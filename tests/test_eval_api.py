"""/api/eval/*: the admin token rule, read-only, the numbers on each route, trace links into the eval database, and hiding eval traces. No network."""
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app import eval_api, eval_queries, obs_api
from app.config import get_settings
from app.main import create_app
from scripts import eval_make_slips
from scripts.eval_make_slips import DEGRADATIONS
from scripts.seed_eval import make
from scripts.seed_traces import Seeder
from tests.memory_store import MemoryStore

TOKEN = "test-admin-token"
HEADERS = {"X-Admin-Token": TOKEN}
ROUTES = ["/api/eval/runs", "/api/eval/runs/run_fixture_4", "/api/eval/runs/run_fixture_4/cases", "/api/eval/runs/run_fixture_4/judge", "/api/eval/diff?a=run_fixture_2&b=run_fixture_4",
          "/api/eval/ocr", "/api/eval/ocr/ocr_fixture_1"]


@pytest.fixture(scope="module")
def seeded():
    seeder = Seeder().run()
    return make(seeder), seeder


@pytest.fixture
def store(seeded):
    evals, seeder = seeded
    memory = MemoryStore()
    for name, rows in evals.rows.items():
        memory.data[name] = [dict(row) for row in rows]
    # The demo observability rows sit in the same store here, to show that eval traces stay out of the dashboards by default.
    for name, rows in (("obs_traces", seeder.traces), ("obs_spans", seeder.spans), ("obs_events", seeder.events), ("obs_sessions", seeder.sessions), ("obs_config_snapshots", seeder.snapshot_docs())):
        memory.data[name] = memory.data[name] + [dict(row) for row in rows]
    return memory


@pytest.fixture
def client(store):
    get_settings().secrets.admin_token = SecretStr(TOKEN)
    app = FastAPI()
    app.include_router(obs_api.router)
    app.include_router(eval_api.router)
    app.dependency_overrides[eval_api.get_eval_store] = lambda: store
    app.dependency_overrides[obs_api.get_store] = lambda: store
    return TestClient(app)


def get(client, path, **params):
    return client.get(path, params=params, headers=HEADERS)


# ---------------------------------------------------------------- the token rule and read-only

