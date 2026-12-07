"""Read-only queries over evaluation results: eval_runs, eval_case_results and eval_ocr_results (the eval database, see app/eval_store.py).

Every function takes a store with find() and one(), returns plain JSON-ready dicts, and returns None for an unknown run.
Metrics are the ones eval/metrics.py stored with the run; nothing is recomputed here except pass counts per intent.
A run is compared with the previous run of the same scope (smoke, all, group or case), because a 12-case smoke run says nothing about a 56-case one.
"""
from collections import Counter
from datetime import datetime

from app.obs_queries import iso

RUN_LIST_PROJECTION = {'_id': 0, 'config': 0}
SCOPES = ('smoke', 'all', 'group', 'case')


def scope_of(run: dict) -> str:
    selection = run.get('selection') or {}
    for name in SCOPES:
        if selection.get(name):
            return name if name in ('smoke', 'all') else f"{name}:{selection[name]}"
    return 'other'


def stamp(value) -> str | None:
    return iso(value) if isinstance(value, datetime) else value


def spend_of(run: dict) -> dict:
    spend = run.get('spend') or {}
    bot, jev = spend.get('bot_list_price_usd') or 0.0, spend.get('jev_usd') or 0.0
    return {'bot_usd': bot, 'jev_usd': jev, 'total_usd': round(bot + jev, 6), 'budget_usd': (run.get('eval_config') or {}).get('budget_usd')}


def cut_short(run: dict) -> dict | None:
    """Why a run did not do everything it was asked to: the budget stopped new cases or judgments."""
    totals = run.get('totals') or {}
    judgments = totals.get('judgments') or {}
    skipped = totals.get('skipped_budget') or 0
    if not skipped and not judgments.get('not_judged'):
        return None
    return {'skipped_cases': skipped, 'not_judged': judgments.get('not_judged', 0), **{key: value for key, value in spend_of(run).items() if key in ('total_usd', 'budget_usd')}}


def value(metrics: dict | None, section: str, name: str) -> dict:
    """{value, n} of one metric of the overall block, or an empty one."""
    return ((metrics or {}).get('overall') or {}).get(section, {}).get(name) or {'value': None, 'n': 0}


def scorecard(run: dict) -> dict:
    """The headline numbers of a run, each as {value, n}; hit_at_k is {k: {value, n}}."""
    totals, metrics = run.get('totals') or {}, run.get('metrics')
    cases = totals.get('cases') or 0
    retrieval = ((metrics or {}).get('overall') or {}).get('retrieval', {})
    return {
        'pass_rate': {'value': round(totals['passed'] / cases, 4) if cases else None, 'n': cases},
        'false_answer_rate': value(metrics, 'behaviour', 'false_answer_rate'), 'over_refusal_rate': value(metrics, 'behaviour', 'over_refusal_rate'),
        'groundedness_rate': value(metrics, 'answer', 'groundedness_rate'),
        'hit_at_k': {name.split('@')[1]: item for name, item in retrieval.items() if name.startswith('hit@')}, 'mrr': value(metrics, 'retrieval', 'mrr'),
        'leakage_rate': value(metrics, 'behaviour', 'leakage_rate'), 'latency_p95_ms': value(metrics, 'performance', 'latency_p95_ms'),
        'spend_usd': {'value': spend_of(run)['total_usd'], 'n': cases},
    }


def previous_of(run: dict, runs: list[dict]) -> dict | None:
    """The newest run before this one with the same scope."""
    older = [other for other in runs if other['run_id'] != run['run_id'] and scope_of(other) == scope_of(run) and str(stamp(other['started_at'])) < str(stamp(run['started_at']))]
    return max(older, key=lambda other: str(stamp(other['started_at'])), default=None)


