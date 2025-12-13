from pathlib import Path
import shutil
from elarin.domain.service.sandbox.interface import ISandbox
import tempfile
import subprocess
from elarin.domain.service.sandbox.util.subprocess import subprocess as sp
from elarin.domain.model.sandbox import RunOutput
from elarin.port.out.exception import FileOutsideSandboxError, FileNotFoundError


def assert_exists(path: Path, description: str | None = None) -> None:
    description = description or str(path)
    if not path.exists():
        raise FileNotFoundError(f"{description} not found at path: {path}")


def build_run_output(process: subprocess.CompletedProcess) -> RunOutput:
    stdout: bytes = process.stdout
    stderr: bytes = process.stderr
    status_code = process.returncode

    return RunOutput(
        stdout=stdout.decode("utf-8"),
        stderr=stderr.decode("utf-8"),
        status_code=status_code,
    )


class Sandbox(ISandbox):
    def __init__(self, sandbox_dir: Path, python_executable: Path):
        self.sandbox_dir = Path(sandbox_dir)
        self.python_executable = Path(python_executable)
        assert_exists(self.sandbox_dir, "Sandbox directory")
        assert_exists(self.python_executable, "Python executable in sandbox")

    def assert_inside_sandbox(self, path: Path, description: str | None = None) -> None:
        description = description or str(path)
        path = Path(path).resolve()
        if self.sandbox_dir not in path.parents and self.sandbox_dir != path:
            raise FileOutsideSandboxError(
                f"{description} at {path} is outside the sandbox."
            )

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

    def run_program(self, filepath: Path) -> RunOutput:
        filepath = Path(filepath)
        self.assert_inside_sandbox(filepath, "Program file")
        assert_exists(filepath, "Program file")
        process = sp.run(
            [str(self.python_executable), str(filepath)],
        )
        return build_run_output(process)

    def add_file(self, filepath: Path, to: str = "./") -> Path:
        filepath = Path(filepath)
        assert_exists(filepath)
        if to.endswith("/"):
            dest_path = self.sandbox_dir / to / filepath.name
        else:
            dest_path = self.sandbox_dir / to
        dest_path = dest_path.resolve()
        self.assert_inside_sandbox(dest_path, "Destination path")
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(filepath, dest_path)
        return dest_path

    def run_code(self, code: str) -> RunOutput:
        with tempfile.NamedTemporaryFile(
            mode="w+", suffix=".py", dir=self.sandbox_dir
        ) as temp_file:
            temp_file.write(code)
            temp_file.flush()

            process = sp.run(
                [str(self.python_executable), temp_file.name],
            )
        return build_run_output(process)
