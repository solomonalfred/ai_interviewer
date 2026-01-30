from __future__ import annotations
import httpx
from sdk.ai_interview_sdk.llm.base import LLMResponse, Message


class OllamaClient:
    def __init__(self,
                 base_url: str = "http://localhost:11434"):
        self.base_url = base_url.rstrip("/")

    def chat(self,
             *,
             model: str,
             system: str | None,
             messages: list[Message],
             temperature: float = 0.2,
             max_tokens: int = 1024) -> LLMResponse:
        payload_msgs = []
        if system:
            payload_msgs.append({"role":"system","content":system})
        payload_msgs.extend([{"role": m["role"],
                              "content": m["content"]} for m in messages])

        payload = {"model": model,
                   "messages": payload_msgs,
                   "stream": False,
                   "options": {"temperature": temperature}}
        with httpx.Client(timeout=60) as client:
            r = client.post(f"{self.base_url}/api/chat", json=payload)
            r.raise_for_status()
            j = r.json()
        text = (j.get("message", {}) or {}).get("content", "") or ""
        return LLMResponse(text=text.strip(), raw=j)
