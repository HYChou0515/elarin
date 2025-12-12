from msgspec import Struct


class LLMConfig_Google(Struct, tag="google"):
    model: str
    api_key: str


LLMConfig = LLMConfig_Google


class SysConfig(Struct):
    llm: LLMConfig
