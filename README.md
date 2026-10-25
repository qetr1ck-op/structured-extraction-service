# Structured Extraction Service: щоденні звіти репетитора

Сервіс перетворює вільні нотатки репетитора про один навчальний день учня (українською, з помилками, суржиком, змішаними мовами) на валідний JSON за схемою `schema.py` і порівнює моделі та промпти на golden set.

## Що потрібно

- Python 3.11+
- [Ollama](https://ollama.com) (запущений на `localhost:11434`) і дві моделі:
  - `ollama pull llama3.1:8b`
  - `ollama pull hf.co/INSAIT-Institute/MamayLM-Gemma-3-12B-IT-v2.0-GGUF` (україномовна, близько 7 GB)
- Ключ OpenRouter (безкоштовні ліміти або кілька центів: весь прогін коштує менше $0.10)

## Запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # вставте OPENROUTER_API_KEY
python main.py
```

`python main.py` проганяє усі комбінації модель × версія промпту × семплінг по 100 текстах (llama близько 40 хвилин, MamayLM близько 50, провайдерська кілька; готові файли в `results/` пропускаються), зберігає виходи в `results/`, а в кінці друкує таблицю метрик і пише `results/summary.md`.

- Вже наявні файли в `results/` пропускаються (кеш). `python main.py --force` перезапускає все.
- `python main.py local`, `python main.py mamay` або `python main.py provider` запускає лише одну модель (ключі з `config.toml`).
- Без ключа OpenRouter провайдерська модель пропускається, локальна працює.
- `python evaluate.py` перераховує метрики з уже збережених результатів.

## Структура

| Шлях | Що це |
|---|---|
| `schema.py` | Pydantic-схема `Report` (7 полів, 2 enum-списки вкладених об'єктів) |
| `llm.py` | Спільний інтерфейс до будь-якого OpenAI-сумісного API, structured output, валідація, одна спроба виправлення |
| `config.toml` | Моделі, ціни, конфігурації семплінгу (temperature, top_p), версії промптів, timeout, retries |
| `main.py` | Запуск матриці експериментів, логування |
| `evaluate.py` | Метрики на golden set |
| `prompts/` | `v1.md`, `v2.md`, `CHANGELOG.md` |
| `data/texts.json` | 100 «брудних» синтетичних текстів про вигаданого учня (без персональних даних) |
| `data/golden.json` | 30 розмічених вручну текстів (id 1-30) |
| `test_repair.py` | Офлайн-перевірка валідації та виправлення (`python test_repair.py`) |
| `results/` | Один `.jsonl` на комбінацію + `summary.md` |
| `REPORT.md` | Звіт-порівняння |

## Як це працює

- Structured output: `response_format` з JSON Schema, `strict: true`.
- Timeout 60 с і 2 автоматичні retry на мережеві помилки (`config.toml`).
- Кожну відповідь валідуємо за `Report`. Невалідна: одна спроба виправлення (помилка валідації йде назад у модель), далі статус `failed`.
- Кожен рядок результату містить модель, версію промпту, параметри семплінгу, статус, токени, latency і вартість.

## Метрики

Точність по полях рахується на golden set. `failed` відповідь вважається помилкою по всіх полях.

- `date`, `weekday`, `engagement`: точний збіг.
- `activities`: Jaccard за множиною пар (subject, kind).
- `difficulties`: Jaccard за множиною категорій.
- `successes_count`: збіг кількості пунктів у `successes`.
- Також: % валідних відповідей (і з першої спроби), latency p50/p95, вартість на 1000 документів.

Вільнотекстові поля (`description`, `situation`) не оцінюються автоматично.
