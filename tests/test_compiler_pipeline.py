from agentic_compiler import AgenticCompiler, CompilerConfig
from agentic_compiler.models import CompileStatus


def test_compiler_turns_goal_into_reviewed_artifacts():
    compiler = AgenticCompiler(CompilerConfig(project_name="demo-api"))

    result = compiler.compile("Build a tiny REST API with health checks")

    assert result.status == CompileStatus.PASSED
    assert result.project_name == "demo-api"
    assert [stage.name for stage in result.stages] == [
        "parse",
        "plan",
        "review",
        "emit",
    ]
    assert all(stage.status == CompileStatus.PASSED for stage in result.stages)
    assert {artifact.path for artifact in result.artifacts} == {
        "PLAN.md",
        "CHECKLIST.md",
        "AGENT_TASKS.yaml",
    }
    assert "health checks" in result.artifact_text("PLAN.md").lower()


def test_compiler_blocks_empty_goal():
    compiler = AgenticCompiler()

    result = compiler.compile("   ")

    assert result.status == CompileStatus.FAILED
    assert result.artifacts == []
    assert "empty" in result.diagnostics[0].message.lower()


def test_compile_result_writes_artifacts(tmp_path):
    result = AgenticCompiler().compile("Ship a CLI that greets users")

    written = result.write_to(tmp_path)

    assert sorted(path.name for path in written) == [
        "AGENT_TASKS.yaml",
        "CHECKLIST.md",
        "PLAN.md",
    ]
    assert (tmp_path / "PLAN.md").read_text().startswith("# Agentic Compile Plan")
