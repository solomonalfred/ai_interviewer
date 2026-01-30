from __future__ import annotations
from sdk.ai_interview_sdk.settings import Settings


def build_client(provider: str, settings: Settings):
    p = provider.lower().strip()
    if p == "ollama":
        from .ollama_client import OllamaClient
        return OllamaClient(base_url=settings.ollama_base_url)
    if p == "qwen":
        from .qwen_client import QwenClient
        return QwenClient(api_key=settings.qwen_api_key or "", base_url=settings.qwen_base_url)
    if p == "mistral":
        if not settings.mistral_api_key:
            raise RuntimeError("MISTRAL_API_KEY is not set")
        try:
            from .mistral_client import MistralClient
        except Exception as e:
            raise RuntimeError("mistralai SDK not installed. Install: pip install mistralai") from e
        return MistralClient(api_key=settings.mistral_api_key)
    if p == "gigachat":
        try:
            from .gigachat_client import GigaChatClient
        except Exception as e:
            raise RuntimeError("gigachat SDK not installed. Install: pip install gigachat") from e
        return GigaChatClient(
            credentials=settings.gigachat_credentials,
            verify_ssl_certs=settings.gigachat_verify_ssl_certs,
            scope=settings.gigachat_scope,
        )
    raise ValueError(f"Unknown provider: {provider}")
