"""Checking the judge against a person: a sample of judged items goes to a CSV, you fill human_label, Cohen's kappa says how far Jev agrees.

Kappa is (observed agreement - chance agreement) / (1 - chance agreement): 1 is perfect, 0 is no better than chance.
"""
import csv
import random
from pathlib import Path

from eval.judge import Judgment

COLUMNS = ["item_id", "judge", "question", "evidence", "answer", "jev_label", "jev_confidence", "human_label"]


def cohen_kappa(first: list[str], second: list[str]) -> float | None:
    n = len(first)
    if not n or n != len(second):
        return None
    observed = sum(a == b for a, b in zip(first, second)) / n
    chance = sum((first.count(label) / n) * (second.count(label) / n) for label in set(first) | set(second))
    # Both raters used one single label throughout: they agree and kappa is not defined; report it as 1.
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def sample_rows(items: dict[str, Judgment], size: int, seed: str) -> list[dict]:
    """Up to `size` judged items, taken in turn from each judge type so none is left out. Only calls Jev made, not verdicts code reached."""
    random_ = random.Random(seed)
    pools: dict[str, list[Judgment]] = {}
    for judgment in items.values():
        if judgment.source == "jev" and judgment.label:
            pools.setdefault(judgment.judge, []).append(judgment)
    for pool in pools.values():
        pool.sort(key=lambda judgment: judgment.key)
        random_.shuffle(pool)
    chosen: list[Judgment] = []
    while len(chosen) < size and any(pools.values()):
        for name in sorted(pools):
            if pools[name] and len(chosen) < size:
                chosen.append(pools[name].pop())
    return [_row(judgment) for judgment in chosen]


def _row(judgment: Judgment) -> dict:
    state = judgment.state
    evidence = state.get("passage") or "\n---\n".join(f"[{item['n']}] {item['text']}" for item in state.get("passages", []))
    return {"item_id": judgment.key[:16], "judge": judgment.judge, "question": state.get("question", ""), "evidence": evidence, "answer": state.get("answer", ""),
            "jev_label": judgment.label, "jev_confidence": round(judgment.confidence or 0, 3), "human_label": ""}


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_sample(path: Path, rows: list[dict]) -> str:
    """Never overwrites a sheet you have started filling in."""
    if any((row.get("human_label") or "").strip() for row in read_rows(path)):
        return f"{path.name} already has human labels, so it was left alone"
    if not rows:
        return "no judged items to sample yet"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return f"wrote {len(rows)} items to {path.name}; fill human_label and run python -m eval.calibrate"


def kappa_report(path: Path) -> dict | None:
    """Kappa overall and per judge over the rows a person has labelled; None when no row is labelled."""
    labelled = [row for row in read_rows(path) if (row.get("human_label") or "").strip()]
    if not labelled:
        return None
    def column(rows: list[dict], name: str) -> list[str]:
        return [row[name].strip().casefold() for row in rows]

    report = {"n": len(labelled), "unlabelled": len(read_rows(path)) - len(labelled),
              "kappa": cohen_kappa(column(labelled, "human_label"), column(labelled, "jev_label")), "by_judge": {}}
    for name in sorted({row["judge"] for row in labelled}):
        rows = [row for row in labelled if row["judge"] == name]
        report["by_judge"][name] = {"n": len(rows), "kappa": cohen_kappa(column(rows, "human_label"), column(rows, "jev_label"))}
    return report


def kappa_line(path: Path) -> str | None:
    report = kappa_report(path)
    if report is None:
        return None
    return f"Judge vs human labels: kappa {report['kappa']:.2f} on {report['n']} items (" + ", ".join(f"{name} {item['kappa']:.2f} on {item['n']}" for name, item in report["by_judge"].items()) + ")"
