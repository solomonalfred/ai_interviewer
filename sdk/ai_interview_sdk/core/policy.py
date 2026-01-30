from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import random
import yaml


@dataclass(frozen=True)
class Question:
    topic: str
    difficulty: int
    text: str
    kind: str = "qa"      # qa | code_fix
    code: str | None = None

class QuestionBank:
    def __init__(self, path: Path):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        self.questions: list[Question] = []
        for topic, arr in data.items():
            for item in arr:
                self.questions.append(
                    Question(
                        topic=str(topic),
                        difficulty=int(item["difficulty"]),
                        text=str(item["q"]),
                        kind=str(item.get("kind", "qa")),
                        code=item.get("code"),
                    )
                )

    def pick(self,
             *,
             difficulty: int,
             avoid_topics: list[str],
             avoid_questions: list[str],
             preferred_topic: str | None,
             allow_code_questions: bool,
             strict: bool = False) -> Question:
        cand = [q for q in self.questions if (q.difficulty == difficulty
                                              if strict
                                              else abs(q.difficulty - difficulty) <= 1)]
        if not allow_code_questions:
            cand = [q for q in cand if q.kind != "code_fix"]
        if preferred_topic:
            pref = [q for q in cand if q.topic == preferred_topic]
            if pref:
                cand = pref
        recent_topics = set((avoid_topics or [])[-3:])
        c2 = [q for q in cand if q.topic not in recent_topics]
        if c2:
            cand = c2
        asked = set((avoid_questions or [])[-30:])
        c3 = [q for q in cand if q.text not in asked]
        if c3:
            cand = c3
        return random.choice(cand) if cand else random.choice(self.questions)

def update_difficulty(current: int, answer_quality: int) -> int:
    if answer_quality >= 4:
        return min(5, current + 1)
    if answer_quality <= 2:
        return max(1, current - 1)
    return current
