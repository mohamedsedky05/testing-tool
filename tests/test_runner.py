"""Tests for core/runner.py — pytest execution and result parsing."""
import pytest
from core.runner import _parse_output, run_tests, validate_test_syntax

# ── Test code fixtures ────────────────────────────────────────────────────────

PASSING = """
def test_math():
    assert 1 + 1 == 2

def test_strings():
    assert "hello".upper() == "HELLO"

def test_lists():
    lst = [1, 2, 3]
    assert len(lst) == 3
"""

FAILING = """
def test_will_fail():
    assert 1 == 2, "intentional failure"
"""

MIXED = """
def test_passes():
    assert True

def test_fails():
    assert False
"""

SYNTAX_ERROR = "def broken(:\n    pass"

IMPORT_ERROR = """
import nonexistent_module_xyz

def test_something():
    assert True
"""


# ── run_tests: return structure ───────────────────────────────────────────────

def test_run_tests_returns_required_keys():
    results = run_tests(PASSING)
    required = {"success", "total", "passed", "failed", "errors", "output", "test_code"}
    assert required.issubset(results.keys())


def test_run_tests_stores_test_code():
    results = run_tests(PASSING)
    assert results["test_code"] == PASSING


# ── run_tests: pass/fail detection ───────────────────────────────────────────

def test_run_passing_tests_success_true():
    results = run_tests(PASSING)
    assert results["success"] is True
    assert results["passed"] >= 3
    assert results["failed"] == 0


def test_run_failing_tests_success_false():
    results = run_tests(FAILING)
    assert results["success"] is False
    assert results["failed"] >= 1


def test_run_mixed_tests_counts():
    results = run_tests(MIXED)
    assert results["passed"] >= 1
    assert results["failed"] >= 1
    assert results["success"] is False


# ── run_tests: output captured ────────────────────────────────────────────────

def test_run_tests_output_not_empty():
    results = run_tests(PASSING)
    assert len(results["output"]) > 0


def test_run_failing_test_output_contains_fail_info():
    results = run_tests(FAILING)
    assert "FAILED" in results["output"] or "assert" in results["output"].lower()


# ── run_tests: error handling ─────────────────────────────────────────────────

def test_run_syntax_error_handled():
    results = run_tests(SYNTAX_ERROR)
    # Should not raise; errors count should be non-zero or output mentions error
    assert results["errors"] > 0 or "error" in results["output"].lower()


def test_run_import_error_handled():
    results = run_tests(IMPORT_ERROR)
    assert results["errors"] > 0 or "error" in results["output"].lower()


# ── _parse_output ─────────────────────────────────────────────────────────────

def test_parse_all_passed():
    out = "3 passed in 0.10s"
    r = _parse_output(out)
    assert r["passed"] == 3
    assert r["failed"] == 0
    assert r["total"]  == 3


def test_parse_mixed_summary():
    out = "2 passed, 1 failed in 0.50s"
    r = _parse_output(out)
    assert r["passed"] == 2
    assert r["failed"] == 1
    assert r["total"]  == 3


def test_parse_with_errors():
    out = "1 passed, 1 failed, 2 errors in 0.30s"
    r = _parse_output(out)
    assert r["passed"] == 1
    assert r["failed"] == 1
    assert r["errors"] == 2


def test_parse_with_warnings():
    out = "4 passed, 2 warnings in 0.20s"
    r = _parse_output(out)
    assert r["passed"]   == 4
    assert r["warnings"] == 2


def test_parse_skipped():
    out = "2 passed, 1 skipped in 0.15s"
    r = _parse_output(out)
    assert r["passed"]  == 2
    assert r["skipped"] == 1


def test_parse_empty_output():
    r = _parse_output("")
    assert r["total"] == 0


def test_parse_collection_error_sets_error_count():
    out = "ERROR collecting test_broken.py\nSyntaxError: ..."
    r = _parse_output(out)
    assert r["errors"] >= 1


# ── validate_test_syntax ──────────────────────────────────────────────────────

def test_validate_valid_code():
    assert validate_test_syntax(PASSING) is True


def test_validate_invalid_code():
    assert validate_test_syntax(SYNTAX_ERROR) is False


def test_validate_empty_string():
    assert validate_test_syntax("") is True


def test_validate_imports_only():
    assert validate_test_syntax("import os\nimport sys\n") is True
