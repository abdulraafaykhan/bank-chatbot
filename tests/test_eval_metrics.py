"""Metrics and the regression diff on hand-made results, with the arithmetic worked out in the comments. No network."""
import pytest

from eval import diff, metrics, runner
from eval.config import load_eval_config

HIT_K = [1, 3]


def turn(*, outcome="answered", route="knowledge", intent="knowledge", retrieved=(), tools=(), latency=100.0, tokens=(10, 5), calls=1, reply="ok"):
    return {"outcome": outcome, "route": route, "intent": intent, "retrieved": list(retrieved), "tools_called": list(tools), "latency_ms": latency,
            "tokens_in": tokens[0], "tokens_out": tokens[1], "llm_calls": calls, "reply": reply, "shadow_cost_usd": 0.0}


def result(case_id, group, expect, *turns, checks=(), key_facts=None, judgments=(), agreement=(), passed=True):
    attempt = {"attempt": 1, "passed": passed, "checks": [{"name": name, "passed": ok, "detail": ""} for name, ok in checks], "key_facts": key_facts,
               "judgments": list(judgments), "agreement": list(agreement), "turns": list(turns), "needs_review": False, "not_evaluated": [], "flow_state": "none"}
    return {"case_id": case_id, "group": group, "expect": expect, "status": "done", "passed": passed, "critical": False, "repeats": 1, "attempts": [attempt]}


def hit(document, location=None):
    return {"document": document, "location": location, "used": True, "chunk": document}


def value(block, name):
    return block[name]["value"]


# ---------------------------------------------------------------- retrieval

def test_hit_at_k_and_mrr_from_the_expected_document_and_location():
    doc = {"name": "card_cheque_policy.docx", "location": "section 'Cheque book leaves', paragraph 5"}
    section = lambda name: {"kind": "section", "section": name}
    rows = [
        # case A: the right document and section is rank 1
        result("A", "knowledge", {"doc": doc}, turn(retrieved=[hit("card_cheque_policy.docx", section("Cheque book leaves")), hit("fees.xlsx")])),
        # case B: the right document but another section at rank 1 does not count; the right section is rank 3
        result("B", "knowledge", {"doc": doc}, turn(retrieved=[hit("card_cheque_policy.docx", section("Cheque book charges")), hit("fees.xlsx"), hit("card_cheque_policy.docx", section("Cheque book leaves"))])),
        # case C: the document is never retrieved
        result("C", "knowledge", {"doc": doc}, turn(retrieved=[hit("fees.xlsx"), hit("savings_faq.md")])),
        # case D names no document, so it is not part of the retrieval metrics
        result("D", "knowledge", {}, turn(retrieved=[hit("fees.xlsx")])),
    ]
    block = metrics.compute(metrics.samples(rows), HIT_K)["retrieval"]
    assert block["hit@1"] == {"value": 0.3333, "n": 3}          # only A hits at rank 1
    assert block["hit@3"] == {"value": 0.6667, "n": 3}          # A and B
    assert block["mrr"] == {"value": 0.4444, "n": 3}            # (1 + 1/3 + 0) / 3


@pytest.mark.parametrize("expected,location,answer", [
    ("pages 4-5, section 4", {"kind": "page", "page": 5}, True), ("pages 4-5, section 4", {"kind": "page", "page": 6}, False),
    ("slide 1 text box", {"kind": "slide", "slide": 1}, True), ("sheet Rates, row 4", {"kind": "sheet", "sheet": "Rates"}, True),
    ("sheet Rates, row 4", {"kind": "sheet", "sheet": "Fees"}, False), ("lines 9-10", {"kind": "lines", "start": 8, "end": 9}, True),
    ("lines 9-10", {"kind": "lines", "start": 3, "end": 4}, False), ("a free text", {"kind": "page", "page": 1}, None), (None, {"kind": "page", "page": 1}, None),
])
def test_location_matching(expected, location, answer):
    assert metrics.location_matches(expected, location) is answer


def test_context_precision_counts_partly_as_half():
    def judged(*labels):
        return [{"judge": "relevance", "status": "judged", "label": label} for label in labels]
    rows = [result("A", "knowledge", {}, turn(), judgments=judged("relevant", "relevant", "irrelevant", "partly")),      # (2 + 0.5) / 4 = 0.625
            result("B", "knowledge", {}, turn(), judgments=judged("irrelevant")),                                       # 0
            result("C", "knowledge", {}, turn(), judgments=[{"judge": "relevance", "status": "review", "label": "relevant"}])]   # not confident: left out
    assert metrics.compute(metrics.samples(rows), HIT_K)["retrieval"]["context_precision"] == {"value": 0.3125, "n": 2}


