# Compiler pipeline

Agentic Compiler is split into explicit stages.

1. `lexer.py`: source text to token stream
2. `parser.py`: token stream to AST
3. `typechecker.py`: AST semantic validation
4. `codegen.py`: AST to Python source
5. `compiler.py`: public orchestration and execution wrapper
6. `cli.py`: Typer command line interface

Diagnostics are represented by `Diagnostic` and surfaced through result objects or `CompileError` for parse-time failures.
