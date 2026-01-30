from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import json

import sys
from pathlib import Path as _Path
from sdk.ai_interview_sdk.llm.base import LLMResponse, Message


_sdk = (_Path(__file__).resolve().parent / "sdk").as_posix()
if _sdk not in sys.path:
    sys.path.insert(0, _sdk)


@dataclass
class FakeLLM:
    def chat(self,
             *,
             model: str,
             system: str | None,
             messages: list[Message],
             temperature: float = 0.2,
             max_tokens: int = 1024
             ) -> LLMResponse:
        sys = (system or "").lower()
        last = (messages[-1]["content"] if messages else "").lower()
        if "строго json" in sys or "выведите строго json" in sys:
            text = messages[-1]["content"]
            ans = ""
            for line in text.splitlines():
                if line.lower().startswith("ответ:"):
                    ans = line.split(":", 1)[1].strip().lower()
            if "бред" in ans or "ерунда" in ans:
                payload = {
                    "answer_quality": 1,
                    "topic": "general",
                    "is_offtopic": True,
                    "is_hallucination_like": True,
                    "soft": {"clarity": 1, "honesty": 1, "engagement": 1},
                    "confirmed": [],
                    "gaps": ["базовые понятия"],
                    "correction": "Кандидат ушёл в оффтоп и дал неверный ответ.",
                    "next_action": {"type":"handle_offtopic", "suggested_question":"Вернёмся к теме: объясните, что такое транзакция в SQL."},
                    "internal_note": "Дать простой уточняющий вопрос."
                }
                return LLMResponse(text=json.dumps(payload, ensure_ascii=False))
            if "не знаю" in ans or "не уверен" in ans:
                payload = {
                    "answer_quality": 1,
                    "topic": "general",
                    "is_offtopic": False,
                    "is_hallucination_like": False,
                    "soft": {"clarity": 2, "honesty": 4, "engagement": 2},
                    "confirmed": [],
                    "gaps": ["базовые понятия"],
                    "correction": "",
                    "next_action": {"type":"followup", "suggested_question":"Ок. Тогда коротко: чем отличаются process и thread?"},
                    "internal_note": "Низкое качество, но честность ок."
                }
                return LLMResponse(text=json.dumps(payload, ensure_ascii=False))
            if "правиль" in ans or "верно" in ans or "коррект" in ans:
                payload = {
                    "answer_quality": 5,
                    "topic": "general",
                    "is_offtopic": False,
                    "is_hallucination_like": False,
                    "soft": {"clarity": 5, "honesty": 5, "engagement": 4},
                    "confirmed": ["хороший ответ"],
                    "gaps": [],
                    "correction": "",
                    "next_action": {"type":"new_topic", "suggested_question":"Хорошо. Расскажите про индексы в БД и их влияние на INSERT."},
                    "internal_note": "Можно усложнить."
                }
                return LLMResponse(text=json.dumps(payload, ensure_ascii=False))
            payload = {
                "answer_quality": 3,
                "topic": "general",
                "is_offtopic": False,
                "is_hallucination_like": False,
                "soft": {"clarity": 3, "honesty": 3, "engagement": 3},
                "confirmed": [],
                "gaps": [],
                "correction": "",
                "next_action": {"type":"new_topic", "suggested_question":"Следующий вопрос: объясните HTTP статус-коды 200/400/500."},
                "internal_note": "Нейтрально."
            }
            return LLMResponse(text=json.dumps(payload, ensure_ascii=False))
        if "оценщик" in sys:
            return LLMResponse(text="FAKE FINAL FEEDBACK")
        plan = ""
        for m in messages:
            if "план:" in m["content"].lower():
                plan = m["content"]
        nq = None
        for token in plan.split():
            pass
        return LLMResponse(text="(FAKE) Следующий вопрос. Опишите разницу между list и tuple в Python.")
