import os
import time
from dataclasses import dataclass


@dataclass
class LLMResult:
    text: str
    provider: str
    fallback: bool = False


class LLMClient:
    """Provider-neutral facade. SDK integrations remain optional at deployment time."""
    key_names = {"google": "GOOGLE_API_KEY", "openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "groq": "GROQ_API_KEY", "mistral": "MISTRAL_API_KEY"}

    def __init__(self, provider: str = "disabled", model: str = "", timeout: int = 30, retries: int = 2):
        self.provider, self.model, self.timeout, self.retries = provider, model, timeout, retries

    def analyze(self, prompt: str) -> LLMResult:
        if self.provider == "disabled" or not os.getenv(self.key_names.get(self.provider, "")):
            return LLMResult("LLM unavailable; deterministic analysis retained.", self.provider, True)
        for attempt in range(self.retries + 1):
            try:
                return self._invoke(prompt)
            except (TimeoutError, ConnectionError):
                if attempt == self.retries: break
                time.sleep(0.2 * (attempt + 1))
        return LLMResult("Provider failed; deterministic analysis retained.", self.provider, True)

    def _invoke(self, prompt: str) -> LLMResult:
        raise ConnectionError("Install and configure the selected provider integration")


MODEL_CATALOG = {
    "google": ["gemini-2.0-flash", "gemini-2.5-pro"],
    "openai": ["gpt-4.1-mini", "gpt-4.1"],
    "anthropic": ["claude-sonnet-4"],
    "groq": ["llama-3.3-70b-versatile"],
    "mistral": ["mistral-large-latest"],
}