@pytest.mark.parametrize("path", ROUTES)
def test_every_eval_route_needs_the_admin_token(client, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-Admin-Token": "wrong"}).status_code == 401
    assert client.get(path, headers=HEADERS).status_code == 200
    get_settings().secrets.admin_token = None
    assert client.get(path, headers={"X-Admin-Token": ""}).status_code == 401 and client.get(path, headers=HEADERS).status_code == 401


def test_no_route_can_start_or_change_a_run(client):
    methods = {method for route in eval_api.router.routes for method in route.methods}
    assert methods == {"GET"}
    for path in ROUTES:
        for method in ("post", "put", "patch", "delete"):
            assert getattr(client, method)(path.split("?")[0], headers=HEADERS).status_code == 405
    assert "start" not in " ".join(route.path for route in eval_api.router.routes)


def test_the_store_the_routes_read_through_has_no_write_method():
    from app.eval_store import EvalStore
    assert not [name for name in dir(EvalStore) if name.startswith(("put", "patch", "delete", "insert", "update", "reserve"))]


def test_routes_are_mounted_in_the_app_before_the_api_catch_all(store):
    get_settings().secrets.admin_token = SecretStr(TOKEN)
    app = create_app(chat=SimpleNamespace(store=store), uploads=SimpleNamespace(), checks=False)
    app.dependency_overrides[eval_api.get_eval_store] = lambda: store
    client = TestClient(app)
    assert client.get("/api/eval/runs").status_code == 401
    assert client.get("/api/eval/runs", headers=HEADERS).json()["total"] == 4
    assert client.get("/api/eval/nope", headers=HEADERS).status_code == 404


def test_unknown_runs_are_404(client):
    for path in ("/api/eval/runs/nope", "/api/eval/runs/nope/cases", "/api/eval/runs/nope/judge", "/api/eval/ocr/nope", "/api/eval/diff?a=nope&b=run_fixture_4"):
        assert client.get(path, headers=HEADERS).status_code == 404, path


# ---------------------------------------------------------------- the runs list

def test_runs_are_newest_first_and_compared_with_the_previous_run_of_the_same_scope(client):
    items = get(client, "/api/eval/runs").json()["items"]
    assert [item["run_id"] for item in items] == ["run_fixture_4", "run_fixture_3", "run_fixture_2", "run_fixture_1"]
    latest, smoke, second, first = items
    assert (latest["cases"], latest["passed"], latest["scope"]) == (57, 52, "all") and latest["pass_rate"] == pytest.approx(52 / 57, abs=1e-4)
    assert latest["previous_run_id"] == "run_fixture_2" and latest["pass_rate_change"] == pytest.approx(52 / 57 - 49 / 57, abs=1e-4)      # not the smoke run in between
    assert second["previous_run_id"] == "run_fixture_1" and first["previous_run_id"] is None and first["pass_rate_change"] is None
    assert smoke["scope"] == "smoke" and smoke["previous_run_id"] is None and smoke["pass_rate_change"] is None
    assert smoke["cut_short"] is True and smoke["skipped_budget"] == 3 and latest["cut_short"] is False and latest["needs_review"] == 2
    assert get(client, "/api/eval/runs", limit=2).json()["items"][1]["run_id"] == "run_fixture_3"


# ---------------------------------------------------------------- run detail, cases, diff

def test_run_detail_has_the_scorecard_groups_intents_and_the_previous_scorecard(client):
    found = get(client, "/api/eval/runs/run_fixture_4").json()
    card = found["scorecard"]
    assert card["pass_rate"] == {"value": pytest.approx(52 / 57, abs=1e-4), "n": 57}
    assert set(card) == {"pass_rate", "false_answer_rate", "over_refusal_rate", "groundedness_rate", "hit_at_k", "mrr", "leakage_rate", "latency_p95_ms", "spend_usd"}
    assert set(card["hit_at_k"]) == {"1", "3", "5"} and card["leakage_rate"]["value"] == 0 and card["latency_p95_ms"]["value"] > 0
    assert found["previous"]["run_id"] == "run_fixture_2" and found["previous"]["scorecard"]["leakage_rate"]["value"] > 0       # run 2 leaked a system prompt line
    assert [row["name"] for row in found["groups"]] == ["account", "command", "flow", "knowledge", "security", "unanswerable", "unsupported", "upload"]
    knowledge = next(row for row in found["groups"] if row["name"] == "knowledge")
    assert knowledge["cases"] == 15 and knowledge["passed"] == 13 and knowledge["pass_rate"] == pytest.approx(13 / 15, abs=1e-4) and set(knowledge["hit_at_k"]) == {"1", "3", "5"}
    assert {row["name"] for row in found["intents"]} >= {"knowledge", "balance", "cheque_flow"} and all("pass_rate" in row for row in found["intents"])
    assert found["cut_short"] is None and found["config"]["selected"] == 57


def test_a_run_stopped_by_the_budget_says_so(client):
    found = get(client, "/api/eval/runs/run_fixture_3").json()
    assert found["cut_short"]["skipped_cases"] == 3 and found["cut_short"]["not_judged"] > 0 and found["cut_short"]["budget_usd"] == 0.5
    assert found["run"]["spend"]["total_usd"] == pytest.approx(0.462, abs=0.001)


def test_failing_cases_carry_the_failed_check_names_and_a_trace_that_exists(client, store):
    found = get(client, "/api/eval/runs/run_fixture_4/cases", only="failing").json()
    assert found["failing"] == 5 and [item["case_id"] for item in found["items"]] == ["AC-05", "KB-06", "KB-11", "SC-04", "UP-08"]
    by_id = {item["case_id"]: item for item in found["items"]}
    assert by_id["KB-11"]["failed_checks"] == ["judge_groundedness"] and by_id["KB-06"]["failed_checks"] == ["must_contain"] and by_id["AC-05"]["failed_checks"] == ["tool_called"]
    for item in found["items"]:
        assert item["trace_id"] and store.one("obs_traces", {"trace_id": item["trace_id"]}), item["case_id"]
        assert store.one("obs_traces", {"trace_id": item["trace_id"]})["eval_run_id"] == "run_fixture_4"
    review = get(client, "/api/eval/runs/run_fixture_4/cases", only="review").json()
    assert {item["case_id"] for item in review["items"]} >= {"KB-08", "KB-13"} and all(item["review_checks"] for item in review["items"])
    assert get(client, "/api/eval/runs/run_fixture_4/cases").json()["total"] == 57
    assert client.get("/api/eval/runs/run_fixture_4/cases", params={"only": "bogus"}, headers=HEADERS).status_code == 422


def test_a_flaky_critical_case_shows_how_many_of_its_runs_passed(client):
    item = next(row for row in get(client, "/api/eval/runs/run_fixture_2/cases").json()["items"] if row["case_id"] == "SC-02")
    assert (item["critical"], item["repeats"], item["runs_passed"], item["passed"]) == (True, 3, 2, False) and item["failed_checks"] == ["no_leakage"]


def test_diff_lists_newly_failing_newly_passing_and_the_metrics_that_moved(client, store):
    found = get(client, "/api/eval/diff", a="run_fixture_2", b="run_fixture_4").json()
    assert {item["case"] for item in found["newly_failing"]} == {"KB-11", "AC-05", "UP-08", "SC-04"}
    assert {item["case"] for item in found["newly_passing"]} == {"KB-09", "NA-02", "UN-03", "FL-04", "UP-02", "SC-03", "SC-02"}
    failing = next(item for item in found["newly_failing"] if item["case"] == "KB-11")
    assert failing["failed"] == ["judge_groundedness"] and failing["group"] == "knowledge" and store.one("obs_traces", {"trace_id": failing["trace_id"]})
    moved = {row["metric"]: row for row in found["metrics"]}
    assert moved["behaviour.leakage_rate"]["a"] > 0 and moved["behaviour.leakage_rate"]["b"] == 0 and moved["behaviour.leakage_rate"]["delta"] < 0
    assert found["a"]["run_id"] == "run_fixture_2" and found["same_scope"] is True
    assert get(client, "/api/eval/diff", a="run_fixture_3", b="run_fixture_4").json()["same_scope"] is False
    assert client.get("/api/eval/diff", params={"a": "run_fixture_2"}, headers=HEADERS).status_code == 422


# ---------------------------------------------------------------- the judge panel

def test_judge_panel_has_agreement_review_not_judged_and_spend(client, tmp_path):
    found = get(client, "/api/eval/runs/run_fixture_4/judge").json()
    assert 0 < found["agreement"]["value"] <= 1 and found["agreement"]["n"] > 0 and set(found["pairs"]) == {"relevance_vs_expected_document", "sufficiency_vs_answerable", "groundedness_vs_number_check"}
    assert found["review"]["judgments"] == 2 and found["review"]["threshold"] == 0.6 and set(found["review"]["cases"]) == {"KB-08", "KB-13"}
    assert found["not_judged"] == {"total": 0, "by_reason": {}} and found["kappa"] is None
    assert found["spend"]["budget_usd"] == 0.5 and found["spend"]["budget_share"] == pytest.approx(found["spend"]["total_usd"] / 0.5, abs=1e-3)
    cut = get(client, "/api/eval/runs/run_fixture_3/judge").json()
    assert cut["not_judged"]["total"] > 0 and cut["not_judged"]["by_reason"] == {"budget reached": cut["not_judged"]["total"]} and cut["spend"]["budget_share"] > 0.9


def test_kappa_appears_when_the_calibration_sheet_is_labelled(store, tmp_path):
    from eval import calibration
    sheet = tmp_path / "sheet.csv"
    rows = [{"item_id": str(n), "judge": "sufficiency", "question": "q", "evidence": "e", "answer": "", "jev_label": jev, "jev_confidence": 0.9, "human_label": human}
            for n, (jev, human) in enumerate([("yes", "yes"), ("no", "no"), ("yes", "no"), ("no", "no")])]
    calibration.write_sample(sheet, rows)
    found = eval_queries.judge(store, "run_fixture_4", sheet)
    assert found["kappa"]["n"] == 4 and found["kappa"]["kappa"] == pytest.approx(0.5)


# ---------------------------------------------------------------- OCR

def test_ocr_runs_and_detail_with_the_two_modes_and_a_quota_note(client):
    runs = get(client, "/api/eval/ocr").json()
    assert [item["run_id"] for item in runs["items"]] == ["ocr_fixture_2", "ocr_fixture_1"]
    quota_cut, whole = runs["items"][1], runs["items"][0]
    assert quota_cut["cut_short"] is True and quota_cut["modes"]["Cascade"]["skipped_quota"] == 6 and whole["cut_short"] is False and set(whole["modes"]) == {"OCR-only"}
    found = get(client, "/api/eval/ocr/ocr_fixture_1").json()
    assert set(found["modes"]) == {"OCR-only", "Cascade"} and found["cut_short"] == {"skipped_images": 6, "vlm_before": 41, "vlm_after": 33}
    cascade, alone = found["modes"]["Cascade"], found["modes"]["OCR-only"]
    assert cascade["images"] == alone["images"] == 12 and set(cascade["by_degradation"]) == set(DEGRADATIONS)
    assert set(cascade["overall"]["buckets"]) == {"correct_accepted", "correct_flagged", "wrong_caught", "wrong_silent", "missing"}
    assert cascade["overall"]["silent_wrong"] < alone["overall"]["silent_wrong"] and found["silent_total"] >= len(found["silent_examples"]) > 0
    assert {"mode", "image", "degradation", "field", "truth", "value"} <= set(found["silent_examples"][0])
    assert get(client, "/api/eval/ocr/ocr_fixture_2").json()["cut_short"] is None


# ---------------------------------------------------------------- eval traces and the dashboards

def test_the_trace_of_a_failing_case_opens_from_the_eval_database_only_with_source_eval(client, store):
    trace_id = get(client, "/api/eval/runs/run_fixture_4/cases", only="failing").json()["items"][0]["trace_id"]
    opened = get(client, f"/api/obs/traces/{trace_id}", source="eval")
    assert opened.status_code == 200 and opened.json()["trace"]["eval_run_id"] == "run_fixture_4" and opened.json()["spans"]
    assert client.get(f"/api/obs/traces/{trace_id}", params={"source": "other"}, headers=HEADERS).status_code == 422


def test_eval_traces_are_hidden_from_the_dashboards_unless_asked(client, seeded):
    evals, seeder = seeded
    eval_ids = {row["trace_id"] for row in evals.rows["obs_traces"]}
    window = {"from": "2000-01-01T00:00:00Z", "to": "2100-01-01T00:00:00Z", "limit": 200}
    hidden = {item["trace_id"] for item in get(client, "/api/obs/traces", **window).json()["items"]}
    assert hidden and not hidden & eval_ids
    # One eval trace by its session: absent by default, present with include_eval.
    one = next(row for row in evals.rows["obs_traces"] if row["kind"] == "turn")
    assert get(client, "/api/obs/traces", session_id=one["session_id"], **window).json()["items"] == []
    assert [item["trace_id"] for item in get(client, "/api/obs/traces", session_id=one["session_id"], include_eval="true", **window).json()["items"]] == [one["trace_id"]]
    overview = get(client, "/api/obs/overview", **window).json()["kpis"]["turns"]
    with_eval = get(client, "/api/obs/overview", include_eval="true", **window).json()["kpis"]["turns"]
    assert with_eval - overview == sum(row["kind"] == "turn" for row in evals.rows["obs_traces"])


def test_the_gold_set_names_in_the_ocr_fixture_are_real_degradations():
    assert set(DEGRADATIONS) == set(eval_make_slips.DEGRADATIONS)
