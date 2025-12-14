from collections.abc import Generator
from contextlib import contextmanager
from elarin.domain.model.sys_config import LLMConfig_Google
from elarin.domain.service.llm.interface import ILLMService
import dspy
from google import genai


class QA(dspy.Signature):
    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


class GoogleLLMService(ILLMService):
    def __init__(self, config: LLMConfig_Google):
        self.client = genai.Client(api_key=config.api_key)
        self.model = config.model
        self.lm = dspy.LM(f"{config.provider}/{config.model}", api_key=config.api_key)

        self.predict_qa = dspy.Predict(QA)

    def get_cost(self) -> float:
        return sum([entry["cost"] for entry in self.lm.history if entry.get("cost")])

    def generate_text(self, prompt: str) -> str:
        response = self.client.models.generate_content(
            model=self.model, contents=prompt
        )
        return response.text

    @contextmanager
    def load_llm(self) -> Generator[dspy.LM]:
        with dspy.context(lm=self.lm):
            yield self.lm

    def question_answer(self, question: str) -> str:
        with dspy.context(lm=self.lm):
            response: QA = self.predict_qa(question=question)
        return response.answer
