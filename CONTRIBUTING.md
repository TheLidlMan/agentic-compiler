# Contributing

Keep the compiler boring and inspectable. Agent systems fail when magic replaces contracts.

## Local checks

```bash
pip install -e ".[dev]"
pytest -q
ruff check .
mypy src/agentic_compiler
```

## Rules

- Add tests for behavior changes.
- Keep passes small.
- Emit diagnostics for uncertainty.
- Do not make network calls in the default compiler pipeline.
- Keep generated artifacts stable unless a change is intentional and documented.
