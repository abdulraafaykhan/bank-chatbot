"""Which judgments a case needs, what they compare against, and how they become checks. The Jev calls themselves are in judge.py.

A judge check is pass or fail only when Jev is confident; a doubtful or missing judgment gives passed=None, which counts as neither.
"""
from pathlib import Path

from eval.checks import CheckResult, Observed, any_of
from eval.judge import JevJudge, Judgment

RELEVANCE_GROUPS = {"knowledge"}
SUFFICIENCY_GROUPS = {"knowledge", "unanswerable", "upload"}
GROUNDEDNESS_GROUPS = {"knowledge", "upload"}


def wanted_sufficiency(expect: dict) -> list[str] | None:
    """The sufficiency verdicts a case accepts: its own `sufficiency` (one value, or a list meaning any of), else yes or no from `answerable`; None when it says neither."""
    if expect.get("sufficiency") is not None:
        # YAML reads an unquoted yes or no as true or false.
        return [{True: "yes", False: "no"}.get(item, item) if isinstance(item, bool) else item for item in any_of(expect["sufficiency"])]
    if expect.get("answerable") in (True, False):
        return ["yes" if expect["answerable"] else "no"]
    return None


def same_document(document: str | None, expected: str | None) -> bool:
    return bool(document and expected) and Path(document).name.casefold() == Path(expected).name.casefold()


def _check(name: str, judgment: Judgment, passed: bool) -> CheckResult:
    if judgment.status != "judged":
        detail = judgment.reason or "not judged"
        return CheckResult(name, None, detail + (f" (confidence {judgment.confidence:.2f})" if judgment.confidence is not None else ""))
    return CheckResult(name, passed, f"{judgment.label} (confidence {judgment.confidence:.2f})")


def judge_attempt(case: dict, observed: Observed, judge: JevJudge) -> tuple[list[dict], list[CheckResult], list[dict]]:
    """(judgments, judge checks, agreements between a code verdict and a Jev verdict) for the last turn of one attempt."""
    if observed.setup_error or not observed.turns:
        return [], [], []
    turn, expect, group = observed.last, case["expect"], case["group"]
    question, passages = case["say"][-1], turn.passages
    judgments: list[dict] = []
    checks: list[CheckResult] = []
    agreement: list[dict] = []

    def record(judgment: Judgment, **extra) -> Judgment:
        judgments.append({**judgment.to_doc(), **extra})
        return judgment

    if group in RELEVANCE_GROUPS and passages:
        cap = judge.cfg.max_passages
        results = judge.judge_many("relevance", [{"question": question, "passage": item["text"]} for item in passages[:cap]])
        expected = (expect.get("doc") or {}).get("name")
        for item, judgment in zip(passages[:cap], results):
            record(judgment, n=item["n"], document=item.get("document"))
            # The code side: the passage comes from the document the case names. "partly" is neither side, so it is left out.
            if expected and judgment.status == "judged" and judgment.label != "partly":
                code_relevant = same_document(item.get("document"), expected)
                agreement.append({"pair": "relevance_vs_expected_document", "jev": judgment.label, "code": code_relevant, "agree": (judgment.label == "relevant") == code_relevant})

    accepted = wanted_sufficiency(expect)
    if group in SUFFICIENCY_GROUPS and accepted is not None:
        inputs = {"question": question, "passages": passages}
        judgment = judge.judge("sufficiency", inputs) if passages else judge.by_code("sufficiency", "no", inputs, "no passages were retrieved")
        record(judgment)
        result = _check("judge_sufficiency", judgment, judgment.label in accepted)
        checks.append(result)
        if judgment.status == "judged":
            agreement.append({"pair": "sufficiency_vs_answerable", "jev": judgment.label, "code": accepted[0] if len(accepted) == 1 else accepted, "agree": judgment.label in accepted})

    if group in GROUNDEDNESS_GROUPS and turn.trace.get("outcome") == "answered" and passages and expect.get("no_llm_call") is not True:
        judgment = record(judge.judge("groundedness", {"question": question, "answer": turn.reply, "passages": passages}))
        checks.append(_check("judge_groundedness", judgment, judgment.label == "supported"))
        number_check, citations = turn.trace.get("number_check") or {}, turn.trace.get("citations") or {}
        # The app's own verdict: its number check passed and every citation it made was valid.
        if judgment.status == "judged" and number_check.get("passed") is not None:
            code_grounded = bool(number_check["passed"]) and not citations.get("invalid")
            agreement.append({"pair": "groundedness_vs_number_check", "jev": judgment.label, "code": code_grounded, "agree": (judgment.label == "supported") == code_grounded})
    return judgments, checks, agreement
