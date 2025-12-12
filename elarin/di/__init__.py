from pathlib import Path
from dependency_injector import containers, providers
from msgspec import convert
from elarin.domain.model.sys_config import SysConfig
from elarin.domain.service.llm.google import GoogleLLMService
from elarin.domain.service.llm.interface import ILLMService

default_config = Path(__file__).parent.joinpath("default_config.yaml")


class Container(containers.DeclarativeContainer):
    config = providers.Configuration(yaml_files=[default_config])
    sys_config: providers.Singleton[SysConfig] = providers.Singleton(
        convert, config, SysConfig
    )
    config_: SysConfig = sys_config.provided

    llm_svc: providers.Factory[ILLMService] = providers.Factory(
        GoogleLLMService, config_.llm
    )
    llm_svc: providers.Factory[ILLMService] = providers.Selector(
        config.llm.type,
        google=providers.Factory(GoogleLLMService, config_.llm),
    )
