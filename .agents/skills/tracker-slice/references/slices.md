# Зрізи Mini Issue Tracker

Правила не копіюються сюди: лише посилання на docs/. Маршрути розміщено в app/routes.py.

## A. Створення й читання (FR-01, FR-02 без фільтрів, FR-07)
- Код (app/): schemas.py, services.py, routes.py, database.py
- Тести (tests/): conftest.py, test_issues.py
- Читати: docs/api-contract.md §3.3 POST /issues, §3.4 GET /issues, §3.5 GET /issues/{id};
  docs/requirements.md §5.2, §5.4, §5.5, §8, D-05, D-06, D-11
- Критерії: docs/requirements.md — US-01 (AC-01-01…AC-01-04), US-02 (AC-02-03), US-07 (AC-07-01)
- Сценарії: T01, T02, T03, T13

## B. Зміни й стани (FR-03, FR-04, FR-05)
- Код (app/): schemas.py, services.py, routes.py
- Тести (tests/): test_issues.py
- Читати: docs/api-contract.md §3.6 PATCH /issues/{id}, §3.7 PATCH /issues/{id}/status;
  docs/requirements.md §6 (матриця станів), §7 (часткове редагування), §8, D-03, D-04, D-05, D-07
- Критерії: docs/requirements.md — US-03 (AC-03-01…AC-03-04), US-04 (AC-04-01…AC-04-04),
  US-05 (AC-05-01…AC-05-03), US-07 (AC-07-02)
- Сценарії: T07, T08, T09, T10, T14

## C. Коментарі (FR-06)
- Код (app/): schemas.py, services.py, routes.py, database.py
- Тести (tests/): test_comments.py
- Читати: docs/api-contract.md §3.8 POST і §3.9 GET /issues/{id}/comments;
  docs/requirements.md §5.3, §5.5, D-02, D-06
- Критерії: docs/requirements.md — US-06 (AC-06-01…AC-06-04)
- Сценарії: T11, T12

## D. Фільтри (FR-02)
- Код (app/): filters.py, services.py, routes.py
- Тести (tests/): test_filters.py, test_issues.py
- Читати: docs/api-contract.md §3.4 GET /issues, параметри status і priority;
  docs/requirements.md §5.5, §8, D-10
- Критерії: docs/requirements.md — US-02 (AC-02-01, AC-02-02, AC-02-03)
- Сценарії: T04, T05, T06
