from __future__ import annotations

from typing import Any

from resumeshield.config import Settings, get_settings


class TransformersModelProvider:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if self.settings.model_provider not in {"transformers", "huggingface"}:
            raise ValueError(
                f"Unsupported model provider: {self.settings.model_provider}. "
                "Use MODEL_PROVIDER=transformers."
            )
        self.tokenizer: Any | None = None
        self.model: Any | None = None

    def generate_text(self, prompt: str, max_new_tokens: int = 256) -> str:
        if not prompt.strip():
            raise ValueError("Prompt must not be empty.")

        tokenizer, model = self._load_model()
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True)
        output_ids = model.generate(**inputs, max_new_tokens=max_new_tokens)
        return tokenizer.decode(output_ids[0], skip_special_tokens=True).strip()

    def _load_model(self) -> tuple[Any, Any]:
        if self.tokenizer is None or self.model is None:
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            self.tokenizer = AutoTokenizer.from_pretrained(self.settings.model_name)
            self.model = AutoModelForSeq2SeqLM.from_pretrained(
                self.settings.model_name
            )
        return self.tokenizer, self.model


HuggingFaceModelProvider = TransformersModelProvider


def get_model_provider(settings: Settings | None = None) -> TransformersModelProvider:
    return TransformersModelProvider(settings=settings)
