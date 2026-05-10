"""
Generates pytest test code using the Groq API.
Supports four test generation modes: unit, integration, static, coverage.
"""
import os
import re
from typing import Dict, Generator

from groq import Groq

MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPTS: Dict[str, str] = {
    "unit": (
        "You are an expert Python test engineer. Generate comprehensive pytest unit tests.\n"
        "Rules:\n"
        "- Test each function in complete isolation; mock all external dependencies.\n"
        "- Cover: happy path, boundary conditions, error/exception cases.\n"
        "- Use pytest fixtures for shared setup.\n"
        "- Name tests descriptively: test_<function>_<scenario>.\n"
        "- Output ONLY valid Python code. No markdown, no explanation text."
    ),
    "integration": (
        "You are an expert Python test engineer. Generate pytest integration tests.\n"
        "Rules:\n"
        "- Test how multiple components interact; use real objects, mock only external I/O.\n"
        "- Cover complete workflows and data transformations end-to-end.\n"
        "- Verify side effects and inter-component contracts.\n"
        "- Output ONLY valid Python code. No markdown, no explanation text."
    ),
    "static": (
        "You are an expert Python code reviewer. Generate pytest tests that expose latent bugs.\n"
        "Focus on:\n"
        "- Missing input validation (None, empty, negative values).\n"
        "- Division-by-zero and ZeroDivisionError paths.\n"
        "- Off-by-one errors in loops and slices.\n"
        "- Unhandled exceptions (KeyError, IndexError, TypeError).\n"
        "- Security issues: path traversal, injection, unsafe deserialization.\n"
        "- Each test must include a comment explaining the bug it targets.\n"
        "- Output ONLY valid Python code. No markdown, no explanation text."
    ),
    "coverage": (
        "You are an expert Python test engineer. Generate pytest tests to maximise code coverage.\n"
        "Rules:\n"
        "- Cover every branch of every conditional statement.\n"
        "- Exercise all loop variants: zero iterations, one, many.\n"
        "- Trigger every exception-handling block.\n"
        "- Hit boundary values for all numeric parameters.\n"
        "- Output ONLY valid Python code. No markdown, no explanation text."
    ),
    "all": (
        "You are an expert Python test engineer. Generate a comprehensive pytest test suite "
        "that combines unit tests, integration tests, static-analysis tests (to catch bugs), "
        "and coverage-maximising tests.\n"
        "- Organise tests into clearly commented sections.\n"
        "- Cover every function: normal cases, edge cases, error cases.\n"
        "- Output ONLY valid Python code. No markdown, no explanation text."
    ),
}


def extract_python_code(text: str) -> str:
    """Strip markdown fences from the model's response, returning bare Python."""
    matches = re.findall(r"```(?:python)?\n(.*?)```", text, re.DOTALL)
    if matches:
        return "\n\n".join(m.strip() for m in matches)

    stripped = text.strip()
    if stripped.startswith(("import ", "from ", "#", "def ", "class ", "@")):
        return stripped

    return stripped


def generate_tests(code_files: Dict[str, str], test_type: str) -> str:
    """
    Generate tests for the given source files using Groq (blocking).

    Args:
        code_files: Mapping of {relative_path: source_code}.
        test_type: One of 'unit', 'integration', 'static', 'coverage', 'all'.

    Returns:
        Cleaned pytest-compatible Python code string.
    """
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

    code_context = "\n\n".join(
        f"# === File: {name} ===\n{code}" for name, code in code_files.items()
    )
    system_prompt = SYSTEM_PROMPTS.get(test_type, SYSTEM_PROMPTS["unit"])
    user_message = (
        f"Generate {test_type} tests for the following Python source code.\n"
        "Make every test actually runnable with pytest.\n\n"
        f"{code_context}"
    )

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=4096,
    )
    return extract_python_code(response.choices[0].message.content)


def generate_tests_streaming(
    code_files: Dict[str, str], test_type: str
) -> Generator[str, None, None]:
    """
    Generate tests with token-level streaming.
    Yields raw text chunks as they arrive from Groq.
    Callers are responsible for assembling and cleaning the full output.
    """
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

    code_context = "\n\n".join(
        f"# === File: {name} ===\n{code}" for name, code in code_files.items()
    )
    system_prompt = SYSTEM_PROMPTS.get(test_type, SYSTEM_PROMPTS["unit"])
    user_message = (
        f"Generate {test_type} tests for the following Python source code.\n"
        "Make every test actually runnable with pytest.\n\n"
        f"{code_context}"
    )

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=4096,
        stream=True,
    )
    for chunk in stream:
        content = chunk.choices[0].delta.content
        if content:
            yield content
