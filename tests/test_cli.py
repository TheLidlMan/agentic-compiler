from typer.testing import CliRunner

from agentic_compiler.cli import app


def test_cli_compile_writes_output(tmp_path):
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "compile",
            "Build a notes app with sync",
            "--project",
            "notes",
            "--out",
            str(tmp_path),
        ],
    )

    assert result.exit_code == 0
    assert "Compiled notes" in result.output
    assert (tmp_path / "PLAN.md").exists()
    assert (tmp_path / "CHECKLIST.md").exists()
    assert (tmp_path / "AGENT_TASKS.yaml").exists()


def test_cli_validate_accepts_generated_bundle(tmp_path):
    runner = CliRunner()
    compile_result = runner.invoke(app, ["compile", "Build search", "--out", str(tmp_path)])
    assert compile_result.exit_code == 0

    validate_result = runner.invoke(app, ["validate", str(tmp_path)])

    assert validate_result.exit_code == 0
    assert "valid" in validate_result.output.lower()
