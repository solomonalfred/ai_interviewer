from __future__ import annotations

from pydantic import Field, AliasChoices
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    interview_provider: str = "ollama"
    interview_log_path: str = "./logs/{date}_{name}.json"
    interviewer_model_gigachat: str = "GigaChat"
    observer_model_gigachat: str = "GigaChat"
    evaluator_model_gigachat: str = "GigaChat"
    gigachat_credentials: str | None = None
    gigachat_scope: str | None = None
    gigachat_verify_ssl_certs: bool = True
    interviewer_model_mistral: str = "mistral-large-latest"
    observer_model_mistral: str = "mistral-large-latest"
    evaluator_model_mistral: str = "mistral-large-latest"
    mistral_api_key: str | None = None
    qwen_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("QWEN_API_KEY", "DASHSCOPE_API_KEY"),
    )
    qwen_base_url: str = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    interviewer_model_qwen: str = "qwen-plus"
    observer_model_qwen: str = "qwen-plus"
    evaluator_model_qwen: str = "qwen-plus"
    ollama_base_url: str = "http://localhost:11434"
    interviewer_model_ollama: str = "llama3.1"
    observer_model_ollama: str = "llama3.1"
    evaluator_model_ollama: str = "llama3.1"
    vosk_model_path: str | None = None

def get_settings() -> Settings:
    return Settings()
