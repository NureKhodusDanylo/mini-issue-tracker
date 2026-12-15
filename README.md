# Mini Issue Tracker

Навчальний наскрізний проєкт дисципліни «Штучний інтелект у програмній інженерії» (ХНУРЕ), ЛР1–ЛР4.
Невеликий локальний REST-сервіс для обліку заявок (issues): створення, перегляд і фільтрація, часткове редагування,
керування статусом, призначення виконавця, коментарі. У ЛР4 додається AI-рекомендація категорії та пріоритету.

Рекомендований стек: Python, FastAPI, SQLite, pytest. Графічного інтерфейсу немає: демонстрація через REST API і сторінку документації API.

## Стан проєкту

| ЛР | Тема | Стан | Версія |
|---|---|---|---|
| ЛР1 | Вимоги та проєктування з AI-асистентом | специфікація | tag `lab01-spec` |
| ЛР2 | Реалізація з AI-асистентом | FR-01…FR-07, тести T01–T14, Skill v1 | tag `lab02-implemented` |
| ЛР3 | Тестування з AI-асистентом | T1 (113 тестів), матриця M1–M3 (MS 67% → 100%), фікси M1/M3 | tag `lab03-verified` |
| ЛР4 | ПЗ з AI-компонентом | — | — |

## Запуск (ЛР2)

Python 3.11 (перевірено на 3.11.9), Windows / Linux / macOS. Мережа потрібна лише для встановлення пакетів.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

Документація API: http://127.0.0.1:8000/docs. Робоча БД — `data/app.db` (створюється автоматично, не в Git);
інший шлях: змінна середовища `MIT_DB_PATH`.

Перевірки (з кореня репозиторію):

```bash
python -m pytest -q
python -m ruff check app tests --select E4,E7,E9,F,I
python -m bandit -q -r app
```

Тести створюють окрему тимчасову БД (`tmp_path`) і ніколи не торкаються `data/app.db`.

### Структура коду

| Файл | Відповідальність |
|---|---|
| `app/main.py` | `create_app(db_path)`, `/health` |
| `app/routes.py` | HTTP-маршрути, перетворення винятків на 404 / 409 / 422 |
| `app/schemas.py` | Схеми входу/виходу: типи, межі, trim, заборона зайвих полів |
| `app/services.py` | Бізнес-правила: порядок 404 → 422 → 409, переходи статусів, PATCH, коментарі |
| `app/filters.py` | Предикати фільтрів `matches_status`, `matches_priority` (мікроексперимент ЛР2) |
| `app/database.py` | SQLite: схема, FK, транзакції, два тестові користувачі |

### Skill для AI-агента

`.agents/skills/tracker-slice/` — Skill реалізації одного зрізу (SKILL.md + `references/slices.md`).
Копія для Claude Code — `.claude/skills/tracker-slice/`; при зміні Skill оновлюються обидві теки.

## Документація (ЛР1)

| Файл | Зміст |
|---|---|
| [docs/requirements.md](docs/requirements.md) | **Єдине джерело істини**: FR, user stories і критерії приймання, NFR, журнал уточнень, контракт даних, матриця станів, правила PATCH, каталог результатів |
| [docs/architecture.md](docs/architecture.md) | Компоненти та відповідальності, модель сутностей, ADR-01, ADR-02 |
| [docs/api-contract.md](docs/api-contract.md) | 9 маршрутів REST API з полями, кодами та прикладами |
| [docs/traceability.csv](docs/traceability.csv) | FR → US/AC → компонент/API → майбутній тест |
| [docs/ai-log.md](docs/ai-log.md) | Журнал взаємодій з AI-асистентами |
| [docs/lab-01.md](docs/lab-01.md) | Короткий звіт ЛР1 |
| [docs/team-plan-lab01.md](docs/team-plan-lab01.md) | План робіт кожного учасника, рев’ю, підготовка до захисту |
| [docs/lab-02.md](docs/lab-02.md) | Звіт ЛР2 |
| [docs/team-plan-lab03.md](docs/team-plan-lab03.md) | ЛР3: завдання кожного учасника, рев’ю, захист |
| [docs/lab-03.md](docs/lab-03.md), [reports/lr3/](reports/lr3/) | Звіт ЛР3, логи, матриця, звіти покриття й Bandit |
| [docs/experiment-lr2.md](docs/experiment-lr2.md), [docs/experiment-lr2.csv](docs/experiment-lr2.csv) | Мікроексперимент «з AI / без AI» |

## Команда

| Учасник | GitHub |
|---|---|
| Кузнецов Герман | NureKuznetsovHerman |
| Ходус Данило | NureKhodusDanylo |
| Салтикова Юлія | NureSaltykovaYuliia |
| Вдовенко Олег | NureVdovenkoOleh |
| Бєлікова Марина | NureBielikovaMaryna |

Застосунок працює лише локально із синтетичними даними і не призначений для публічного розміщення.
