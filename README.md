# Multi-Agent Interview Coach v2 (SDK + CLI + REST API + HTML/JS + Voice CLI)

## Кратко о проекте
Проект реализует «многоагентного» интервьюера:
- **Interviewer** задаёт вопросы (по банку + по плану).
- **Observer** оценивает качество ответа и сигнализирует про ошибки/оффтоп.
- **Evaluator** формирует итоговый отчёт. В лог дополнительно сохраняются его краткие «рассуждения» (обобщённые основания вердикта).

## Что реализовано по требованиям
1) **SDK отделён от CLI**: ядро в `sdk/interview_coach_sdk`, интерфейсы в `cli/` и `api/`.
2) **REST API + HTML/JS интерфейс**:
   - `http://127.0.0.1:8000/` — кабинет интервьюера (логин `admin` / пароль `admin`)
   - `http://127.0.0.1:8000/candidate.html` — кабинет кандидата
3) **Лимит вопросов**: если не указано — **до 10** (по умолчанию `max_questions=10`).
4) **Раннее завершение**:
   - 3 неверных ответа подряд → `too_many_incorrect_answers`
   - 2+ случаев оффтоп/«бред» → `too_much_offtopic_or_hallucination`
   - команда `стоп` → `user_stop`
5) **Начало с простых вопросов**: первое задание всегда выбирается строго из сложности `difficulty=1`.
6) **Банк вопросов**: 30+ на каждый уровень сложности (1..5) + `code_fix` вопросы (только текстовый режим).
7) **Логи**: путь к логам CLI задаётся через `.env` (переменная `INTERVIEW_LOG_PATH`).
8) **Тесты**: SDK early-stop + базовые smoke-тесты API.

---

## 1) Установка
```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows:
# .venv\Scripts\activate

pip install -U pip
pip install -r requirements.txt
```

Скопируйте `.env.example` → `.env` и настройте нужный провайдер.

---

## 2) Провайдеры LLM
Поддерживаются:
- `ollama` (по умолчанию, локально и бесплатно)
- `mistral` (нужен `MISTRAL_API_KEY`)
- `gigachat` (нужны `GIGACHAT_CREDENTIALS`, опционально scope)
- `qwen` (DashScope / Model Studio, нужен `QWEN_API_KEY` или `DASHSCOPE_API_KEY`)

Переключение:
- в `.env`: `INTERVIEW_PROVIDER=ollama|mistral|gigachat|qwen`
- или в CLI: `--provider ...`
- или в API: поле `provider` при создании интервью

---

## 3) Логи CLI (через .env)
В `.env` задайте шаблон:
```env
INTERVIEW_LOG_PATH=./logs/{date}_{name}.json
```
Плейсхолдеры:
- `{date}` → `YYYYMMDD_HHMMSS`
- `{name}` → имя кандидата (приводится к безопасному виду)

---

## 4) Ollama (локально, бесплатно)
1) Установите Ollama
2) Скачайте модель:
```bash
ollama pull llama3.1
```
3) Проверьте доступность сервера:
```bash
curl http://localhost:11434/api/tags
```

### Как «завершить работу» Ollama
- Если Ollama запущен в текущем терминале: `Ctrl+C`.
- Если Ollama запущен как фоновый процесс/приложение: завершите процесс `ollama` (например, через Диспетчер задач).

---

## 5) Qwen (DashScope / Model Studio)
В `.env`:
```env
INTERVIEW_PROVIDER=qwen
QWEN_API_KEY=...   # или DASHSCOPE_API_KEY=...
QWEN_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1
INTERVIEWER_MODEL_QWEN=qwen-plus
OBSERVER_MODEL_QWEN=qwen-plus
EVALUATOR_MODEL_QWEN=qwen-plus
```

---

## 6) Запуск API + UI
```bash
python -m ai_interview_api.app
```

---

## 7) Запуск CLI (текст)
### Linux/macOS
```bash
PYTHONPATH=./sdk:./cli python -m ai_interview_cli.main --name "Алекс" --position "Backend Developer" --grade Junior --experience "Django, SQL"
```

### Windows (PowerShell)
```powershell
$env:PYTHONPATH=".\sdk;.\cli"
python -m interview_coach_cli.main --name "Алекс" --position "Backend Developer"
```

---

## 8) Голосовой режим CLI (опционально)
Установите дополнительные зависимости:
```bash
pip install vosk sounddevice numpy
```

Скачайте модель Vosk (ru) и укажите путь:
- `--vosk-model /path/to/vosk-model-ru`
или в `.env`: `VOSK_MODEL_PATH=/path/to/vosk-model-ru`

Запуск:
```bash
python -m ai_interview_cli.main --name "Алекс" --position "Backend Developer" --voice --vosk-model /path/to/vosk-model-ru
```

---

## 9) Тесты
```bash
pytest -q
```

---

## 10) Где менять правила остановки
`sdk/interview_coach_sdk/core/stop_policy.py`
