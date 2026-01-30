from __future__ import annotations
from pathlib import Path
from typing import Mapping

from .settings import Settings
from .llm.registry import build_client
from .agents.interviewer import InterviewerAgent
from .agents.observer import ObserverAgent
from .agents.evaluator import EvaluatorAgent
from .core.policy import QuestionBank
from .core.stop_policy import StopPolicy
from .core.engine import InterviewEngine


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")

def _pick_model(role: str,
                provider: str,
                settings: Settings,
                model_overrides: Mapping[str, str] | None = None) -> str:
    if model_overrides:
        override = (model_overrides.get(role) or "").strip()
        if override:
            return override
    p = provider.lower()
    if p == "gigachat":
        return getattr(settings, f"{role}_model_gigachat")
    if p == "mistral":
        return getattr(settings, f"{role}_model_mistral")
    if p == "ollama":
        return getattr(settings, f"{role}_model_ollama")
    if p == "qwen":
        return getattr(settings, f"{role}_model_qwen")
    raise ValueError(p)

def build_engine(
    *,
    settings: Settings,
    provider: str | None = None,
    question_bank_path: Path | None = None,
    stop_policy: StopPolicy | None = None,
    model_overrides: Mapping[str, str] | None = None,
) -> InterviewEngine:
    prov = (provider or settings.interview_provider).lower()
    llm = build_client(prov, settings)
    pkg_dir = Path(__file__).parent
    prompts = pkg_dir / "prompts"
    data_dir = pkg_dir / "data"
    qb_path = question_bank_path or (data_dir / "question_bank.yaml")
    qb = QuestionBank(qb_path)
    interviewer = InterviewerAgent(
        llm=llm,
        model=_pick_model("interviewer", prov, settings, model_overrides),
        system_prompt=_read(prompts / "interviewer_system.md"),
    )
    observer = ObserverAgent(
        llm=llm,
        model=_pick_model("observer", prov, settings, model_overrides),
        system_prompt=_read(prompts / "observer_system.md"),
    )
    evaluator = EvaluatorAgent(
        llm=llm,
        model=_pick_model("evaluator", prov, settings, model_overrides),
        system_prompt=_read(prompts / "evaluator_system.md"),
    )
    sp = stop_policy or StopPolicy()
    return InterviewEngine(interviewer=interviewer, observer=observer, evaluator=evaluator, question_bank=qb, stop_policy=sp)
