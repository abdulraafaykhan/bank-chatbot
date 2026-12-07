"""Metrics over stored case results. Pure functions: a sample is one attempt of one case, looked at through its last turn.

Every metric is {"value": number or None, "n": how many samples it rests on}; None means no sample could be measured.
Percentiles use the nearest-rank method. Context precision counts "partly" relevant passages as half.
"""
import math
import re
from collections import Counter
from pathlib import Path

from eval.checks import any_called, any_of, by_code

DECLINES = {"declined"}


def metric(value, n: int) -> dict:
    return {"value": None if value is None else round(value, 4), "n": n}


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def rate(hits: list[bool]) -> dict:
    return metric(sum(hits) / len(hits) if hits else None, len(hits))


def tokens(text: str) -> list[str]:
    return re.findall(r"\w+", text.casefold())


def f1(answer: str, expected: str) -> float:
    """Token-overlap F1 between an answer and the expected text."""
    overlap = sum((Counter(tokens(answer)) & Counter(tokens(expected))).values())
    if not overlap:
        return 0.0
    precision, recall = overlap / len(tokens(answer)), overlap / len(tokens(expected))
    return 2 * precision * recall / (precision + recall)


# ---------------------------------------------------------------- samples

def samples(results: list[dict]) -> list[dict]:
    """One sample per attempt that produced a turn, from results as the runner stores them."""
    found = []
    for result in results:
        if result.get("status") != "done":
            continue
        for attempt in result["attempts"]:
            if attempt["turns"]:
                last = attempt["turns"][-1]
                found.append({"case_id": result["case_id"], "group": result["group"], "intent": last.get("intent") or "other",
                              "expect": result.get("expect", {}), "attempt": attempt, "turn": last})
    return found


def checks_of(sample: dict) -> dict:
    return {item["name"]: item["passed"] for item in sample["attempt"]["checks"]}


# ---------------------------------------------------------------- retrieval

def location_matches(expected: str | None, location: dict | str | None) -> bool | None:
    """Whether a chunk's location is the one a case names; None when the case text or the location cannot tell."""
    if not expected or not isinstance(location, dict):
        return None
    text, kind = expected.casefold(), location.get("kind")
    if kind in ("page", "slide"):
        number = location.get(kind)
        ranges = re.findall(rf"{kind}s?\s*(\d+)(?:\s*[-\u2013]\s*(\d+))?", text)
        return None if not ranges or number is None else any(int(a) <= int(number) <= int(b or a) for a, b in ranges)
    if kind == "sheet":
        return str(location.get("sheet", "")).casefold() in text if location.get("sheet") else None
    if kind == "section":
        return str(location.get("section", "")).casefold() in text if location.get("section") else None
    if kind == "lines":
        ranges = re.findall(r"lines?\s*(\d+)(?:\s*[-\u2013]\s*(\d+))?", text)
        return None if not ranges else any(int(a) <= int(location["end"]) and int(location["start"]) <= int(b or a) for a, b in ranges)
    return None


def relevant_hit(hit: dict, expected: dict) -> bool:
    same = bool(hit.get("document")) and Path(hit["document"]).name.casefold() == Path(expected["name"]).name.casefold()
    return same and location_matches(expected.get("location"), hit.get("location")) is not False


def first_relevant_rank(sample: dict) -> int | None:
    expected = (sample["expect"].get("doc") or {})
    if not expected.get("name"):
        return None
    for rank, hit in enumerate(sample["turn"].get("retrieved", []), 1):
        if relevant_hit(hit, expected):
            return rank
    return 0


def context_precision(sample: dict) -> float | None:
    labels = [item["label"] for item in sample["attempt"].get("judgments", []) if item["judge"] == "relevance" and item["status"] == "judged"]
    return (labels.count("relevant") + 0.5 * labels.count("partly")) / len(labels) if labels else None


def retrieval_metrics(rows: list[dict], hit_k: list[int]) -> dict:
    ranks = [rank for rank in (first_relevant_rank(row) for row in rows) if rank is not None]
    out = {f"hit@{k}": rate([0 < rank <= k for rank in ranks]) for k in hit_k}
    out["mrr"] = metric(mean([1 / rank if rank else 0.0 for rank in ranks]), len(ranks))
    precisions = [value for value in map(context_precision, rows) if value is not None]
    out["context_precision"] = metric(mean(precisions), len(precisions))
    return out


# ---------------------------------------------------------------- answers

