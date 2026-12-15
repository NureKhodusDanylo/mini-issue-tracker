# ЛР3. Тестування та виправлення дефектів з AI-асистентом

Команда: Кузнецов Герман, Ходус Данило, Салтикова Юлія, Вдовенко Олег, Бєлікова Марина.
Репозиторій: https://github.com/NureKhodusDanylo/mini-issue-tracker
Базовий реліз: `R0 = lab02-implemented` (`e45473f`).
Зафіксований набір тестів: `T0 = lab02-implemented` (`e45473f`, 86 тестів), `T1 = 2993558` (113 тестів = 86 T0 + 22 AI після рев’ю оракулів + 5 власних тестів команди без AI).
Фінальна відмітка: tag `lab03-verified`.

## 1. Метрики T0 та T1 на базовому релізі R0

| Показник | T0 (`lab02-implemented`) | T1 (`2993558`) | Джерело |
|---|---|---|---|
| Кількість тестових випадків | 86 | 113 (+22 AI, +5 власних) | `reports/lr3/pytest-t0-r0.log`, `reports/lr3/coverage-t1.log` |
| Проходження на R0 | 86/86 (100%) | 113/113 (100%) | `reports/lr3/matrix.md` |
| Покриття рядків (`app/`) | 261/261 (100.0%) | 261/261 (100.0%) | `reports/lr3/coverage-t0.json`, `reports/lr3/coverage-t1.json` |
| Покриття гілок (`app/`) | 40/40 (100.0%) | 40/40 (100.0%) | `reports/lr3/coverage-t0.json`, `reports/lr3/coverage-t1.json` |
| Mutation Score (M1–M3) | **2/3 (67%)** | **3/3 (100%)** | `reports/lr3/matrix.md` |
| Час прогону на R0 | 8.3 с | 11.3 с | `reports/lr3/matrix.md` |
| Bandit (`app/`) | 0 issues | 0 issues | `reports/lr3/bandit-r0.json` |

Ключове спостереження: на R0 набір T0 вже мав **100% покриття рядків і гілок**, але пропустив мутацію M2 (`MS = 67%`), бо не перевіряв комбінацію «валідне поле + невідомий `assignee_id`» із повторним `GET`. Після додавання тестів AI та власних сценаріїв команди `MS` зріс до **100% (3/3)** без зміни коду R0.

## 2. Власні сценарії команди (без AI)

Файл: `tests/test_lr3_team.py` (5 окремих комітів від кожного учасника до запуску матриці мутацій):

| Учасник | Тест | Правило | Коміт |
|---|---|---|---|
| Кузнецов Герман | `test_team_kuznetsov_list_order_preserved_after_patch` | AC-02-02, D-06 | `c4112d4` |
| Салтикова Юлія | `test_team_saltykova_patch_atomic_with_bad_assignee` | AC-03-02, §7 | `170e053` |
| Вдовенко Олег | `test_team_vdovenko_created_at_immutable` | §5.2 | `c796fe5` |
| Бєлікова Марина | `test_team_bielikova_assignee_survives_restart` | AC-07-01, AC-05-01 | `afbd5d6` |
| Ходус Данило | `test_team_khodus_comment_apostrophe_roundtrip` | AC-06-01, NFR-04 | `2993558` |

## 3. Матриця виявлення T0 / T1 × M1–M3

Повні логи й JUnit XML — `reports/lr3/run-*.log`, `reports/lr3/run-*.xml`, зведена таблиця — `reports/lr3/matrix.md`.

