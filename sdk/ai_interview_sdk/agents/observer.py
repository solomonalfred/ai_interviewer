from __future__ import annotations
from dataclasses import dataclass
from typing import Any

from sdk.ai_interview_sdk.llm.base import LLMClient
from sdk.ai_interview_sdk.core.state import InterviewState
from sdk.ai_interview_sdk.core.json_utils import extract_json


@dataclass
class ObserverAgent:
    llm: LLMClient
    model: str
    system_prompt: str

    def analyze(self,
                state: InterviewState,
                *,
                last_question: str,
                user_answer: str
                ) -> dict[str, Any]:
        profile = state["profile"]
        payload = (
            f"Профиль: позиция={profile['position']}, уровень={profile['grade_target']}, опыт={profile['experience']}\n"
            f"Текущая сложность={state.get('difficulty', 2)}\n"
            f"Вопрос: {last_question}\n"
            f"Ответ: {user_answer}\n"
        )
        resp = self.llm.chat(model=self.model,
                             system=self.system_prompt,
                             messages=[{"role":"user","content":payload}],
                             temperature=0.1,
                             max_tokens=750)
        try:
            return extract_json(resp.text)
        except Exception:
            retry = self.llm.chat(model=self.model,
                                  system=self.system_prompt,
                                  messages=[{"role":"user",
                                             "content":payload},
                                            {"role":"user",
                                             "content":"Выведи строго JSON."}],
                                  temperature=0.0, max_tokens=750)
            return extract_json(retry.text)
