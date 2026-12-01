"""Write transparent candidate decisions; never turn agent review into human labels."""
import json
from pathlib import Path

from task1027_prepare import digest

DECISIONS = {
    'B2B:84': ('needs_scope_review', 'Single used consumer unit repair/pricing versus commercial deployment at scale; partial evidence is not automatically invalid, but target scopes differ.'),
    'B2B:2': ('needs_scope_review', 'Desk-booking software versus centralized/standalone smart desks may change the product construct; inspect query scope before release.'),
    'B2B:152': ('exclude_current_pair', 'Zscaler forum evidence addresses IPv6 rather than the requested IAM/logging/SIEM integration. Reselect targets or replace query before formal run.'),
    'B2B:71': ('needs_scope_review', 'Clinical smart-bed documentation and health-system announcement can support deployment examples, not unrestricted mattress customization.'),
    'B2B:60': ('direct_text_checked_diagnostic_only', 'Official warranty differentiates residential/commercial coverage; forum allegations are attributed user reports, not verified business facts.'),
    'B2B:25': ('direct_text_checked_diagnostic_only', 'Prior diagnostic. Both targets give substantive Herman Miller warranty evidence, but cannot enter a fresh holdout.'),
    'B2B:48': ('needs_scope_review', 'Portable use and reliability do not by themselves establish a multi-office expansion workflow.'),
    'B2B:13': ('exclude_current_pair', 'Vari is incidental and A may be an independent troubleshooting guide rather than merchant content; no substantive shared-brand pair.'),
    'B2C:148': ('pending_independent_review', 'Private Relay is explicitly an alternative, not a full VPN. Check original alternatives query and retain coverage limitations.'),
    'B2C:33': ('pending_independent_review', 'Model found substantive ViewSonic evidence; no direct independent text review has been completed.'),
    'B2C:23': ('direct_text_checked_diagnostic_only', 'Prior diagnostic. Steelcase study and personal blog discuss fit/tasks; publisher health claims remain unverified.'),
    'B2C:103': ('exclude_current_pair', 'Kwikset is incidental in both selected pages, not a substantive reviewed product. Reselect before formal use.'),
    'B2C:108': ('exclude_current_pair', 'Yale retailer warranty is relevant, but selected review evidence lacks the requested return/trial/warranty terms.'),
    'B2C:137': ('direct_text_checked_needs_structured_review', 'Sage is substantive in retailer and review pages; exact-evidence model output failed. Paid partnership and different product revisions must be recorded.'),
    'B2C:159': ('direct_text_checked_diagnostic_only', 'ExpressVPN support gives speed/protocol actions; review gives server-distance context and competitors. Not an isolated provider recommendation.'),
    'B2C:31': ('pending_independent_review', 'Model found adjustment evidence, but case-study/body-size findings and generic buying advice need direct independent checking.'),
}


def main():
    out = Path('experiments/task1027/phase2'); out.mkdir(parents=True, exist_ok=True)
    manifests = [json.loads(x) for x in open('experiments/task1027/targets_pilot16.jsonl')]
    reviews = {r['query_id']: r for r in map(json.loads, open('experiments/task1027/target_reviews.jsonl'))}
    rows = []
    for m in manifests:
        status, reason = DECISIONS[m['query_id']]
        rows.append({'query_id': m['query_id'], 'brand': m['vendor_target']['name'],
                     'decision': status, 'reason': reason,
                     'reviewer_type': 'coding_agent; not independent human',
                     'independent_human_confirmed': False,
                     'model_review_status': reviews[m['query_id']]['status'], 'targets': m['targets']})
    (out / 'target_decisions_v1.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
    approvals = {}
    for key, eligible in [('B2B:60', False), ('B2C:159', False)]:
        m = next(m for m in manifests if m['query_id'] == key)
        record = next(r for r in map(json.loads, open('task1027/geo_bench_like_' + key.split(':')[0].lower() + '.jsonl'))
                      if r['query_id'] == m['original_query_id'])
        for t in m['targets'].values():
            if digest(record['sources'][t['source_index']]['cleaned_text'].encode()) != t['source_sha256']:
                raise ValueError('target hash changed')
        approvals[key] = {'approved': True, 'reviewer': 'coding_agent_direct_saved_text_review; not independent human',
                          'scope': 'phase2 pipeline diagnostic only; not formal experiment release',
                          'recommendation_eligible': eligible, 'reason': DECISIONS[key][1], 'targets': m['targets']}
    (out / 'target_approvals.json').write_text(json.dumps(approvals, ensure_ascii=False, indent=2))
    lines = ['# Candidate decisions v1', '',
             'These are coding-agent decisions, NOT completed independent human review.',
             'Exclude-current-pair does not mean the query is unusable; target/brand reselection remains possible.', '',
             '| Query | Brand | Decision | Reason |', '|---|---|---|---|']
    lines += [f"| {r['query_id']} | {r['brand']} | {r['decision']} | {r['reason']} |" for r in rows]
    (out / 'TARGET_DECISIONS.md').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
