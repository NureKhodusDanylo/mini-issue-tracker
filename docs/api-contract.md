# Mini Issue Tracker — API-контракт

Базова адреса (локально): `http://127.0.0.1:8000`. Формат: JSON, UTF-8. Автентифікації немає.
Документація API в ЛР2: `/docs` (Swagger UI).

Назви полів, допустимі значення і правила — [requirements.md](requirements.md) §5. Правила часткового оновлення — §7,
матриця переходів — §6, каталог результатів і порядок перевірок 404 → 422 → 409 — §8 і D-04. Тут вони не повторюються.

## 1. Огляд маршрутів

| # | Метод і шлях | Призначення | Успіх | Помилки | FR |
|---|---|---|---|---|---|
| 1 | `GET /health` | Технічна перевірка запуску | 200 | — | NFR-01 |
| 2 | `GET /users` | Два тестові користувачі | 200 | — | FR-05, FR-06 |
| 3 | `POST /issues` | Створити заявку | 201 | 422 | FR-01 |
| 4 | `GET /issues` | Список, фільтри `status`, `priority` (AND) | 200 | 422 | FR-02 |
| 5 | `GET /issues/{id}` | Одна заявка | 200 | 404, 422 | FR-02 |
| 6 | `PATCH /issues/{id}` | Часткова зміна `title`, `description`, `priority`, `assignee_id` | 200 | 404, 422, 409 | FR-03, FR-05 |
| 7 | `PATCH /issues/{id}/status` | Окрема операція зміни статусу | 200 | 404, 422, 409 | FR-04 |
| 8 | `POST /issues/{id}/comments` | Додати коментар | 201 | 404, 422 | FR-06 |
| 9 | `GET /issues/{id}/comments` | Коментарі заявки | 200 | 404, 422 | FR-06 |
| 10 | `POST /issues/{id}/triage` | Рекомендація категорії, пріоритету й підсумку (ЛР4) | 200 | 404, 422 | FR-08 |

`422` у маршрутах з `{id}` також означає, що `id` не є цілим числом. Неіснуючий цілий `id` (зокрема 0 або від’ємний) — 404.

## 2. Спільні формати

**Issue** (відповідь):
```json
{
  "id": 1,
  "title": "Login fails",
  "description": "500 after submit",
  "status": "OPEN",
  "priority": "medium",
  "assignee_id": null,
  "created_at": "2026-12-08T10:15:30Z"
}
```

**Comment** (відповідь):
```json
{ "id": 1, "issue_id": 1, "author_id": 1, "text": "Reproduced on v1.2", "created_at": "2026-12-08T10:20:00Z" }
```

**Помилка** — однаковий формат для 404, 409, 422 (`errors` є лише для 422):
```json
{
  "detail": "Validation failed",
  "errors": [ { "field": "title", "message": "length must be 3..120 after trimming" } ]
}
```

## 3. Маршрути

### 3.1 `GET /health`
- Вхід: немає. Відповідь 200: `{"status": "ok"}`.

### 3.2 `GET /users`
- Вхід: немає. Відповідь 200:
```json
[ { "id": 1, "name": "Agent A" }, { "id": 2, "name": "Agent B" } ]
```

### 3.3 `POST /issues`
- Body: `title` (string, обов’язкове), `description` (string, необов’язкове, default `""`), `priority` (enum, default `medium`). Інші поля, зокрема `id`, `status`, `created_at`, `assignee_id` (D-11), — 422.
- 201: створений Issue (`status = "OPEN"`, `assignee_id = null`, `id` і `created_at` встановлює сервер).
- 422: порушення правил §5.2 або зайве поле.

Приклад:
```http
POST /issues
{"title": "  Login fails  ", "description": "500 after submit", "priority": "high"}
```
```http
201 Created
{"id": 1, "title": "Login fails", "description": "500 after submit", "status": "OPEN",
 "priority": "high", "assignee_id": null, "created_at": "2026-12-08T10:15:30Z"}
```
Приклад помилки:
```http
POST /issues
{"title": "ab", "status": "CLOSED"}
```
```http
422 Unprocessable Content
{"detail": "Validation failed", "errors": [
  {"field": "title", "message": "length must be 3..120 after trimming"},
  {"field": "status", "message": "field is not allowed"}]}
```

### 3.4 `GET /issues`
- Query: `status` (необов’язковий, enum), `priority` (необов’язковий, enum). Разом — логічне AND.
- 200: масив Issue в порядку створення; без збігів — `[]`.
- 422: невідоме значення фільтра (D-10), напр. `?priority=HIGH`.

Приклад: `GET /issues?status=OPEN&priority=high` → `200 [ {"id": 1, "status": "OPEN", "priority": "high", ...} ]`.
Приклад без збігів: `GET /issues?status=CLOSED` → `200 []`.

### 3.5 `GET /issues/{id}`
- Path: `id` (integer). 200: Issue. 404: заявки немає. 422: `id` не є цілим числом.

Приклад: `GET /issues/999` → `404 {"detail": "Issue 999 not found"}`.

### 3.6 `PATCH /issues/{id}`
- Path: `id`. Body: непорожня підмножина `title`, `description`, `priority`, `assignee_id`. Семантика — requirements §7.
- 200: оновлений Issue.
- 404: заявки немає. 422: `{}`, `null` у недопустимому полі, невідоме поле, порушення меж — **жодна** зміна не зберігається. 409: заявка CLOSED.