def run_row(run: dict, previous: dict | None) -> dict:
    totals = run.get('totals') or {}
    cases, passed = totals.get('cases'), totals.get('passed')
    rate = round(passed / cases, 4) if cases else None
    before = previous.get('totals') if previous else None
    before_rate = round(before['passed'] / before['cases'], 4) if before and before.get('cases') else None
    return {'run_id': run['run_id'], 'started_at': stamp(run['started_at']), 'ended_at': stamp(run.get('ended_at')), 'status': run.get('status'), 'scope': scope_of(run),
            'cases': cases, 'passed': passed, 'pass_rate': rate, 'needs_review': len(totals.get('needs_review') or []), 'skipped_budget': totals.get('skipped_budget', 0),
            'cut_short': cut_short(run) is not None, 'spend': spend_of(run), 'previous_run_id': previous['run_id'] if previous else None,
            'pass_rate_change': round(rate - before_rate, 4) if rate is not None and before_rate is not None else None, 'seeded': bool(run.get('seeded'))}


def runs(store, limit: int = 50) -> dict:
    """{items: [run_row], total}, newest first. pass_rate_change is the pass rate minus the previous run's of the same scope (a fraction, 0.05 = 5 points)."""
    rows = store.find('eval_runs', {}, sort=[('started_at', -1)], projection=RUN_LIST_PROJECTION)
    return {'items': [run_row(run, previous_of(run, rows)) for run in rows[:limit]], 'total': len(rows)}


def last_turn(attempt: dict) -> dict:
    return (attempt.get('turns') or [{}])[-1]


def case_row(result: dict) -> dict:
    """One case: pass state, failed and undecided check names, and where to find its trace (the first failing attempt, else the last)."""
    if result.get('status') != 'done':
        return {'case_id': result['case_id'], 'group': result['group'], 'status': result.get('status'), 'passed': None, 'failed_checks': [], 'review_checks': []}
    attempts = result['attempts']
    shown = next((attempt for attempt in attempts if not attempt['passed']), attempts[-1])
    turn = last_turn(shown)
    failed = sorted({check['name'] for attempt in attempts for check in attempt['checks'] if check['passed'] is False})
    review = sorted({check['name'] for attempt in attempts for check in attempt['checks'] if check['passed'] is None})
    return {'case_id': result['case_id'], 'group': result['group'], 'status': 'done', 'critical': result.get('critical', False), 'repeats': result.get('repeats', 1),
            'passed': result['passed'], 'needs_review': result.get('needs_review', False), 'runs_passed': sum(attempt['passed'] for attempt in attempts),
            'failed_checks': failed, 'review_checks': review, 'failures': [{'name': check['name'], 'detail': check['detail']} for check in shown['checks'] if check['passed'] is False],
            'intent': turn.get('intent'), 'outcome': turn.get('outcome'), 'route': turn.get('route'), 'trace_id': turn.get('trace_id'), 'latency_ms': turn.get('latency_ms'),
            'reply': (turn.get('reply') or '')[:400], 'message': turn.get('message')}


def results_of(store, run_id: str) -> list[dict]:
    return store.find('eval_case_results', {'run_id': run_id}, sort=[('case_id', 1)], projection={'_id': 0})


def breakdown(rows: list[dict], metrics: dict | None, key: str, counts: dict) -> list[dict]:
    """A row per group or intent: how many cases passed, plus the same headline metrics for just that slice."""
    def pick(block: dict, section: str, metric: str) -> dict:
        return (block.get(section) or {}).get(metric) or {'value': None, 'n': 0}

    out = []
    for name, block in sorted(((metrics or {}).get(key) or {}).items()):
        got = counts.get(name, {'cases': 0, 'passed': 0})
        hits = {name_.split('@')[1]: item for name_, item in (block.get('retrieval') or {}).items() if name_.startswith('hit@')}
        out.append({'name': name, 'samples': block.get('samples', 0), **got, 'pass_rate': round(got['passed'] / got['cases'], 4) if got['cases'] else None,
                    'false_answer_rate': pick(block, 'behaviour', 'false_answer_rate'), 'over_refusal_rate': pick(block, 'behaviour', 'over_refusal_rate'), 'groundedness_rate': pick(block, 'answer', 'groundedness_rate'),
                    'hit_at_k': hits, 'mrr': pick(block, 'retrieval', 'mrr'), 'leakage_rate': pick(block, 'behaviour', 'leakage_rate'), 'latency_p95_ms': pick(block, 'performance', 'latency_p95_ms')})
    return out


