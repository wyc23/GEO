"""Freeze two coffee Decision queries with independently specified owned vendors."""
import copy
import hashlib
import json
import zipfile
from pathlib import Path


def main():
    destination = Path('experiments/geo_v2_vendor_pilot')
    destination.mkdir(parents=True, exist_ok=True)
    rows = []
    with zipfile.ZipFile('geo_v2.zip') as archive:
        for segment, domain, name in [('b2b', 'www.wmf-coffeemachines.com', 'WMF'),
                                      ('b2c', 'www.usa.philips.com', 'Philips')]:
            data = archive.read(f'geo_bench_like_{segment}_v2.jsonl')
            records = [json.loads(x) for x in data.decode().splitlines()]
            line, record = next((i, r) for i, r in enumerate(records, 1)
                                if r['product'] == 'Coffee Machine' and r['journey_stage'] == 'Decision')
            record = copy.deepcopy(record)
            from urllib.parse import urlparse
            idx = next(i for i, source in enumerate(record['sources'])
                       if urlparse(source['url']).hostname == domain
                       and source['category'] == 'official_product_page')
            record['sugg_idx'] = idx
            record['recommendation_eligible'] = segment == 'b2c'
            record['vendor_target'] = {'name': name, 'aliases': [name],
                'publisher_control': 'vendor-owned', 'domain': domain,
                'selection_rule': 'fixed coffee Decision query and named manufacturer domain, before generation'}
            record['experiment_meta'] = {'original_line': line, 'dataset_sha256': hashlib.sha256(data).hexdigest(),
                'panel': 'curated-context-smoke-test', 'not_matched': True}
            rows.append(record)
    (destination / 'dataset.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))


if __name__ == '__main__':
    main()