Приклад (зняти виконавця і підвищити пріоритет):
```http
PATCH /issues/1
{"assignee_id": null, "priority": "high"}
```
```http
200 OK
{"id": 1, "title": "Login fails", "description": "500 after submit", "status": "OPEN",
 "priority": "high", "assignee_id": null, "created_at": "2026-12-08T10:15:30Z"}
```
Приклад помилки (атомарність):
```http
PATCH /issues/1
{"title": "Valid new title", "priority": "urgent"}
```
```http
422 Unprocessable Content
{"detail": "Validation failed", "errors": [{"field": "priority", "message": "must be one of: low, medium, high"}]}
```
`title` заявки 1 залишився `"Login fails"`.

Приклад помилки (закрита заявка, D-07):
```http
PATCH /issues/2               (заявка 2 має статус CLOSED)
{"title": "Another title"}
```
```http
409 Conflict
{"detail": "Closed issue cannot be edited"}
```

### 3.7 `PATCH /issues/{id}/status`
- Path: `id`. Body: `{"status": "OPEN" | "IN_PROGRESS" | "CLOSED"}`, інші поля — 422.
- 200: Issue з новим статусом; для повторного встановлення поточного статусу — Issue без змін.
- 404: заявки немає. 422: `status` відсутній, `null`, поза переліком або передано зайве поле (D-05). 409: перехід заборонений матрицею §6.

Приклад:
```http
PATCH /issues/1/status
{"status": "IN_PROGRESS"}
```
```http
200 OK
{"id": 1, "status": "IN_PROGRESS", ...}
```
Приклад помилки:
```http
PATCH /issues/2/status        (заявка 2 має статус CLOSED)
{"status": "OPEN"}
```
```http
409 Conflict
{"detail": "Transition CLOSED -> OPEN is not allowed"}
```

### 3.8 `POST /issues/{id}/comments`
- Path: `id`. Body: `author_id` (1 | 2, обов’язкове), `text` (string, обов’язкове, 1–1000 після trim). Інші поля — 422.
- 201: створений Comment. Дозволено і для заявки в стані CLOSED.
- 404: заявки немає. 422: порожній / задовгий текст, невідомий автор, зайве поле.

Приклад:
```http
POST /issues/1/comments
{"author_id": 2, "text": "Reproduced on v1.2"}
```
```http
201 Created
{"id": 1, "issue_id": 1, "author_id": 2, "text": "Reproduced on v1.2", "created_at": "2026-12-08T10:20:00Z"}
```
Приклади помилок:
```http
POST /issues/1/comments
{"author_id": 3, "text": "   "}
```
```http
422 Unprocessable Content
{"detail": "Validation failed", "errors": [
  {"field": "author_id", "message": "must be 1 or 2"},
  {"field": "text", "message": "must not be empty"}]}
```
```http
POST /issues/999/comments
{"author_id": 1, "text": "Hello"}
```
```http
404 Not Found
{"detail": "Issue 999 not found"}
```

### 3.9 `GET /issues/{id}/comments`
- Path: `id` (integer). 200: масив Comment у порядку створення (може бути `[]`). 404: заявки немає. 422: `id` не є цілим числом.

Приклад: `GET /issues/1/comments` → `200 [ {"id": 1, "issue_id": 1, "author_id": 2, "text": "Reproduced on v1.2", ...} ]`.

### 3.10 `POST /issues/{id}/triage` (FR-08, ЛР4)
- Path: `id` (integer). Тіла немає. Заявка й коментарі не змінюються (AC-08-01).
- Порядок: пошук заявки → 404 до будь-якого виклику провайдера; для наявної заявки — завжди 200.
- 200:
```json
{
  "issue_id": 3,
  "suggestion": {"category": "frontend", "priority": "low",
                 "summary": "Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють."},
  "source": "rule_based",
  "fallback_used": true,
  "error_code": "disabled",
  "needs_review": true,
  "retrieved_card_ids": [],
  "latency_ms": 2
}
```
| Поле | Значення |
|---|---|
| `suggestion.category` | `frontend` \| `backend` \| `account` \| `other` |
| `suggestion.priority` | `low` \| `medium` \| `high` |
| `suggestion.summary` | 1–160 символів після trim, українською |
| `source` | `llm` \| `mock` \| `rule_based` — джерело фінальної поради |
| `fallback_used`, `error_code` | успіх: `false`, `null`; резервна порада: `true` і `timeout` \| `invalid_output` \| `unavailable` \| `disabled` |
| `needs_review` | завжди `true` |
| `retrieved_card_ids` | ID карток, тексти яких передано провайдеру; інакше `[]` |
| `latency_ms` | час обробки, ціле ≥ 0 |
- 404: `{"detail": "Issue 999 not found"}`. 422: `id` не є цілим числом.

## 4. Зведена таблиця кодів

| Код | Коли |
|---|---|
| 200 | Успішне читання або зміна, зокрема повторне встановлення поточного статусу і порожній список; рекомендація FR-08 (також резервна) |
| 201 | Створено заявку або коментар |
| 404 | Заявки з таким `id` не існує |
| 409 | Запит коректний за формою, але суперечить стану заявки: заборонений перехід або редагування CLOSED |
| 422 | Запит некоректний за формою або значеннями |

Інших кодів для бізнес-ситуацій контракт не використовує; для кожного випадку помилки — рівно один код.
