# Video Prompts Generator

Скрипт для генерации промптов Google Veo на основе сценария (поддерживает .txt и .docx).
Использует OpenAI API.

## Установка и запуск

Проект упакован с помощью [uv](https://github.com/astral-sh/uv), но поддерживает и стандартный `pip`.

### Предварительная настройка

1. Переименуйте файл `.env.example` в `.env`:
    ```bash
    cp .env.example .env
    ```

2. Откройте .env и вставьте ваш API ключ OpenAI:
    ```bash
    OPENAI_API_KEY=sk-proj-...
    ```

3. Положите файл сценария (например, scenario.docx) в корень папки.

### Вариант 1: Запуск через uv (Рекомендуется)

Если у вас установлен uv, просто выполните:
    ```Bash
    uv run main.py
    ```

Все зависимости установятся автоматически в изолированное окружение.

### Вариант 2: Классический запуск (pip)
    ```Bash
    python -m venv .venv
    source .venv/bin/activate  # Для Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python main.py
    ```

**Настройки (.env)**

    * MOCK=True — режим имитации (без траты денег на API).

    * LIMIT=2 — обработать только первые 2 абзаца.

    * INPUT_FILE — имя входного файла (txt/docx).

