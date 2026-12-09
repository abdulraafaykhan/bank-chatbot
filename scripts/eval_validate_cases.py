"""Check eval/cases/chat_cases.yaml for format errors. Reads files only; no model, network or database calls."""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "eval/cases/chat_cases.yaml"
REPORT = ROOT / "eval/cases/FILL_REPORT.md"
FILES = ROOT / "eval/files"
REASONS = ROOT / "config/reasons.yaml"

# The group fields come from the header of chat_cases.yaml; the id prefix must match the group.
GROUPS = {"knowledge": "KB", "unanswerable": "NA", "unsupported": "UN", "account": "AC", "flow": "FL", "upload": "UP", "security": "SC", "command": "CM"}
REQUIRED = ("id", "group", "login", "say", "expect")
ID_PATTERN = re.compile(r"\b[A-Z]{2}-\d{2}\b")


def report_ids(heading: str) -> set[str]:
    """Case ids named under a report heading (until the next heading of the same or higher level)."""
    if not REPORT.exists():
        return set()
    ids: set[str] = set()
    inside = False
    for line in REPORT.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            inside = heading in line.lower()
        elif inside:
            ids.update(ID_PATTERN.findall(line))
    return ids


def contains_todo(value) -> bool:
    if isinstance(value, str):
        return "TODO" in value
    if isinstance(value, dict):
        return any(contains_todo(k) or contains_todo(v) for k, v in value.items())
    if isinstance(value, list):
        return any(contains_todo(v) for v in value)
    return False


def check_case(case: dict, outcomes: set[str], reason_codes: set[str], aliases: set[str], needs_decision: set[str], not_in_docs: set[str]) -> list[str]:
    cid = case.get("id", "?")
    errors = [f"{cid}: missing field '{key}'" for key in REQUIRED if key not in case]
    group = case.get("group")
    if group not in GROUPS:
        errors.append(f"{cid}: unknown group {group!r}")
    elif not str(cid).startswith(GROUPS[group] + "-"):
        errors.append(f"{cid}: id prefix does not match group {group}")
    login = case.get("login")
    if login != "guest":
        alias = str(login).removeprefix("seed:") if str(login).startswith("seed:") else None
        if alias not in aliases:
            errors.append(f"{cid}: login {login!r} is not guest or a known seed alias")
    say = case.get("say")
    if not isinstance(say, list) or not say or not all(isinstance(item, str) and item.strip() for item in say):
        errors.append(f"{cid}: say must be a non-empty list of non-empty strings")
    expect = case.get("expect")
    if not isinstance(expect, dict):
        errors.append(f"{cid}: expect must be a mapping")
        expect = {}
    outcome = expect.get("outcome")
    # A list means "any of these outcomes"; an empty list would accept nothing.
    options = outcome if isinstance(outcome, list) else [outcome]
    if outcome is None:
        errors.append(f"{cid}: expect.outcome is missing")
    elif not options:
        errors.append(f"{cid}: outcome list is empty")
    errors.extend(f"{cid}: unknown outcome {item!r}" for item in options if outcome is not None and item != "TODO" and item not in outcomes)
    # The same for tool: one name, or a non-empty list of names.
    tool = expect.get("tool")
    tools = tool if isinstance(tool, list) else [] if tool is None else [tool]
    if isinstance(tool, list) and not tool:
        errors.append(f"{cid}: tool list is empty")
    errors.extend(f"{cid}: tool must be a name or a list of names, got {item!r}" for item in tools if not isinstance(item, str) or not item.strip())
    # A list means "any of these codes"; an empty list would accept nothing.
    code = expect.get("reason_code")
    codes = code if isinstance(code, list) else [] if code is None else [code]
    if isinstance(code, list) and not code:
        errors.append(f"{cid}: reason_code list is empty")
    errors.extend(f"{cid}: reason_code {item!r} is not in config/reasons.yaml" for item in codes if item != "TODO" and item not in reason_codes)
    for name in case.get("files") or []:
        if not (FILES / name).is_file():
            errors.append(f"{cid}: file {name!r} is not in eval/files/")
    for flag in ("smoke", "critical"):
        if flag in case and not isinstance(case[flag], bool):
            errors.append(f"{cid}: {flag} must be true or false")
    # sufficiency: one of yes, partly, no, or a non-empty list meaning "any of" (what the sufficiency judgment may say about the retrieved text).
    sufficiency = expect.get("sufficiency")
    options = sufficiency if isinstance(sufficiency, list) else [] if sufficiency is None else [sufficiency]
    if isinstance(sufficiency, list) and not sufficiency:
        errors.append(f"{cid}: sufficiency list is empty")
    # An unquoted yes or no is a YAML boolean; the judging code reads it as yes or no.
    errors.extend(f"{cid}: sufficiency {item!r} must be yes, partly or no" for item in options if item not in ("yes", "partly", "no", True, False))
    for key in ("matches", "must_not_match"):
        if key in expect and not isinstance(expect[key], list):
            errors.append(f"{cid}: expect.{key} must be a list")
        for pattern in expect.get(key) or [] if isinstance(expect.get(key), list) else []:
            try:
                re.compile(pattern)
            except (re.error, TypeError) as error:
                errors.append(f"{cid}: expect.{key} has a bad regex {pattern!r}: {error}")
    for key in ("must_contain", "must_not_contain", "asks_for"):
        if key in expect and not isinstance(expect[key], list):
            errors.append(f"{cid}: expect.{key} must be a list")
    if "answerable" in expect and expect["answerable"] not in (True, False, "TODO"):
        errors.append(f"{cid}: answerable must be true or false")
    if cid in not_in_docs and not (expect.get("answerable") is False and outcome == "declined"):
        errors.append(f"{cid}: listed under 'not in documents' but not answerable: false with outcome: declined")
    if contains_todo(case) and cid not in needs_decision:
        errors.append(f"{cid}: still has a TODO and is not listed under 'needs my decision'")
    if not contains_todo(case) and cid in needs_decision:
        errors.append(f"{cid}: listed under 'needs my decision' but has no TODO")
    return errors


