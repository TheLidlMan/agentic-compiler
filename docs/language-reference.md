# Agentic Language Reference

Agentic source files use the `.ag` extension by convention.

## Lexical structure

Whitespace separates tokens. Newlines are not significant. Semicolons are optional separators.

Line comments start with `//` and continue to the end of the line.

String literals use double quotes and support common escapes like `\n`, `\t`, `\"`, and `\\`.

## Types

- `Int`
- `Bool`
- `String`
- `Void`
- `List[T]`

The compiler performs static type checks before code generation. Unknown type names are rejected. `Void` is only valid as a function return type.

## Statements

### Immutable binding

```agentic
let name: String = "Ada"
```

### Mutable binding

```agentic
var count: Int = 0
count = count + 1
```

### List index assignment

The list binding must be mutable and the assigned value must match the element type.

```agentic
var xs: List[Int] = [1, 2, 3]
xs[1] = 20
```

### Functions

```agentic
fn add(a: Int, b: Int) -> Int {
  return a + b
}
```

Non-`Void` functions must definitely return. Duplicate function names and duplicate parameter names are rejected.

### If / else if / else

```agentic
if x > 10 {
  print("big")
} else if x == 10 {
  print("ten")
} else {
  print("small")
}
```

### While

```agentic
while count < 3 {
  count = count + 1
}
```

### For

```agentic
for item in [1, 2, 3] {
  print(item)
}

for i in range(0, 5) {
  print(i)
}
```

### Break and continue

`break` and `continue` are valid only inside `while` and `for` loops.

```agentic
while true {
  if done { break }
  continue
}
```

## Expressions

Operator precedence from tightest to loosest:

1. calls and indexing
2. unary `!` and `-`
3. `*`, `/`, `%`
4. `+`, `-`
5. `<`, `<=`, `>`, `>=`
6. `==`, `!=`
7. `&&`
8. `||`

`Int / Int` uses integer division and compiles to Python `//`.

## Built-ins

- `len(list) -> Int`
- `str(value) -> String`
- `range(...) -> List[Int]`

## Compilation targets

### Python

Agentic compiles to readable Python 3 source. Function definitions are emitted before top-level executable statements so forward function references work.

### Three-address IR

The `ir` backend emits WHILE3ADDR-style code:

- constants and copies: `x = 1`, `y = x`
- binary ops: `t0 = x + y`
- labels: `L0:`
- unconditional jumps: `goto L0`
- conditional jumps: `ifz t0 goto L1`
- output: `print x`

Nested expressions are lowered through compiler-generated temporaries.

## Current limits

- No modules or imports
- No classes or structs
- No floats
- No closures
- Three-address IR execution currently targets scalar control-flow programs, not lists/functions
- No optimizer yet
