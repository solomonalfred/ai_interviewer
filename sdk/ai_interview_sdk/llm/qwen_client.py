from __future__ import annotations
import httpx
from sdk.ai_interview_sdk.llm.base import LLMResponse, Message


class QwenClient:
    def __init__(self,
                 api_key: str,
                 base_url: str):
        if not api_key:
            raise RuntimeError("QWEN_API_KEY (или DASHSCOPE_API_KEY) не задан")
        self.api_key = api_key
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
            payload_msgs.append({"role": "system",
                                 "content": system})
        payload_msgs.extend([{"role": m["role"],
                              "content": m["content"]} for m in messages])

        payload = {
            "model": model,
            "messages": payload_msgs,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60) as client:
            r = client.post(f"{self.base_url}/chat/completions",
                            json=payload,
                            headers=headers)
            r.raise_for_status()
            j = r.json()
        text = ""
        try:
            text = j["choices"][0]["message"]["content"]
        except Exception:
            text = str(j)
        return LLMResponse(text=(text or "").strip(), raw=j)
