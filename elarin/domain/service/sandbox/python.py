from collections.abc import Generator
import subprocess
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
import time
from elarin.domain.model.sys_config import SandboxConfig__Python
from elarin.domain.service.sandbox.interface import ISandboxService
from elarin.domain.service.sandbox.sandbox import Sandbox
from elarin.domain.service.sandbox.util.subprocess import subprocess as sp


def _has_uv() -> bool:
    try:
        sp.run(
            ["uv", "--version"],
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


class SandboxService(ISandboxService):
    def __init__(self, config: SandboxConfig__Python):
        self.config = config
        if self.config.dir.count("%(tmp)s") > 1:
            raise ValueError(
                "The 'dir' configuration can contain at most one '%(tmp)s' placeholder."
            )
        d = self.config.dir % (
            {
                "cwd": os.getcwd(),
                "time": time.strftime("%Y%m%d_%H%M%S"),
                "tmp": "%(tmp)s",  # we will replace this later
            }
        )
        d = Path(d).resolve()
        self.tmpd_root = d.parent
        self.tmpd_prefix, _, self.tmpd_suffix = d.name.partition("%(tmp)s")
        if self.config.tool == "auto":
            if _has_uv():
                self.config.tool = "uv"
            else:
                raise RuntimeError(
                    "No suitable sandbox tool found. Please install 'uv' or specify another tool."
                )

    @contextmanager
    def create_sandbox(self) -> Generator[Sandbox]:
        self.tmpd_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(
            dir=str(self.tmpd_root),
            prefix=self.tmpd_prefix,
            suffix=self.tmpd_suffix,
            delete=self.config.delete_after_use,
            ignore_cleanup_errors=self.config.ignore_cleanup_errors,
        ) as tmpd:
            if self.config.tool == "uv":
                yield self.setup_uv(tmpd)
            else:
                raise NotImplementedError(
                    f"Sandbox tool '{self.config.tool}' is not implemented."
                )

    def setup_uv(self, tmpd: str | Path) -> Sandbox:
        sp.run(
            [
                "uv",
                "init",
                "--name",
                "elarin-sandbox",
                "--no-workspace",
                "--bare",
                "--python",
                self.config.python,
            ],
            cwd=tmpd,
        )
        if self.config.dependencies:
            sp.run(
                ["uv", "add", "--no-sync", *self.config.dependencies],
                cwd=tmpd,
            )
        sp.run(["uv", "lock"], cwd=tmpd)
        return Sandbox.from_uv(Path(tmpd))