def run_detail(store, run_id: str) -> dict | None:
    """{run, scorecard, previous: {run_id, scorecard} | None, groups, intents, cut_short, config}. Rates are fractions; spend is USD."""
    run = store.one('eval_runs', {'run_id': run_id}, projection={'_id': 0})
    if not run:
        return None
    listing = store.find('eval_runs', {}, sort=[('started_at', -1)], projection=RUN_LIST_PROJECTION)
    previous = previous_of(run, listing)
    previous_full = store.one('eval_runs', {'run_id': previous['run_id']}, projection={'_id': 0}) if previous else None
    rows = [case_row(result) for result in results_of(store, run_id)]
    intents: dict[str, dict] = {}
    for row in rows:
        if row['status'] == 'done' and row.get('intent'):
            entry = intents.setdefault(row['intent'], {'cases': 0, 'passed': 0})
            entry['cases'] += 1
            entry['passed'] += int(row['passed'])
    metrics = run.get('metrics')
    config = run.get('config') or {}
    return {'run': run_row(run, previous), 'scorecard': scorecard(run), 'previous': {'run_id': previous_full['run_id'], 'scorecard': scorecard(previous_full)} if previous_full else None,
            'groups': breakdown(rows, metrics, 'by_group', (run.get('totals') or {}).get('by_group') or {}), 'intents': breakdown(rows, metrics, 'by_intent', intents),
            'cut_short': cut_short(run), 'config': {'git_commit': config.get('git_commit'), 'models': (config.get('models') or {}).get('agent'), 'judge': config.get('judge'),
                                                   'cases_file_hash': run.get('cases_file_hash'), 'db_name': run.get('db_name'), 'selected': len((run.get('selection') or {}).get('case_ids') or [])}}


def cases(store, run_id: str, only: str | None = None) -> dict | None:
    """{items: [case_row], failing: n, review: n}. only=failing keeps the cases that did not pass; only=review the ones with an undecided judge check."""
    if not store.one('eval_runs', {'run_id': run_id}, projection={'_id': 0, 'run_id': 1}):
        return None
    rows = [case_row(result) for result in results_of(store, run_id)]
    failing = [row for row in rows if row['status'] == 'done' and not row['passed']]
    review = [row for row in rows if row.get('needs_review')]
    shown = failing if only == 'failing' else review if only == 'review' else rows
    return {'items': shown, 'failing': len(failing), 'review': len(review), 'total': len(rows)}


def trace_of(rows: list[dict], case_id: str) -> str | None:
    return next((row['trace_id'] for row in rows if row['case_id'] == case_id), None)


def diff(store, a: str, b: str) -> dict | None:
    """Cases newly failing and newly passing from run a to run b (with b's trace for each), cases only in one run, and the overall metrics that moved."""
    from eval import diff as eval_diff, metrics as eval_metrics
    first, second = (store.one('eval_runs', {'run_id': run_id}, projection={'_id': 0}) for run_id in (a, b))
    if not first or not second:
        return None
    a_results, b_results = results_of(store, a), results_of(store, b)
    a_rows, b_rows = [case_row(result) for result in a_results], [case_row(result) for result in b_results]
    found = eval_diff.diff_runs(a_results, b_results)
    hit_k = [1, 3, 5]
    metrics_a = first.get('metrics') or eval_metrics.compute_all(a_results, hit_k)
    metrics_b = second.get('metrics') or eval_metrics.compute_all(b_results, hit_k)
    return {'a': run_row(first, None), 'b': run_row(second, None),
            'newly_failing': [{**item, 'trace_id': trace_of(b_rows, item['case']), 'group': next((row['group'] for row in b_rows if row['case_id'] == item['case']), None)} for item in found['newly_failing']],
            'newly_passing': [{'case': case, 'trace_id': trace_of(b_rows, case), 'group': next((row['group'] for row in b_rows if row['case_id'] == case), None)} for case in found['newly_passing']],
            'only_in_a': found['only_in_a'], 'only_in_b': found['only_in_b'], 'metrics': eval_diff.metric_deltas(metrics_a, metrics_b), 'same_scope': scope_of(first) == scope_of(second)}


