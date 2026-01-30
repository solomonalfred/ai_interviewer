from __future__ import annotations
from dataclasses import dataclass
from typing import Any

from sdk.ai_interview_sdk.core.state import InterviewState
from sdk.ai_interview_sdk.core.policy import QuestionBank, update_difficulty
from sdk.ai_interview_sdk.core.stop_policy import StopPolicy, should_stop
from sdk.ai_interview_sdk.agents.interviewer import InterviewerAgent
from sdk.ai_interview_sdk.agents.observer import ObserverAgent
from sdk.ai_interview_sdk.agents.evaluator import EvaluatorAgent


def _safe_int(x: Any, default: int) -> int:
    try:
        return int(x)
    except Exception:
        return default

@dataclass
class InterviewEngine:
    interviewer: InterviewerAgent
    observer: ObserverAgent
    evaluator: EvaluatorAgent
    question_bank: QuestionBank
    stop_policy: StopPolicy

    def start(self, state: InterviewState) -> InterviewState:
        state["difficulty"] = 1
        q = self.question_bank.pick(
            difficulty=1,
            avoid_topics=state.get("asked_topics", []),
            avoid_questions=state.get("asked_questions", []),
            preferred_topic=None,
            allow_code_questions=state.get("allow_code_questions", True),
            strict=True,
        )
        state["current_topic"] = q.topic
        state["last_question"] = q.text
        state.setdefault("asked_questions", []).append(q.text)
        state["observer_notes"] = "Старт: первый вопрос."
        state["interviewer_plan"] = f"Задать: {q.text}"
        return self._interviewer_step(state)

    def step(self, state: InterviewState) -> InterviewState:
        state = self._observer_step(state)
        state = self._interviewer_step(state)
        state = self._stop_gate(state)
        return state

    def _observer_step(self, state: InterviewState) -> InterviewState:
        last_q = state.get("last_question") or ""
        user_a = state.get("last_user_message") or ""
        obs = self.observer.analyze(state, last_question=last_q, user_answer=user_a)
        aq = _safe_int(obs.get("answer_quality", 2), 2)
        state["difficulty"] = update_difficulty(state.get("difficulty", 2), aq)
        topic = str(obs.get("topic") or state.get("current_topic") or "general")
        state["current_topic"] = topic
        state.setdefault("confirmed_skills", [])
        state.setdefault("knowledge_gaps", [])
        state.setdefault("corrections", [])
        state.setdefault("soft_skills", {"clarity": 3, "honesty": 3, "engagement": 3})
        for s in obs.get("confirmed") or []:
            s = str(s).strip()
            if s and s not in state["confirmed_skills"]:
                state["confirmed_skills"].append(s)
        for g in obs.get("gaps") or []:
            g = str(g).strip()
            if g and g not in state["knowledge_gaps"]:
                state["knowledge_gaps"].append(g)
        corr = str(obs.get("correction") or "").strip()
        if corr:
            state["corrections"].append(corr)
        soft = obs.get("soft") or {}
        for k in ("clarity", "honesty", "engagement"):
            if k in soft:
                state["soft_skills"][k] = _safe_int(soft[k], state["soft_skills"][k])
        policy = self.stop_policy
        state.setdefault("incorrect_streak", 0)
        state.setdefault("hallucination_count", 0)
        state.setdefault("offtopic_count", 0)
        is_off = bool(obs.get("is_offtopic", False))
        is_hal = bool(obs.get("is_hallucination_like", False))
        if is_off:
            state["offtopic_count"] += 1
        if is_hal:
            state["hallucination_count"] += 1
        if aq <= policy.incorrect_quality_threshold:
            state["incorrect_streak"] += 1
        else:
            state["incorrect_streak"] = 0
        state["observer_notes"] = str(obs.get("internal_note") or "").strip()
        next_action = obs.get("next_action") or {}
        suggested = str(next_action.get("suggested_question") or "").strip()
        action_type = str(next_action.get("type") or "new_topic").strip()
        if not suggested:
            q = self.question_bank.pick(
                difficulty=state.get("difficulty", 2),
                avoid_topics=state.get("asked_topics", []),
                avoid_questions=state.get("asked_questions", []),
                preferred_topic=topic if action_type == "new_topic" else None,
                allow_code_questions=state.get("allow_code_questions", True),
            )
            suggested = q.text
            state["current_topic"] = q.topic
        state["interviewer_plan"] = f"type={action_type}; next_question={suggested}"
        state["last_question"] = suggested
        state.setdefault("asked_questions", []).append(suggested)
        return state

    def _interviewer_step(self, state: InterviewState) -> InterviewState:
        visible = self.interviewer.next_message(state)
        state.setdefault("asked_topics", [])
        if state.get("current_topic"):
            state["asked_topics"].append(str(state["current_topic"]))
        state.setdefault("messages", [])
        state["messages"].append({"role": "assistant", "content": visible})
        state["agent_visible_message"] = visible
        return state

    def _stop_gate(self, state: InterviewState) -> InterviewState:
        ended, reason = should_stop(
            turn_id=state.get("turn_id", 0),
            policy=self.stop_policy,
            incorrect_streak=state.get("incorrect_streak", 0),
            offtopic_count=state.get("offtopic_count", 0),
            hallucination_count=state.get("hallucination_count", 0),
            user_stop=bool(state.get("stop_requested", False)),
        )
        state["ended_early"] = ended and reason not in {"max_questions_reached"}
        if ended:
            state["end_reason"] = reason
        else:
            state["end_reason"] = None
        return state

    def final_feedback(self, state: InterviewState) -> tuple[str, str, dict[str, Any]]:
        return self.evaluator.evaluate(state)
