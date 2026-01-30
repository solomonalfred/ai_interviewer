import sys, json
from pathlib import Path

import cli.ai_interview_cli.main as cli_main

from sdk.ai_interview_sdk.core.policy import QuestionBank
from sdk.ai_interview_sdk.core.stop_policy import StopPolicy
from sdk.ai_interview_sdk.core.engine import InterviewEngine
from sdk.ai_interview_sdk.agents.interviewer import InterviewerAgent
from sdk.ai_interview_sdk.agents.observer import ObserverAgent
from sdk.ai_interview_sdk.agents.evaluator import EvaluatorAgent

from fakes import FakeLLM

def _fake_engine():
    llm = FakeLLM()
    pkg = Path(__file__).resolve().parents[1] / "sdk" / "ai_interview_sdk"
    qb = QuestionBank(pkg / "data" / "question_bank.yaml")
    interviewer = InterviewerAgent(llm=llm,
                                   model="fake",
                                   system_prompt="Вы — агент «Интервьюер».")
    observer = ObserverAgent(llm=llm,
                             model="fake",
                             system_prompt="Вы — агент «Наблюдатель». Выведите СТРОГО JSON")
    evaluator = EvaluatorAgent(llm=llm,
                               model="fake",
                               system_prompt="Вы — агент «Оценщик».")
    return InterviewEngine(interviewer=interviewer,
                           observer=observer,
                           evaluator=evaluator,
                           question_bank=qb,
                           stop_policy=StopPolicy(max_questions=10))

def test_cli_creates_log_and_stops(monkeypatch, tmp_path):
    monkeypatch.setattr(cli_main,
                        "build_engine", lambda *a, **k: _fake_engine())
    monkeypatch.setattr(cli_main,
                        "load_dotenv", lambda *a, **k: None)
    monkeypatch.setattr(cli_main,
                        "get_settings", lambda: type("S", (),
                                                     {"interview_provider":"gigachat",
                                                      "vosk_model_path":None})())
    answers = iter(["не знаю", "не знаю", "не знаю"])
    monkeypatch.setattr("builtins.input", lambda *a, **k: next(answers))
    logp = tmp_path / "log.json"
    sys.argv = ["prog", "--name","Alex","--position","Backend","--log", str(logp)]
    cli_main.main()
    assert logp.exists()
    j = json.loads(logp.read_text(encoding="utf-8"))
    assert (j["meta"]["end_reason"] in
            ("too_many_incorrect_answers",
             "user_stop","too_much_offtopic_or_hallucination",
             "max_questions_reached"))
