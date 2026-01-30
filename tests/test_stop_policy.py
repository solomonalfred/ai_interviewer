from sdk.ai_interview_sdk.core.stop_policy import StopPolicy, should_stop

def test_stop_by_max_questions():
    pol = StopPolicy(max_questions=10)
    ended, reason = should_stop(turn_id=10,
                                policy=pol,
                                incorrect_streak=0,
                                offtopic_count=0,
                                hallucination_count=0,
                                user_stop=False)
    assert ended and reason == "max_questions_reached"

def test_stop_by_incorrect_streak():
    pol = StopPolicy(max_questions=10, incorrect_streak_limit=3)
    ended, reason = should_stop(turn_id=2,
                                policy=pol,
                                incorrect_streak=3,
                                offtopic_count=0,
                                hallucination_count=0,
                                user_stop=False)
    assert ended and reason == "too_many_incorrect_answers"

def test_stop_by_offtopic_or_hallucination_cases():
    pol = StopPolicy(max_questions=10, off_topic_or_hallucination_limit=2)
    ended1, _ = should_stop(turn_id=2,
                            policy=pol,
                            incorrect_streak=0,
                            offtopic_count=1,
                            hallucination_count=1,
                            user_stop=False)
    assert not ended1  # 1 случай, даже если отмечены оба флага
    ended2, reason2 = should_stop(turn_id=2,
                                  policy=pol,
                                  incorrect_streak=0,
                                  offtopic_count=2,
                                  hallucination_count=2,
                                  user_stop=False)
    assert ended2 and reason2 == "too_much_offtopic_or_hallucination"

def test_user_stop():
    pol = StopPolicy(max_questions=10)
    ended, reason = should_stop(turn_id=1,
                                policy=pol,
                                incorrect_streak=0,
                                offtopic_count=0,
                                hallucination_count=0,
                                user_stop=True)
    assert ended and reason == "user_stop"
