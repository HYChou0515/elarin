from msgspec import Struct


class RunOutput(Struct):
    stderr: str
    stdout: str
    status_code: int
