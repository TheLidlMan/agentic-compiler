# CLI Reference

## `agentic-compile compile`

Compile a high-level goal into artifacts.

```bash
agentic-compile compile "Build a CLI" --project my-cli --out build/my-cli
```

Options:

- `--project`, `-p`: project name used in emitted artifacts.
- `--out`, `-o`: output directory. Defaults to `agentic-build`.

## `agentic-compile validate`

Validate that a directory contains the expected artifact bundle.

```bash
agentic-compile validate build/my-cli
```
