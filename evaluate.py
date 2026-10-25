"""Metrics per results file, measured on the golden set. Writes results/summary.md."""
import json
import math
import statistics
from pathlib import Path

FIELDS = ["date", "weekday", "engagement", "activities", "difficulties", "successes_count"]


def jaccard(a: set, b: set) -> float:
    return 1.0 if not a and not b else len(a & b) / len(a | b)


def field_scores(pred: dict, gold: dict) -> dict:
    return {
        "date": float(pred["date"] == gold["date"]),
        "weekday": float(pred["weekday"] == gold["weekday"]),
        "engagement": float(pred["engagement"] == gold["engagement"]),
        "activities": jaccard({(a["subject"], a["kind"]) for a in pred["activities"]},
                              {(a["subject"], a["kind"]) for a in gold["activities"]}),
        "difficulties": jaccard({d["category"] for d in pred["difficulties"]},
                                {d["category"] for d in gold["difficulties"]}),
        "successes_count": float(len(pred["successes"]) == len(gold["successes"])),
    }


def percentile(values: list[float], p: float) -> float:
    s = sorted(values)
    return s[max(0, math.ceil(p * len(s)) - 1)]


def summarize(results_dir: Path, golden_path: Path) -> None:
    golden = {g["id"]: g for g in json.loads(golden_path.read_text(encoding="utf-8"))}
    lines = ["| model | prompt | sampling | valid % | first-try % | " + " | ".join(FIELDS) +
             " | avg acc | p50 s | p95 s | $/1000 docs |",
             "|" + "---|" * (9 + len(FIELDS))]
    for path in sorted(results_dir.glob("*.jsonl")):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        n = len(rows)
        valid = sum(r["status"] != "failed" for r in rows)
        first = sum(r["status"] == "ok" for r in rows)
        acc = {f: [] for f in FIELDS}
        for r in rows:
            if r["id"] not in golden:
                continue
            # a failed response counts as wrong on every field
            scores = field_scores(r["report"], golden[r["id"]]) if r["report"] else dict.fromkeys(FIELDS, 0.0)
            for f in FIELDS:
                acc[f].append(scores[f])
        means = {f: statistics.mean(v) for f, v in acc.items()}
        secs = [r["seconds"] for r in rows]
        cost_1000 = sum(r["cost_usd"] for r in rows) / n * 1000
        r0 = rows[0]
        lines.append(
            f"| {r0['model']} | {r0['prompt_version']} | {r0['sampling_key']} | {valid / n:.0%} | {first / n:.0%} | "
            + " | ".join(f"{means[f]:.2f}" for f in FIELDS)
            + f" | {statistics.mean(means.values()):.2f} | {statistics.median(secs):.1f} | "
            f"{percentile(secs, 0.95):.1f} | {cost_1000:.4f} |")
    table = "\n".join(lines)
    (results_dir / "summary.md").write_text(table + "\n", encoding="utf-8")
    print("\n" + table)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    summarize(root / "results", root / "data" / "golden.json")
