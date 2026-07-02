import pytest

from resumeshield.config import Settings
from resumeshield.model_provider import TransformersModelProvider


class FakeTokenizer:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def __call__(self, prompt: str, return_tensors: str, truncation: bool) -> dict:
        self.calls.append(
            {
                "prompt": prompt,
                "return_tensors": return_tensors,
                "truncation": truncation,
            }
        )
        return {"input_ids": [[1, 2, 3]]}

    def decode(self, output_ids: list[int], skip_special_tokens: bool) -> str:
        return " Candidate looks relevant. "


class FakeModel:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def generate(self, **kwargs):  # type: ignore[no-untyped-def]
        self.calls.append(kwargs)
        return [[4, 5, 6]]


def test_transformers_provider_generates_text_without_mock_mode() -> None:
    provider = TransformersModelProvider(
        Settings(
            MOCK_MODE=False,
            MODEL_PROVIDER="transformers",
            MODEL_NAME="google/flan-t5-base",
        )
    )
    fake_tokenizer = FakeTokenizer()
    fake_model = FakeModel()
    provider.tokenizer = fake_tokenizer
    provider.model = fake_model

    output = provider.generate_text("Summarise candidate fit.", max_new_tokens=32)

    assert output == "Candidate looks relevant."
    assert fake_tokenizer.calls == [
        {
            "prompt": "Summarise candidate fit.",
            "return_tensors": "pt",
            "truncation": True,
        }
    ]
    assert fake_model.calls == [{"input_ids": [[1, 2, 3]], "max_new_tokens": 32}]


def test_transformers_provider_accepts_legacy_huggingface_provider_name() -> None:
    provider = TransformersModelProvider(Settings(MODEL_PROVIDER="huggingface"))

    assert provider.settings.model_provider == "huggingface"


def test_transformers_provider_rejects_non_transformers_provider() -> None:
    with pytest.raises(ValueError, match="MODEL_PROVIDER=transformers"):
        TransformersModelProvider(Settings(MODEL_PROVIDER="openai"))


def test_transformers_provider_rejects_empty_prompt() -> None:
    provider = TransformersModelProvider(Settings(MODEL_PROVIDER="transformers"))
    provider.tokenizer = FakeTokenizer()
    provider.model = FakeModel()

    with pytest.raises(ValueError, match="Prompt must not be empty"):
        provider.generate_text("   ")
