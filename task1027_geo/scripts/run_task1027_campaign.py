"""Screen, freeze and supervise a resumable two-role GEO experiment batch."""
import argparse
import collections
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime
from zoneinfo import ZoneInfo

from geo_llm_service import ServiceClient
from run_task1027_pilot import REVIEW, check_review, json_call
from task1027_prepare import GROUPS, canonical_id, digest
from run_official_geo_qwen_reproduction import PAPER_METHOD_NAMES

ROOT = Path(__file__).resolve().parents[2]
CODE_FILES = ('run_task1027_campaign.py', 'run_task1027_pilot.py', 'geo_llm_service.py',
              'geo_brand_metrics.py', 'geo_vendor_rubrics.py', 'evaluate_geo_vendor.py',
              'task1027_prepare.py', 'run_official_geo_qwen_reproduction.py',
              'run_geo_split_model_experiment.py', 'official_geo_prompt_profiles.py',
              'analyze_task1027_formal.py')
CELLS = [(s, t) for s in ('B2B', 'B2C') for t in ('Awareness', 'Consideration', 'Decision', 'Usage')]


def now():
    return datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(timespec='seconds')


def read_rows(path):
    if not path.exists():
        return []
    with path.open() as f:
        return [json.loads(x) for x in f if x.strip()]


def candidate_pool(all_targets, segment, stage, excluded):
    return [m for m in all_targets if (m['segment'], m['journey_stage']) == (segment, stage)
            and m['query_id'] not in excluded]


def atomic_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


def write_rows(path, values):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(''.join(json.dumps(v, ensure_ascii=False) + '\n' for v in values), encoding='utf-8')
    temporary.replace(path)


def review_passes(review):
    if review.get('status') != 'ok':
        return False
    for group, allowed in GROUPS.items():
        target = review['review']['targets'][group]
        if not (target['brand_substantive'] and target['query_relevant']
                and not target['needs_human_review'] and target['category'] in allowed):
            return False
    return True


def public_service_settings(path):
    text = path.read_text()
    def value(label):
        match = re.search(r'^' + re.escape(label) + r'\s*:\s*(.+)$', text, re.I | re.M)
        if not match:
            raise ValueError('missing public service setting')
        return match.group(1).strip().strip('`').rstrip('/')
    return {'endpoint': value('base url'), 'model': value('model name')}


def complete_query(rows, manifest, methods, completions):
    expected = {(g, m) for g in GROUPS for m in ['baseline', *methods]}
    if len(rows) != len(expected) or {(r['group'], r['method']) for r in rows} != expected:
        return False
    return all(r['query_id'] == manifest['query_id'] and r['target'] == manifest['targets'][r['group']]
               and len(r['answers']) == completions and len(r['vendor_evaluations']) == completions
               and len(r['answer_call_keys']) == completions for r in rows)


def worker_command(run_dir, manifest, args):
    job = run_dir / 'queries' / manifest['query_id'].replace(':', '_')
    return [sys.executable, '-u', str(Path(__file__).resolve().parent / 'run_task1027_pilot.py'), '--mode', 'run',
            '--root', str(ROOT / 'task1027'), '--output-dir', str(job),
            '--manifest', str(run_dir / 'targets_frozen.jsonl'),
            '--reviews', str(run_dir / 'target_reviews_frozen.jsonl'),
            '--approvals', str(run_dir / 'target_approvals.json'), '--query-ids', manifest['query_id'],
            '--methods', ','.join(args.methods), '--completions', str(args.completions),
            '--judge-version', 'vendor-v1.3', '--protocol-file', str(run_dir / 'PROTOCOL.md')]


