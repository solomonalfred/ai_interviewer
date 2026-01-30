from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class StopPolicy:
    max_questions: int = 10
    incorrect_streak_limit: int = 7
    off_topic_or_hallucination_limit: int = 7
    incorrect_quality_threshold: int = 7

def should_stop(*,
                turn_id: int,
                policy: StopPolicy,
                incorrect_streak: int,
                offtopic_count: int,
                hallucination_count: int,
                user_stop: bool) -> tuple[bool, str]:
    if user_stop:
        return True, "user_stop"
    if turn_id >= policy.max_questions:
        return True, "max_questions_reached"
    if incorrect_streak >= policy.incorrect_streak_limit:
        return True, "too_many_incorrect_answers"
    if max(offtopic_count, hallucination_count) >= policy.off_topic_or_hallucination_limit:
        return True, "too_much_offtopic_or_hallucination"
    return False, ""