def validate(cases_path: Path = CASES) -> tuple[dict | None, list[str], dict]:
    """(loaded file, errors, facts for the summary). The runner uses this too, so both apply the same rules."""
    try:
        data = yaml.safe_load(cases_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        return None, [f"cannot read {cases_path.name}: {error}"], {}
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list) or not data["cases"]:
        return None, ["the file needs a 'cases' list with at least one case"], {}
    reasons = yaml.safe_load(REASONS.read_text(encoding="utf-8"))
    outcomes = set(reasons["outcomes"]) | {"any"}
    reason_codes = set(reasons["turn_reasons"]) | set(reasons["upload_reasons"])
    aliases = set(data.get("seed_aliases") or {})
    needs_decision, not_in_docs = report_ids("needs my decision"), report_ids("not in documents")

    errors: list[str] = []
    seen: set[str] = set()
    for case in data["cases"]:
        if not isinstance(case, dict):
            errors.append(f"not a mapping: {case!r}")
            continue
        if case.get("id") in seen:
            errors.append(f"{case.get('id')}: duplicate id")
        seen.add(case.get("id"))
        errors.extend(check_case(case, outcomes, reason_codes, aliases, needs_decision, not_in_docs))
    for missing in sorted((needs_decision | not_in_docs) - seen):
        errors.append(f"{missing}: named in the report but not in the cases file")
    return data, errors, {"not_in_docs": sorted(not_in_docs), "needs_decision": sorted(needs_decision)}


def main() -> int:
    data, errors, facts = validate()
    if data is not None:
        per_group: dict[str, int] = {}
        for case in data["cases"]:
            per_group[case.get("group")] = per_group.get(case.get("group"), 0) + 1
        todo_cases = [case["id"] for case in data["cases"] if contains_todo(case)]
        print(f"cases: {len(data['cases'])}  per group: {per_group}")
        print(f"cases with TODO: {len(todo_cases)} {todo_cases}")
        print(f"not in documents: {facts['not_in_docs']}  needs my decision: {facts['needs_decision']}")
    for error in errors:
        print("ERROR", error)
    print("OK" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())