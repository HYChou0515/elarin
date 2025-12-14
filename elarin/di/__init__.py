from pathlib import Path
from dependency_injector import containers, providers
from elarin.domain.model.sys_config import SysConfig
from elarin.domain.service.config import ConfigService, IConfigService
from elarin.domain.service.llm.google import GoogleLLMService
from elarin.domain.service.llm.interface import ILLMService
from elarin.domain.service.optimizer.interface import IOptimizerService
from elarin.domain.service.optimizer.optimizer import OptimizerService
from elarin.domain.service.sandbox.interface import ISandboxService
from elarin.domain.service.sandbox.python import SandboxService

default_config = Path(__file__).parent.joinpath("default_config.yaml")


class Container(containers.DeclarativeContainer):
    config = providers.Configuration(yaml_files=[default_config])
    config_svc: providers.Singleton[IConfigService] = providers.Singleton(
        ConfigService, config_dict=config
    )
    config_: SysConfig = config_svc.provided.setup.call()

    llm_svc: providers.Singleton[ILLMService] = providers.Selector(
        config.llm.type,
        google=providers.Singleton(GoogleLLMService, config_.llm),
    )

    sandbox_svc: providers.Factory[ISandboxService] = providers.Selector(
        config.sandbox.type,
        python=providers.Factory(SandboxService, config_.sandbox),
    )

    optimizer_svc: providers.Factory[IOptimizerService] = providers.Factory(
        OptimizerService,
        llm_service=llm_svc,
        sandbox_service=sandbox_svc,
    )


def get_container() -> Container:
    return Container()
