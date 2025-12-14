from abc import ABC, abstractmethod
from contextlib import AbstractContextManager

import dspy


class ILLMService(ABC):
    @abstractmethod
    def generate_text(self, prompt: str) -> str:
        pass

    @abstractmethod
    def question_answer(self, question: str) -> str:
        pass

    @abstractmethod
    def load_llm(self) -> AbstractContextManager[dspy.LM]:
        pass
