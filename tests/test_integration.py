"""
End-to-end integration tests for the full pipeline:
    reader → generator (mocked) → runner

These tests exercise the complete tool against the sample_project directory.
The Groq API is mocked so no GROQ_API_KEY is required.
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Ensure the project root is importable regardless of working directory
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

SAMPLE_PROJECT = ROOT / "sample_project"

# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_mock_client(test_code: str):
    """Return a mock Groq client whose .chat.completions.create() returns test_code."""
    mock_message = MagicMock()
    mock_message.content = test_code

    mock_choice = MagicMock()
    mock_choice.message = mock_message

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response
    return mock_client


SIMPLE_PASSING_TESTS = """
import pytest

def test_placeholder_always_passes():
    assert 1 + 1 == 2

def test_string_upper():
    assert "hello".upper() == "HELLO"
"""


# ── Sample project filesystem ─────────────────────────────────────────────────

def test_sample_project_directory_exists():
    assert SAMPLE_PROJECT.exists(), f"sample_project not found at {SAMPLE_PROJECT}"


def test_sample_project_has_expected_files():
    files = list(SAMPLE_PROJECT.glob("*.py"))
    names = [f.name for f in files]
    assert "calculator.py" in names
    assert "api_client.py" in names
    assert "data_processor.py" in names


# ── Reader on sample project ──────────────────────────────────────────────────

def test_reader_scans_sample_project():
    from core.reader import scan_project
    files = scan_project(str(SAMPLE_PROJECT))
    assert len(files) >= 3


def test_reader_returns_calculator_source():
    from core.reader import scan_project
    files = scan_project(str(SAMPLE_PROJECT))
    assert "calculator.py" in files
    assert "def add" in files["calculator.py"]


def test_reader_extracts_calculator_signatures():
    from core.reader import extract_signatures, scan_project
    files = scan_project(str(SAMPLE_PROJECT))
    sigs = extract_signatures(files["calculator.py"])
    fn_names = [f["name"] for f in sigs["functions"]]
    assert "add" in fn_names
    assert "divide" in fn_names
    assert "multiply" in fn_names


def test_reader_extracts_api_client_class():
    from core.reader import extract_signatures, scan_project
    files = scan_project(str(SAMPLE_PROJECT))
    sigs = extract_signatures(files["api_client.py"])
    class_names = [c["name"] for c in sigs["classes"]]
    assert "APIClient" in class_names


# ── Full pipeline: reader → (mocked) generator → runner ──────────────────────

@patch("core.generator.Groq")
def test_pipeline_unit_tests(mock_cls):
    mock_cls.return_value = _make_mock_client(SIMPLE_PASSING_TESTS)

    from core.generator import generate_tests
    from core.reader import scan_project
    from core.runner import run_tests

    files = scan_project(str(SAMPLE_PROJECT))
    code = generate_tests(files, "unit")

    assert code is not None
    assert len(code.strip()) > 0

    results = run_tests(code, str(SAMPLE_PROJECT))
    assert "success" in results
    assert "total" in results
    assert results["total"] >= 0


@patch("core.generator.Groq")
@pytest.mark.parametrize("test_type", ["unit", "integration", "static", "coverage"])
def test_pipeline_all_test_types(mock_cls, test_type):
    mock_cls.return_value = _make_mock_client(SIMPLE_PASSING_TESTS)

    from core.generator import generate_tests
    from core.reader import scan_project
    from core.runner import run_tests

    files = scan_project(str(SAMPLE_PROJECT))
    code = generate_tests(files, test_type)
    results = run_tests(code, str(SAMPLE_PROJECT))

    assert isinstance(results["success"], bool)


@patch("core.generator.Groq")
def test_pipeline_passes_with_runnable_tests(mock_cls):
    """A pipeline run with genuinely passing tests should report success."""
    mock_cls.return_value = _make_mock_client(SIMPLE_PASSING_TESTS)

    from core.generator import generate_tests
    from core.reader import scan_project
    from core.runner import run_tests

    files = scan_project(str(SAMPLE_PROJECT))
    code = generate_tests(files, "unit")
    results = run_tests(code, str(SAMPLE_PROJECT))

    assert results["passed"] >= 2
    assert results["success"] is True


@patch("core.generator.Groq")
def test_pipeline_detects_failing_test(mock_cls):
    """A pipeline run with a deliberately failing test reports failure."""
    failing_code = "def test_intentional_fail():\n    assert False\n"
    mock_cls.return_value = _make_mock_client(failing_code)

    from core.generator import generate_tests
    from core.reader import scan_project
    from core.runner import run_tests

    files = scan_project(str(SAMPLE_PROJECT))
    code = generate_tests(files, "unit")
    results = run_tests(code, str(SAMPLE_PROJECT))

    assert results["failed"] >= 1
    assert results["success"] is False
