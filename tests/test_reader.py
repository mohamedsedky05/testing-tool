"""Tests for core/reader.py — file scanning and signature extraction."""
import pytest
from core.reader import extract_signatures, format_code_context, scan_project


# ── scan_project ────────────────────────────────────────────────────────────

def test_scan_single_file(tmp_path):
    f = tmp_path / "module.py"
    f.write_text("def hello():\n    return 'world'\n")
    result = scan_project(str(f))
    assert "module.py" in result
    assert "def hello()" in result["module.py"]


def test_scan_directory_returns_all_py_files(tmp_path):
    (tmp_path / "a.py").write_text("x = 1")
    (tmp_path / "b.py").write_text("y = 2")
    result = scan_project(str(tmp_path))
    assert len(result) == 2
    assert "a.py" in result
    assert "b.py" in result


def test_scan_skips_pycache(tmp_path):
    pycache = tmp_path / "__pycache__"
    pycache.mkdir()
    (pycache / "cached.py").write_text("# cached")
    (tmp_path / "real.py").write_text("x = 1")
    result = scan_project(str(tmp_path))
    assert list(result.keys()) == ["real.py"]


def test_scan_skips_dot_venv(tmp_path):
    venv = tmp_path / ".venv"
    venv.mkdir()
    (venv / "lib.py").write_text("# venv lib")
    (tmp_path / "app.py").write_text("pass")
    result = scan_project(str(tmp_path))
    assert list(result.keys()) == ["app.py"]


def test_scan_nonexistent_path_raises():
    with pytest.raises(FileNotFoundError):
        scan_project("/this/path/does/not/exist/at/all")


def test_scan_non_py_single_file_raises(tmp_path):
    f = tmp_path / "data.txt"
    f.write_text("hello")
    with pytest.raises(ValueError):
        scan_project(str(f))


def test_scan_skips_empty_files(tmp_path):
    (tmp_path / "empty.py").write_text("")
    (tmp_path / "nonempty.py").write_text("x = 1")
    result = scan_project(str(tmp_path))
    assert "empty.py" not in result
    assert "nonempty.py" in result


def test_scan_nested_subdirectory(tmp_path):
    sub = tmp_path / "pkg"
    sub.mkdir()
    (sub / "mod.py").write_text("z = 3")
    result = scan_project(str(tmp_path))
    assert any("mod.py" in k for k in result)


# ── extract_signatures ───────────────────────────────────────────────────────

def test_extract_functions():
    code = "def add(a, b):\n    return a + b\n"
    sig = extract_signatures(code)
    names = [f["name"] for f in sig["functions"]]
    assert "add" in names


def test_extract_function_args():
    code = "def greet(name: str, loud: bool = False): pass"
    sig = extract_signatures(code)
    fn = next(f for f in sig["functions"] if f["name"] == "greet")
    assert "name" in fn["args"]
    assert "loud" in fn["args"]


def test_extract_async_function():
    code = "async def fetch(url):\n    pass"
    sig = extract_signatures(code)
    fn = sig["functions"][0]
    assert fn["name"] == "fetch"
    assert fn["is_async"] is True


def test_extract_class():
    code = "class Calc:\n    def add(self, a, b): return a+b\n"
    sig = extract_signatures(code)
    assert len(sig["classes"]) == 1
    cls = sig["classes"][0]
    assert cls["name"] == "Calc"
    assert "add" in cls["methods"]


def test_extract_class_docstring():
    code = 'class Foo:\n    """My class."""\n    pass'
    sig = extract_signatures(code)
    assert sig["classes"][0]["docstring"] == "My class."


def test_extract_invalid_syntax_returns_empty():
    result = extract_signatures("def broken(!!!")
    assert result == {"functions": [], "classes": []}


# ── format_code_context ──────────────────────────────────────────────────────

def test_format_code_context_includes_filenames():
    files = {"a.py": "x = 1", "b.py": "y = 2"}
    ctx = format_code_context(files)
    assert "a.py" in ctx
    assert "b.py" in ctx
    assert "x = 1" in ctx
