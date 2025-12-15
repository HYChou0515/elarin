from abc import ABC, abstractmethod
import logging

from msgspec import convert

from elarin.domain.model.sys_config import SysConfig


class IConfigService(ABC):
    @abstractmethod
    def setup(self) -> SysConfig:
        pass


class ConfigService(IConfigService):
    def __init__(self, config_dict: dict):
        self.config = convert(config_dict, SysConfig)

    def setup(self) -> SysConfig:
        self.setup_logger()
        return self.config

    def setup_logger(self):
        logger = logging.getLogger("elarin")
        logger.setLevel(self.config.logger.level)

        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            self.config.logger.format,
            datefmt=self.config.logger.datefmt,
        )
        handler.setFormatter(formatter)

        # handler 自己也可以設 level（可選）
        handler.setLevel(self.config.logger.level)

        for h in logger.handlers:
            logger.removeHandler(h)
        logger.addHandler(handler)

        # 關鍵：避免傳到 root logger
        logger.propagate = False
        return
