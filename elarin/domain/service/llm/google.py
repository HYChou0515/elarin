from elarin.domain.model.sys_config import LLMConfig_Google
from elarin.domain.service.llm.interface import ILLMService
from google import genai


class GoogleLLMService(ILLMService):
    def __init__(self, config: LLMConfig_Google):
        self.client = genai.Client(api_key=config.api_key)
        self.model = config.model

    def generate_text(self, prompt: str) -> str:
        response = self.client.models.generate_content(
            model=self.model, contents=prompt
        )
        return response.text
