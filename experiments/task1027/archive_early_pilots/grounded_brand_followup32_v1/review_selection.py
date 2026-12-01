"""Apply documented pre-answer excerpt review; retain raw selection immutably."""
import json
from core import HERE,ROOT,read,digest,frozen,atomic,treatments
from task1027_prepare import canonical_id

# Decisions made from query and original text before any formal outcome generation.
REJECT={
    ('B2B:52','A',4896):'Service availability does not provide procurement/operating cost evidence for the how-much question.',
    ('B2B:35','A',1831):'Generic deployment/use list does not state infrastructure or accessory requirements.',
    ('B2B:121','B',2926):'Vague support praise gives no substantive service commitment or evaluation criterion.',
    ('B2B:59','A',4558):'Generic sustainability commitment does not establish reliability, spare parts or service.',
    ('B2B:61','A',1415):'Merged quote ending and following sentence retain a dangling first-person appraisal; exclude entire candidate.',
    ('B2C:65','B',3340):'These insights relies on prior referent; exclude this unanchored sentence from front movement.'}


def main():
    rows=read(HERE/'selection/selected.jsonl');out=HERE/'selection_reviewed';out.mkdir(exist_ok=True)
    records={canonical_id(r['query_id']):r for seg in ('b2b','b2c') for r in read(ROOT/'task1027'/f'geo_bench_like_{seg}.jsonl')}
    decisions=[];final=[];seen=set()
    for row in rows:
        original=dict(row['selector']);retained=[];removed=[]
        for span in original['spans']:
            key=(row['query_id'],row['group'],span['start'])
            if key in REJECT:removed.append({'span':span,'reason':REJECT[key]});seen.add(key)
            else:retained.append(span)
        row['selector']={**original,'spans':retained,'active':bool(retained),
            'reasons':[r for r in original['reasons'] if r['id'] in {s['id'] for s in retained}],
            'inactive_reason':original['inactive_reason'] if retained or not original['spans'] else 'pre-answer excerpt review rejected all selected candidates'}
        text=records[row['query_id']]['sources'][row['target']['source_index']]['cleaned_text']
        variants,ctl=treatments(text,row['query'],row['selector'])
        row.update(texts=variants,control=ctl,treatment_sha256={k:digest(v) for k,v in variants.items()},
            pre_answer_review={'reviewer':'coding agent; not independent human','removed_spans':removed,'raw_selector':original,
                              'policy':'no new spans added; all originally active cases read before answer generation'})
        decisions.append({'query_id':row['query_id'],'group':row['group'],'before_active':original['active'],
            'after_active':bool(retained),'removed':removed})
        final.append(row)
    assert seen==set(REJECT)
    serial=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in final)
    p=out/'selected.jsonl'
    if p.exists() and p.read_text()!=serial:raise ValueError('frozen reviewed selection changed')
    p.write_text(serial)
    frozen(out/'manifest.json',{'raw_selection_sha256':digest((HERE/'selection/selected.jsonl').read_bytes()),
        'review_code_sha256':digest(__file__ and open(__file__,'rb').read()),'reviewed_selection_sha256':digest(serial),
        'before_answer_generation':True,'decisions':decisions})
    atomic(out/'status.json',{'targets':len(final),'active':sum(r['selector']['active'] for r in final),
        'control_matched':sum(r['control'].get('length_matched_25pct',False) for r in final)})


if __name__=='__main__':main()
