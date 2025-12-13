from pathlib import Path
import shutil
from elarin.domain.service.sandbox.interface import ISandbox
import tempfile
import subprocess
import psutil
import time
import threading
from elarin.domain.service.sandbox.util.subprocess import subprocess as sp
from elarin.domain.model.sandbox import RunOutput, TrackedRunOutput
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

    def _run_command(self, command: list[str]) -> TrackedRunOutput:
        start_time = time.time()
        process = subprocess.Popen(
            command,
            cwd=self.sandbox_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        monitor_info = {
            "max_memory": 0,
            "memory_time": 0.0,
            "cpu_time": 0.0,
            "max_cpu": 0.0,
        }

        def monitor():
            try:
                p = psutil.Process(process.pid)

                # Track CPU time per process to account for terminated children
                cpu_time_by_pid = {}

                last_time = time.time()
                while process.poll() is None:
                    now = time.time()
                    dt = now - last_time
                    last_time = now

                    try:
                        children = p.children(recursive=True)
                        all_procs = [p] + children

                        current_rss = 0
                        current_cpu_percent = 0

                        for proc in all_procs:
                            try:
                                # CPU Time
                                c = proc.cpu_times()
                                cpu_time_by_pid[proc.pid] = c.user + c.system

                                # Memory
                                current_rss += proc.memory_info().rss / (1 << 20)  # MB

                                # CPU Percent
                                current_cpu_percent += (
                                    proc.cpu_percent() / 100
                                )  # 100% = 1 core
                            except (psutil.NoSuchProcess, psutil.AccessDenied):
                                continue

                        monitor_info["cpu_time"] = sum(cpu_time_by_pid.values())
                        monitor_info["max_memory"] = max(
                            monitor_info["max_memory"], current_rss
                        )
                        monitor_info["max_cpu"] = max(
                            monitor_info["max_cpu"], current_cpu_percent
                        )
                        monitor_info["memory_time"] += current_rss * dt

                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        break
                    time.sleep(0.01)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        monitor_thread = threading.Thread(target=monitor)
        monitor_thread.start()

        stdout, stderr = process.communicate()
        monitor_thread.join()

        wall_time = time.time() - start_time

        return TrackedRunOutput(
            stdout=stdout.decode("utf-8", errors="replace"),
            stderr=stderr.decode("utf-8", errors="replace"),
            status_code=process.returncode,
            cpu_time=monitor_info["cpu_time"],
            max_cpu=monitor_info["max_cpu"],
            wall_time=wall_time,
            memory_time=int(monitor_info["memory_time"]),
            max_memory=monitor_info["max_memory"],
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

    def run_program(self, filepath: Path) -> TrackedRunOutput:
        filepath = Path(filepath)
        self.assert_inside_sandbox(filepath, "Program file")
        assert_exists(filepath, "Program file")
        return self._run_command(
            [str(self.python_executable), str(filepath)],
        )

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

    def run_code(self, code: str) -> TrackedRunOutput:
        with tempfile.NamedTemporaryFile(
            mode="w+", suffix=".py", dir=self.sandbox_dir
        ) as temp_file:
            temp_file.write(code)
            temp_file.flush()

            return self._run_command(
                [str(self.python_executable), temp_file.name],
            )