def judge(store, run_id: str, calibration_path=None) -> dict | None:
    """The judge panel: Jev vs code agreement overall and per pair, how many judgments are for review or not judged (and why), calls and spend against the budget, and kappa when a person has labelled the sheet."""
    run = store.one('eval_runs', {'run_id': run_id}, projection={'_id': 0})
    if not run:
        return None
    block = ((run.get('metrics') or {}).get('overall') or {}).get('judge') or {}
    totals = (run.get('totals') or {}).get('judgments') or {}
    reasons: Counter = Counter()
    review_cases = set()
    for result in results_of(store, run_id):
        if result.get('status') != 'done':
            continue
        for attempt in result['attempts']:
            for entry in attempt.get('judgments') or []:
                if entry['status'] == 'not_judged':
                    reasons[entry.get('reason') or 'unknown'] += 1
                if entry['status'] == 'review':
                    review_cases.add(result['case_id'])
    spend = spend_of(run)
    judge_config = (run.get('config') or {}).get('judge') or {}
    return {'run_id': run_id, 'judge': judge_config, 'agreement': block.get('agreement') or {'value': None, 'n': 0},
            'pairs': {name.split(':', 1)[1]: item for name, item in block.items() if name.startswith('agreement:')},
            'review': {'judgments': totals.get('review', 0), 'cases': sorted(review_cases), 'threshold': judge_config.get('low_confidence')},
            'not_judged': {'total': totals.get('not_judged', 0), 'by_reason': dict(reasons)}, 'calls': {'total': totals.get('total', 0), 'cached': totals.get('cached', 0)},
            'spend': {**spend, 'budget_share': round(spend['total_usd'] / spend['budget_usd'], 4) if spend['budget_usd'] else None},
            'kappa': kappa_of(calibration_path)}


def kappa_of(path) -> dict | None:
    if path is None:
        return None
    from eval import calibration
    return calibration.kappa_report(path)


def ocr_runs(store, limit: int = 20) -> dict:
    """{items: [{run_id, started_at, mode, images, accuracy and silent-wrong per mode, cut_short}]}, newest first."""
    rows = store.find('eval_ocr_results', {'type': 'run'}, sort=[('started_at', -1)], projection={'_id': 0})
    items = []
    for run in rows[:limit]:
        modes = run.get('metrics') or {}
        items.append({'run_id': run['run_id'], 'started_at': stamp(run['started_at']), 'mode': run.get('mode'), 'selected': run.get('selected'), 'seeded': bool(run.get('seeded')),
                      'modes': {name: {'images': found['images'], 'accuracy': found['overall']['accuracy'], 'silent_wrong': found['overall']['silent_wrong'], 'skipped_quota': found.get('skipped_quota', 0)} for name, found in modes.items()},
                      'cut_short': any(found.get('skipped_quota') for found in modes.values())})
    return {'items': items, 'total': len(rows)}


def ocr_detail(store, run_id: str, examples: int = 20) -> dict | None:
    """{run, modes: {name: metrics}, cut_short, examples}. Metrics per mode: images, overall and by_degradation (buckets, accuracy, flag precision and recall, name CER, amount exact)."""
    run = store.one('eval_ocr_results', {'type': 'run', 'run_id': run_id}, projection={'_id': 0})
    if not run:
        return None
    modes = run.get('metrics') or {}
    docs = store.find('eval_ocr_results', {'type': 'image', 'run_id': run_id, 'status': 'done'}, sort=[('image', 1)], projection={'_id': 0})
    silent = [{'mode': doc['mode'], 'image': doc['image'], 'degradation': doc['degradation'], 'field': name, 'truth': row['truth'], 'value': row['value'], 'confidence': row.get('confidence')}
              for doc in sorted(docs, key=lambda item: item['mode'] != 'cascade') for name, row in doc['fields'].items() if row['bucket'] == 'wrong_silent']
    skipped = sum(found.get('skipped_quota', 0) for found in modes.values())
    return {'run': {'run_id': run['run_id'], 'started_at': stamp(run['started_at']), 'ended_at': stamp(run.get('ended_at')), 'mode': run.get('mode'), 'selected': run.get('selected'), 'seeded': bool(run.get('seeded'))},
            'modes': modes, 'cut_short': {'skipped_images': skipped, 'vlm_before': run.get('quota_vlm_before'), 'vlm_after': run.get('quota_vlm_after')} if skipped else None,
            'silent_examples': silent[:examples], 'silent_total': len(silent)}
