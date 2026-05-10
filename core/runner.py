"""
Executes generated pytest tests in a subprocess and parses the results.
Handles temp-file lifecycle, PYTHONPATH setup, and output parsing.
"""
import os
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict


def run_tests(test_code: str, project_path: str = None) -> Dict[str, Any]:
    """
    Write test_code to a temp file, run pytest, parse and return results.

    Args:
        test_code: Valid Python test code compatible with pytest.
        project_path: Optional directory to prepend to PYTHONPATH so the
                      generated tests can import from the target project.

    Returns:
        Dict with keys:
          success (bool), total (int), passed (int), failed (int),
          errors (int), warnings (int), skipped (int),
          output (str), test_code (str), error_message (str|None)
    """
    results: Dict[str, Any] = {
        "success": False,
        "total": 0,
        "passed": 0,
        "failed": 0,
        "errors": 0,
        "warnings": 0,
        "skipped": 0,
        "output": "",
        "test_code": test_code,
        "error_message": None,
    }

    # Inject sys.path fixup so imports resolve against the target project
    path_preamble = ""
    if project_path:
        escaped = project_path.replace("\\", "\\\\")
        path_preamble = (
            "import sys as _sys\n"
            f'_sys.path.insert(0, r"{escaped}")\n\n'
        )
    full_code = path_preamble + test_code

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix="_test.py",
            prefix="generated_",
            delete=False,
            encoding="utf-8",
        ) as tmp:
            tmp.write(full_code)
            tmp_path = tmp.name

        env = os.environ.copy()
        if project_path:
            existing = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = (
                f"{project_path}{os.pathsep}{existing}" if existing else project_path
            )

        cmd = [
            sys.executable, "-m", "pytest",
            tmp_path,
            "-v",
            "--tb=short",
            "--no-header",
            "-q",
        ]

        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
        )

        output = proc.stdout + ("\n" + proc.stderr if proc.stderr.strip() else "")
        results["output"] = output.strip()
        results.update(_parse_output(output))
        results["success"] = proc.returncode == 0

    except subprocess.TimeoutExpired:
        results["error_message"] = "Test execution timed out (120 s limit)."
        results["output"] = "Timeout: tests exceeded the 120-second limit."
    except Exception as exc:
        results["error_message"] = str(exc)
        results["output"] = f"Runner error: {exc}"
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    return results


def _parse_output(output: str) -> Dict[str, int]:
    """Parse pytest's summary line into a counts dict."""
    counts: Dict[str, int] = {
        "passed": 0,
        "failed": 0,
        "errors": 0,
        "warnings": 0,
        "skipped": 0,
        "total": 0,
    }

    pattern = re.compile(
        r"(\d+)\s+(passed|failed|error(?:s)?|warning(?:s)?|skipped)",
        re.IGNORECASE,
    )
    _label_map = {
        "passed":  "passed",
        "failed":  "failed",
        "error":   "errors",
        "warning": "warnings",
        "skipped": "skipped",
    }
    for m in pattern.finditer(output):
        n    = int(m.group(1))
        key  = _label_map.get(m.group(2).lower().rstrip("s"))
        if key:
            counts[key] += n

    # Collection errors / SyntaxErrors are not caught by the summary line
    if ("ERROR collecting" in output or "SyntaxError" in output) and counts["errors"] == 0:
        counts["errors"] = 1

    counts["total"] = counts["passed"] + counts["failed"] + counts["errors"]
    return counts


def validate_test_syntax(test_code: str) -> bool:
    """Return True if test_code compiles without a SyntaxError."""
    try:
        compile(test_code, "<generated>", "exec")
        return True
    except SyntaxError:
        return False
