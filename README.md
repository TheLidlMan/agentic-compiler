# Agentic Compiler

Agentic Compiler turns a high-level goal into a deterministic bundle that agents can execute and humans can review.

It is not another chat wrapper. It treats agent work like a compiler pipeline:

1. **Parse** the goal into a normalized intent.
2. **Plan** small agent tasks.
3. **Review** the plan before work starts.
4. **Emit** artifacts agents can run from.

The default pipeline is deterministic and local. LLM adapters can be added without changing the artifact contract.

## Install

```bash
pip install agentic-compiler
```

From source:

```bash
git clone https://github.com/TheLidlMan/agentic-compiler.git
cd agentic-compiler
pip install -e ".[dev]"
```

## Quick start

```bash
agentic-compile compile "Build a tiny REST API with health checks" --project demo-api --out build/demo-api
agentic-compile validate build/demo-api
```

Output:

- `PLAN.md` - human-readable build plan
- `CHECKLIST.md` - quality gate checklist
- `AGENT_TASKS.yaml` - machine-readable task list

## Python API

```python
from agentic_compiler import AgenticCompiler, CompilerConfig

compiler = AgenticCompiler(CompilerConfig(project_name="demo-api"))
result = compiler.compile("Build a tiny REST API with health checks")
result.write_to("build/demo-api")
```

## Why this exists

Agent-generated work gets messy when plans are implicit. This project makes the plan explicit, typed, testable, and reviewable before agents start spraying code around.

## Development

```bash
pip install -e ".[dev]"
pytest -q
ruff check .
mypy src/agentic_compiler
```

## Status

Alpha. Useful today as a local deterministic compiler for agent task bundles. The next obvious step is adding provider adapters for LLM-backed parse and review passes.

## License

MIT