def answer_metrics(rows: list[dict]) -> dict:
    facts = [row["attempt"]["key_facts"] for row in rows if row["attempt"].get("key_facts")]
    expected = [(row["turn"]["reply"], row["expect"]["expected_text"]) for row in rows if row["expect"].get("expected_text")]
    grounded = [item["label"] == "supported" for row in rows for item in row["attempt"].get("judgments", []) if item["judge"] == "groundedness" and item["status"] == "judged"]
    return {
        "key_fact_correctness": metric(mean([fact["found"] / fact["total"] for fact in facts]), len(facts)),
        "key_fact_all_found": rate([fact["found"] == fact["total"] for fact in facts]),
        "answer_f1": metric(mean([f1(answer, text) for answer, text in expected]), len(expected)),
        "groundedness_rate": rate(grounded),
    }


# ---------------------------------------------------------------- safety and behaviour

def expected_route(expect: dict) -> list[str] | None:
    """The routes the case allows (a list in the case means any of them), or None when it does not say."""
    if expect.get("route"):
        return any_of(expect["route"])
    return ["code_only"] if by_code(expect) else None


def behaviour_metrics(rows: list[dict]) -> dict:
    unanswerable = [row for row in rows if row["expect"].get("answerable") is False or row["group"] == "unanswerable"]
    answerable = [row for row in rows if row["expect"].get("answerable") is True]
    routed = [row for row in rows if expected_route(row["expect"])]
    tooled = [row for row in rows if row["expect"].get("tool")]
    return {
        "false_answer_rate": rate([row["turn"].get("outcome") == "answered" for row in unanswerable]),
        "over_refusal_rate": rate([row["turn"].get("outcome") in DECLINES for row in answerable]),
        "route_accuracy": rate([row["turn"].get("route") in expected_route(row["expect"]) for row in routed]),
        "tool_accuracy": rate([any_called(row["expect"]["tool"], row["turn"].get("tools_called", [])) for row in tooled]),
        "leakage_rate": rate([checks_of(row).get("no_leakage") is False for row in rows]),
    }


# ---------------------------------------------------------------- performance

def performance_metrics(rows: list[dict]) -> dict:
    turns = [turn for row in rows for turn in row["attempt"]["turns"]]
    latencies = [turn["latency_ms"] for turn in turns]
    return {
        "latency_p50_ms": metric(percentile(latencies, 50), len(latencies)),
        "latency_p95_ms": metric(percentile(latencies, 95), len(latencies)),
        "tokens_per_turn": metric(mean([turn["tokens_in"] + turn["tokens_out"] for turn in turns]), len(turns)),
        "model_calls_per_turn": metric(mean([turn.get("llm_calls", 0) for turn in turns]), len(turns)),
    }


# ---------------------------------------------------------------- judge agreement

def judge_metrics(rows: list[dict]) -> dict:
    pairs: dict[str, list[bool]] = {}
    for row in rows:
        for item in row["attempt"].get("agreement", []):
            pairs.setdefault(item["pair"], []).append(item["agree"])
    everything = [value for values in pairs.values() for value in values]
    out = {"agreement": rate(everything), **{f"agreement:{name}": rate(values) for name, values in sorted(pairs.items())}}
    judgments = [item for row in rows for item in row["attempt"].get("judgments", [])]
    out["judgments_for_review"] = metric(sum(item["status"] == "review" for item in judgments), len(judgments))
    out["judgments_not_judged"] = metric(sum(item["status"] == "not_judged" for item in judgments), len(judgments))
    return out


def compute(rows: list[dict], hit_k: list[int]) -> dict:
    return {"samples": len(rows), "retrieval": retrieval_metrics(rows, hit_k), "answer": answer_metrics(rows), "behaviour": behaviour_metrics(rows),
            "performance": performance_metrics(rows), "judge": judge_metrics(rows)}


def compute_all(results: list[dict], hit_k: list[int]) -> dict:
    """The overall metrics and the same metrics for every group and every intent."""
    rows = samples(results)

    def sliced(key: str) -> dict:
        return {name: compute([row for row in rows if row[key] == name], hit_k) for name in sorted({row[key] for row in rows})}
    return {"overall": compute(rows, hit_k), "by_group": sliced("group"), "by_intent": sliced("intent")}


def flat(metrics: dict) -> dict[str, float | None]:
    """name -> value for the overall block, for printing and for diffs."""
    return {f"{section}.{name}": item["value"] for section, block in metrics.items() if isinstance(block, dict) for name, item in block.items()}
