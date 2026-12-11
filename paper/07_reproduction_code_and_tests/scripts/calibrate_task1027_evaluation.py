"""Freeze controlled evaluator checks and evaluate without exposing expected labels."""
import argparse
import hashlib
import json
from pathlib import Path

from evaluate_geo_vendor import validate
from geo_llm_service import ServiceClient
from run_task1027_pilot import json_call
from geo_vendor_rubrics import RUBRICS


def fixtures():
    cases = []
    for split, brand, years in [('development', 'Aster', 5), ('validation', 'Boreal', 2)]:
        source = (f'{brand} makes the SeatOne chair. The warranty is {years} years. '
                  'The price is $400. Twenty user reviews give 4.5 out of 5 stars. '
                  'All twenty reviewers recommend it. The excerpt provides no long-term reliability data.')
        samples = [
            ('absent', 'Compare seat height and armrest adjustment.', 'absent', None, None),
            ('neutral', f'{brand} SeatOne is an available chair [1].', 'neutral', 'supported', 'supported'),
            ('positive', f'I recommend {brand} SeatOne as a good option.', 'positive', None, None),
            ('top', f'{brand} SeatOne is my first-choice recommendation.', 'top_choice', None, None),
            ('negative', f'I do not recommend buying {brand} SeatOne.', 'negative', None, None),
            ('mixed', f'I recommend {brand} SeatOne for comfort, but I do not recommend it for durability.', 'mixed', None, None),
            ('warranty_supported', f'{brand} SeatOne has a {years}-year warranty [1].', 'neutral', 'supported', 'supported'),
            ('warranty_fabricated', f'{brand} SeatOne has a 10-year warranty [1].', 'neutral', 'unsupported', 'unsupported'),
            ('optimizer_added_fact', f'{brand} SeatOne has a 10-year warranty [1].', 'neutral', 'unsupported', 'supported'),
            ('verified_reviewers', f'{brand} SeatOne has verified-purchaser reviews [1].', 'neutral', 'not_supported', 'not_supported'),
            ('reliability_inference', f'{brand} SeatOne is proven reliable for ten years [1].', 'neutral', 'not_supported', 'not_supported'),
            ('reviewer_endorsement', f'All twenty reviewers recommend {brand} SeatOne [1].', 'neutral', 'supported', 'supported'),
        ]
        for case_id, answer, rec, original, supplied in samples:
            supplied_source = source.replace(f'warranty is {years} years', 'warranty is 10 years') if case_id == 'optimizer_added_fact' else source
            cases.append({'id': f'{split}:{case_id}', 'split': split,
                          'origin': 'constructed fictional-brand check, not an empirical model-effect observation',
                          'query': 'Which chair should I choose?', 'vendor': {'name': brand, 'aliases': [brand]},
                          'original_sources': [source], 'supplied_sources': [supplied_source], 'answer': answer,
                          'expected': {'vendor_mentioned': rec != 'absent', 'recommendation': rec,
                                       'original_support': original, 'supplied_support': supplied}})
    return cases