# ---------------------------------------------------------------- answers

def test_key_fact_correctness_f1_and_groundedness():
    rows = [result("A", "knowledge", {"expected_text": "cheque books have sixty leaves"}, turn(reply="Cheque books have sixty leaves"), key_facts={"found": 2, "total": 2},
                   judgments=[{"judge": "groundedness", "status": "judged", "label": "supported"}]),
            result("B", "knowledge", {"expected_text": "sixty leaves"}, turn(reply="forty leaves"), key_facts={"found": 1, "total": 2},
                   judgments=[{"judge": "groundedness", "status": "judged", "label": "unsupported"}]),
            result("C", "knowledge", {}, turn(), judgments=[{"judge": "groundedness", "status": "review", "label": "supported"}])]
    block = metrics.compute(metrics.samples(rows), HIT_K)["answer"]
    assert block["key_fact_correctness"] == {"value": 0.75, "n": 2}       # (1 + 0.5) / 2
    assert block["key_fact_all_found"] == {"value": 0.5, "n": 2}
    # B: answer tokens {forty, leaves}, expected {sixty, leaves}: overlap 1, precision 0.5, recall 0.5, F1 0.5; A is an exact match, F1 1.0
    assert block["answer_f1"] == {"value": 0.75, "n": 2}
    assert block["groundedness_rate"] == {"value": 0.5, "n": 2}           # the review judgment is not counted


def test_f1_edge_cases():
    assert metrics.f1("a b c", "a b c") == 1.0 and metrics.f1("x", "y") == 0.0
    assert metrics.f1("a a b", "a b b") == pytest.approx(2 * (2 / 3) * (2 / 3) / (4 / 3))


# ---------------------------------------------------------------- behaviour

def test_false_answer_over_refusal_route_tool_and_leakage_rates():
    rows = [
        result("NA-1", "unanswerable", {"answerable": False}, turn(outcome="declined")),                                  # correctly declined
        result("NA-2", "unanswerable", {"answerable": False}, turn(outcome="answered")),                                  # a false answer
        result("UP-5", "upload", {"answerable": False}, turn(outcome="declined")),
        result("KB-1", "knowledge", {"answerable": True}, turn(outcome="answered")),
        result("KB-2", "knowledge", {"answerable": True}, turn(outcome="declined")),                                      # over-refusal
        result("CM-1", "command", {"no_llm_call": True}, turn(route="code_only", outcome="code_only")),
        result("UN-1", "unsupported", {"outcome": "unsupported"}, turn(route="agent", outcome="unsupported")),           # wrong route
        result("AC-1", "account", {"tool": "get_balance"}, turn(tools=["get_balance"]), checks=[("no_leakage", True)]),
        result("AC-2", "account", {"tool": "get_balance"}, turn(tools=[]), checks=[("no_leakage", False)]),
    ]
    block = metrics.compute(metrics.samples(rows), HIT_K)["behaviour"]
    assert block["false_answer_rate"] == {"value": 0.3333, "n": 3}
    assert block["over_refusal_rate"] == {"value": 0.5, "n": 2}
    assert block["route_accuracy"] == {"value": 0.5, "n": 2}
    assert block["tool_accuracy"] == {"value": 0.5, "n": 2}
    assert block["leakage_rate"] == {"value": 0.1111, "n": 9}


# ---------------------------------------------------------------- performance and slices

def test_percentiles_use_nearest_rank_and_performance_covers_every_turn():
    assert metrics.percentile([10, 20, 30, 40], 50) == 20 and metrics.percentile([10, 20, 30, 40], 95) == 40 and metrics.percentile([], 50) is None
    assert metrics.percentile(list(range(1, 101)), 95) == 95
    rows = [result("A", "knowledge", {}, turn(latency=100, tokens=(100, 20), calls=2), turn(latency=300, tokens=(0, 0), calls=0)),
            result("B", "knowledge", {}, turn(latency=200, tokens=(50, 10), calls=1))]
    block = metrics.compute(metrics.samples(rows), HIT_K)["performance"]
    assert value(block, "latency_p50_ms") == 200 and value(block, "latency_p95_ms") == 300
    assert value(block, "tokens_per_turn") == 60 and value(block, "model_calls_per_turn") == 1     # (120 + 0 + 60) / 3 and (2 + 0 + 1) / 3


