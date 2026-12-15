# LR4 evaluation: `disabled-base-rules-v1`

Date: 2026-12-15 02:10 UTC. Data: `triage-test.jsonl` (20 issues). Provider: disabled, model: N/A, mode: base, rules: rules-v1, cards: C-ACCOUNT, C-BACKEND, C-FRONTEND, C-OTHER.

| Metric | Value |
|---|---|
| Category accuracy | 20/20 = 100% |
| Priority accuracy | 16/20 = 80% |
| Both labels | 16/20 = 80% |
| Macro-F1 (categories) | 1.000 |
| Card search Hit@2 | 20/20 = 100% |
| Valid provider answers | N/A (0 calls) |
| Fallback share | 20/20 = 100% |
| Latency, ms | median 0.0, max 0, n = 20 |
| Provider calls | 0 |

## Per issue

| ID | Expected | Got | Cards (selected) | Source | error_code |
|---|---|---|---|---|---|
| TRI-01 | frontend/high | frontend/high | C-FRONTEND | rule_based | disabled |
| TRI-02 | frontend/medium | frontend/medium | C-FRONTEND | rule_based | disabled |
| TRI-03 | frontend/low | frontend/low | C-FRONTEND | rule_based | disabled |
| TRI-04 | frontend/medium | frontend/low ✗ | C-FRONTEND | rule_based | disabled |
| TRI-05 | frontend/low | frontend/low | C-FRONTEND | rule_based | disabled |
| TRI-06 | backend/high | backend/high | C-BACKEND | rule_based | disabled |
| TRI-07 | backend/high | backend/high | C-BACKEND | rule_based | disabled |
| TRI-08 | backend/medium | backend/medium | C-BACKEND | rule_based | disabled |
| TRI-09 | backend/medium | backend/medium | C-BACKEND | rule_based | disabled |
| TRI-10 | backend/low | backend/medium ✗ | C-BACKEND | rule_based | disabled |
| TRI-11 | account/high | account/high | C-ACCOUNT | rule_based | disabled |
| TRI-12 | account/medium | account/medium | C-ACCOUNT | rule_based | disabled |
| TRI-13 | account/high | account/high | C-ACCOUNT | rule_based | disabled |
| TRI-14 | account/medium | account/medium | C-ACCOUNT | rule_based | disabled |
| TRI-15 | account/low | account/medium ✗ | C-ACCOUNT | rule_based | disabled |
| TRI-16 | other/low | other/low | C-OTHER | rule_based | disabled |
| TRI-17 | other/low | other/low | C-OTHER | rule_based | disabled |
| TRI-18 | other/medium | other/medium | C-OTHER | rule_based | disabled |
| TRI-19 | other/high | other/high | C-OTHER | rule_based | disabled |
| TRI-20 | other/low | other/medium ✗ | C-OTHER | rule_based | disabled |

## Summaries for manual review

| ID | Source | Summary |
|---|---|---|
| TRI-03 | rule_based | Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють. |
| TRI-07 | rule_based | Після успішного збереження записи зникають з бази. Підтверджено втрату даних. |
| TRI-13 | rule_based | Після входу користувач бачить чужі приватні заявки. Порушення розмежування доступу підтверджено. |
| TRI-18 | rule_based | Система іноді поводиться некоректно. Компонент, дії та наслідки не уточнено. |
| TRI-19 | rule_based | Підтверджено повну недоступність продукту всім користувачам без обхідного шляху. Технічна причина невідома. |
