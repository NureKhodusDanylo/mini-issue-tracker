# LR4 evaluation: `mock-agent-rules-v2`

Date: 2026-12-15 02:14 UTC. Data: `triage-test.jsonl` (20 issues). Provider: mock, model: MockLLM (синтетично), mode: agent, rules: rules-v2, cards: C-ACCOUNT, C-BACKEND, C-FRONTEND, C-OTHER.

| Metric | Value |
|---|---|
| Category accuracy | 20/20 = 100% |
| Priority accuracy | 20/20 = 100% |
| Both labels | 20/20 = 100% |
| Macro-F1 (categories) | 1.000 |
| Card search Hit@2 | 20/20 = 100% |
| Valid provider answers | 17/20 = 85% (синтетично: відповіді й збої задані сценарієм MockLLM) |
| Fallback share | 3/20 = 15% |
| Latency, ms | median 0.0, max 0, n = 20 |
| Provider calls | 20 |

## Per issue

| ID | Expected | Got | Cards (selected) | Source | error_code |
|---|---|---|---|---|---|
| TRI-01 | frontend/high | frontend/high | C-FRONTEND | mock | None |
| TRI-02 | frontend/medium | frontend/medium | C-FRONTEND | mock | None |
| TRI-03 | frontend/low | frontend/low | C-FRONTEND | mock | None |
| TRI-04 | frontend/medium | frontend/medium | C-FRONTEND | mock | None |
| TRI-05 | frontend/low | frontend/low | C-FRONTEND | rule_based | invalid_output |
| TRI-06 | backend/high | backend/high | C-BACKEND | mock | None |
| TRI-07 | backend/high | backend/high | C-BACKEND | mock | None |
| TRI-08 | backend/medium | backend/medium | C-BACKEND | mock | None |
| TRI-09 | backend/medium | backend/medium | C-BACKEND | mock | None |
| TRI-10 | backend/low | backend/low | C-BACKEND | rule_based | timeout |
| TRI-11 | account/high | account/high | C-ACCOUNT | mock | None |
| TRI-12 | account/medium | account/medium | C-ACCOUNT | mock | None |
| TRI-13 | account/high | account/high | C-ACCOUNT | mock | None |
| TRI-14 | account/medium | account/medium | C-ACCOUNT | mock | None |
| TRI-15 | account/low | account/low | C-ACCOUNT | mock | None |
| TRI-16 | other/low | other/low | C-OTHER | mock | None |
| TRI-17 | other/low | other/low | C-OTHER | mock | None |
| TRI-18 | other/medium | other/medium | C-OTHER | rule_based | invalid_output |
| TRI-19 | other/high | other/high | C-OTHER | mock | None |
| TRI-20 | other/low | other/low | C-OTHER | mock | None |

## Summaries for manual review

| ID | Source | Summary |
|---|---|---|
| TRI-03 | mock | Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють. |
| TRI-07 | mock | Після успішного збереження записи зникають з бази. Підтверджено втрату даних. |
| TRI-13 | mock | Після входу користувач бачить чужі приватні заявки. Порушення розмежування доступу підтверджено. |
| TRI-18 | rule_based | Система іноді поводиться некоректно. Компонент, дії та наслідки не уточнено. |
| TRI-19 | mock | Підтверджено повну недоступність продукту всім користувачам без обхідного шляху. Технічна причина невідома. |
