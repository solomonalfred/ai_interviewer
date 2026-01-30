from __future__ import annotations
from dataclasses import dataclass
import json
from typing import Any, Tuple, Dict, List

from sdk.ai_interview_sdk.llm.base import LLMClient
from sdk.ai_interview_sdk.core.state import InterviewState


def _extract_json(text: str) -> dict[str, Any] | None:
    text = (text or "").strip()
    if not text:
        return None
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        chunk = text[start:end+1]
        try:
            obj = json.loads(chunk)
            if isinstance(obj, dict):
                return obj
        except Exception:
            return None
    return None

def _as_str_list(x: Any, max_items: int = 20) -> list[str]:
    if not x:
        return []
    if isinstance(x, list):
        out = []
        for it in x[:max_items]:
            s = str(it).strip()
            if s:
                out.append(s)
        return out
    s = str(x).strip()
    if not s:
        return []
    parts = [p.strip(" •-\t") for p in s.splitlines()]
    return [p for p in parts if p][:max_items]

@dataclass
class EvaluatorAgent:
    llm: LLMClient
    model: str
    system_prompt: str

    def evaluate(self, state: InterviewState) -> Tuple[str, str, Dict[str, Any]]:
        profile = state["profile"]
        turns = state.get("turns", [])
        confirmed = state.get("confirmed_skills", [])
        gaps = state.get("knowledge_gaps", [])
        corrections = state.get("corrections", [])
        soft = state.get("soft_skills", {})
        transcript = []
        for t in turns:
            transcript.append(f"Q: {t['agent_visible_message']}")
            transcript.append(f"A: {t['user_message']}")
        transcript_text = "\n".join(transcript[-80:])
        prompt = (
            f"Профиль: {profile}\n"
            f"Причина окончания: {state.get('end_reason')}\n"
            f"Транскрипт:\n{transcript_text}\n\n"
            f"Confirmed: {confirmed}\nGaps: {gaps}\nCorrections: {corrections}\nSoft: {soft}\n"
            f"Сформируй итог."
        )
        resp = self.llm.chat(
            model=self.model,
            system=self.system_prompt,
            messages=[{"role":"user","content":prompt}],
            temperature=0.2,
            max_tokens=1700,
        )
        raw = resp.text.strip()
        obj = _extract_json(raw)
        extras: Dict[str, Any] = {
            "what_to_improve": [],
            "recommended_resources": [],
        }
        if obj:
            final_report = str(obj.get("final_report") or "").strip()
            reasoning = str(obj.get("evaluator_reasoning") or "").strip()
            extras["what_to_improve"] = _as_str_list(obj.get("what_to_improve"), max_items=20)
            extras["recommended_resources"] = _as_str_list(obj.get("recommended_resources"), max_items=20)
            if final_report:
                return final_report, reasoning, extras
        return raw, "", extras