def publish(run_dir, state, selected):
    state['updated_at'] = now()
    all_rows = []
    for m in selected:
        path = run_dir / 'queries' / m['query_id'].replace(':', '_') / 'pilot_results.jsonl'
        try:
            all_rows.extend(read_rows(path))
        except json.JSONDecodeError:
            state.setdefault('read_warnings', {})[m['query_id']] = 'partial result write; retry at next checkpoint'
    write_rows(run_dir / 'results.jsonl', all_rows)
    state['condition_rows_saved'] = len(all_rows)
    state['unique_answer_requests_saved'] = len({k for r in all_rows for k in r['answer_call_keys']})
    state['judge_format_valid'] = sum(v['status'] == 'ok' for r in all_rows for v in r['vendor_evaluations'])
    state['judge_records'] = sum(len(r['vendor_evaluations']) for r in all_rows)
    state['semantic_review_records'] = sum(v.get('semantic_audit', {}).get('status') == 'review_required'
                                           for r in all_rows for v in r['vendor_evaluations'])
    atomic_json(run_dir / 'status.json', state)
    lines = ['# GEO batch progress', '', f"Updated: {state['updated_at']}",
             f"Status: {state['phase']}; supervisor PID: {state['pid']}",
             f"Targets frozen: {len(selected)}; completed: {len(state.get('completed', []))}; failed: {len(state.get('failed', {}))}",
             f"Saved condition rows: {len(all_rows)}; unique answer requests: {state['unique_answer_requests_saved']}",
             f"Judge format valid: {state['judge_format_valid']}/{state['judge_records']}; semantic review records: {state['semantic_review_records']}",
             '', 'This batch is automatically screened, not independently human-verified.',
             'A/B baseline records share answers. Do not treat them as independent query observations.',
             '', '## Active queries']
    lines.extend('- ' + q + ': PID ' + str(p) for q, p in state.get('active', {}).items())
    lines += ['', '## Screening', '```json', json.dumps(state.get('screening', {}), indent=2), '```']
    (run_dir / 'PROGRESS.md').write_text('\n'.join(lines) + '\n')
    return all_rows


