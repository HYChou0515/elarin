from typing import Literal
from msgspec import Struct


class LLMConfig_Google(Struct, kw_only=True, tag="google"):
    provider: str
    model: str
    api_key: str


LLMConfig = LLMConfig_Google


class BaseSandboxConfig(Struct, kw_only=True):
    delete_after_use: bool = True
    ignore_cleanup_errors: bool = False
    dir: str = "%(cwd)s/sandboxes/sandbox_%(time)s_%(tmp)s"


class SandboxConfig__Uv(BaseSandboxConfig, kw_only=True, tag="uv"):
    pass


class SandboxConfig__Python(BaseSandboxConfig, kw_only=True, tag="python"):
    tool: Literal["auto", "uv"] = "auto"
    python: str
    dependencies: list[str]


SandboxConfig = SandboxConfig__Uv | SandboxConfig__Python


class LoggerConfig(Struct, kw_only=True):
    level: str = "WARNING"
    format: str = "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
    datefmt: str = "%Y-%m-%d %H:%M:%S"


class SysConfig(Struct):
    llm: LLMConfig
    sandbox: SandboxConfig
    logger: LoggerConfig
