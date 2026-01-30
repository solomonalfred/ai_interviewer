from __future__ import annotations
from dataclasses import dataclass
from sdk.ai_interview_sdk.llm.base import LLMClient
from sdk.ai_interview_sdk.core.state import InterviewState


@dataclass
class InterviewerAgent:
    llm: LLMClient
    model: str
    system_prompt: str

    def next_message(self, state: InterviewState) -> str:
        profile = state["profile"]
        observer_notes = state.get("observer_notes") or ""
        interviewer_plan = state.get("interviewer_plan") or ""
        ctx = (
            f"Профиль: позиция={profile['position']}, уровень={profile['grade_target']}, опыт={profile['experience']}\n"
            f"Сложность={state.get('difficulty', 2)}\n"
            f"Заметка Наблюдателя: {observer_notes}\n"
            f"План: {interviewer_plan}\n"
        )
        msgs = state.get("messages", [])[-8:]
        messages = ([{"role": "user", "content": ctx}] +
                    msgs +
                    [{"role":"user","content":"Сформулируй следующее сообщение кандидату."}])
        resp = self.llm.chat(model=self.model,
                             system=self.system_prompt,
                             messages=messages,
                             temperature=0.2,
                             max_tokens=380)
        return resp.text.strip()
