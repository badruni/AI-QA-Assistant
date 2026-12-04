# Testing Guide — AI QA Assistant

## Official test runner (recommended)

Always use the isolated runner so `AI_QA_DATA_DIR` is set to a temporary
directory **before** any application module is imported:

```powershell
# Windows (PowerShell)
$env:AI_QA_DATA_DIR = "C:\Users\ASUS\AI_QA_Assistant_Data"   # may point anywhere; runner overrides it
.\.venv-scanner\Scripts\python.exe tools/run_tests_isolated.py
```

```bash
# Run a single module
python tools/run_tests_isolated.py tests.test_demo_output_quality

# Verbose
python tools/run_tests_isolated.py -v

# Filter by file pattern
python tools/run_tests_isolated.py -p "test_test_*.py"
```

The runner:
- creates a temporary DataRoot under `%TEMP%`;
- sets `AI_QA_DATA_DIR` (and `AI_QA_TEST_RUNNER_ACTIVE=1`) before importing any module;
- runs `unittest discover` (or the requested modules) as a subprocess;
- removes the temporary DataRoot afterwards;
- returns the test process exit code.

## Direct unittest (not recommended)

Running `python -m unittest ...` directly requires `AI_QA_DATA_DIR` to be
set, but it does **not** guarantee isolation if the variable points to a real
DataRoot. Prefer the isolated runner. If you must run directly, point the
variable at a throwaway directory:

```powershell
$env:AI_QA_DATA_DIR = "$env:TEMP\ai_qa_test_scratchpad"
```

## Regression guards

- `tests/test_isolated_runner.py` only passes under the isolated runner.
- `TestIsolation` classes in `test_demo_output_quality.py` and
  `test_test_case_model.py` verify that no test writes to the user's DataRoot.

## Safety rules for tests

- Never point `AI_QA_DATA_DIR` at the user's DataRoot during development.
- Always use an isolated temporary DataRoot.
- Do not delete or modify user DataRoot artifacts (`GUIDE`, `DEMO`, `EVP`,
  `UATP`, `LOGGER_TEST`, `SECURITY_TEST`).
