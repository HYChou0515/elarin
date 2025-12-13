from msgspec import Struct


class RunOutput(Struct):
    stderr: str
    stdout: str
    status_code: int


class TrackedRunOutput(RunOutput):
    cpu_time: float  # core * sec
    max_cpu: float  # in cores
    wall_time: float  # sec
    memory_time: float  # MB * sec
    max_memory: float  # MB
