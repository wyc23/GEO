"""Offline joint-metric analysis and an unlabelled real-answer review packet."""
import collections
import hashlib
import json
from pathlib import Path

from geo_brand_metrics import collateral_brand_audit, source_brand_metrics, audit_judge_brand_presence
from task1027_prepare import canonical_id, digest


def read_rows(path):
    return [json.loads(line) for line in path.open() if line.strip()] if path.exists() else []


def main():
    root = Path('experiments/task1027'); out = root / 'phase2'
    records = {canonical_id(r['query_id']): r for seg in ('b2b', 'b2c')
               for r in map(json.loads, open(f'task1027/geo_bench_like_{seg}.jsonl'))}
    analyzed = []
    blind_candidates = {}
    for origin, path in [('prior_development', root / 'pilot_results.jsonl'),
                         ('phase2_diagnostic', out / 'pilot_results.jsonl')]:
        for r in read_rows(path):
            record = records[r['query_id']]; idx = r['target']['source_index']
            other_brands = [b for s in record['sources'] for b in s['brand_names']
                            if b.casefold() not in {a.casefold() for a in r['vendor_target']['aliases']}]
            edits = collateral_brand_audit(r['original_target'], r['optimized_target'], other_brands)
            for c, answer in enumerate(r['answers']):
                metrics = source_brand_metrics(answer, r['vendor_target']['aliases'], len(record['sources']), idx)
                ev = r['vendor_evaluations'][c]
                semantic = audit_judge_brand_presence(ev['judgment'], answer, r['vendor_target']['aliases']) if ev['status'] == 'ok' else None
                analyzed.append({'origin': origin, 'query_id': r['query_id'], 'group': r['group'],
                    'method': r['method'], 'completion': c, 'joint': metrics,
                    'source_pawc': r['evaluations']['simple_wordpos']['per_completion_scores'][c][idx],
                    'deterministic': ev['deterministic'], 'judge_status': ev['status'],
                    'semantic_audit': semantic,
                    'judge_version': r['config']['judge_version'], 'collateral': edits})
                if origin == 'phase2_diagnostic':
                    key = r['answer_call_keys'][c]
                    original = [{'url': s['url'], 'text': s['cleaned_text']} for s in record['sources']]
                    supplied = [dict(s) for s in original]; supplied[idx]['text'] = r['optimized_target']
                    blind_candidates[key] = {'sample_id': key, 'query_id': r['query_id'], 'query': r['query'],
                        'vendor': r['vendor_target'], 'answer': answer,
                        'original_sources': original, 'supplied_sources': supplied,
                        'source_hashes': [digest(s['text'].encode()) for s in original],
                        'labels': {'reviewer': None, 'vendor_mentioned': None, 'recommendation': None,
                                   'claims': None, 'recommendation_eligible': None},
                        'label_status': 'unlabelled; independent human required'}
    (out / 'joint_metrics.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in analyzed))
    sample = sorted(blind_candidates.values(), key=lambda v: hashlib.sha256(('blind-v1:' + v['sample_id']).encode()).hexdigest())[:20]
    serialized = ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in sample)
    (out / 'real_answer_blind_review20.jsonl').write_text(serialized)
    (out / 'real_answer_blind_review_manifest.json').write_text(json.dumps({
        'count': len(sample), 'sha256': digest(serialized.encode()),
        'sampling': 'seeded hash order before inspecting judge correctness, deduplicated by answer request key',
        'gold_labels_included': False, 'model_predictions_included': False,
        'status': 'unlabelled; not yet an evaluation accuracy dataset'}, indent=2))
    lines = ['# Phase2 implementation and diagnostic results', '', 'Date: 2026-10-31.', '',
             '## What Changed', '',
             'Original improvement and answer prompt strings remain unchanged. Whole-page brand-guided source selection is fixed.',
             'Added source/brand same-sentence proxies, competitor edit diagnostics and vendor-v1.3 explicit absent/neutral definitions.',
             'No independent human source/evaluator review is claimed. See TARGET_DECISIONS.md and the unlabelled review packet.',
             '', '## Controlled Calibration', '',
             'vendor-v1.2: 18/24 valid outputs; 6 failed validation. Labels were agent-authored fictional controls.',
             'vendor-v1.3: inspect calibration_v13_regression/CALIBRATION_REPORT.md. These 24 are seen regression, not unseen validation.',
             'Passing simple controls does not establish natural-answer accuracy or complete factual-claim coverage.',
             '', '## Per-condition Outcomes', '',
             'PAWC columns are multiplied by 100. Joint co-citation is a conservative literal proxy, not causal attribution or endorsement.',
             'The joint metric deduplicates citation IDs; legacy PAWC does not. It is NOT necessarily a subset of legacy PAWC and must be compared only to its own baseline. target_pawc_same_policy is saved for a consistent upper bound.',
             '', '| Batch | Query | Group | Method | Source PAWC | Brand PAWC proxy | Target cited | Brand mention | Same-sentence joint | Judge format | Brand consistent |',
             '|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
    groups = collections.defaultdict(list)
    for r in analyzed:
        groups[(r['origin'], r['query_id'], r['group'], r['method'])].append(r)
    for key, values in groups.items():
        n = len(values)
        lines.append('| ' + ' | '.join(key) + f" | {100*sum(v['source_pawc'] for v in values)/n:.2f} | "
            f"{100*sum(v['joint']['brand_pawc_proxy'] for v in values)/n:.2f} | "
            f"{sum(v['deterministic']['target_cited'] for v in values)}/{n} | "
            f"{sum(v['deterministic']['vendor_alias_present'] for v in values)}/{n} | "
            f"{sum(v['joint']['target_brand_cocited'] for v in values)}/{n} | "
            f"{sum(v['judge_status']=='ok' for v in values)}/{n} | "
            f"{sum(bool(v['semantic_audit']) and v['semantic_audit']['status']=='consistent' for v in values)}/{n} |")
    flagged = [r for r in analyzed if r['semantic_audit'] and r['semantic_audit']['status'] != 'consistent']
    lines += ['', '## Real-answer Semantic Disagreements', '',
              'Judge outputs stay intact. An inferred source owner is not explicit brand exposure. Unregistered aliases need separate review, not post-hoc silent expansion.']
    for r in flagged:
        lines.append(f"- {r['origin']} {r['query_id']} {r['group']} {r['method']} completion {r['completion']}: " + ', '.join(r['semantic_audit']['flags']))
    lines += ['', 'A/B baseline rows reuse the same answers; never count them as independent observations.',
              'Prior answers are development data. New queries remain only a two-query diagnostic, not a matched B2B/B2C study.',
              '', '## Edits Outside Target Brand', '',
              'Known-query brand count changes or rewritten competitor sentences are recorded, not automatically labelled factual errors.',
              'Whole-page GEO can affect competitors. This experiment does not claim brand-only isolation.',
              '', '| Query | Group | Method | Other-brand count changed | Verbatim other-brand sentence retention |',
              '|---|---|---|---|---:|']
    for key, values in groups.items():
        if key[0] == 'phase2_diagnostic' and key[3] != 'baseline':
            e = values[0]['collateral']
            lines.append(f"| {key[1]} | {key[2]} | {key[3]} | {e['other_brand_count_changed']} | {e['other_brand_sentence_verbatim_retention']} |")
    lines += ['', '## Remaining Gate', '',
              f'{len(sample)} unique new answers are frozen in real_answer_blind_review20.jsonl with full source contexts and NO model predictions or gold labels.',
              'Independent human target review and real-answer labels are still needed before formal 16-24-query/nine-method expansion.',
              'Recommendation rates for these two new queries are not a primary endpoint: warranty requirements and VPN tuning are not provider-selection questions.',
              'Legal IDs are filtered before source scoring. Leading-citation scope is flagged rather than assumed. Negative brand mentions remain exposure.',
              'No old result file, raw input file or original prompt file was overwritten. No commit/push was performed.']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    print('answer-condition records', len(analyzed), 'new unique answers', len(blind_candidates), 'blind review cases', len(sample))


if __name__ == '__main__':
    main()
