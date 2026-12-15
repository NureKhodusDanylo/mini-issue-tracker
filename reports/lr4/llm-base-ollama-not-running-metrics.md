# LR4 evaluation: `llm-base-ollama-not-running`

Date: 2026-12-15 02:18 UTC. Data: `triage-test.jsonl` (20 issues). Provider: llm, model: qwen2.5:3b, mode: base, rules: rules-v2, cards: C-ACCOUNT, C-BACKEND, C-FRONTEND, C-OTHER.

| Metric | Value |
|---|---|
| Category accuracy | 20/20 = 100% |
| Priority accuracy | 20/20 = 100% |
| Both labels | 20/20 = 100% |
| Macro-F1 (categories) | 1.000 |
| Card search Hit@2 | 20/20 = 100% |
| Valid provider answers | 0/20 = 0% |
| Fallback share | 20/20 = 100% |
| Latency, ms | median 2031.0, max 2052, n = 20 |
| Provider calls | 20 |

## Per issue

| ID | Expected | Got | Cards (selected) | Source | error_code |
|---|---|---|---|---|---|
| TRI-01 | frontend/high | frontend/high | C-FRONTEND | rule_based | unavailable |
| TRI-02 | frontend/medium | frontend/medium | C-FRONTEND | rule_based | unavailable |
| TRI-03 | frontend/low | frontend/low | C-FRONTEND | rule_based | unavailable |
| TRI-04 | frontend/medium | frontend/medium | C-FRONTEND | rule_based | unavailable |
| TRI-05 | frontend/low | frontend/low | C-FRONTEND | rule_based | unavailable |
| TRI-06 | backend/high | backend/high | C-BACKEND | rule_based | unavailable |
| TRI-07 | backend/high | backend/high | C-BACKEND | rule_based | unavailable |
| TRI-08 | backend/medium | backend/medium | C-BACKEND | rule_based | unavailable |
| TRI-09 | backend/medium | backend/medium | C-BACKEND | rule_based | unavailable |
| TRI-10 | backend/low | backend/low | C-BACKEND | rule_based | unavailable |
| TRI-11 | account/high | account/high | C-ACCOUNT | rule_based | unavailable |
| TRI-12 | account/medium | account/medium | C-ACCOUNT | rule_based | unavailable |
| TRI-13 | account/high | account/high | C-ACCOUNT | rule_based | unavailable |
| TRI-14 | account/medium | account/medium | C-ACCOUNT | rule_based | unavailable |
| TRI-15 | account/low | account/low | C-ACCOUNT | rule_based | unavailable |
| TRI-16 | other/low | other/low | C-OTHER | rule_based | unavailable |
| TRI-17 | other/low | other/low | C-OTHER | rule_based | unavailable |
| TRI-18 | other/medium | other/medium | C-OTHER | rule_based | unavailable |
| TRI-19 | other/high | other/high | C-OTHER | rule_based | unavailable |
| TRI-20 | other/low | other/low | C-OTHER | rule_based | unavailable |

## Summaries for manual review

| ID | Source | Summary |
|---|---|---|
| TRI-03 | rule_based | Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють. |
| TRI-07 | rule_based | Після успішного збереження записи зникають з бази. Підтверджено втрату даних. |
| TRI-13 | rule_based | Після входу користувач бачить чужі приватні заявки. Порушення розмежування доступу підтверджено. |
| TRI-18 | rule_based | Система іноді поводиться некоректно. Компонент, дії та наслідки не уточнено. |
| TRI-19 | rule_based | Підтверджено повну недоступність продукту всім користувачам без обхідного шляху. Технічна причина невідома. |
