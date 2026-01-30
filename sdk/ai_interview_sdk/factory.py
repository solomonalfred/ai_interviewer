from __future__ import annotations
from pathlib import Path
from sdk.ai_interview_sdk.settings import Settings
from sdk.ai_interview_sdk.llm.registry import build_client
from sdk.ai_interview_sdk.agents.interviewer import InterviewerAgent
from sdk.ai_interview_sdk.agents.observer import ObserverAgent
from sdk.ai_interview_sdk.agents.evaluator import EvaluatorAgent
from sdk.ai_interview_sdk.core.policy import QuestionBank
from sdk.ai_interview_sdk.core.stop_policy import StopPolicy
from sdk.ai_interview_sdk.core.engine import InterviewEngine


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")

def _pick_model(role: str,
                provider: str,
                settings: Settings) -> str:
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

def build_engine(*,
                 settings: Settings,
                 provider: str | None = None,
                 question_bank_path: Path | None = None,
                 stop_policy: StopPolicy | None = None
                 ) -> InterviewEngine:
    prov = (provider or settings.interview_provider).lower()
    llm = build_client(prov, settings)

    pkg_dir = Path(__file__).parent
    prompts = pkg_dir / "prompts"
    data_dir = pkg_dir / "data"

    qb_path = question_bank_path or (data_dir / "question_bank.yaml")
    qb = QuestionBank(qb_path)

    interviewer = InterviewerAgent(llm=llm,
                                   model=_pick_model("interviewer", prov, settings),
                                   system_prompt=_read(prompts / "interviewer_system.md"))
    observer = ObserverAgent(llm=llm,
                             model=_pick_model("observer", prov, settings),
                             system_prompt=_read(prompts / "observer_system.md"))
    evaluator = EvaluatorAgent(llm=llm,
                               model=_pick_model("evaluator", prov, settings),
                               system_prompt=_read(prompts / "evaluator_system.md"))

    sp = stop_policy or StopPolicy()
    return InterviewEngine(interviewer=interviewer,
                           observer=observer,
                           evaluator=evaluator,
                           question_bank=qb,
                           stop_policy=sp)
