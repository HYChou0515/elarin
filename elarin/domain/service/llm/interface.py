from abc import ABC, abstractmethod


class ILLMService(ABC):
    @abstractmethod
    def generate_text(self, prompt: str) -> str:
        pass

    @abstractmethod
    def question_answer(self, question: str) -> str:
        pass
