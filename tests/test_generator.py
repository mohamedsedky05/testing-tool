"""Tests for core/generator.py — Groq API integration (mocked)."""
from unittest.mock import MagicMock, patch

import pytest

from core.generator import MODEL, SYSTEM_PROMPTS, extract_python_code, generate_tests

# ── Fixtures ─────────────────────────────────────────────────────────────────

SAMPLE_FILES = {"calc.py": "def add(a, b):\n    return a + b\n"}

MOCK_RESPONSE_TEXT = """\
import pytest

def test_add_two_positives():
    from calc import add
    assert add(2, 3) == 5

def test_add_with_zero():
    from calc import add
    assert add(0, 5) == 5
"""


def _mock_client(response_text: str):
    """Return a mock Groq client whose .chat.completions.create() returns response_text."""
    mock_message = MagicMock()
    mock_message.content = response_text

    mock_choice = MagicMock()
    mock_choice.message = mock_message

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response
    return mock_client


# ── extract_python_code ───────────────────────────────────────────────────────

def test_extract_strips_markdown_fence():
    md = f"```python\n{MOCK_RESPONSE_TEXT}```"
    result = extract_python_code(md)
    assert "def test_add" in result
    assert "```" not in result


def test_extract_plain_python_unchanged():
    result = extract_python_code(MOCK_RESPONSE_TEXT)
    assert "def test_add" in result


def test_extract_generic_fence_no_lang():
    md = f"```\n{MOCK_RESPONSE_TEXT}\n```"
    result = extract_python_code(md)
    assert "def test_add" in result


def test_extract_multiple_blocks():
    md = "```python\nimport pytest\n```\n\n```python\ndef test_x(): pass\n```"
    result = extract_python_code(md)
    assert "import pytest" in result
    assert "def test_x" in result


# ── SYSTEM_PROMPTS ────────────────────────────────────────────────────────────

def test_all_test_types_have_prompts():
    for kind in ("unit", "integration", "static", "coverage", "all"):
        assert kind in SYSTEM_PROMPTS
        assert len(SYSTEM_PROMPTS[kind]) > 50


def test_prompts_contain_no_code_output():
    """Prompts must instruct the model to return only Python code."""
    for kind, prompt in SYSTEM_PROMPTS.items():
        assert "ONLY" in prompt or "only" in prompt, (
            f"Prompt for '{kind}' should instruct output-only Python code"
        )


# ── generate_tests ────────────────────────────────────────────────────────────

@patch("core.generator.Groq")
def test_generate_tests_returns_string(mock_cls):
    mock_cls.return_value = _mock_client(MOCK_RESPONSE_TEXT)
    result = generate_tests(SAMPLE_FILES, "unit")
    assert isinstance(result, str)
    assert len(result) > 0


@patch("core.generator.Groq")
def test_generate_tests_calls_generate_content_once(mock_cls):
    client = _mock_client(MOCK_RESPONSE_TEXT)
    mock_cls.return_value = client
    generate_tests(SAMPLE_FILES, "unit")
    client.chat.completions.create.assert_called_once()


@patch("core.generator.Groq")
def test_generate_tests_uses_correct_model(mock_cls):
    client = _mock_client(MOCK_RESPONSE_TEXT)
    mock_cls.return_value = client
    generate_tests(SAMPLE_FILES, "unit")
    call_kwargs = client.chat.completions.create.call_args.kwargs
    assert call_kwargs.get("model") == MODEL


@patch("core.generator.Groq")
def test_generate_tests_passes_code_in_message(mock_cls):
    client = _mock_client(MOCK_RESPONSE_TEXT)
    mock_cls.return_value = client
    generate_tests(SAMPLE_FILES, "unit")
    call_kwargs = client.chat.completions.create.call_args.kwargs
    messages = call_kwargs.get("messages")
    user_content = next(m["content"] for m in messages if m["role"] == "user")
    assert "def add" in user_content          # source code forwarded


@patch("core.generator.Groq")
@pytest.mark.parametrize("test_type", ["unit", "integration", "static", "coverage", "all"])
def test_generate_tests_all_types(mock_cls, test_type):
    mock_cls.return_value = _mock_client(MOCK_RESPONSE_TEXT)
    result = generate_tests(SAMPLE_FILES, test_type)
    assert isinstance(result, str)


@patch("core.generator.Groq")
def test_generate_tests_unknown_type_falls_back_to_unit(mock_cls):
    """Unknown test_type should not raise — falls back to unit prompt."""
    mock_cls.return_value = _mock_client(MOCK_RESPONSE_TEXT)
    result = generate_tests(SAMPLE_FILES, "nonexistent_type")
    assert isinstance(result, str)
