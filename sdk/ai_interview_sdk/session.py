from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

from .core.state import InterviewState, CandidateProfile
from .core.stop_policy import StopPolicy
from .core.engine import InterviewEngine
from .logging.interview_logger import InterviewLogger

@dataclass
class InterviewResult:
    ended: bool
    visible_message: str | None
    end_reason: str | None
    feedback: str | None
    what_to_improve: list[str] | None = None
    recommended_resources: list[str] | None = None

class InterviewSession:
    def __init__(self,
                 *,
                 engine: InterviewEngine,
                 profile: CandidateProfile,
                 stop_policy: StopPolicy,
                 allow_code_questions: bool = True):
        self.engine = engine
        self.policy = stop_policy
        self.state: InterviewState = {
            "profile": profile,
            "turns": [],
            "messages": [],
            "turn_id": 0,
            "max_questions": stop_policy.max_questions,
            "difficulty": 1,
            "asked_topics": [],
            "asked_questions": [],
            "stop_requested": False,
            "incorrect_streak": 0,
            "hallucination_count": 0,
            "offtopic_count": 0,
            "allow_code_questions": allow_code_questions,
        }

    def start(self) -> str:
        self.state = self.engine.start(self.state)
        return self.state.get("agent_visible_message") or ""

    def answer(self, user_message: str) -> InterviewResult:
        user_message = user_message or ""
        self.state["last_user_message"] = user_message
        self.state.setdefault("messages", []).append({"role": "user", "content": user_message})

        visible = self.state.get("agent_visible_message") or ""
        internal = ""
        if self.state.get("observer_notes"):
            internal += f"[Observer]: {self.state['observer_notes']} "
        if self.state.get("interviewer_plan"):
            internal += f"[Interviewer]: {self.state['interviewer_plan']}"

        turn_id = int(self.state.get("turn_id", 0)) + 1
        self.state["turn_id"] = turn_id
        self.state.setdefault("turns", []).append({
            "turn_id": turn_id,
            "agent_visible_message": visible,
            "user_message": user_message,
            "internal_thoughts": internal.strip(),
        })

        if user_message.strip().lower() in {"стоп", "стоп интервью", "stop"}:
            self.state["stop_requested"] = True

        self.state = self.engine.step(self.state)

        if self.state.get("end_reason"):
            feedback, reasoning, extras = self.engine.final_feedback(self.state)
            self.state["final_feedback_text"] = feedback or ""
            self.state["evaluator_reasoning"] = reasoning or ""
            self.state["what_to_improve"] = extras.get("what_to_improve") or []
            self.state["recommended_resources"] = extras.get("recommended_resources") or []
            return InterviewResult(
                ended=True,
                visible_message=None,
                end_reason=self.state.get("end_reason"),
                feedback=feedback,
                what_to_improve=self.state["what_to_improve"],
                recommended_resources=self.state["recommended_resources"],
            )

        return InterviewResult(ended=False, visible_message=self.state.get("agent_visible_message"), end_reason=None, feedback=None)

    def export_log(self, log_path: Path) -> None:
        logger = InterviewLogger(participant_name=self.state["profile"]["participant_name"], log_path=log_path)
        for t in self.state.get("turns", []):
            logger.add_turn(t["turn_id"], t["agent_visible_message"], t["user_message"], t["internal_thoughts"])

        if self.state.get("end_reason") or self.state.get("ended_early"):
            logger.meta = {
                "end_reason": self.state.get("end_reason"),
                "incorrect_streak": self.state.get("incorrect_streak"),
                "offtopic_count": self.state.get("offtopic_count"),
                "hallucination_count": self.state.get("hallucination_count"),
            }

        logger.set_final_feedback(self.state.get("final_feedback_text") or "")
        logger.set_evaluator_reasoning(self.state.get("evaluator_reasoning") or "")
        logger.save()
