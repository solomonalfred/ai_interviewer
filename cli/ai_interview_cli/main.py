from __future__ import annotations
import argparse
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from dotenv import load_dotenv
import re
from datetime import datetime

from sdk.ai_interview_sdk.settings import get_settings
from sdk.ai_interview_sdk.factory import build_engine
from sdk.ai_interview_sdk.core.stop_policy import StopPolicy
from sdk.ai_interview_sdk.session import InterviewSession
from cli.ai_interview_cli.voice import VoiceConfig, record_and_transcribe


def _safe_name(s: str) -> str:
    s = (s or "").strip().replace(" ", "_")
    s = re.sub(r"[^0-9A-Za-zА-Яа-я_\-]+", "", s)
    return s or "candidate"

def _render_log_path(template: str, name: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return template.replace("{date}", ts).replace("{name}", _safe_name(name))

console = Console()

def main():
    parser = argparse.ArgumentParser(description="Multi-Agent Interview Coach (CLI)")
    parser.add_argument("--name",
                        required=True)
    parser.add_argument("--position",
                        required=True)
    parser.add_argument("--grade",
                        default="Junior")
    parser.add_argument("--experience",
                        default="")
    parser.add_argument("--provider",
                        default=None,
                        help="ollama|gigachat|mistral|qwen")
    parser.add_argument("--max-questions",
                        type=int,
                        default=10,
                        help="если не указано — до 10")
    parser.add_argument("--log",
                        default=None,
                        help="(опционально) путь к логу. Если не задан — берётся из INTERVIEW_LOG_PATH")
    parser.add_argument("--no-code",
                        action="store_true",
                        help="отключить вопросы по исправлению кода (text-only)")
    parser.add_argument("--voice",
                        action="store_true",
                        help="голосовой ввод (Vosk офлайн)")
    parser.add_argument("--vosk-model",
                        default=None,
                        help="путь к модели Vosk")
    parser.add_argument("--silence-ms",
                        type=int,
                        default=1200,
                        help="сколько тишины считать концом ответа")
    args = parser.parse_args()
    load_dotenv()
    settings = get_settings()
    provider = args.provider or settings.interview_provider
    stop_policy = StopPolicy(max_questions=args.max_questions)
    engine = build_engine(settings=settings,
                          provider=provider,
                          stop_policy=stop_policy)
    profile = {
        "participant_name": args.name,
        "position": args.position,
        "grade_target": args.grade,
        "experience": args.experience,
    }
    session = InterviewSession(engine=engine,
                               profile=profile,
                               stop_policy=stop_policy,
                               allow_code_questions=not args.no_code)
    console.print(Panel.fit(
        f"Интервью начато. Максимум вопросов: {args.max_questions}.\n"
        f"Раннее завершение: 3 неверных подряд или 2 оффтоп/бред.\n"
        f"Остановить: 'стоп'.",
        title="Interview Coach (CLI)"
    ))
    first_q = session.start()
    console.print(f"[bold cyan]Интервьюер:[/bold cyan] {first_q}")
    vosk_path = args.vosk_model or settings.vosk_model_path
    while True:
        if args.voice:
            if not vosk_path:
                raise SystemExit("Для voice режима укажи --vosk-model или VOSK_MODEL_PATH")
            console.print("[dim]Говорите ответ... (окончание по тишине)[/dim]")
            user = record_and_transcribe(VoiceConfig(vosk_model_path=vosk_path,
                                                     silence_ms=args.silence_ms))
            console.print(f"[bold]Кандидат (voice):[/bold] {user}")
        else:
            user = input("Кандидат: ").strip()
        res = session.answer(user)
        if res.ended:
            log_tpl = (args.log or getattr(settings, "interview_log_path", None) or "./logs/{date}_{name}.json")
            log_path = Path(_render_log_path(log_tpl, args.name))
            session.export_log(log_path)
            console.print(Panel(res.feedback or "", title=f"Final feedback (reason={res.end_reason})"))
            console.print(f"Лог: {log_path.resolve()}")
            break
        console.print(f"[bold cyan]Интервьюер:[/bold cyan] {res.visible_message}")

if __name__ == "__main__":
    main()
