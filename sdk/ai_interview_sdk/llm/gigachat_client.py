from __future__ import annotations
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
from sdk.ai_interview_sdk.llm.base import LLMResponse, Message


class GigaChatClient:
    def __init__(self,
                 credentials: str | None = None,
                 verify_ssl_certs: bool = True,
                 scope: str | None = None):
        self.credentials = credentials
        self.verify_ssl_certs = verify_ssl_certs
        self.scope = scope

    def chat(self, *, model: str, system: str | None, messages: list[Message],
             temperature: float = 0.2, max_tokens: int = 1024) -> LLMResponse:
        full = []
        if system:
            full.append(Messages(role=MessagesRole.USER,
                                 content=f"[SYSTEM]\n{system}"))
        for m in messages:
            role = MessagesRole.USER if m["role"] == "user" else MessagesRole.ASSISTANT
            full.append(Messages(role=role,
                                 content=m["content"]))
        chat = Chat(model=model,
                    messages=full,
                    temperature=temperature,
                    max_tokens=max_tokens)
        with GigaChat(credentials=self.credentials,
                      verify_ssl_certs=self.verify_ssl_certs,
                      scope=self.scope) as client:
            resp = client.chat(chat)
        return LLMResponse(text=resp.choices[0].message.content.strip(), raw=resp)
