# ai_interviewer

Система для проведения и оценки технических интервью на русском языке в формате:
- интерфейс командной строки (Command Line Interface, CLI)
- веб-интерфейс пользователя (User Interface, UI) через REST API (Representational State Transfer Application Programming Interface, REST API)

Проект поддерживает несколько поставщиков больших языковых моделей (Large Language Model, LLM) и позволяет:
- администратору (интервьюеру) создавать кандидатов и назначать им интервью
- кандидату проходить назначенные интервью и получать итоговый разбор с рекомендациями «что подтянуть»
- сохранять подробные логи (включая рассуждения оценщика)

---

## Технические требования

- Операционная система: **Windows 11**
- Python: **3.11 и выше**
- Оперативная память: **не менее 10 ГБ**
- Доступ в Интернет: требуется для облачных провайдеров (Mistral, GigaChat, Qwen). Для Ollama — опционально (только для загрузки моделей).

---

## Установка

### 1) Клонирование репозитория

```powershell
git clone https://github.com/solomonalfred/ai_interviewer.git
cd ai_interviewer
```

### 2) Создание виртуального окружения (Python 3.11+)

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -V
```

Убедитесь, что версия Python **3.11+**.

### 3) Установка зависимостей

```powershell
pip install -U pip
pip install -r requirements.txt
```

---

## Конфигурация (.env)

В корне проекта создайте файл `.env` (или скопируйте шаблон, если он присутствует, например `.env.example` → `.env`) и заполните параметры.

Минимальный пример:

```env
# Выбор провайдера: mistral | gigachat | qwen | ollama
INTERVIEW_PROVIDER=mistral

# Путь к файлу логов (поддерживает шаблоны {date} и {name})
INTERVIEW_LOG_PATH=.\logs\{date}_{name}.json

# Mistral
MISTRAL_API_KEY=***секрет***

INTERVIEWER_MODEL_MISTRAL=mistral-large-latest
OBSERVER_MODEL_MISTRAL=mistral-large-latest
EVALUATOR_MODEL_MISTRAL=mistral-large-latest

# GigaChat
GIGACHAT_CREDENTIALS=***base64(client_id:client_secret)***
GIGACHAT_SCOPE=GIGACHAT_API_PERS
GIGACHAT_VERIFY_SSL_CERTS=false

INTERVIEWER_MODEL_GIGACHAT=GigaChat
OBSERVER_MODEL_GIGACHAT=GigaChat
EVALUATOR_MODEL_GIGACHAT=GigaChat

# Qwen (OpenAI-compatible endpoint)
QWEN_API_KEY=***секрет***
QWEN_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1

INTERVIEWER_MODEL_QWEN=qwen-plus
OBSERVER_MODEL_QWEN=qwen-plus
EVALUATOR_MODEL_QWEN=qwen-plus

# Ollama (локально)
OLLAMA_BASE_URL=http://localhost:11434

INTERVIEWER_MODEL_OLLAMA=llama3.1
OBSERVER_MODEL_OLLAMA=llama3.1
EVALUATOR_MODEL_OLLAMA=llama3.1
```

---

## Поддерживаемые провайдеры и наименования моделей

Ниже перечислены типовые значения, которые используются в `.env`:

### 1) Mistral
- `INTERVIEW_PROVIDER=mistral`
- Примеры моделей:
  - `mistral-large-latest`
  - `mistral-medium-latest` (если используется)

### 2) GigaChat
- `INTERVIEW_PROVIDER=gigachat`
- Примеры моделей:
  - `GigaChat`

### 3) Qwen
- `INTERVIEW_PROVIDER=qwen`
- Примеры моделей:
  - `qwen-plus`
  - `qwen-turbo` (если используется)

### 4) Ollama
- `INTERVIEW_PROVIDER=ollama`
- Примеры моделей:
  - `llama3.1`
  - любые доступные в Ollama, указанные в переменных `*_MODEL_OLLAMA`

---

## Запуск CLI

### Базовый запуск

```powershell
$env:PYTHONPATH=".\sdk;.\cli"
python -m cli.ai_interview_cli.main `
  --name "Алекс" `
  --position "Backend Developer" `
  --grade "Senior / Team Lead" `
  --experience "Более 7 лет, эксперт. Уверенный в себе, требовательный"
