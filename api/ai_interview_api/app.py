from __future__ import annotations
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from sdk.ai_interview_sdk.settings import get_settings
from sdk.ai_interview_sdk.factory import build_engine
from sdk.ai_interview_sdk.core.stop_policy import StopPolicy
from sdk.ai_interview_sdk.session import InterviewSession

from .db.storage import (
    init_db, ensure_default_admin,
    create_user, verify_user, issue_token, token_to_user,
    create_interview, get_interview, update_interview_state, list_interviews
)


app = FastAPI(title="AI interview API")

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

@app.on_event("startup")
def _startup():
    init_db()
    ensure_default_admin()

@app.get("/",
         response_class=HTMLResponse)
def interviewer_page():
    return _html("interviewer.html")

@app.get("/candidate.html",
         response_class=HTMLResponse)
def candidate_page():
    return _html("candidate.html")

@app.post("/api/login")
def login(payload: dict[str, Any]):
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()
    v = verify_user(username, password)
    if not v:
        raise HTTPException(status_code=401, detail="Bad credentials")
    uid, role = v
    token = issue_token(uid)
    return {"token": token, "role": role}

@app.post("/api/interviewer/create_candidate")
def api_create_candidate(payload: dict[str, Any],
                         user=Depends(auth_user)):
    uid, role = user
    if role != "interviewer":
        raise HTTPException(status_code=403, detail="Forbidden")
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()
    if not username or not password:
        raise HTTPException(status_code=400, detail="username/password required")
    try:
        new_id = create_user(username, password, "candidate")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Cannot create user: {e}")
    return {"candidate_user_id": new_id}

@app.post("/api/interviewer/create_interview")
def api_create_interview(payload: dict[str, Any],
                         user=Depends(auth_user)):
    uid, role = user
    if role != "interviewer":
        raise HTTPException(status_code=403, detail="Forbidden")

    candidate_user_id = int(payload.get("candidate_user_id"))
    profile = {
        "participant_name": str(payload.get("participant_name", "Кандидат")),
        "position": str(payload.get("position", "Backend Developer")),
        "grade_target": str(payload.get("grade", "Junior")),
        "experience": str(payload.get("experience", "")),
    }
    max_questions = int(payload.get("max_questions", 10) or 10)
    allow_code = bool(payload.get("allow_code_questions", True))

    load_dotenv()
    settings = get_settings()
    provider = str(payload.get("provider") or settings.interview_provider)
    sp = StopPolicy(max_questions=max_questions)
    engine = build_engine(settings=settings,
                          provider=provider,
                          stop_policy=sp)
    session = InterviewSession(engine=engine,
                               profile=profile,
                               stop_policy=sp,
                               allow_code_questions=allow_code)
    first_q = session.start()
    session.state["agent_visible_message"] = first_q
    iid = create_interview(candidate_user_id, profile, session.state)
    return {"interview_id": iid, "first_question": first_q}

@app.get("/api/interviewer/interviews")
def api_list_interviews(user=Depends(auth_user)):
    uid, role = user
    if role != "interviewer":
        raise HTTPException(status_code=403, detail="Forbidden")
    return {"items": list_interviews()}

@app.get("/api/candidate/my_interviews")
def api_candidate_interviews(user=Depends(auth_user)):
    uid, role = user
    if role != "candidate":
        raise HTTPException(status_code=403, detail="Forbidden")
    items = [x for x in list_interviews() if x["candidate_user_id"] == uid]
    return {"items": items}

@app.get("/api/interview/{iid}")
def api_get_interview(iid: int, user=Depends(auth_user)):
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
def api_answer(iid: int, payload: dict[str, Any], user=Depends(auth_user)):
    uid, role = user
    it = get_interview(iid)
    if not it:
        raise HTTPException(status_code=404, detail="Not found")
    if role == "candidate" and it["candidate_user_id"] != uid:
        raise HTTPException(status_code=403, detail="Forbidden")
    if it["status"] != "active":
        return {"ended": True,
                "status": it["status"],
                "message": "Interview is not active"}

    user_message = str(payload.get("message", ""))
    load_dotenv()
    settings = get_settings()
    provider = str(payload.get("provider") or settings.interview_provider)
    max_q = int(payload.get("max_questions") or it["state"].get("max_questions", 10) or 10)
    allow_code = bool(it["state"].get("allow_code_questions", True))
    sp = StopPolicy(max_questions=max_q)
    engine = build_engine(settings=settings,
                          provider=provider,
                          stop_policy=sp)
    session = InterviewSession(engine=engine,
                               profile=it["profile"],
                               stop_policy=sp,
                               allow_code_questions=allow_code)
    session.state = it["state"]
    res = session.answer(user_message)
    status = "done" if res.ended else "active"
    update_interview_state(iid, session.state, status=status)
    return {"ended": res.ended,
            "end_reason": res.end_reason,
            "next_question": res.visible_message,
            "feedback": res.feedback,
            "status": status}

@app.post("/api/interview/{iid}/stop")
def api_stop(iid: int, user=Depends(auth_user)):
    uid, role = user
    it = get_interview(iid)
    if not it:
        raise HTTPException(status_code=404, detail="Not found")
    if role == "candidate" and it["candidate_user_id"] != uid:
        raise HTTPException(status_code=403, detail="Forbidden")
    it["state"]["stop_requested"] = True
    it["state"]["end_reason"] = "user_stop"
    update_interview_state(iid, it["state"], status="done")
    return {"ok": True, "status": "done"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("ai_interview_api.app:app",
                host="127.0.0.1",
                port=8000,
                reload=False)
