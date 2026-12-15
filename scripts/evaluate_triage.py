"""LR4: evaluate the triage component on the 20 control issues (data/triage-test.jsonl).

The classifier, the card search and the provider receive only title and description; the expected
labels are used here only for scoring. One result row per issue is written for every run.

    python scripts/evaluate_triage.py                      # provider=disabled (rules + card search)
    python scripts/evaluate_triage.py --provider mock      # SYNTHETIC: scripted MockLLM, checks the pipeline
    python scripts/evaluate_triage.py --provider llm --model qwen2.5:3b   # optional, real model (Ollama)
Outputs reports/lr4/<run_id>.jsonl and reports/lr4/<run_id>-metrics.md.
"""

import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.triage.providers import MockLLM, OllamaProvider  # noqa: E402
from app.triage.rules import CARD_ORDER, RULES_VERSION, RuleBasedClassifier, load_cards  # noqa: E402
from app.triage.schemas import Suggestion  # noqa: E402
from app.triage.service import TriageService  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "lr4"
CALL_LIMIT = 30
SUMMARY_IDS = ("TRI-03", "TRI-07", "TRI-13", "TRI-18", "TRI-19")
# Synthetic mock run: the mock repeats the rules' advice as JSON, except these scripted failures.
MOCK_FAILURES = {
    "TRI-05": "```json\n{}\n```",  # Markdown-wrapped JSON -> invalid_output
    "TRI-10": TimeoutError("synthetic timeout"),  # -> timeout
    "TRI-18": '{"category": "other", "priority": "medium", "summary": "x", "execute": "rm"}',  # extra field
}
CATEGORY_CARD = {"account": "C-ACCOUNT", "backend": "C-BACKEND", "frontend": "C-FRONTEND", "other": "C-OTHER"}


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class CountingProvider:
    """Shared call counter for a real model: stops before the 30th call is exceeded."""

    def __init__(self, inner):
        self.inner, self.source, self.calls = inner, inner.source, 0

    def generate(self, prompt: str) -> str:
        if self.calls >= CALL_LIMIT:
            raise SystemExit(f"call limit {CALL_LIMIT} reached")
        self.calls += 1
        return self.inner.generate(prompt)


