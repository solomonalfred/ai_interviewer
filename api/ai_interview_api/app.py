from __future__ import annotations
from pathlib import Path
from typing import Any, Mapping
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from sdk.ai_interview_sdk.settings import get_settings
from sdk.ai_interview_sdk.factory import build_engine
from sdk.ai_interview_sdk.core.stop_policy import StopPolicy
from sdk.ai_interview_sdk.session import InterviewSession
from api.ai_interview_api.db.storage import (
    init_db, ensure_default_admin,
    create_user, verify_user, issue_token, token_to_user,
    create_interview, get_interview, update_interview_state, list_interviews
)


app = FastAPI(title="Interview Coach API")

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

def _html(name: str) -> str:
    return (TEMPLATES_DIR / name).read_text(encoding="utf-8")

def auth_user(authorization: str | None = Header(default=None)) -> tuple[int, str]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    u = token_to_user(token)
    if not u:
        raise HTTPException(status_code=401, detail="Invalid token")
    return u

def _require_role(user: tuple[int, str], role: str) -> None:
    if user[1] != role:
        raise HTTPException(status_code=403, detail="Forbidden")

def _clean_models(payload: Mapping[str, Any] | None) -> dict[str, str]:
    if not payload:
        return {}
    out: dict[str, str] = {}
    for k in ("interviewer", "observer", "evaluator"):
        v = str(payload.get(k, "") or "").strip()
        if v:
            out[k] = v
    return out

@app.on_event("startup")
def _startup() -> None:
    init_db()
    ensure_default_admin()

@app.get("/", response_class=HTMLResponse)
def interviewer_page() -> str:
    return _html("interviewer.html")

@app.get("/candidate.html", response_class=HTMLResponse)
def candidate_page() -> str:
    return _html("candidate.html")

@app.post("/api/login")
def login(payload: dict[str, Any]) -> dict[str, Any]:
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()
    v = verify_user(username, password)
    if not v:
        raise HTTPException(status_code=401, detail="Bad credentials")
    uid, role = v
    token = issue_token(uid)
    return {"token": token, "role": role}

@app.get("/api/admin/models")
def admin_models(user=Depends(auth_user)) -> dict[str, Any]:
    _require_role(user, "interviewer")
    load_dotenv()
    s = get_settings()
    return {
        "defaults": {
            "gigachat": {
                "interviewer": s.interviewer_model_gigachat,
                "observer": s.observer_model_gigachat,
                "evaluator": s.evaluator_model_gigachat,
            },
            "mistral": {
                "interviewer": s.interviewer_model_mistral,
                "observer": s.observer_model_mistral,
                "evaluator": s.evaluator_model_mistral,
            },
            "ollama": {
                "interviewer": s.interviewer_model_ollama,
                "observer": s.observer_model_ollama,
                "evaluator": s.evaluator_model_ollama,
            },
            "qwen": {
                "interviewer": s.interviewer_model_qwen,
                "observer": s.observer_model_qwen,
                "evaluator": s.evaluator_model_qwen,
            },
        },
        "note": "Можно указать свои модели при создании интервью: models.{interviewer|observer|evaluator}. Пустое значение = взять из .env по умолчанию."
    }

@app.post("/api/admin/users")
def admin_create_user(payload: dict[str, Any],
                      user=Depends(auth_user)) -> dict[str, Any]:
    _require_role(user, "interviewer")
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()
    role = str(payload.get("role", "candidate")).strip() or "candidate"
    if role not in {"candidate", "interviewer"}:
        raise HTTPException(status_code=400, detail="role must be candidate|interviewer")
    if not username or not password:
        raise HTTPException(status_code=400, detail="username/password required")
    try:
        new_id = create_user(username, password, role)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Cannot create user: {e}")
    return {"user_id": new_id, "role": role}

@app.post("/api/admin/interviews")
def admin_create_interview(payload: dict[str, Any],
                           user=Depends(auth_user)) -> dict[str, Any]:
    _require_role(user, "interviewer")

    candidate_user_id = int(payload.get("candidate_user_id"))
    profile = {
        "participant_name": str(payload.get("participant_name", "Кандидат")),
        "position": str(payload.get("position", "Backend Developer")),
        "grade_target": str(payload.get("grade", "Junior")),
        "experience": str(payload.get("experience", "")),
    }
    max_questions = int(payload.get("max_questions") or 10)
    max_questions = max(1, min(max_questions, 50))
    allow_code = bool(payload.get("allow_code_questions", True))
    provider_override = str(payload.get("provider") or "").strip() or None
    model_overrides = _clean_models(payload.get("models") or {})
    load_dotenv()
    settings = get_settings()
    provider = (provider_override or settings.interview_provider)
    sp = StopPolicy(max_questions=max_questions)
    engine = build_engine(settings=settings,
                          provider=provider,
                          stop_policy=sp,
                          model_overrides=model_overrides)
    session = InterviewSession(engine=engine,
                               profile=profile,
                               stop_policy=sp,
                               allow_code_questions=allow_code)
    first_q = session.start()
    session.state["agent_visible_message"] = first_q
    session.state["provider"] = provider
    session.state["model_overrides"] = model_overrides
    session.state["allow_code_questions"] = allow_code
    session.state["max_questions"] = max_questions
    iid = create_interview(candidate_user_id, profile, session.state)
    return {"interview_id": iid,
            "first_question": first_q,
            "provider": provider,
            "models": model_overrides}

