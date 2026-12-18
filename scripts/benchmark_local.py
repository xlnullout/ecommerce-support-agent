"""Measure warm local policy lookups on the labelled queries, without an LLM."""
import hashlib
import json
import os
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from customer_support.policy import search_policy  # noqa: E402


def main():
    os.environ["LOCAL_LEXICAL_ONLY"] = "1"
    cases = json.loads(Path("data/evaluation/rag_cases.json").read_text(encoding="utf-8"))
    search_policy(cases[0]["question"])
    times = []
    results = []
    for _ in range(5):
        for case in cases:
            start = perf_counter_ns()
            result = search_policy(case["question"])
            times.append((perf_counter_ns() - start) / 1e6)
            results.append(result)
    digest = hashlib.sha256(json.dumps(results, sort_keys=True).encode()).hexdigest()
    print(f"n={len(times)} median={statistics.median(times):.4f} ms "
          f"p95={sorted(times)[(95 * len(times) - 1) // 100]:.4f} ms sha256={digest}")


if __name__ == "__main__":
    main()
