"""Typed models used by the compiler pipeline."""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


class CompileStatus(str, Enum):
    """Lifecycle status for a full compile or an individual stage."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


class Diagnostic(BaseModel):
    """A compiler diagnostic intended for humans and automation."""

    code: str
    message: str
    stage: str | None = None
    severity: str = "error"


class Artifact(BaseModel):
    """A file emitted by the compiler."""

    path: str
    content: str
    media_type: str = "text/plain"


class StageResult(BaseModel):
    """Result for one compiler pass."""

    name: str
    status: CompileStatus
    summary: str
    diagnostics: list[Diagnostic] = Field(default_factory=list)


class CompileResult(BaseModel):
    """Complete compiler output."""

    project_name: str
    status: CompileStatus
    stages: list[StageResult] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)
    diagnostics: list[Diagnostic] = Field(default_factory=list)

    def artifact_text(self, path: str) -> str:
        """Return content for an emitted artifact by path."""

        for artifact in self.artifacts:
            if artifact.path == path:
                return artifact.content
        raise KeyError(path)

    def write_to(self, directory: str | Path) -> list[Path]:
        """Write all artifacts to a directory and return written paths."""

        root = Path(directory)
        root.mkdir(parents=True, exist_ok=True)
        written: list[Path] = []
        for artifact in self.artifacts:
            destination = root / artifact.path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(artifact.content, encoding="utf-8")
            written.append(destination)
        return written
