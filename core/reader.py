"""
Scans Python project directories and extracts code structure.
Handles both single files and full project directories.
"""
import ast
from pathlib import Path
from typing import Dict

# Directories to skip during project scan
_SKIP_DIRS = {
    "__pycache__", ".git", ".venv", "venv", "env", ".env",
    "node_modules", ".pytest_cache", ".mypy_cache", "dist", "build",
    ".tox", ".eggs", ".idea", ".vscode",
}


def scan_project(project_path: str) -> Dict[str, str]:
    """
    Recursively scan a Python project and return all .py file contents.

    Args:
        project_path: Path to a project directory or a single .py file.

    Returns:
        Dict mapping relative file paths to their source code strings.

    Raises:
        FileNotFoundError: If the path does not exist.
        ValueError: If a single file path is not a .py file.
    """
    path = Path(project_path)

    if not path.exists():
        raise FileNotFoundError(f"Path does not exist: {project_path}")

    # Handle single-file input
    if path.is_file():
        if path.suffix != ".py":
            raise ValueError(f"Not a Python file: {project_path}")
        return {path.name: path.read_text(encoding="utf-8", errors="ignore")}

    files: Dict[str, str] = {}
    for py_file in sorted(path.rglob("*.py")):
        # Skip any file nested under a blacklisted directory name
        if any(part in _SKIP_DIRS for part in py_file.parts):
            continue

        rel_path = py_file.relative_to(path).as_posix()
        try:
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            if content.strip():  # skip empty files
                files[rel_path] = content
        except OSError:
            pass

    return files


def extract_signatures(code: str) -> dict:
    """
    Extract function and class signatures from Python source code.

    Returns a dict with two keys:
      - "functions": list of dicts with name, args, lineno, docstring, is_async
      - "classes": list of dicts with name, methods, lineno, docstring, bases
    """
    result: dict = {"functions": [], "classes": []}

    try:
        tree = ast.parse(code)
    except SyntaxError:
        return result

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result["functions"].append(
                {
                    "name": node.name,
                    "args": [a.arg for a in node.args.args],
                    "lineno": node.lineno,
                    "docstring": ast.get_docstring(node) or "",
                    "is_async": isinstance(node, ast.AsyncFunctionDef),
                }
            )
        elif isinstance(node, ast.ClassDef):
            methods = [
                item.name
                for item in node.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            bases = []
            for base in node.bases:
                try:
                    bases.append(ast.unparse(base))
                except Exception:
                    bases.append(str(base))

            result["classes"].append(
                {
                    "name": node.name,
                    "methods": methods,
                    "lineno": node.lineno,
                    "docstring": ast.get_docstring(node) or "",
                    "bases": bases,
                }
            )

    return result


def format_code_context(files: Dict[str, str]) -> str:
    """Format multiple source files into a single annotated string for AI context."""
    parts = []
    for filename, code in files.items():
        parts.append(f"# === File: {filename} ===\n{code}")
    return "\n\n".join(parts)
