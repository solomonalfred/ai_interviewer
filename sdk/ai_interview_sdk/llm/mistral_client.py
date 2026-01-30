from __future__ import annotations
from mistralai import Mistral
from sdk.ai_interview_sdk.llm.base import LLMResponse, Message


class MistralClient:
    def __init__(self, api_key: str):
        self.client = Mistral(api_key=api_key)

    def chat(self,
             *,
             model: str,
             system: str | None,
             messages: list[Message],
             temperature: float = 0.2,
             max_tokens: int = 1024) -> LLMResponse:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.extend(messages)
        resp = self.client.chat.complete(model=model,
                                         messages=msgs,
                                         temperature=temperature,
                                         max_tokens=max_tokens)
        return LLMResponse(text=resp.choices[0].message.content.strip(), raw=resp)
