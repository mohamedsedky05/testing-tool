# Python Test Generator

Automatically generate and run pytest tests for any Python project using Google Gemini AI.

## Features

- **4 test modes** — unit, integration, static (bug-finding), coverage
- **CLI** — rich terminal UI with progress spinners and results table
- **Web UI** — Flask app with real-time streaming via SSE
- **Auto-runner** — generated tests are executed immediately with pytest

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Get a Gemini API key

1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Create a free API key
3. Set the environment variable:

```bash
# Windows (PowerShell)
$env:GEMINI_API_KEY = "your-key-here"

# Windows (Command Prompt)
set GEMINI_API_KEY=your-key-here

# Linux / macOS
export GEMINI_API_KEY=your-key-here
```

## CLI Usage

```bash
# Generate unit tests for a project
python tool.py --project ./my_project --type unit

# Generate all test types and save output
python tool.py --project ./my_project --type all --output tests_out.py

# Test against a single file
python tool.py --project ./my_project/module.py --type coverage
```

**Test types:** `unit` | `integration` | `static` | `coverage` | `all`

## Web UI

```bash
python app.py
# Open http://localhost:5000
```

Enter a project path or upload `.py` files, choose a test type, and watch tests
generate and run in real time.

## Run the tool's own test suite

```bash
pytest tests/ -v
```

All 64 tests run without a Gemini API key (the API is mocked).

## Project structure

```
my_testing_tool/
├── core/
│   ├── generator.py   # Gemini API integration
│   ├── reader.py      # Project file scanner + AST parser
│   └── runner.py      # pytest subprocess runner
├── tests/             # Tool's own test suite (64 tests)
├── sample_project/    # Demo project with intentional bugs
├── templates/
│   └── index.html     # Web UI
├── app.py             # Flask web server
├── tool.py            # CLI entry point
└── requirements.txt
```

## Model

Uses **gemini-2.0-flash** — Google's fast, free-tier model via the `google-generativeai` SDK.
