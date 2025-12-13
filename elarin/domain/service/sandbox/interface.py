from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from elarin.domain.model.sandbox import RunOutput


class ISandbox(ABC):
    @abstractmethod
    def run_code(self, code: str) -> RunOutput:
        pass


class ISandboxService(ABC):
    @abstractmethod
    def create_sandbox(self) -> AbstractContextManager[ISandbox]:
        pass
