"""LR3 step 5: run frozen test sets on R0 and on every mutation, build the detection matrix.

Each run uses a clean temporary copy: app/ from the code commit, tests/ from the test-set commit
(git archive), so the same files are used for every mutation. Every test still gets its own
tmp_path DB through tests/conftest.py.

Usage (from the repository root):
    python scripts/lr3_matrix.py --tests T0=lab02-implemented T1=<commit> \
        --code R0=lab02-implemented M1=lr3/m1-reopen M2=lr3/m2-partial-patch M3=lr3/m3-sql-title
Writes reports/lr3/run-<code>-<tests>.log, reports/lr3/run-<code>-<tests>.xml and reports/lr3/matrix.md.
"""

import argparse
import io
import subprocess
import sys
import tarfile
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPORTS = Path("reports/lr3")


def rev(ref: str) -> str:
    return subprocess.run(
        ["git", "rev-parse", "--short", f"{ref}^{{commit}}"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def extract(ref: str, path: str, dest: Path) -> None:
    data = subprocess.run(["git", "archive", "--format=tar", ref, path],
                          capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")


def run(code_ref: str, tests_ref: str, label: str) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        extract(code_ref, "app", root)
        extract(tests_ref, "tests", root)
        xml_path = (REPORTS / f"run-{label}.xml").resolve()
        start = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
             "-W", "ignore::DeprecationWarning", f"--junitxml={xml_path}"],
            cwd=root, capture_output=True, text=True,
        )
        seconds = time.perf_counter() - start
    (REPORTS / f"run-{label}.log").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    failed, total = [], 0
    for case in ET.parse(xml_path).getroot().iter("testcase"):
        total += 1
        if case.find("failure") is not None or case.find("error") is not None:
            node = case.find("failure") if case.find("failure") is not None else case.find("error")
            reason = (node.get("message") or "").splitlines()[0][:160]
            failed.append((f"{case.get('classname')}::{case.get('name')}", reason))
    return {"failed": failed, "total": total, "seconds": seconds, "exit": proc.returncode}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tests", nargs="+", required=True)
    parser.add_argument("--code", nargs="+", required=True)
    parser.add_argument("--out", default="matrix.md", help="summary file name in reports/lr3/")
    args = parser.parse_args()
    tests = dict(item.split("=", 1) for item in args.tests)
    codes = dict(item.split("=", 1) for item in args.code)
    REPORTS.mkdir(parents=True, exist_ok=True)

    results = {}
    for cname, cref in codes.items():
        for tname, tref in tests.items():
            res = run(cref, tref, f"{cname.lower()}-{tname.lower()}")
            results[cname, tname] = res
            print(f"{cname} x {tname}: {res['total'] - len(res['failed'])}/{res['total']} passed, "
                  f"{res['seconds']:.1f} s")

    lines = [f"# LR3: {args.out.removesuffix('.md')}", "",
             "Code: " + ", ".join(f"{c} = `{r}` ({rev(r)})" for c, r in codes.items()),
             "Tests: " + ", ".join(f"{t} = `{r}` ({rev(r)})" for t, r in tests.items()), ""]
    base = next(iter(codes))
    for tname in tests:
        r0 = results[base, tname]
        lines.append(f"- {tname} on {base}: {r0['total'] - len(r0['failed'])}/{r0['total']} passed, "
                     f"{r0['seconds']:.1f} s")
    lines += ["", "| Code | " + " | ".join(f"Detected by {t}?" for t in tests) + " |",
              "|---|" + "---|" * len(tests)]
    score = {t: 0 for t in tests}
    mutants = [c for c in codes if c != base]
    for cname in mutants:
        cells = []
        for tname in tests:
            res = results[cname, tname]
            base_failed = {f for f, _ in results[base, tname]["failed"]}
            new = [f for f in res["failed"] if f[0] not in base_failed]
            if new:
                score[tname] += 1
            cells.append(f"yes ({len(new)} of {res['total']} failed)" if new else "no")
        lines.append(f"| {cname} | " + " | ".join(cells) + " |")
    lines += ["", "| Set | MS |", "|---|---|"]
    for tname in tests if mutants else []:
        lines.append(f"| {tname} | {score[tname]}/{len(mutants)} = "
                     f"{100 * score[tname] / len(mutants):.0f} % |")
    lines += ["", "## Failed tests (evidence)", ""]
    for (cname, tname), res in results.items():
        if cname == base or not res["failed"]:
            continue
        lines.append(f"### {cname} x {tname}")
        lines += [f"- `{f}` — {reason}" for f, reason in res["failed"]]
        lines.append("")
    (REPORTS / args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print((REPORTS / args.out).resolve())


if __name__ == "__main__":
    main()
