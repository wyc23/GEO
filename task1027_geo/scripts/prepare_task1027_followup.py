"""Freeze prior-query exclusions without looking at future answer outcomes."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIOR = ('experiments/task1027/targets_pilot16.jsonl',
         'experiments/task1027/pilot_results.jsonl',
         'experiments/task1027/phase2/pilot_results.jsonl',
         'experiments/task1027/formal_20261031_full9/results.jsonl')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir', required=True, type=Path)
    args = p.parse_args()
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    origins = {}
    hashes = {}
    for name in PRIOR:
        path = ROOT/name
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open() as stream:
            for line in stream:
                if line.strip():
                    qid = json.loads(line)['query_id']
                    origins.setdefault(qid, set()).add(name)
    rows = [{'query_id':q, 'origins':sorted(origins[q])} for q in sorted(origins)]
    text = ''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows)
    path = out/'excluded_prior_queries.jsonl'
    if path.exists() and path.read_text() != text:
        raise ValueError('prior sample changed; do not overwrite frozen exclusions')
    path.write_text(text)
    (out/'exclusion_provenance.json').write_text(json.dumps({
        'excluded_query_count':len(rows), 'prior_sha256':hashes,
        'excluded_manifest_sha256':hashlib.sha256(text.encode()).hexdigest(),
        'scope':'query-disjoint from prior pilot and formal answers; not product/brand disjoint'}, indent=2)+'\n')
    print('Frozen exclusions:', len(rows), path)


if __name__ == '__main__':
    main()
