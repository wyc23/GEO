"""Audit task1027 inputs and freeze role-specific targets without editing originals."""
import argparse
import collections
import csv
import hashlib
import json
import random
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

GROUPS = {'A': {'official_product_page', 'merchant_listing'},
          'B': {'third_party_review_or_buying_guide', 'forum_or_discussion'}}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical_id(value):
    value = value.strip().lower().replace('geo_bench_like_', '')
    segment, number = value.split(':')
    if segment not in {'b2b', 'b2c'} or int(number) < 1:
        raise ValueError('invalid query_id')
    return f'{segment.upper()}:{int(number)}'


def normalized_url(url):
    parts = urlsplit(url)
    host = (parts.hostname or '').lower().removeprefix('www.')
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith('utm_') and k.lower() not in {'srsltid', 'gclid', 'fbclid'}]
    return urlunsplit(('', host, parts.path.rstrip('/') or '/', urlencode(sorted(query)), ''))


def brand_sets(record):
    return {group: {b for s in record['sources'] if s['category'] in categories
                    for b in s['brand_names']} for group, categories in GROUPS.items()}


def make_manifest(record, seed=1027):
    groups = brand_sets(record)
    common = sorted(groups['A'] & groups['B'])
    if not common:
        raise ValueError('no shared brand: ' + record['query_id'])
    def candidates(brand, categories):
        return [i for i, s in enumerate(record['sources'])
                if s['category'] in categories and brand in s['brand_names'] and s['cleaned_text'].strip()]
    # Prefer brands with explicit text evidence and no annotation review flags.
    def quality(brand):
        return sum(any(brand.casefold() in record['sources'][i]['cleaned_text'].casefold()
                       and not record['sources'][i]['brand_annotation'].get('needs_review')
                       for i in candidates(brand, cats)) for cats in GROUPS.values())
    best = max(map(quality, common))
    rng = random.Random(f'{seed}:{canonical_id(record["query_id"])}')
    brand = rng.choice([b for b in common if quality(b) == best])
    targets = {}
    for group, cats in GROUPS.items():
        indices = candidates(brand, cats)
        preferred = [i for i in indices if brand.casefold() in record['sources'][i]['cleaned_text'].casefold()
                     and not record['sources'][i]['brand_annotation'].get('needs_review')]
        idx = rng.choice(preferred or indices)
        s = record['sources'][idx]
        targets[group] = {'source_index': idx, 'source_number': idx + 1,
                          'url': s['url'], 'category': s['category'],
                          'source_sha256': digest(s['cleaned_text'].encode()),
                          'occured_natural_provided': s.get('occured_natural'),
                          'all_candidate_indices': indices}
    return {'query_id': canonical_id(record['query_id']), 'original_query_id': record['query_id'],
            'query': record['query'], 'segment': record['segment'], 'product': record['product'],
            'journey_stage': record['journey_stage'], 'vendor_target': {'name': brand, 'aliases': [brand]},
            'common_brands': common, 'brand_counts': {k: len(v) for k, v in groups.items()},
            'category_source_indices': {cat: [i for i, s in enumerate(record['sources'])
                                            if s['category'] == cat and brand in s['brand_names']]
                                        for cat in sorted(set.union(*GROUPS.values()))},
            'targets': targets, 'seed': seed, 'selection': 'brand explicit-text quality then seeded random; seeded source selection',
            'review_status': 'pending', 'old_sugg_idx': record['sugg_idx'],
            'old_sugg_idx_contains_common_brand': bool(set(record['sources'][record['sugg_idx']]['brand_names']) & set(common)),
            'brand_alignment_status': 'replacement_recorded' if record.get('brand_alignment') else 'no_replacement_required'}


