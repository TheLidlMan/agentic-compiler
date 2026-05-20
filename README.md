# Agentic Compiler

Agentic Compiler is a tiny typed programming language compiler. It lexes, parses, type-checks, and emits readable Python code, then can run the generated program in a restricted execution environment.

This is not an agent-plan artifact generator. It is a real compiler pipeline for a small language.

## Features

- Lexer with comments, strings, integers, booleans, identifiers, and operators
- Recursive descent parser with Pratt-style expression precedence
- AST dataclasses for statements and expressions
- Static checks for variables, mutability, function calls, lists, returns, and operators
- Python code generator
- CLI: `check`, `compile`, `run`, `tokens`, `ast`, `repl`
- Public API: `tokenize`, `parse_source`, `check_source`, `compile_source`, `run_source`
- Tested with pytest, ruff, and strict mypy

## Install

```bash
pip install -e .[dev]
```

## Quick start

Create `main.ag`:

```agentic
fn fact(n: Int) -> Int {
  if n <= 1 {
    return 1
  } else {
    return n * fact(n - 1)
  }
}

print(fact(5))
```

Run it:

```bash
agentic-compile run main.ag
# 120
```

Compile it to Python:

```bash
agentic-compile compile main.ag --out main.py
python main.py
```

## Language overview

### Bindings

`let` creates an immutable binding. `var` creates a mutable binding.

```agentic
let answer: Int = 42
var total: Int = 0
total = total + answer
```

### Types

Supported types:

- `Int`
- `Bool`
- `String`
- `Void` for functions that do not return a value
- `List[T]`, for example `List[Int]`

Empty lists require an annotation:

```agentic
let xs: List[Int] = []
```

### Functions

```agentic
fn add(a: Int, b: Int) -> Int {
  return a + b
}

print(add(2, 3))
```

### Control flow

```agentic
var i: Int = 0
while i < 3 {
  print(i)
  i = i + 1
}

for item in [1, 2, 3] {
  print(item)
}
```

### Built-ins

- `print(value)` as a statement
- `len(list)` returns `Int`
- `str(value)` returns `String`

## CLI

```bash
agentic-compile check main.ag
agentic-compile compile main.ag --out main.py
agentic-compile run main.ag
agentic-compile tokens main.ag
agentic-compile ast main.ag
agentic-compile repl
```

## Python API

```python
from agentic_compiler import compile_source, run_source

compiled = compile_source('print(1 + 2)')
print(compiled.python_source)

result = run_source('print(1 + 2)')
assert result.stdout == '3\n'
```

## Development

```bash
python -m pytest -q
python -m ruff check .
python -m mypy src/agentic_compiler --strict
```

## Status

Alpha. The compiler is deliberately small, but the pipeline is real: source text becomes tokens, AST, checked semantics, generated Python, and optionally execution output.