@app.get("/api/admin/interviews")
def admin_list_interviews(user=Depends(auth_user)) -> dict[str, Any]:
    _require_role(user, "interviewer")
    return {"items": list_interviews()}

@app.get("/api/candidate/interviews")
def candidate_interviews(user=Depends(auth_user)) -> dict[str, Any]:
    _require_role(user, "candidate")
    uid, _ = user
    items = [x for x in list_interviews() if x["candidate_user_id"] == uid]
    return {"items": items}

@app.get("/api/candidate/interviews/{iid}")
def candidate_get_interview(iid: int,
                            user=Depends(auth_user)) -> dict[str, Any]:
    _require_role(user, "candidate")
    uid, _ = user
    it = get_interview(iid)
    if not it:
        raise HTTPException(status_code=404, detail="Not found")
    if it["candidate_user_id"] != uid:
        raise HTTPException(status_code=403, detail="Forbidden")
    return {"id": it["id"],
            "status": it["status"],
            "profile": it["profile"],
            "state": it["state"]}

@app.post("/api/candidate/interviews/{iid}/answer")
def candidate_answer(iid: int,
                     payload: dict[str, Any],
                     user=Depends(auth_user)
                     ) -> dict[str, Any]:
    _require_role(user, "candidate")
    uid, _ = user
    it = get_interview(iid)
    if not it:
        raise HTTPException(status_code=404, detail="Not found")
    if it["candidate_user_id"] != uid:
        raise HTTPException(status_code=403, detail="Forbidden")
    if it["status"] != "active":
        st = it["state"] or {}
        return {
            "ended": True,
            "status": it["status"],
            "end_reason": st.get("end_reason") or "already_finished",
            "final_report": st.get("final_feedback_text") or "",
            "what_to_improve": st.get("what_to_improve") or [],
            "recommended_resources": st.get("recommended_resources") or [],
        }
    user_message = str(payload.get("message", ""))
    load_dotenv()
    settings = get_settings()
    st = it["state"] or {}
    provider = str(st.get("provider") or settings.interview_provider)
    model_overrides = st.get("model_overrides") or {}
    max_q = int(st.get("max_questions") or 10)
    allow_code = bool(st.get("allow_code_questions", True))
    sp = StopPolicy(max_questions=max_q)
    engine = build_engine(settings=settings,
                          provider=provider,
                          stop_policy=sp,
                          model_overrides=model_overrides)
    session = InterviewSession(engine=engine,
                               profile=it["profile"],
                               stop_policy=sp,
                               allow_code_questions=allow_code)
    session.state = st
    res = session.answer(user_message)
    status = "done" if res.ended else "active"
    update_interview_state(iid, session.state, status=status)
    if res.ended:
        return {
            "ended": True,
            "status": status,
            "end_reason": res.end_reason or session.state.get("end_reason") or "ended",
            "final_report": res.feedback or "",
            "what_to_improve": res.what_to_improve or
                               session.state.get("what_to_improve") or [],
            "recommended_resources": res.recommended_resources or
                                     session.state.get("recommended_resources") or [],
        }
    return {
        "ended": False,
        "status": status,
        "next_question": res.visible_message or "",
    }

@app.post("/api/candidate/interviews/{iid}/stop")
def candidate_stop(iid: int,
                   user=Depends(auth_user)) -> dict[str, Any]:
    _require_role(user, "candidate")
    uid, _ = user
    it = get_interview(iid)
    if not it:
        raise HTTPException(status_code=404, detail="Not found")
    if it["candidate_user_id"] != uid:
        raise HTTPException(status_code=403, detail="Forbidden")
    st = it["state"] or {}
    st["stop_requested"] = True
    st["end_reason"] = "user_stop"
    update_interview_state(iid, st, status="done")
    return {"ok": True, "status": "done"}

@app.post("/api/interviewer/create_candidate")
def api_create_candidate(payload: dict[str, Any],
                         user=Depends(auth_user)) -> dict[str, Any]:
    payload = dict(payload)
    payload.setdefault("role", "candidate")
    return admin_create_user(payload, user)

@app.post("/api/interviewer/create_interview")
def api_create_interview(payload: dict[str, Any],
                         user=Depends(auth_user)) -> dict[str, Any]:
    return admin_create_interview(payload, user)

@app.get("/api/interviewer/interviews")
def api_list_interviews(user=Depends(auth_user)) -> dict[str, Any]:
    return admin_list_interviews(user)

@app.get("/api/candidate/my_interviews")
def api_candidate_interviews(user=Depends(auth_user)) -> dict[str, Any]:
    return candidate_interviews(user)

@app.get("/api/interview/{iid}")
def api_get_interview(iid: int, user=Depends(auth_user)) -> dict[str, Any]:
    uid, role = user
    it = get_interview(iid)
    if not it:
        raise HTTPException(status_code=404, detail="Not found")
    if role == "candidate" and it["candidate_user_id"] != uid:
        raise HTTPException(status_code=403, detail="Forbidden")
    return {"id": it["id"],
            "status": it["status"],
            "profile": it["profile"],
            "state": it["state"]}

@app.post("/api/interview/{iid}/answer")
def api_answer(iid: int,
               payload: dict[str, Any],
               user=Depends(auth_user)) -> dict[str, Any]:
    return candidate_answer(iid, payload, user)

@app.post("/api/interview/{iid}/stop")
def api_stop(iid: int, user=Depends(auth_user)) -> dict[str, Any]:
    return candidate_stop(iid, user)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.ai_interview_api.app:app", host="127.0.0.1", port=8000, reload=False)
