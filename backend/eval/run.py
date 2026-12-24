import argparse
import json
import time
from collections import Counter
from pathlib import Path

import httpx
import sqlglot
from google.genai import errors
from sqlglot import exp

from app.agent import answer
from app.db import run_readonly
from app.schema_index import ensure_index

HERE = Path(__file__).parent
RESULTS = HERE / "results.jsonl"
LEVELS = ["easy", "medium", "hard", "vague"]
RETRYABLE = {429, 500, 503}


class QuotaExhausted(Exception):
    pass


def with_backoff(fn):
    delay = 15
    for _ in range(6):
        try:
            return fn()
        except errors.APIError as e:
            if e.code not in RETRYABLE:
                raise
            print(f"    Gemini returned {e.code}, waiting {delay}s")
        except httpx.TransportError as e:
            print(f"    Connection to Gemini failed ({type(e).__name__}), waiting {delay}s")
        time.sleep(delay)
        delay *= 2
    raise QuotaExhausted()


def normalize(rows):
    # Column order and row order are ignored; numbers are compared to 2 decimals.
    def cell(value):
        return f"{value:.2f}" if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value)

    return Counter(tuple(sorted(cell(v) for v in row)) for row in rows)


def reference_tables(sql):
    tree = sqlglot.parse_one(sql, read="postgres")
    cte_names = {cte.alias for cte in tree.find_all(exp.CTE)}
    return {t.name for t in tree.find_all(exp.Table)} - cte_names


def failure_type(result, columns, rows):
    if result["error"]:
        return "sql_error" if result["sql"] else "no_sql"
    if len(result["columns"]) != len(columns):
        return "different_columns"
    if len(result["rows"]) != len(rows):
        return "different_row_count"
    return "different_values"


def run_case(case):
    columns, rows = run_readonly(case["sql"])
    record = {"id": case["id"], "difficulty": case["difficulty"], "question": case["question"]}
    try:
        result = with_backoff(lambda: answer(case["question"]))
    except QuotaExhausted:
        raise
    except Exception as e:
        # Anything else is the agent's own failure and counts against it.
        return {**record, "passed": False, "failure": "agent_exception", "error": f"{type(e).__name__}: {e}"}
    passed = not result["error"] and normalize(result["rows"]) == normalize(rows)
    return {
        **record,
        "passed": passed,
        "failure": None if passed else failure_type(result, columns, rows),
        "attempts": result["attempts"],
        "missing_tables": sorted(reference_tables(case["sql"]) - set(result["tables"])),
        "sql": result["sql"],
        "error": result["error"],
    }


def load_results():
    if not RESULTS.exists():
        return {}
    return {r["id"]: r for r in map(json.loads, RESULTS.read_text().splitlines())}


def summarize(results, total):
    print(f"\nCompleted {len(results)}/{total} questions")
    for level in LEVELS:
        group = [r for r in results if r["difficulty"] == level]
        if group:
            print(f"  {level:7} {sum(r['passed'] for r in group)}/{len(group)}")
    print(f"  {'overall':7} {sum(r['passed'] for r in results)}/{len(results)}")
    failures = Counter(r["failure"] for r in results if not r["passed"])
    print("Failure types:", dict(failures.most_common()))
    retried = [r for r in results if r.get("attempts", 1) > 1]
    print(f"Needed a retry: {len(retried)} ({sum(r['passed'] for r in retried)} passed)")
    missed = [r for r in results if r.get("missing_tables")]
    print(f"Retrieval missed a reference table: {len(missed)} ({sum(r['passed'] for r in missed)} passed)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fresh", action="store_true", help="discard saved results instead of resuming")
    parser.add_argument("--delay", type=float, default=1.0, help="seconds to wait between questions")
    args = parser.parse_args()

    if args.fresh:
        RESULTS.unlink(missing_ok=True)
    cases = json.loads((HERE / "questions.json").read_text())
    done = load_results()
    with_backoff(ensure_index)

    try:
        for case in cases:
            if case["id"] in done:
                continue
            record = run_case(case)
            done[case["id"]] = record
            with RESULTS.open("a") as f:
                f.write(json.dumps(record) + "\n")
            status = "PASS" if record["passed"] else f"FAIL {record['failure']}"
            print(f"{case['id']:3} {case['difficulty']:6} {status}")
            time.sleep(args.delay)
    except QuotaExhausted:
        print("Stopped: Gemini kept rate limiting. Run again later to resume.")
    summarize(list(done.values()), len(cases))


if __name__ == "__main__":
    main()