| Мутація | Гілка (коміт) | Виявлено T0? | Виявлено T1? | Що впало в T1 |
|---|---|---|---|---|
| **M1** (повторне відкриття CLOSED) | `lr3/m1-reopen` (`296a899`) | так (2/86) | так (3/113) | `test_t09_t10_full_state_matrix[path6-OPEN-409]`, `test_t10_closed_cannot_reopen`, `test_ai03_rejected_requests_do_not_change_data[...]` |
| **M2** (частковий запис при відхиленому PATCH) | `lr3/m2-partial-patch` (`a13ae86`) | **ні (0/86)** | **так (2/113)** | `test_ai01_patch_atomic_priority_with_unknown_assignee`, `test_team_saltykova_patch_atomic_with_bad_assignee` |
| **M3** (назва з апострофом у SQL) | `lr3/m3-sql-title` (`f919854`) | так (1/86) | так (2/113) | `test_patch_title_with_apostrophe_is_stored_as_is`, `test_ai07_title_is_stored_exactly[O'Brien]` |
| **Mutation Score** | — | **2/3 (67%)** | **3/3 (100%)** | — |

## 4. Картки дефектів (M1, M2, M3)

### Картка M1 — повторне відкриття закритої заявки (`CLOSED → OPEN`)
- **Гілка дефекту:** `lr3/m1-reopen` (`296a899`). **Контрольний запит:** `reports/lr3/control-m1.txt` — `PATCH /issues/{id}/status` з `{"status": "OPEN"}` для CLOSED повертає `200`, повторний `GET` показує `status = "OPEN"` (за контрактом `requirements.md` §6: `409`, статус залишається `CLOSED`).
- **Причина:** у `app/services.py` в `ALLOWED_TRANSITIONS` додано заборонену пару `("CLOSED", "OPEN")`.
- **Виправлення (Skill `tracker-slice` v1, зріз B):** гілка `lr3/fix-m1` (`1e7942c`) — видалено зайвий рядок `("CLOSED", "OPEN")` у `app/services.py`, тести й очікування не змінювались.
- **Доказ «падає → виправлення → проходить»:** до патча `reports/lr3/m1-before-fix.log` (`2 failed, 8 passed`: T10 падає `assert 200 == 409`), після патча `reports/lr3/m1-after-fix.log` (`10 passed`), повний `pytest -q` — `86 passed`, Ruff і Bandit — 0.
- **Перевірка колегою (Кузнецов Герман):** diff `lr3/m1-reopen..lr3/fix-m1` змінює лише 1 рядок в `app/services.py`, T10 повертає `409` і зберігає `CLOSED`.

### Картка M2 — частковий запис при відхиленому PATCH (`422`)
- **Гілка дефекту:** `lr3/m2-partial-patch` (`a13ae86`). **Контрольний запит:** `reports/lr3/control-m2.txt`:
  - до PATCH: `priority = "medium"`, `assignee_id = 1`;
  - `PATCH /issues/{id}` з `{"priority": "high", "assignee_id": 3}` → HTTP `422`;
  - після повторного `GET /issues/{id}`: `priority = "high"` (частковий запис!), `assignee_id = 1`.
- **Причина:** у `app/schemas.py` перевірку діапазону `assignee_id` прибрано зі схеми, а в `app/services.py` решту полів записано й зафіксовано `conn.commit()` до перевірки `assignee_id` — порушено атомарність (`requirements.md` §7, AC-03-02).
- **Чому важливий повторний GET:** HTTP-код `422` сам по собі не виявляє дефект — часткове збереження видно лише при порівнянні обох полів до PATCH і після повторного `GET`.
- **Виявлення:** T0 пропустив M2; T1 виявив двома тестами (`test_ai01_patch_atomic_priority_with_unknown_assignee` і власний тест Салтикової `test_team_saltykova_patch_atomic_with_bad_assignee`).
- **Перевірка колегою (Салтикова Юлія):** підтверджено обидва поля до/після GET, код 422 і пояснення атомарності за §7.

