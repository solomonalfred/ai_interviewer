from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Protocol


Message = dict[str, Any]

@dataclass(frozen=True)
class LLMResponse:
    text: str
    raw: Any | None = None

class LLMClient(Protocol):
    def chat(
        self,
        *,
        model: str,
        system: str | None,
        messages: list[Message],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        ...
