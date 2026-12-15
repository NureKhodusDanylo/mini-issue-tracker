"""LR4 agent demo: base vs agent mode on TRI-03 and TRI-13 with a scripted MockLLM (offline).

    python scripts/demo_agent.py            # prints the table and writes reports/lr4/agent-comparison.md
The mock answers are scripted (synthetic); the comparison shows calls, cards and prompt size,
not the quality of a real model.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.triage.providers import MockLLM  # noqa: E402
from app.triage.service import TriageService  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ISSUES = {r["id"]: r for r in map(json.loads, (ROOT / "data" / "triage-test.jsonl").read_text("utf-8").splitlines())}


def suggestion(category, priority, summary):
    return json.dumps({"category": category, "priority": priority, "summary": summary}, ensure_ascii=False)


TRI03_S = suggestion("frontend", "low", "Колір рамки кнопки не відповідає макету; кнопка й інші функції працюють.")
TRI13_S = suggestion("account", "high", "Після входу користувач бачить чужі приватні заявки; порушено розмежування доступу.")
SCRIPTS = {
    ("TRI-03", "base"): [TRI03_S],
    ("TRI-03", "agent"): ['{"action": "finish", "suggestion": ' + TRI03_S + "}"],
    ("TRI-13", "base"): [TRI13_S],
    ("TRI-13", "agent"): ['{"action": "lookup_card", "card_id": "C-ACCOUNT"}',
                          '{"action": "finish", "suggestion": ' + TRI13_S + "}"],
}


def main() -> None:
    lines = [
        "# LR4: base vs agent (MockLLM, синтетично)", "",
        "Command: `python scripts/demo_agent.py`. The mock answers are scripted; the table compares "
        "the control flow (calls, cards, prompt size), not model quality.", "",
        "| Issue | Mode | Actions | Calls | Cards sent (retrieved_card_ids) | Prompt chars (sum) | "
        "Result | Source | error_code |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for issue_id in ("TRI-03", "TRI-13"):
        item = ISSUES[issue_id]
        for mode in ("base", "agent"):
            mock = MockLLM(*SCRIPTS[(issue_id, mode)])
            run = TriageService(provider=mock, mode=mode).run(item["title"], item["description"])
            s = run.suggestion
            lines.append(
                f"| {issue_id} | {mode} | {' → '.join(run.actions) or 'one call'} | {run.provider_calls} | "
                f"{', '.join(run.retrieved_card_ids) or '—'} | {sum(map(len, mock.prompts))} | "
                f"{s['category']}/{s['priority']} | {run.source} | {run.error_code} |"
            )
    text = "\n".join(lines) + "\n"
    (ROOT / "reports" / "lr4" / "agent-comparison.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
