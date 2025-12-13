from pathlib import Path
from elarin.domain.service.sandbox.interface import ISandbox
import tempfile
from elarin.domain.service.sandbox.util.subprocess import subprocess as sp
from elarin.domain.model.sandbox import RunOutput


def assert_exists(path: Path, description: str | None = None) -> None:
    description = description or path.name
    if not path.exists():
        raise FileNotFoundError(f"{description} not found at path: {path}")


class Sandbox(ISandbox):
    def __init__(self, sandbox_dir: Path, python_executable: Path):
        self.sandbox_dir = Path(sandbox_dir)
        self.python_executable = Path(python_executable)
        assert_exists(self.sandbox_dir, "Sandbox directory")
        assert_exists(self.python_executable, "Python executable in sandbox")

    @classmethod
    def from_uv(cls, sandbox_dir: Path):
        sandbox_dir = Path(sandbox_dir)
        assert_exists(sandbox_dir, "Sandbox directory")
        assert_exists(sandbox_dir / "pyproject.toml")
        assert_exists(sandbox_dir / "uv.lock")
        sp.run(
            ["uv", "sync", "--locked"],
            cwd=sandbox_dir,
        )
        return cls(
            sandbox_dir=sandbox_dir,
            python_executable=sandbox_dir / ".venv" / "bin" / "python",
        )

    def run_code(self, code: str) -> RunOutput:
        with tempfile.NamedTemporaryFile(
            mode="w+", suffix=".py", dir=self.sandbox_dir
        ) as temp_file:
            temp_file.write(code)
            temp_file.flush()

            process = sp.run(
                [str(self.python_executable), temp_file.name],
            )
            stdout: bytes = process.stdout
            stderr: bytes = process.stderr
            status_code = process.returncode

        return RunOutput(
            stdout=stdout.decode("utf-8"),
            stderr=stderr.decode("utf-8"),
            status_code=status_code,
        )
