"""Compiler passes.

The default passes are deterministic. They are designed to wrap agent output,
not hide it behind magic. A future LLM adapter can replace or augment any pass
while keeping the same typed contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from textwrap import dedent

import yaml

from agentic_compiler.models import Artifact, CompileStatus, Diagnostic, StageResult


@dataclass
class CompileContext:
    """Mutable context passed through compiler stages."""

    project_name: str
    raw_goal: str
    normalized_goal: str = ""
    capabilities: list[str] = field(default_factory=list)
    tasks: list[str] = field(default_factory=list)
    artifacts: list[Artifact] = field(default_factory=list)


class CompilerPass:
    """Base protocol for compiler passes."""

    name: str

    def run(self, context: CompileContext) -> StageResult:  # pragma: no cover - abstract guard
        raise NotImplementedError


class ParsePass(CompilerPass):
    name = "parse"

    def run(self, context: CompileContext) -> StageResult:
        goal = " ".join(context.raw_goal.strip().split())
        if not goal:
            return StageResult(
                name=self.name,
                status=CompileStatus.FAILED,
                summary="Goal is empty.",
                diagnostics=[
                    Diagnostic(code="AC001", message="Compile goal is empty.", stage=self.name)
                ],
            )
        context.normalized_goal = goal
        context.capabilities = _extract_capabilities(goal)
        return StageResult(
            name=self.name,
            status=CompileStatus.PASSED,
            summary=f"Parsed goal with {len(context.capabilities)} inferred capabilities.",
        )


class PlanPass(CompilerPass):
    name = "plan"

    def run(self, context: CompileContext) -> StageResult:
        capabilities = context.capabilities or ["core workflow"]
        context.tasks = [
            f"Define acceptance criteria for {capability}" for capability in capabilities
        ] + [
            "Implement the smallest vertical slice first",
            "Add automated tests for each behavior",
            "Run integration review and document handoff",
        ]
        return StageResult(
            name=self.name,
            status=CompileStatus.PASSED,
            summary=f"Planned {len(context.tasks)} agent tasks.",
        )


class ReviewPass(CompilerPass):
    name = "review"

    def run(self, context: CompileContext) -> StageResult:
        diagnostics: list[Diagnostic] = []
        if len(context.normalized_goal) < 8:
            diagnostics.append(
                Diagnostic(
                    code="AC010",
                    message="Goal is very short; generated plan may need human tightening.",
                    stage=self.name,
                    severity="warning",
                )
            )
        if not context.tasks:
            diagnostics.append(
                Diagnostic(code="AC011", message="No tasks were planned.", stage=self.name)
            )
        has_error = any(d.severity == "error" for d in diagnostics)
        status = CompileStatus.FAILED if has_error else CompileStatus.PASSED
        return StageResult(
            name=self.name,
            status=status,
            summary="Reviewed plan for basic completeness.",
            diagnostics=diagnostics,
        )


class EmitPass(CompilerPass):
    name = "emit"

    def run(self, context: CompileContext) -> StageResult:
        context.artifacts = [
            Artifact(path="PLAN.md", content=_render_plan(context), media_type="text/markdown"),
            Artifact(
                path="CHECKLIST.md",
                content=_render_checklist(context),
                media_type="text/markdown",
            ),
            Artifact(
                path="AGENT_TASKS.yaml",
                content=_render_tasks_yaml(context),
                media_type="application/yaml",
            ),
        ]
        return StageResult(
            name=self.name,
            status=CompileStatus.PASSED,
            summary=f"Emitted {len(context.artifacts)} artifacts.",
        )


def _extract_capabilities(goal: str) -> list[str]:
    markers = [" with ", " and ", ",", ";"]
    parts = [goal]
    for marker in markers:
        next_parts: list[str] = []
        for part in parts:
            next_parts.extend(part.split(marker))
        parts = next_parts
    capabilities = []
    for part in parts:
        cleaned = part.strip(" .")
        if not cleaned:
            continue
        cleaned = cleaned.removeprefix("Build ").removeprefix("build ")
        capabilities.append(cleaned)
    return capabilities[:8]


def _render_plan(context: CompileContext) -> str:
    tasks = "\n".join(f"{index}. {task}" for index, task in enumerate(context.tasks, start=1))
    return dedent(
        f"""
        # Agentic Compile Plan: {context.project_name}

        ## Goal
        {context.normalized_goal}

        ## Inferred capabilities
        {chr(10).join(f"- {capability}" for capability in context.capabilities)}

        ## Agent execution plan
        {tasks}

        ## Quality gates
        - Tests exist before implementation for new behavior.
        - Review checks spec compliance before code style.
        - Final output includes docs, test evidence, and a runnable handoff.
        """
    ).lstrip()


def _render_checklist(context: CompileContext) -> str:
    checks = [
        "Goal is explicit and scoped",
        "Acceptance criteria are testable",
        "Agent tasks are small enough to review",
        "Generated artifacts are committed",
        "Human handoff is documented",
    ]
    return "# Compile Checklist\n\n" + "\n".join(f"- [ ] {check}" for check in checks) + "\n"


def _render_tasks_yaml(context: CompileContext) -> str:
    payload = {
        "project": context.project_name,
        "goal": context.normalized_goal,
        "tasks": [
            {"id": f"task-{index}", "title": task, "status": "pending"}
            for index, task in enumerate(context.tasks, start=1)
        ],
    }
    return yaml.safe_dump(payload, sort_keys=False)
