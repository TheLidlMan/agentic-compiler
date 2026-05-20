# Compiler pipeline

Agentic Compiler is split into explicit stages.

1. `lexer.py`: source text to token stream
2. `parser.py`: token stream to AST
3. `typechecker.py`: AST semantic validation
4. `threeaddr.py`: AST to three-address IR and simple IR execution
5. `codegen.py`: AST to Python source
6. `compiler.py`: public orchestration and execution wrapper
7. `cli.py`: Typer command line interface

Diagnostics are represented by `Diagnostic` and surfaced through result objects or `CompileError` for parse-time failures.

## Backends

### Python backend

The Python backend emits functions before top-level executable code. This preserves source-level forward references like:

```agentic
print(double(21))
fn double(x: Int) -> Int { return x * 2 }
```

The runtime wrapper executes generated Python with a deliberately small builtin set: `print`, `len`, `str`, `range`, and `list`.

### Three-address IR backend

The IR backend exists to make the compiler feel like a real compiler rather than just a transpiler. It lowers nested expressions into temporary variables and lowers loops into labels plus jumps.

Example source:

```agentic
var total: Int = 0
var i: Int = 0
while i < 3 {
  total = total + i
  i = i + 1
}
print(total)
```

Example IR shape:

```text
total = 0
i = 0
L0:
t0 = i < 3
ifz t0 goto L1
total = total + i
i = i + 1
goto L0
L1:
print total
```

This mirrors the WHILE3ADDR feature set: scalar assignments, binary operations, labels, `goto`, and conditional jumps.