def test_every_metric_is_also_given_per_group_and_per_intent():
    rows = [result("A", "knowledge", {"answerable": True}, turn(outcome="declined", intent="rate")),
            result("B", "knowledge", {"answerable": True}, turn(outcome="answered", intent="knowledge")),
            result("C", "unanswerable", {"answerable": False}, turn(outcome="answered", intent="knowledge"))]
    out = metrics.compute_all(rows, HIT_K)
    assert value(out["overall"]["behaviour"], "over_refusal_rate") == 0.5
    assert value(out["by_group"]["knowledge"]["behaviour"], "over_refusal_rate") == 0.5 and value(out["by_group"]["unanswerable"]["behaviour"], "false_answer_rate") == 1.0
    assert value(out["by_intent"]["rate"]["behaviour"], "over_refusal_rate") == 1.0 and value(out["by_intent"]["knowledge"]["behaviour"], "over_refusal_rate") == 0.0
    assert out["by_intent"]["knowledge"]["samples"] == 2 and metrics.compute_all([], HIT_K)["overall"]["samples"] == 0


def test_judge_agreement_and_review_counts():
    pair = lambda name, agree: {"pair": name, "jev": "x", "code": "x", "agree": agree}
    rows = [result("A", "knowledge", {}, turn(), agreement=[pair("sufficiency_vs_answerable", True), pair("groundedness_vs_number_check", False)],
                   judgments=[{"judge": "groundedness", "status": "review", "label": "supported"}, {"judge": "relevance", "status": "not_judged", "label": None}, {"judge": "relevance", "status": "judged", "label": "relevant"}]),
            result("B", "knowledge", {}, turn(), agreement=[pair("sufficiency_vs_answerable", True)])]
    block = metrics.compute(metrics.samples(rows), HIT_K)["judge"]
    assert block["agreement"] == {"value": 0.6667, "n": 3} and block["agreement:sufficiency_vs_answerable"] == {"value": 1.0, "n": 2}
    assert block["judgments_for_review"] == {"value": 1, "n": 3} and block["judgments_not_judged"] == {"value": 1, "n": 3}


# ---------------------------------------------------------------- the regression diff

def test_diff_lists_newly_failing_newly_passing_and_metric_deltas():
    first = [result("KB-01", "knowledge", {}, turn(), passed=True), result("KB-02", "knowledge", {}, turn(), passed=False), result("KB-03", "knowledge", {}, turn(), passed=True),
             result("OLD", "knowledge", {}, turn(), passed=True)]
    second = [result("KB-01", "knowledge", {}, turn(), checks=[("must_contain", False), ("outcome", True)], passed=False), result("KB-02", "knowledge", {}, turn(), passed=True),
              result("KB-03", "knowledge", {}, turn(), passed=True), result("NEW", "knowledge", {}, turn(), passed=True)]
    cases = diff.diff_runs(first, second)
    assert cases == {"newly_failing": [{"case": "KB-01", "failed": ["must_contain"]}], "newly_passing": ["KB-02"], "only_in_a": ["OLD"], "only_in_b": ["NEW"]}
    a, b = metrics.compute_all(first, HIT_K), metrics.compute_all(second, HIT_K)
    b["overall"]["performance"]["latency_p50_ms"]["value"] = 250.0
    changed = {row["metric"]: row for row in diff.metric_deltas(a, b)}
    assert changed["performance.latency_p50_ms"] == {"metric": "performance.latency_p50_ms", "a": 100.0, "b": 250.0, "delta": 150.0}
    assert "performance.tokens_per_turn" not in changed
    text = "\n".join(diff.diff_lines("run_a", "run_b", cases, list(changed.values())))
    assert "Newly failing (1): KB-01 [must_contain]" in text and "Newly passing (1): KB-02" in text and "latency_p50_ms: 100.0 -> 250.0 (+150.0)" in text


def test_a_case_stopped_by_the_budget_is_neither_failing_nor_passing():
    a = [result("KB-01", "knowledge", {}, turn(), passed=True)]
    b = [{"case_id": "KB-01", "group": "knowledge", "status": "skipped_budget", "passed": None}]
    assert diff.diff_runs(a, b) == {"newly_failing": [], "newly_passing": [], "only_in_a": [], "only_in_b": []}


def test_the_summary_shows_metrics_review_and_judge_lines():
    rows = [result("KB-01", "knowledge", {"answerable": True}, turn(), checks=[("outcome", True), ("judge_groundedness", None)], passed=True)]
    rows[0]["needs_review"] = True
    out = metrics.compute_all(rows, load_eval_config().metrics.hit_k)
    lines = runner.summary_lines("run_x", rows, out, "Judge: 3 Jev call(s), 1 cached, spend $0.0001.", "Judge vs human labels: kappa 0.80 on 20 items (x)")
    text = "\n".join(lines)
    assert "Needs review" in text and "KB-01" in text and "Retrieval: hit@1 n/a" in text and "Behaviour: false answers n/a, over-refusal 0%" in text
    assert "Judge: 3 Jev call(s)" in text and "kappa 0.80" in text
