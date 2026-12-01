"""Freeze common DeepSeek-selected exact spans before any outcome generation."""
import argparse
import json
from pathlib import Path
from core import ROOT,HERE,SELECTOR_PROMPT,read,digest,atomic,frozen,candidates,competitors,validate_selection,treatments
from geo_llm_service import ServiceClient
from run_task1027_pilot import json_call
from task1027_prepare import canonical_id


def select_one(client,m,record,g,vendor):
    target=m['targets'][g]; text=record['sources'][target['source_index']]['cleaned_text'];aliases=vendor['aliases']
    assert digest(text)==target['source_sha256']
    other=competitors(record,aliases); pool=candidates(text,aliases,other)
    keys=[]
    if pool:
        payload={'query':m['query'],'target_brand':vendor,'candidates':pool}
        selected,keys=json_call(client,[{'role':'system','content':SELECTOR_PROMPT},{'role':'user','content':json.dumps(payload,ensure_ascii=False)}],
            f"selector:{m['query_id']}:{g}",lambda v:validate_selection(v,pool,text,aliases,other))
    else:
        selected={'active':False,'spans':[],'reasons':[],'inactive_reason':'no explicit-brand competitor-free exact candidate'}
    variants,ctl=treatments(text,m['query'],selected)
    retained={b: all(s in variants['brand_evidence_movement'] for s in [u['text'] for u in __import__('core').units(text) if __import__('core').alias_present(u['text'],[b])]) for b in other}
    assert all(retained.values())
    return {'query_id':m['query_id'],'query':m['query'],'group':g,'target':target,'vendor_target':vendor,
        'source_sha256':digest(text),'candidate_count':len(pool),'candidates':pool,'selector':selected,
        'selector_call_keys':keys,'control':ctl,'other_brands':other,'competitor_sentence_verbatim_retained':retained,
        'treatment_sha256':{k:digest(v) for k,v in variants.items()},'texts':variants}


def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['dev','formal'],required=True);args=p.parse_args()
    source=ROOT/'experiments/task1027/followup32_v1'
    official=read(source/'targets_frozen.jsonl'); approvals=json.loads((source/'target_approvals.json').read_text())
    records={canonical_id(r['query_id']):r for seg in ('b2b','b2c') for r in read(ROOT/'task1027'/f'geo_bench_like_{seg}.jsonl')}
    if args.mode=='dev':
        prior=read(ROOT/'experiments/task1027/formal_20261031_full9/targets_frozen.jsonl')
        exclude={m['query_id'] for m in official}
        manifests=[]
        for seg in ('B2B','B2C'):
            manifests+=sorted([m for m in prior if m['segment']==seg and m['query_id'] not in exclude],key=lambda m:digest('grounded-dev:'+m['query_id']))[:2]
        assert len(manifests)==4
    else:
        gate=json.loads((HERE/'development_gate.json').read_text())
        assert gate['approved'] and gate['dev_sha256']==digest((HERE/gate['dev_file']).read_bytes())
        assert gate['core_sha256']==digest((HERE/'core.py').read_bytes())
        manifests=official
    out=HERE/('development_v2' if args.mode=='dev' else 'selection');out.mkdir(exist_ok=True)
    paths=[source/'targets_frozen.jsonl',source/'target_approvals.json',ROOT/'task1027/geo_bench_like_b2b.jsonl',ROOT/'task1027/geo_bench_like_b2c.jsonl']
    for path in [HERE/'core.py',HERE/'prepare.py',ROOT/'geo_llm_service.py',ROOT/'run_task1027_pilot.py']:paths.append(path)
    frozen(out/'manifest.json',{'input_code_sha256':{str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in paths},'query_ids':[m['query_id'] for m in manifests],
        'selector_prompt':SELECTOR_PROMPT,'semantic_policy':'LLM relevance selection then deterministic exact-span validation; not a semantic oracle',
        'selection_model':'service configured in task1027/llm_service.md','message_mode':'single-user-envelope-v1','thinking':'disabled'})
    client=ServiceClient(ROOT/'task1027/llm_service.md',out/'service_calls.jsonl',message_mode='single-user-envelope-v1',thinking_mode='disabled')
    rows=[]
    for m in manifests:
        vendor=dict(m['vendor_target'])
        if m['query_id'] in approvals and 'vendor_aliases' in approvals[m['query_id']]:vendor['aliases']=approvals[m['query_id']]['vendor_aliases']
        for g in ('A','B'):
            path=out/f"{m['query_id'].replace(':','_')}_{g}.json"
            if path.exists(): row=json.loads(path.read_text())
            else:
                row=select_one(client,m,records[m['query_id']],g,vendor);frozen(path,row)
            rows.append(row); print(m['query_id'],g,'active',row['selector']['active'],'control',row['control']['active'],flush=True)
    serial=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
    path=out/'selected.jsonl'
    if path.exists() and path.read_text()!=serial:raise ValueError('frozen selection changed')
    path.write_text(serial)
    atomic(out/'status.json',{'phase':'complete','queries':len(manifests),'target_count':len(rows),'active':sum(r['selector']['active'] for r in rows),
        'control_active':sum(r['control']['active'] for r in rows),'length_matched_25pct':sum(r['control'].get('length_matched_25pct',False) for r in rows),
        'selected_sha256':digest(serial),'fabricated_or_rewritten_evidence_spans':0})


if __name__=='__main__':main()
