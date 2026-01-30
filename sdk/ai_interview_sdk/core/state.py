from __future__ import annotations
from typing import TypedDict, Any, Literal


Role = Literal["user", "assistant"]

class CandidateProfile(TypedDict):
    participant_name: str
    position: str
    grade_target: str
    experience: str

class TurnLog(TypedDict):
    turn_id: int
    agent_visible_message: str
    user_message: str
    internal_thoughts: str

class InterviewState(TypedDict, total=False):
    profile: CandidateProfile
    turns: list[TurnLog]
    messages: list[dict[str, Any]]

    stop_requested: bool
    ended_early: bool
    end_reason: str | None

    turn_id: int
    max_questions: int

    difficulty: int  # 1..5
    asked_topics: list[str]
    asked_questions: list[str]
    current_topic: str | None
    last_question: str | None

    incorrect_streak: int
    hallucination_count: int
    offtopic_count: int

    observer_notes: str | None
    interviewer_plan: str | None

    confirmed_skills: list[str]
    knowledge_gaps: list[str]
    corrections: list[str]
    soft_skills: dict[str, int]

    allow_code_questions: bool

    last_user_message: str | None
    agent_visible_message: str | None
    final_feedback_text: str | None
