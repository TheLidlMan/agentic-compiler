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

The compiler performs static type checks before code generation.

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

### Functions

```agentic
fn add(a: Int, b: Int) -> Int {
  return a + b
}
```

### If/else

```agentic
if x > 10 {
  print("big")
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

## Compilation target

Agentic compiles to readable Python 3 source. Generated code intentionally avoids imports and mirrors the original program structure.

## Current limits

- No modules or imports
- No classes or structs
- No floats
- No closures
- No list mutation syntax yet
- No optimizer yet
