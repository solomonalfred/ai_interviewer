from __future__ import annotations
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class InterviewLogger:
    participant_name: str
    log_path: Path
    turns: list[dict[str, Any]] = field(default_factory=list)
    final_feedback: str | None = None
    evaluator_reasoning: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    def add_turn(self,
                 turn_id: int,
                 agent_visible_message: str,
                 user_message: str,
                 internal_thoughts: str) -> None:
        self.turns.append({
            "turn_id": turn_id,
            "agent_visible_message": agent_visible_message,
            "user_message": user_message,
            "internal_thoughts": internal_thoughts,
        })

    def set_final_feedback(self, text: str) -> None:
        self.final_feedback = text

    def set_evaluator_reasoning(self, text: str) -> None:
        self.evaluator_reasoning = text

    def save(self) -> None:
        payload = {
            "participant_name": self.participant_name,
            "turns": self.turns,
            "final_feedback": self.final_feedback or "",
            "evaluator_reasoning": self.evaluator_reasoning or "",
            "meta": self.meta,
            "saved_at": datetime.utcnow().isoformat() + "Z",
        }
        self.log_path.parent.mkdir(parents=True,
                                   exist_ok=True)
        self.log_path.write_text(json.dumps(payload,
                                            ensure_ascii=False,
                                            indent=2),
                                 encoding="utf-8")