```

### Дополнительные параметры запуска CLI

Полный список доступных параметров:

```powershell
$env:PYTHONPATH=".\sdk;.\cli"
python -m cli.ai_interview_cli.main -h
```

Типовые параметры (могут отличаться в зависимости от версии проекта):
- `--provider` — переопределить провайдера (mistral / gigachat / qwen / ollama)
- `--max-questions` — максимальное количество вопросов (если не указано, по умолчанию **10**)
- `--log` — путь к лог-файлу (если не указано, используется `INTERVIEW_LOG_PATH`)
- `--no-code` — отключить вопросы с примером кода (только текстовые вопросы)

---

## Запуск REST API и UI

### 1) Запуск сервера

```powershell
$env:PYTHONPATH=".\sdk;.\api"
uvicorn api.ai_interview_api.app:app --host 127.0.0.1 --port 8000 --reload
```

### 2) Ссылки

- UI кабинета интервьюера:  
  `http://127.0.0.1:8000/`
- UI кабинета кандидата:  
  `http://127.0.0.1:8000/candidate.html`
- Документация API (Swagger UI):  
  `http://127.0.0.1:8000/docs`

---

## Что делать в UI

### Кабинет интервьюера (админ)

1) Откройте `http://127.0.0.1:8000/`
2) Авторизуйтесь (если в проекте задан логин/пароль по умолчанию — используйте значения из README/конфига проекта)
3) Создайте кандидата:
   - задайте `username` и `password`
4) Создайте интервью:
   - выберите кандидата
   - задайте параметры (позиция, уровень, максимальное число вопросов; если не указано — **10**)
   - выберите провайдера (mistral / gigachat / qwen / ollama)
   - выберите модели (interviewer / observer / evaluator), либо оставьте значения по умолчанию из `.env`
5) Убедитесь, что интервью появилось в списке и имеет `interview_id`

### Кабинет кандидата

1) Откройте `http://127.0.0.1:8000/candidate.html`
2) Введите учетные данные кандидата
3) Загрузите список интервью (должны появиться назначения)
4) Укажите (или выберите) `interview_id`
5) Проходите вопросы последовательно, отправляя ответы

#### Индикатор загрузки
При запросе следующего вопроса и при отправке ответа в UI отображается индикатор прогрузки (loading). Это штатное поведение, отражающее выполнение запросов к серверу и обработку ответа моделью.

#### Завершение интервью
После завершения UI показывает итог:
- общий результат
- блок «что подтянуть»
- рекомендации (темы/направления для развития)

---

<details>
<summary><strong>Ollama (скрытый раздел): установка, PATH, запуск и остановка</strong></summary>

### 1) Откуда скачать

Варианты:
- официальный сайт (Windows):
```text
https://ollama.com/download/windows
```
- релизы на GitHub:
```text
https://github.com/ollama/ollama/releases
```

### 2) Установка и добавление в PATH

После установки проверьте, доступна ли команда:

```powershell
ollama --version
```

Если PowerShell пишет, что команда не найдена, добавьте папку установки Ollama в `PATH`.

Типичная папка (может отличаться):
```text
C:\Users\<USER>\AppData\Local\Programs\Ollama\
```

Добавление в PATH (для текущей сессии PowerShell):
```powershell
$env:PATH = "$env:PATH;C:\Users\<USER>\AppData\Local\Programs\Ollama\"
ollama --version
```

Чтобы добавить PATH постоянно, используйте системные настройки Windows:
- Параметры → Система → О системе → Дополнительные параметры системы → Переменные среды → Path.

### 3) Запуск сервиса Ollama

Вариант A: запустить приложение Ollama (обычно появляется значок в трее).  
Вариант B: запустить сервер из консоли:

```powershell
ollama serve
```

Проверка доступности:
```powershell
curl http://localhost:11434/api/tags
```

### 4) Загрузка модели

Пример:
```powershell
ollama pull llama3.1
```

### 5) Остановка Ollama

Если `ollama serve` запущен в окне терминала:
- остановка: `Ctrl + C`

Если Ollama работает как приложение:
- завершите через значок в трее (Quit/Exit) или через Диспетчер задач.

Альтернатива через PowerShell:
```powershell
Stop-Process -Name "ollama" -Force
```

</details>

---

## Примечания по безопасности

- Не публикуйте `.env` и ключи API в репозитории.
- Для демонстрации используйте `.env.example` без секретов.

---

## Быстрая диагностика типовых ошибок

### 1) `ModuleNotFoundError` при запуске CLI/API
Проверьте, что выставлен `PYTHONPATH`:
- CLI: `.\sdk;.\cli`
- API: `.\sdk;.\api`

### 2) Ошибка `unrecognized arguments` в PowerShell
Значения с пробелами заключайте в кавычки, например:
```powershell
--grade "Senior / Team Lead"
```

---