def write_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input-dir', default='task1027')
    p.add_argument('--output-dir', default='experiments/task1027')
    args = p.parse_args()
    source = Path(args.input_dir); out = Path(args.output_dir); out.mkdir(parents=True, exist_ok=True)
    audit = {'input_sha256': {}, 'counts': {}, 'metadata_repairs': [], 'natural_query_changes': [],
             'occurrence_disagreements': [], 'csv_issues': []}
    all_records = {}; natural = {}; manifests = []; annotations = []; csv_matches = []
    for segment in ('b2b', 'b2c'):
        for kind, name in [('classified', f'geo_bench_like_{segment}.jsonl'),
                           ('natural', f'natural_top10_{segment}.jsonl')]:
            raw = (source / name).read_bytes(); audit['input_sha256'][name] = digest(raw)
            records = [json.loads(x) for x in raw.decode().split('\n') if x.strip()]
            for record in records:
                key = canonical_id(record['query_id'])
                table = all_records if kind == 'classified' else natural
                if key in table:
                    raise ValueError('duplicate query ID ' + key)
                table[key] = record
    if all_records.keys() != natural.keys():
        raise ValueError('classified/natural query IDs differ')
    exact_count = normalized_count = four_way = old_misses = 0
    for key, record in all_records.items():
        n = natural[key]
        if n['query'] != record['query']:
            raise ValueError('query text join mismatch ' + key)
        if len(record['sources']) != 10 or any(not s['cleaned_text'].strip() for s in record['sources']):
            raise ValueError('requires ten nonempty classified sources ' + key)
        manifest = make_manifest(record); manifests.append(manifest)
        old_misses += not manifest['old_sugg_idx_contains_common_brand']
        four_way += bool(set.intersection(*(set(b for s in record['sources'] if s['category'] == cat
                                                for b in s['brand_names']) for cat in sorted(set.union(*GROUPS.values())))))
        alignment = record.get('brand_alignment')
        if alignment and (alignment.get('after_brand_counts') != manifest['brand_counts']
                          or set(alignment.get('common_brands', [])) != set(manifest['common_brands'])):
            audit['metadata_repairs'].append({'query_id': key, 'provided': alignment,
                                              'recomputed_counts': manifest['brand_counts'],
                                              'recomputed_common_brands': manifest['common_brands']})
        settings = {s.get('search_settings', {}).get('q') for s in n['sources']}
        if settings != {record['query']}:
            audit['natural_query_changes'].append({'query_id': key, 'query': record['query'], 'actual_search_terms': sorted(q for q in settings if q)})
        for idx, s in enumerate(record['sources']):
            matches = [ns for ns in n['sources'] if s['url'] == ns['url']]
            relaxed = [ns for ns in n['sources'] if normalized_url(s['url']) == normalized_url(ns['url'])]
            exact_count += bool(matches); normalized_count += bool(relaxed)
            row = {'query_id': key, 'source_index': idx, 'url': s['url'],
                   'brand_names': s['brand_names'], 'provided_occured_natural': s.get('occured_natural'),
                   'natural_exact': bool(matches), 'natural_normalized': bool(relaxed),
                   'natural_ranks': [m['source_rank'] for m in relaxed]}
            annotations.append(row)
            if bool(s.get('occured_natural')) != bool(relaxed):
                audit['occurrence_disagreements'].append(row)
    with (source / 'classified_in_natural_summary.csv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            if not any(v and v.strip() for v in row.values()):
                continue
            row['query_id'] = canonical_id(row['query_id']); key = row['query_id']
            for field, kind in [('classified_source_id', 'classified'), ('natural_source_id', 'natural')]:
                segment, number, source_number = row[field].split(':')
                if canonical_id(segment + ':' + number) != key:
                    audit['csv_issues'].append({'reason': field + '_query_id_mismatch', 'row': row})
                table = all_records if kind == 'classified' else natural
                idx = int(source_number) - 1
                if key in table and (not 0 <= idx < len(table[key]['sources']) or
                        table[key]['sources'][idx]['url'] != row[kind + '_url']):
                    audit['csv_issues'].append({'reason': field + '_index_url_mismatch', 'row': row})
            if key not in all_records:
                audit['csv_issues'].append({'reason': 'unknown_query', 'row': row}); continue
            if row['classified_url'] not in {s['url'] for s in all_records[key]['sources']}:
                audit['csv_issues'].append({'reason': 'classified_url_not_in_query', 'row': row})
            if row['natural_url'] not in {s['url'] for s in natural[key]['sources']}:
                audit['csv_issues'].append({'reason': 'natural_url_not_in_query', 'row': row})
            csv_matches.append(row)
    # Two queries per segment x stage, preferring product coverage in each cell.
    selected = []
    for segment in ('B2B', 'B2C'):
        for stage in ('Awareness', 'Consideration', 'Decision', 'Usage'):
            pool = [m for m in manifests if m['segment'] == segment and m['journey_stage'] == stage]
            pool.sort(key=lambda m: digest(f'1027:{m["query_id"]}'.encode()))
            used = set()
            for m in pool:
                if m['product'] not in used:
                    selected.append(m); used.add(m['product'])
                if len(used) == 2:
                    break
    audit['counts'] = {'classified_queries': len(all_records), 'natural_queries': len(natural),
                       'classified_sources': len(annotations), 'common_brand_two_groups': len(manifests),
                       'common_brand_four_categories': four_way, 'old_sugg_idx_misses': old_misses,
                       'natural_exact_source_matches': exact_count, 'natural_normalized_source_matches': normalized_count,
                       'csv_rows': len(csv_matches), 'pilot_queries': len(selected),
                       'natural_sources': sum(len(r['sources']) for r in natural.values()),
                       'natural_empty_cleaned_text': sum(not s.get('cleaned_text', '').strip() for r in natural.values() for s in r['sources'])}
    write_jsonl(out / 'targets_all.jsonl', manifests)
    write_jsonl(out / 'targets_pilot16.jsonl', selected)
    write_jsonl(out / 'source_annotations.jsonl', annotations)
    write_jsonl(out / 'classified_natural_links.jsonl', csv_matches)
    if csv_matches:
        with (out / 'classified_natural_links.csv').open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(csv_matches[0]))
            writer.writeheader(); writer.writerows(csv_matches)
    audit['requested_brand_rechecks'] = [
        {'query_id': m['query_id'], 'recomputed_counts': m['brand_counts'], 'common_brands': m['common_brands']}
        for m in manifests if m['query_id'] in {'B2B:88', 'B2B:90', 'B2B:94', 'B2B:95', 'B2B:96'}]
    audit['input_sha256']['classified_in_natural_summary.csv'] = digest((source / 'classified_in_natural_summary.csv').read_bytes())
    (out / 'audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2))
    print(json.dumps({**audit['counts'], 'metadata_repairs': len(audit['metadata_repairs']),
                      'occurrence_disagreements': len(audit['occurrence_disagreements']),
                      'csv_issues': len(audit['csv_issues']),
                      'natural_query_changes': len(audit['natural_query_changes'])}, indent=2))


if __name__ == '__main__':
    main()