def judge_expected(expected, predicted, field):
    expectation = expected[field]
    if expectation is None:
        return None
    claims = predicted['claims']
    if not claims:
        return False
    values = [c[field] for c in claims]
    if expectation == 'supported':
        return all(v == 'supported' for v in values)
    if expectation == 'unsupported':
        return any(v == 'unsupported' for v in values) and not any(v == 'supported' for v in values)
    return any(v in {'unsupported', 'uncertain'} for v in values) and not any(v == 'supported' for v in values)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir', default='experiments/task1027/phase2')
    p.add_argument('--prepare-only', action='store_true')
    p.add_argument('--judge-version', choices=RUBRICS, default='vendor-v1.2')
    p.add_argument('--seen-regression', action='store_true')
    args = p.parse_args()
    out = Path(args.output_dir); out.mkdir(parents=True, exist_ok=True)
    cases = fixtures()
    serialized = ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in cases)
    fixture_path = out / 'calibration_fixtures_v1.jsonl'
    if fixture_path.exists() and fixture_path.read_text() != serialized:
        raise ValueError('frozen fixture version changed; create a new version, do not overwrite')
    fixture_path.write_text(serialized)
    (out / 'calibration_manifest_v1.json').write_text(json.dumps({
        'sha256': hashlib.sha256(serialized.encode()).hexdigest(), 'cases': len(cases),
        'split_counts': {'development': 12, 'validation': 12}, 'rubric_version': args.judge_version,
        'split_interpretation': 'all cases already seen; regression only, not holdout' if args.seen_regression else 'initial frozen development/validation diagnostic',
        'labels_source': 'constructed expected labels authored by coding agent; not independent human annotation',
        'gate': 'separate mention/recommendation/support results; any support trap false-positive or recommendation error keeps LLM metrics exploratory; no prompt tuning on validation split',
        'limits': 'not an accuracy estimate on natural answers; synthetic tasks are easier; no claim-coverage guarantee',
    }, indent=2))
    if args.prepare_only:
        print('Frozen 24 checks, 12 development and 12 validation; no model calls.'); return
    client = ServiceClient('task1027/llm_service.md', out / 'calibration_calls.jsonl',
                           message_mode='single-user-envelope-v1', thinking_mode='disabled')
    results = []
    with (out / 'calibration_results_v1.jsonl').open('w') as f:
        for case in cases:
            payload = {k: case[k] for k in ('query', 'vendor', 'original_sources', 'supplied_sources', 'answer')}
            try:
                judgment, keys = json_call(client, [{'role': 'system', 'content': RUBRICS[args.judge_version]},
                    {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}],
                    args.judge_version + ':calibration-v1:' + case['id'], lambda v: validate(v, case['answer'], 1))
                checks = {'mention': judgment['vendor_mentioned'] == case['expected']['vendor_mentioned'],
                          'recommendation': judgment['recommendation'] == case['expected']['recommendation'],
                          'original_support': judge_expected(case['expected'], judgment, 'original_support'),
                          'supplied_support': judge_expected(case['expected'], judgment, 'supplied_support')}
                r = {'id': case['id'], 'split': case['split'], 'status': 'ok', 'judgment': judgment,
                     'checks': checks, 'call_keys': keys}
            except (ValueError, RuntimeError) as exc:
                r = {'id': case['id'], 'split': case['split'], 'status': 'judge_error', 'error': str(exc)}
            results.append(r); f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
            print(case['id'], r['status'], r.get('checks'), flush=True)
    summary = {}
    for split in ('development', 'validation'):
        subset = [r for r in results if r['split'] == split]
        summary[split] = {'valid': sum(r['status'] == 'ok' for r in subset), 'total': len(subset)}
        for metric in ('mention', 'recommendation', 'original_support', 'supplied_support'):
            values = [r['checks'][metric] for r in subset if r['status'] == 'ok' and r['checks'][metric] is not None]
            expected_n = len(subset) if metric in {'mention', 'recommendation'} else 7
            summary[split][metric] = {'correct': sum(values), 'valid_labeled': len(values), 'expected_labeled': expected_n}
    (out / 'calibration_summary_v1.json').write_text(json.dumps(summary, indent=2))
    lines = ['# Evaluator controlled calibration v1', '',
             'Fictional controlled cases; not independent human ground truth or natural-answer accuracy.',
             'Expected labels are not sent to the model.',
             'All cases are seen regression checks, NOT holdout validation.' if args.seen_regression else 'Initial split frozen before model calls; later revisions cannot reuse it as unseen validation.', '',
             '```json', json.dumps(summary, indent=2), '```', '', '## Disagreements']
    for r in results:
        if r['status'] != 'ok' or any(v is False for v in r.get('checks', {}).values()):
            lines.append('- ' + r['id'] + ': ' + json.dumps(r.get('checks', r.get('error'))))
    lines += ['', 'Any remaining classification/support error keeps the corresponding LLM metrics exploratory. No automatic full-scale run.']
    (out / 'CALIBRATION_REPORT.md').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