def final_report(run_dir, state, rows):
    index = {(r['query_id'], r['group'], r['method']): r for r in rows}
    table = []
    for group in GROUPS:
        for method in state['methods']:
            pairs = [(index[(qid, group, 'baseline')], index[(qid, group, method)])
                     for qid in state['completed'] if (qid, group, method) in index]
            if not pairs:
                continue
            base = sum(b['evaluations']['simple_wordpos']['target_score'] for b, _ in pairs) / len(pairs)
            improved = sum(m['evaluations']['simple_wordpos']['target_score'] for _, m in pairs) / len(pairs)
            def rates(which):
                records = [v for p in pairs for v in p[which]['vendor_evaluations']]
                return {'target_citation': sum(v['deterministic']['target_cited'] for v in records)/len(records),
                        'brand_mention': sum(v['deterministic']['vendor_alias_present'] for v in records)/len(records),
                        'joint': sum(v['source_brand_metrics']['target_brand_cocited'] for v in records)/len(records)}
            table.append({'group': group, 'method': method, 'paired_queries': len(pairs),
                          'baseline_pawc': base, 'method_pawc': improved,
                          'absolute_change': improved-base, 'aggregate_relative_change': improved/base-1 if base else None,
                          'baseline_rates': rates(0), 'method_rates': rates(1)})
    atomic_json(run_dir / 'summary.json', {'state': state, 'paired_effects': table})
    lines = ['# GEO full-method batch report', '', f"Finished: {now()}; state: {state['phase']}",
             f"Model: supplied DeepSeek service; {len(state['methods'])} original GEO methods, whole-page treatments; see campaign.json for completions.",
             'Scope: A=official/merchant; B=review/forum; same selected brand per query; all ten sources retained.',
             'Selection used pre-answer automatic source review, NOT independent human verification. Known invalid or uncertain pairs were excluded.',
             'See PROTOCOL.md and campaign.json for prior-query exclusions; method selection remains exploratory, not a confirmatory claim.',
             'Source position, content, sentiment and length differ. Do not claim causal source-role or B2B/B2C effects.',
             'LLM recommendation/factuality are exploratory; explicit-name semantic disagreements remain flagged.',
             '', '| Group | Method | Query pairs | Baseline PAWC | Method PAWC | Delta pp | Brand mention baseline → method | Joint baseline → method |',
             '|---|---|---:|---:|---:|---:|---|---|']
    for r in table:
        lines.append(f"| {r['group']} | {r['method']} | {r['paired_queries']} | {100*r['baseline_pawc']:.2f} | "
                     f"{100*r['method_pawc']:.2f} | {100*r['absolute_change']:+.2f} | "
                     f"{r['baseline_rates']['brand_mention']:.1%} → {r['method_rates']['brand_mention']:.1%} | "
                     f"{r['baseline_rates']['joint']:.1%} → {r['method_rates']['joint']:.1%} |")
    lines += ['', 'Complete prompts, raw outputs, usage, retries and finish reasons: queries/*/service_calls.jsonl.',
              'Per-answer metrics and semantic flags: results.jsonl. Code/input/config hashes: campaign.json.',
              'Query failures, if any, are excluded from paired tables and explicitly listed in status.json; failed judges are not counted as successful labels.',
              'No recommendation superiority or factual safety is established merely by exposure improvements.']
    (run_dir / 'REPORT.md').write_text('\n'.join(lines) + '\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-dir', required=True)
    p.add_argument('--workers', type=int, default=2)
    p.add_argument('--per-cell', type=int, default=2)
    p.add_argument('--max-screen-per-cell', type=int, default=12)
    p.add_argument('--completions', type=int, default=5)
    p.add_argument('--methods', default=','.join(PAPER_METHOD_NAMES))
    p.add_argument('--exclude-manifest', type=Path,
                   help='JSONL with query_id fields to exclude before source screening')
    p.add_argument('--analysis-output-dir', type=Path,
                   help='write query-clustered analysis to a separate directory after completion')
    p.add_argument('--poll-seconds', type=float, default=15)
    args = p.parse_args(); args.methods = args.methods.split(',')
    if min(args.workers, args.per_cell, args.max_screen_per_cell, args.completions) < 1 or set(args.methods) - set(PAPER_METHOD_NAMES) or len(set(args.methods)) != len(args.methods):
        raise ValueError('invalid campaign configuration')
    run_dir = Path(args.run_dir).resolve(); run_dir.mkdir(parents=True, exist_ok=True)
    lock = (run_dir / 'supervisor.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    (run_dir / 'supervisor.pid').write_text(str(os.getpid()) + '\n')
    state = {'phase': 'preflight', 'pid': os.getpid(), 'started_at': now(), 'methods': args.methods,
             'completed': [], 'failed': {}, 'active': {}, 'screening': {}}
    selected = []; active = {}; attempts = collections.Counter()
    config_path = run_dir / 'campaign.json'
    try:
        fingerprints = {f: digest((Path(__file__).resolve().parent / f).read_bytes()) for f in CODE_FILES}
        input_paths = [ROOT/'task1027'/f'geo_bench_like_{s}.jsonl' for s in ('b2b', 'b2c')]
        auxiliary_paths = [ROOT/'experiments/task1027'/f for f in ('targets_all.jsonl', 'targets_pilot16.jsonl', 'target_reviews.jsonl')]
        auxiliary_paths += [ROOT/'experiments/task1027/phase2/target_decisions_v1.jsonl', ROOT/'task1027/prompt_classifier.md']
        if args.exclude_manifest:
            auxiliary_paths.append(args.exclude_manifest.resolve())
        input_hashes = {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in input_paths + auxiliary_paths}
        service_settings = public_service_settings(ROOT/'task1027/llm_service.md')
        spec = {'workers': args.workers, 'per_cell': args.per_cell, 'methods': args.methods,
                'completions': args.completions, 'code_sha256': fingerprints, 'input_sha256': input_hashes,
                'message_mode': 'single-user-envelope-v1', 'thinking': 'disabled', 'judge_version': 'vendor-v1.3',
                'human_review': 'not independently verified; user-authorized automatically screened run',
                'max_screen_per_cell': args.max_screen_per_cell, 'service': service_settings,
                'python': sys.version, 'protocol_sha256': digest((run_dir/'PROTOCOL.md').read_bytes())}
        if args.exclude_manifest:
            spec['exclude_manifest'] = str(args.exclude_manifest.resolve())
        if args.analysis_output_dir:
            spec['analysis_output_dir'] = str(args.analysis_output_dir.resolve())
        if config_path.exists() and json.loads(config_path.read_text()) != spec:
            raise ValueError('frozen campaign/code/input configuration changed; use a new run directory')
        atomic_json(config_path, spec)
        snapshots = run_dir / 'code_snapshot'; snapshots.mkdir(exist_ok=True)
        for f in CODE_FILES:
            if not (snapshots/f).exists():
                shutil.copy2(ROOT/f, snapshots/f)
        guarded_paths = [ROOT/f for f in CODE_FILES] + input_paths + auxiliary_paths + [run_dir/'PROTOCOL.md']
        guarded_stats = {str(f): (f.stat().st_size, f.stat().st_mtime_ns) for f in guarded_paths}
        def ensure_unchanged():
            if any((f.stat().st_size, f.stat().st_mtime_ns) != guarded_stats[str(f)] for f in guarded_paths):
                raise RuntimeError('code/input changed during frozen campaign; stopping before new query launches')
            if public_service_settings(ROOT/'task1027/llm_service.md') != service_settings:
                raise RuntimeError('public model/endpoint changed; stop rather than mix services')
        client = ServiceClient(ROOT/'task1027/llm_service.md', run_dir/'screening_calls.jsonl',
                               message_mode='single-user-envelope-v1', thinking_mode='disabled')
        response, _ = client.chat([{'role':'user', 'content':'Return only {"status":"ok"}.'}], 'campaign-preflight', max_tokens=256)
        if json.loads(response).get('status') != 'ok':
            raise RuntimeError('service preflight JSON failed')
        all_targets = read_rows(ROOT/'experiments/task1027/targets_all.jsonl')
        excluded = {m['query_id'] for m in read_rows(args.exclude_manifest)} if args.exclude_manifest else set()
        old_pilot = read_rows(ROOT/'experiments/task1027/targets_pilot16.jsonl')
        old_order = {m['query_id']: i for i, m in enumerate(old_pilot)}
        previous = {r['query_id']: r for r in read_rows(ROOT/'experiments/task1027/target_reviews.jsonl')}
        decisions = {r['query_id']: r for r in read_rows(ROOT/'experiments/task1027/phase2/target_decisions_v1.jsonl')}
        records = {canonical_id(r['query_id']): r for path in input_paths for r in read_rows(path)}
        frozen_path = run_dir/'targets_frozen.jsonl'
        if frozen_path.exists():
            selected = read_rows(frozen_path)
            if len(selected) != 8*args.per_cell:
                raise ValueError('incomplete frozen target set')
            if any(m['query_id'] in excluded for m in selected):
                raise ValueError('frozen targets overlap excluded prior queries')
        else:
            state['phase'] = 'screening'; reviews = {}; audit = read_rows(run_dir/'screening_decisions.jsonl')
            cache = {r['query_id']: r for r in audit}
            definition = (ROOT/'task1027/prompt_classifier.md').read_text()
            for segment, stage in CELLS:
                accepted = []; used_products = set()
                candidates = candidate_pool(all_targets, segment, stage, excluded)
                candidates.sort(key=lambda m: (m['query_id'] not in old_order, old_order.get(m['query_id'], 999),
                                               digest(('campaign-1027:'+m['query_id']).encode())))
                for m in candidates[:args.max_screen_per_cell]:
                    ensure_unchanged(); qid = m['query_id']
                    if m['product'] in used_products:
                        continue
                    decision = decisions.get(qid, {}).get('decision')
                    if decision in {'exclude_current_pair', 'needs_scope_review'}:
                        state['screening'][qid] = 'excluded_existing_scope_or_pair_issue'; continue
                    rec = records[qid]
                    for t in m['targets'].values():
                        s = rec['sources'][t['source_index']]
                        if t['url'] != s['url'] or digest(s['cleaned_text'].encode()) != t['source_sha256']:
                            raise ValueError('candidate source changed ' + qid)
                    if qid in cache:
                        review = cache[qid]['result']
                    elif qid in previous and previous[qid]['status'] == 'ok' and any(
                            old['query_id'] == qid and old['targets'] == m['targets']
                            and old['vendor_target'] == m['vendor_target'] for old in old_pilot):
                        review = previous[qid]
                    else:
                        payload_sources = {g: {'url': t['url'], 'prior_category': t['category'],
                            'text': rec['sources'][t['source_index']]['cleaned_text']} for g,t in m['targets'].items()}
                        payload = {'query': m['query'], 'product': m['product'], 'brand': m['vendor_target'], 'sources': payload_sources}
                        try:
                            result, keys = json_call(client, [{'role':'system','content':REVIEW+'\nCategory definitions:\n'+definition},
                                {'role':'user','content':json.dumps(payload, ensure_ascii=False)}],
                                'target-review:'+qid, lambda v: check_review(v, payload_sources))
                            review = {'query_id':qid, 'status':'ok', 'review':result, 'call_keys':keys}
                        except (ValueError, RuntimeError) as exc:
                            if 'HTTP 40' in str(exc):
                                raise
                            review = {'query_id':qid, 'status':'review_error', 'error':str(exc)}
                    accepted_pair = review_passes(review)
                    entry = {'query_id':qid, 'accepted':accepted_pair, 'result':review,
                             'source_hashes':{g:t['source_sha256'] for g,t in m['targets'].items()}}
                    if qid not in cache:
                        audit.append(entry); cache[qid] = entry; write_rows(run_dir/'screening_decisions.jsonl', audit)
                    state['screening'][qid] = 'accepted' if accepted_pair else 'rejected_or_uncertain'
                    print('screen', qid, state['screening'][qid], flush=True)
                    publish(run_dir, state, selected)
                    if accepted_pair:
                        accepted.append(m); reviews[qid] = review; used_products.add(m['product'])
                    if len(accepted) == args.per_cell:
                        break
                if len(accepted) != args.per_cell:
                    raise RuntimeError(f'not enough screened targets in {segment}/{stage}; no silent quota relaxation')
                selected.extend(accepted)
            eligibility_overrides = {'B2B:25':False, 'B2C:23':True, 'B2B:60':False, 'B2C:159':False}
            approvals = {m['query_id']: {'approved':True, 'reviewer':'automatic pre-answer source screening; not independent human',
                         'scope':'user-authorized full-method batch; no confirmatory holdout claim',
                         'recommendation_eligible':eligibility_overrides.get(m['query_id'], reviews[m['query_id']]['review']['recommendation_eligible']),
                         'eligibility_provenance':'known agent override or pre-answer model query label; frozen before generation',
                         'targets':m['targets']} for m in selected}
            write_rows(run_dir/'target_reviews_frozen.jsonl', [reviews[m['query_id']] for m in selected])
            atomic_json(run_dir/'target_approvals.json', approvals)
            write_rows(frozen_path, selected)
        state['phase'] = 'running'; publish(run_dir, state, selected)
        pending = list(selected)
        while pending or active:
            ensure_unchanged()
            while pending and len(active) < args.workers:
                m = pending.pop(0); qid = m['query_id']; job = run_dir/'queries'/qid.replace(':','_')
                job.mkdir(parents=True, exist_ok=True)
                if complete_query(read_rows(job/'pilot_results.jsonl'), m, args.methods, args.completions):
                    state['completed'].append(qid); continue
                attempts[qid] += 1
                log = (job/'worker.log').open('a')
                process = subprocess.Popen(worker_command(run_dir, m, args), cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                active[qid] = (process, log, m); print('start', qid, process.pid, flush=True)
            for qid, (process, log, m) in list(active.items()):
                code = process.poll()
                if code is None:
                    continue
                log.close(); del active[qid]
                job = run_dir/'queries'/qid.replace(':','_')
                if code == 0 and complete_query(read_rows(job/'pilot_results.jsonl'), m, args.methods, args.completions):
                    state['completed'].append(qid); print('complete', qid, flush=True)
                elif attempts[qid] < 2:
                    pending.append(m); print('retry', qid, 'from exact cache', flush=True)
                else:
                    state['failed'][qid] = {'exit_code':code, 'attempts':attempts[qid], 'log':str(job/'worker.log')}
                    print('failed', qid, flush=True)
                    if len(state['failed']) >= 2:
                        raise RuntimeError('two query workers failed; circuit breaker stopped new calls, resume after diagnosis')
            state['active'] = {qid: p.pid for qid,(p,_,_) in active.items()}
            publish(run_dir, state, selected)
            if pending or active:
                time.sleep(args.poll_seconds)
        state['phase'] = 'complete' if not state['failed'] else 'complete_with_failures'
        rows = publish(run_dir, state, selected); final_report(run_dir, state, rows)
        if args.analysis_output_dir:
            subprocess.run([sys.executable, str(ROOT/'analyze_task1027_formal.py'),
                            '--run-dir', str(run_dir), '--output-dir', str(args.analysis_output_dir)], check=True)
            state['analysis_output_dir'] = str(args.analysis_output_dir.resolve())
            publish(run_dir, state, selected)
    except BaseException as exc:
        for process, log, _ in active.values():
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
            log.close()
        state['phase'] = 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed'
        state['error'] = str(exc); state['active'] = {}
        publish(run_dir, state, selected)
        traceback.print_exc()
        raise


if __name__ == '__main__':
    main()
