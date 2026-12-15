# LR4: base vs agent (MockLLM, синтетично)

Command: `python scripts/demo_agent.py`. The mock answers are scripted; the table compares the control flow (calls, cards, prompt size), not model quality.

| Issue | Mode | Actions | Calls | Cards sent (retrieved_card_ids) | Prompt chars (sum) | Result | Source | error_code |
|---|---|---|---|---|---|---|---|---|
| TRI-03 | base | one call | 1 | C-FRONTEND | 1203 | frontend/low | mock | None |
| TRI-03 | agent | finish | 1 | — | 1263 | frontend/low | mock | None |
| TRI-13 | base | one call | 1 | C-ACCOUNT | 1281 | account/high | mock | None |
| TRI-13 | agent | lookup_card → finish | 2 | C-ACCOUNT | 2900 | account/high | mock | None |