### Картка M3 — формування SQL-запиту рядком із `title` (апостроф і B608)
- **Гілка дефекту:** `lr3/m3-sql-title` (`f919854`). **Контрольний запит:** `reports/lr3/control-m3.txt` — `POST /issues` з `"title": "O'Brien"` повертає `500` (`sqlite3.OperationalError: near "Brien": syntax error`), тоді як R0 повертає `201` і точну назву.
- **Причина:** у `app/services.py` (`create_issue`) значення `issue.title` підставлялось у текст SQL через f-рядок `VALUES ('{issue.title}', ?, ?, ?)`.
- **Сканер до виправлення:** `reports/lr3/bandit-m3.json` — **1 знахідка: `B608` (MEDIUM)** у `app/services.py:84`.
- **Виправлення:** гілка `lr3/fix-m3` (`556c44f`) — `issue.title` передається параметром драйвера `?` у сталому параметризованому `INSERT`.
- **Доказ «падає → виправлення → проходить»:** до патча `reports/lr3/m3-before-fix.log` (`1 failed`: `test_patch_title_with_apostrophe_is_stored_as_is`), після патча `reports/lr3/m3-after-fix.log` (`1 passed`), повний `pytest -q` — `86 passed`, `reports/lr3/bandit-m3-fixed.json` — **0 issues**.
- **Перевірка колегою (Вдовенко Олег):** перевірено diff `lr3/m3-sql-title..lr3/fix-m3` (`title` передається через `?`) і обидва JSON-звіти Bandit (B608 до → 0 після).

## 5. Реєстр висновків і рев’ю оракулів (T_AI)

- Первинну чернетку AI збережено до запуску в `reports/lr3/t-ai-draft.txt`, прогін на R0 — `reports/lr3/pytest-t-ai-draft-r0.log`.
- Після ручного рев’ю оракулів за `docs/requirements.md` та `docs/api-contract.md` у `tests/test_lr3_ai.py` зафіксовано 22 тестові випадки (`388b120`): перевірено, що кожен `assert` спирається на контракт ЛР1, а не на внутрішні деталі реалізації, і перевіряє збережений стан через повторний `GET`.
- Розподіл доказів у M3: тест з апострофом доводить точне збереження конкретних даних; огляд коду — передачу через параметр драйвера `?`; Bandit — відсутність шаблону конкатенації SQL (`B608`).

## 6. Внесок учасників та перехресні перевірки

| Учасник | Власний тест (без AI) | Перевірена картка / зона | Результат перевірки |
|---|---|---|---|
| Кузнецов Герман | `test_team_kuznetsov_list_order_preserved_after_patch` (`c4112d4`) | Картка M1 (`lr3/fix-m1`, `1e7942c`) | Diff — лише 1 рядок в `app/services.py`, T10 → 409 і CLOSED, тести не змінювались |
| Салтикова Юлія | `test_team_saltykova_patch_atomic_with_bad_assignee` (`170e053`) | Картка M2 (`lr3/m2-partial-patch`, `a13ae86`) | Обидва поля до/після GET зафіксовано, 422 + частковий запис підтверджено |
| Вдовенко Олег | `test_team_vdovenko_created_at_immutable` (`c796fe5`) | Картка M3 (`lr3/fix-m3`, `556c44f`) | Параметр `?` у `app/services.py`, `bandit-m3.json` (B608) → `bandit-m3-fixed.json` (0) |
| Бєлікова Марина | `test_team_bielikova_assignee_survives_restart` (`afbd5d6`) | Метрики T0/T1 | Звірено з `coverage-t0/t1.json` (261/261, 40/40) і `matrix.md` (MS 67% → 100%) |
| Ходус Данило | `test_team_khodus_comment_apostrophe_roundtrip` (`2993558`) | Інтеграція, прогони, виправлення M1 і M3, звіт | Матриця `27c7f99`, фікси `1e7942c`, `556c44f`, `lab-03.md`, тег `lab03-verified` |

## 7. Висновки

1. **100% покриття рядків і гілок не гарантує виявлення дефектів:** T0 мав 100% покриття на R0, але пропустив M2 (частковий запис при 422), бо не перевіряв стан даних після відхиленого PATCH із невалідним `assignee_id`.
2. **Контрактні тести + власні сценарії підняли MS з 67% до 100%:** як AI-тест (`test_ai01`), так і власний тест команди (`test_team_saltykova`) незалежно виявили M2.
3. **Поєднання тестів, огляду коду та статичного аналізу (Bandit)** дає повний доказ виправлення: кожен інструмент перевіряє свій клас ризиків (поведінка, шлях даних, небезпечний шаблон SQL).
