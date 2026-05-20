# Architecture

Agentic Compiler is a pass-based compiler for agent work.

## Core objects

- `CompilerConfig` controls project name and selected passes.
- `CompileContext` carries mutable state between passes.
- `CompilerPass` transforms the context and returns a `StageResult`.
- `CompileResult` contains final status, diagnostics, stage results, and artifacts.

## Default pipeline

1. `ParsePass`
   - Normalizes the raw goal.
   - Infers simple capabilities.
   - Fails fast on empty input.

2. `PlanPass`
   - Creates small agent tasks.
   - Keeps implementation, tests, and review explicit.

3. `ReviewPass`
   - Checks for basic plan quality.
   - Emits diagnostics instead of hiding uncertainty.

4. `EmitPass`
   - Writes three stable artifacts.
   - Keeps human-readable and machine-readable output together.

## Extension model

Add new passes by implementing:

```python
class MyPass(CompilerPass):
    name = "my-pass"

    def run(self, context: CompileContext) -> StageResult:
        ...
```

Future LLM adapters should plug into passes, not replace the compiler contract. The compiler must still emit typed diagnostics and deterministic artifacts.
