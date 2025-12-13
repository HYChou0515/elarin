import subprocess as sp


class SubprocessHelper:
    def __init__(self, timeout: int | None = None):
        self.default_kwargs = {
            "timeout": timeout,
            "check": True,
            "capture_output": True,
        }

    def run(self, command: list[str], **kwargs) -> sp.CompletedProcess:
        setting = self.default_kwargs.copy()
        setting.update(kwargs)
        return sp.run(command, **setting)


subprocess = SubprocessHelper()
