"""
Flask web application for the Python Test Generator Tool.
Real-time progress is streamed to the browser via Server-Sent Events (SSE)
carried over a chunked POST response (fetch + ReadableStream on the client).
"""
import json
import os
import tempfile
import uuid
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request, stream_with_context
from werkzeug.utils import secure_filename

from core.generator import extract_python_code, generate_tests_streaming
from core.reader import scan_project
from core.runner import run_tests

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB upload limit
app.config["UPLOAD_FOLDER"] = tempfile.gettempdir()


# ── helpers ───────────────────────────────────────────────────────────────────

def _sse(event_type: str, payload: dict) -> str:
    """Format a single SSE data line."""
    return f"data: {json.dumps({'type': event_type, 'data': payload})}\n\n"


def _allowed(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() == "py"


# ── routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/run-tests", methods=["POST"])
def run_tests_endpoint():
    """
    Stream test generation and execution progress via SSE.

    Expects JSON body: { project_path: str, test_type: str }
    Streams events: progress | files | code_chunk | code_complete | results | error | done
    """
    body = request.get_json(silent=True) or {}
    project_path = (body.get("project_path") or "").strip()
    test_type = body.get("test_type", "unit")

    if not project_path:
        return jsonify({"error": "project_path is required"}), 400

    def _stream():
        # ── 1. Scan project ──────────────────────────────────────────────────
        yield _sse("progress", {"step": "reading", "message": "Scanning project files…"})

        try:
            files = scan_project(project_path)
        except FileNotFoundError as exc:
            yield _sse("error", {"message": str(exc)})
            return

        if not files:
            yield _sse("error", {"message": "No Python files found in the project."})
            return

        yield _sse(
            "files",
            {"files": list(files.keys()), "count": len(files)},
        )
        yield _sse(
            "progress",
            {"step": "reading_done", "message": f"Found {len(files)} Python file(s)."},
        )

        # ── 2. Generate tests (streaming) ────────────────────────────────────
        yield _sse(
            "progress",
            {"step": "generating", "message": f"Generating {test_type} tests with Groq…"},
        )

        raw_output = ""
        try:
            for chunk in generate_tests_streaming(files, test_type):
                raw_output += chunk
                yield _sse("code_chunk", {"chunk": chunk})
        except Exception as exc:
            yield _sse("error", {"message": f"Groq API error: {exc}"})
            return

        clean_code = extract_python_code(raw_output)
        yield _sse("code_complete", {"code": clean_code})
        yield _sse(
            "progress",
            {"step": "generating_done", "message": "Tests generated successfully."},
        )

        # ── 3. Run tests ─────────────────────────────────────────────────────
        yield _sse("progress", {"step": "running", "message": "Running tests with pytest…"})

        results = run_tests(clean_code, project_path)

        yield _sse(
            "results",
            {
                "success": results["success"],
                "total": results["total"],
                "passed": results["passed"],
                "failed": results["failed"],
                "errors": results["errors"],
                "skipped": results.get("skipped", 0),
                "output": results["output"],
                "error_message": results.get("error_message"),
            },
        )
        yield _sse("done", {"message": "All done."})

    return Response(
        stream_with_context(_stream()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.route("/api/upload", methods=["POST"])
def upload_files():
    """
    Accept one or more .py file uploads, save them to a temp directory,
    and return the directory path for use as project_path.
    """
    files = request.files.getlist("files")
    if not files:
        return jsonify({"error": "No files provided."}), 400

    upload_dir = Path(app.config["UPLOAD_FOLDER"]) / f"testgen_{uuid.uuid4().hex[:8]}"
    upload_dir.mkdir(parents=True, exist_ok=True)

    saved = []
    for f in files:
        if f and f.filename and _allowed(f.filename):
            name = secure_filename(f.filename)
            f.save(str(upload_dir / name))
            saved.append(name)

    if not saved:
        return jsonify({"error": "No valid .py files found in upload."}), 400

    return jsonify({"path": str(upload_dir), "files": saved})


# ── entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  Python Test Generator – Web UI")
    print("  http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host="0.0.0.0", port=5000)
