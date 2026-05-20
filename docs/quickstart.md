# Quickstart

## 1. Install locally

```bash
git clone https://github.com/TheLidlMan/agentic-compiler.git
cd agentic-compiler
pip install -e ".[dev]"
```

## 2. Compile a goal

```bash
agentic-compile compile "Build a notes app with sync" --project notes --out build/notes
```

## 3. Inspect artifacts

```bash
ls build/notes
cat build/notes/PLAN.md
cat build/notes/AGENT_TASKS.yaml
```

## 4. Validate bundle

```bash
agentic-compile validate build/notes
```

A valid bundle contains:

- `PLAN.md`
- `CHECKLIST.md`
- `AGENT_TASKS.yaml`
