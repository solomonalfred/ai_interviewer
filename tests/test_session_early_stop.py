from pathlib import Path
from sdk.ai_interview_sdk.core.policy import QuestionBank
from sdk.ai_interview_sdk.core.stop_policy import StopPolicy
from sdk.ai_interview_sdk.core.engine import InterviewEngine
from sdk.ai_interview_sdk.agents.interviewer import InterviewerAgent
from sdk.ai_interview_sdk.agents.observer import ObserverAgent
from sdk.ai_interview_sdk.agents.evaluator import EvaluatorAgent
from sdk.ai_interview_sdk.session import InterviewSession

from fakes import FakeLLM

def _engine():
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

def test_early_stop_three_incorrect():
    eng = _engine()
    sp = StopPolicy(max_questions=10)
    sess = InterviewSession(engine=eng,
                            profile={"participant_name":"t",
                                     "position":"x",
                                     "grade_target":"Junior",
                                     "experience":""},
                            stop_policy=sp)
    _ = sess.start()
    for _ in range(3):
        res = sess.answer("не знаю")
    assert res.ended
    assert res.end_reason == "too_many_incorrect_answers"
    assert "FAKE FINAL FEEDBACK" in (res.feedback or "")

def test_early_stop_offtopic_hallucination_two():
    eng = _engine()
    sp = StopPolicy(max_questions=10)
    sess = InterviewSession(engine=eng, profile={"participant_name":"t",
                                                 "position":"x",
                                                 "grade_target":"Junior",
                                                 "experience":""},
                            stop_policy=sp)
    _ = sess.start()
    res1 = sess.answer("бред")
    assert not res1.ended
    res2 = sess.answer("бред")
    assert res2.ended
    assert res2.end_reason == "too_much_offtopic_or_hallucination"
