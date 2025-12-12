from abc import ABC, abstractmethod


class ILLMService(ABC):
    @abstractmethod
    def generate_text(self, prompt: str) -> str:
        pass