def macro_f1(rows: list[dict]) -> float:
    """F1 = 2TP / (2TP + FP + FN) per category; a category with zero denominator gets F1 = 0."""
    scores = []
    for cat in CATEGORY_CARD:
        tp = sum(r["category"] == cat and r["expected_category"] == cat for r in rows)
        fp = sum(r["category"] == cat and r["expected_category"] != cat for r in rows)
        fn = sum(r["category"] != cat and r["expected_category"] == cat for r in rows)
        denom = 2 * tp + fp + fn
        scores.append(2 * tp / denom if denom else 0.0)
    return sum(scores) / len(scores)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["disabled", "mock", "llm"], default="disabled")
    parser.add_argument("--mode", choices=["base", "agent"], default="base")
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--data", default=str(ROOT / "data" / "triage-test.jsonl"))
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()

    provider, model = None, "N/A"
    if args.provider == "llm":
        # structured output only in base mode: the agent's first answer may be lookup_card, not a Suggestion
        schema = Suggestion.model_json_schema() if args.mode == "base" else None
        provider = CountingProvider(OllamaProvider(args.model, schema=schema))
        model = args.model
    service = TriageService(provider=provider, mode=args.mode, cards=load_cards())
    run_id = args.run_id or f"{args.provider}-{args.mode}-{RULES_VERSION}"

    rules = RuleBasedClassifier()
    rows = []
    for item in load(Path(args.data)):
        if args.provider == "mock":
            model = "MockLLM (синтетично)"
            advice = json.dumps(rules.classify(item["title"], item["description"]), ensure_ascii=False)
            answer = MOCK_FAILURES.get(item["id"], advice)
            if args.mode == "agent" and not isinstance(answer, Exception):
                answer = f'{{"action": "finish", "suggestion": {answer}}}' if answer == advice else answer
            service.provider = MockLLM(answer)
        run = service.run(item["title"], item["description"])
        rows.append({
            "id": item["id"], "run_id": run_id, "mode": run.mode, "provider": args.provider,
            "model": model, "prompt_version": run.prompt_version if args.provider != "disabled" else "N/A",
            "rules_version": RULES_VERSION, "source": run.source,
            "expected_category": item["expected_category"], "expected_priority": item["expected_priority"],
            "category": run.suggestion["category"], "priority": run.suggestion["priority"],
            "summary": run.suggestion["summary"],
            "raw_valid": "N/A" if run.provider_calls == 0 else run.valid_responses == run.provider_calls,
            "fallback_used": run.fallback_used, "error_code": run.error_code,
            "provider_calls": run.provider_calls, "valid_responses": run.valid_responses,
            "latency_ms": run.latency_ms, "selected_card_ids": run.selected_card_ids,
            "retrieved_card_ids": run.retrieved_card_ids, "actions": run.actions,
        })

    REPORTS.mkdir(parents=True, exist_ok=True)
    out = REPORTS / f"{run_id}.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    n = len(rows)
    cat = sum(r["category"] == r["expected_category"] for r in rows)
    pri = sum(r["priority"] == r["expected_priority"] for r in rows)
    both = sum(r["category"] == r["expected_category"] and r["priority"] == r["expected_priority"] for r in rows)
    hit = sum(CATEGORY_CARD[r["expected_category"]] in r["selected_card_ids"] for r in rows)
    calls = sum(r["provider_calls"] for r in rows)
    valid = sum(r["valid_responses"] for r in rows)
    fallback = sum(r["fallback_used"] for r in rows)
    lat = [r["latency_ms"] for r in rows]
    valid_share = "N/A (0 calls)" if calls == 0 else f"{valid}/{calls} = {valid / calls:.0%}"
    if args.provider == "mock":
        valid_share += " (синтетично: відповіді й збої задані сценарієм MockLLM)"

    lines = [
        f"# LR4 evaluation: `{run_id}`", "",
        f"Date: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. Data: `{Path(args.data).name}` ({n} issues). "
        f"Provider: {args.provider}, model: {model}, mode: {args.mode}, rules: {RULES_VERSION}, "
        f"cards: {', '.join(CARD_ORDER)}.", "",
        "| Metric | Value |", "|---|---|",
        f"| Category accuracy | {cat}/{n} = {cat / n:.0%} |",
        f"| Priority accuracy | {pri}/{n} = {pri / n:.0%} |",
        f"| Both labels | {both}/{n} = {both / n:.0%} |",
        f"| Macro-F1 (categories) | {macro_f1(rows):.3f} |",
        f"| Card search Hit@2 | {hit}/{n} = {hit / n:.0%} |",
        f"| Valid provider answers | {valid_share} |",
        f"| Fallback share | {fallback}/{n} = {fallback / n:.0%} |",
        f"| Latency, ms | median {statistics.median(lat)}, max {max(lat)}, n = {n} |",
        f"| Provider calls | {calls} |", "",
        "## Per issue", "",
        "| ID | Expected | Got | Cards (selected) | Source | error_code |", "|---|---|---|---|---|---|",
    ]
    for r in rows:
        mark = "" if (r["category"], r["priority"]) == (r["expected_category"], r["expected_priority"]) else " ✗"
        lines.append(
            f"| {r['id']} | {r['expected_category']}/{r['expected_priority']} | "
            f"{r['category']}/{r['priority']}{mark} | {', '.join(r['selected_card_ids'])} | "
            f"{r['source']} | {r['error_code']} |"
        )
    lines += ["", "## Summaries for manual review", "", "| ID | Source | Summary |", "|---|---|---|"]
    lines += [f"| {r['id']} | {r['source']} | {r['summary']} |" for r in rows if r["id"] in SUMMARY_IDS]
    (REPORTS / f"{run_id}-metrics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[4:14]))
    print(out)


if __name__ == "__main__":
    main()
