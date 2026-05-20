"""High-level compiler orchestration."""

from __future__ import annotations

from pydantic import BaseModel, Field

from agentic_compiler.models import CompileResult, CompileStatus, Diagnostic, StageResult
from agentic_compiler.passes import (
    CompileContext,
    CompilerPass,
    EmitPass,
    ParsePass,
    PlanPass,
    ReviewPass,
)


class CompilerConfig(BaseModel):
    """Configuration for an AgenticCompiler instance."""

    project_name: str = "agentic-project"
    stop_on_failure: bool = True
    passes: list[str] = Field(default_factory=lambda: ["parse", "plan", "review", "emit"])


class AgenticCompiler:
    """Compile a high-level goal into reviewed agent execution artifacts."""

    def __init__(self, config: CompilerConfig | None = None) -> None:
        self.config = config or CompilerConfig()
        available: dict[str, CompilerPass] = {
            "parse": ParsePass(),
            "plan": PlanPass(),
            "review": ReviewPass(),
            "emit": EmitPass(),
        }
        self._passes = [available[name] for name in self.config.passes]

    def compile(self, goal: str) -> CompileResult:
        """Run all compiler passes for a goal."""

        context = CompileContext(project_name=self.config.project_name, raw_goal=goal)
        stages: list[StageResult] = []
        diagnostics: list[Diagnostic] = []

        for compiler_pass in self._passes:
            result = compiler_pass.run(context)
            stages.append(result)
            diagnostics.extend(result.diagnostics)
            if result.status == CompileStatus.FAILED and self.config.stop_on_failure:
                return CompileResult(
                    project_name=self.config.project_name,
                    status=CompileStatus.FAILED,
                    stages=stages,
                    artifacts=[],
                    diagnostics=diagnostics,
                )

        status = (
            CompileStatus.FAILED
            if any(stage.status == CompileStatus.FAILED for stage in stages)
            else CompileStatus.PASSED
        )
        return CompileResult(
            project_name=self.config.project_name,
            status=status,
            stages=stages,
            artifacts=context.artifacts if status == CompileStatus.PASSED else [],
            diagnostics=diagnostics,
        )
