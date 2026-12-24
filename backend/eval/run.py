import json
from collections import Counter
from pathlib import Path

from app.agent import answer
from app.db import run_readonly
from app.schema_index import ensure_index


def normalize(rows):
    # Column order and row order are ignored; numbers are compared to 2 decimals.
    def cell(value):
        return f"{value:.2f}" if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value)

    return Counter(tuple(sorted(cell(v) for v in row)) for row in rows)


def main():
    ensure_index()
    cases = json.loads((Path(__file__).parent / "questions.json").read_text())
    passed = 0
    for i, case in enumerate(cases, 1):
        expected = normalize(run_readonly(case["sql"])[1])
        result = answer(case["question"])
        ok = not result["error"] and normalize(result["rows"]) == expected
        passed += ok
        print(f"{i:2}. {'PASS' if ok else 'FAIL'} (attempts={result['attempts']}) {case['question']}")
        if not ok:
            print(f"    sql:   {result['sql']}")
            print(f"    error: {result['error']}")
    print(f"\nAccuracy: {passed}/{len(cases)}")


if __name__ == "__main__":
    main()
