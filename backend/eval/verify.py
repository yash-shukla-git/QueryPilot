import json
import re
from collections import Counter
from pathlib import Path

from app.config import MAX_ROWS
from app.db import run_readonly

LEVELS = {"easy", "medium", "hard", "vague"}


def check(case):
    """Return (problems, rows) for one reference query."""
    try:
        columns, rows = run_readonly(case["sql"])
    except Exception as e:
        return [f"error: {str(e).strip()}"], []
    problems = []
    if not rows:
        problems.append("returns no rows")
    if len(rows) == MAX_ROWS:
        problems.append("hits the row limit, so the comparison would be truncated")
    if any(v is None for row in rows for v in row):
        problems.append("contains NULL")
    # Top-N references put the ranking metric last; a tie at the cut-off makes the expected rows arbitrary.
    limit = re.search(r"\bLIMIT (\d+)\s*$", case["sql"])
    if limit:
        n = int(limit.group(1))
        more = run_readonly(case["sql"][: limit.start()] + f"LIMIT {n + 1}")[1]
        if len(more) > n and more[n - 1][-1] == more[n][-1]:
            problems.append("tie at the LIMIT boundary")
    return problems, rows


def main():
    cases = json.loads((Path(__file__).parent / "questions.json").read_text())
    assert len({c["id"] for c in cases}) == len(cases), "duplicate ids"
    assert len({c["question"].lower() for c in cases}) == len(cases), "duplicate questions"
    assert all(c["difficulty"] in LEVELS for c in cases), "unknown difficulty"
    failed = 0
    for case in cases:
        problems, rows = check(case)
        failed += bool(problems)
        sample = rows[0] if rows else None
        print(f"{case['id']:3} {'FAIL' if problems else 'ok  '} rows={len(rows):3} first={sample} {'; '.join(problems)}")
    print(f"\n{len(cases)} questions {dict(Counter(c['difficulty'] for c in cases))}, {failed} with problems")


if __name__ == "__main__":
    main()
