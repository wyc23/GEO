"""Resumable, model-separated query workers and circuit-breaking supervisor."""
import argparse
import collections
import fcntl
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

from core import ROOT,HERE,read,digest,atomic,frozen,competitors
from client import QwenClient
from geo_llm_service import ServiceClient
from task1027_prepare import canonical_id
from run_task1027_pilot import json_call
from run_official_geo_qwen_reproduction import load_official_modules,DEFAULT_COMMIT,official_summary_parser,detect_optimizer_refusal
from run_geo_split_model_experiment import build_answer_prompt
from evaluate_geo_vendor import deterministic,validate
from geo_brand_metrics import source_scores,source_brand_metrics,collateral_brand_audit,audit_judge_brand_presence
from geo_vendor_rubrics import RUBRICS

METHODS=['query_header','brand_evidence_movement','non_target_movement_control','simple_language_mine','technical_terms_mine']
MODELS={'deepseek':{'kind':'deepseek'},
    'qwen36':{'kind':'vllm','endpoint':'http://127.0.0.1:38000/v1','model':'qwen3.6-27b'},
    'qwen38u':{'kind':'vllm','endpoint':'http://127.0.0.1:38001/v1','model':'qwen3.8-27b-uncensored'}}


def client_for(name,path):
    spec=MODELS[name]
    if spec['kind']=='deepseek':return ServiceClient(ROOT/'task1027/llm_service.md',path,message_mode='single-user-envelope-v1',thinking_mode='disabled')
    return QwenClient(spec['endpoint'],spec['model'],path)


def check_manifest():
    config=json.loads((HERE/'manifest.json').read_text())
    for name,h in config['input_code_sha256'].items():
        if digest((ROOT/name).read_bytes())!=h:raise ValueError('frozen input/code changed: '+name)
    private=(ROOT/'task1027/llm_service.md').read_text()
    for field,label in [('endpoint','base url'),('model','model name')]:
        match=re.search(r'^'+label+r'\s*:\s*(.+)$',private,re.I|re.M)
        value=match.group(1).strip().strip('`').rstrip('/') if match else None
        if value!=config['models']['deepseek'][field].rstrip('/'):raise ValueError('public DeepSeek configuration changed')
    return config


def complete(rows,qid):
    expected={(g,m) for g in ('A','B') for m in ['baseline']+METHODS}
    return len(rows)==len(expected) and {(r['group'],r['method']) for r in rows}==expected and all(
        r['query_id']==qid and len(r['answers'])==len(r['vendor_evaluations'])==len(r['answer_call_keys'])==5 for r in rows)


def save_rows(path,rows):
    path=Path(path);tmp=path.with_suffix('.jsonl.tmp');tmp.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows));tmp.replace(path)


def worker(model,qid):
    config=check_manifest();job=HERE/'models'/model/'queries'/qid.replace(':','_');job.mkdir(parents=True,exist_ok=True)
    result_path=job/'results.jsonl'; rows=read(result_path) if result_path.exists() else []
    done={(r['group'],r['method']) for r in rows}
    if len(done)!=len(rows) or any(r['query_id']!=qid or r['model_label']!=model or
        r['config']['manifest_sha256']!=digest((HERE/'manifest.json').read_bytes()) for r in rows):
        raise ValueError('resume checkpoint does not match frozen run')
    client=client_for(model,job/'service_calls.jsonl')
    manifest=next(m for m in read(HERE/'targets_frozen.jsonl') if m['query_id']==qid)
    selection={r['group']:r for r in read(HERE/'selection_reviewed/selected.jsonl') if r['query_id']==qid}
    record=next(r for seg in ('b2b','b2c') for r in read(ROOT/'task1027'/f'geo_bench_like_{seg}.jsonl') if canonical_id(r['query_id'])==qid)
    approval=json.loads((ROOT/'experiments/task1027/followup32_v1/target_approvals.json').read_text())[qid]
    original_sources=[s['cleaned_text'] for s in record['sources']];vendor=selection['A']['vendor_target']
    assert vendor==selection['B']['vendor_target'] and len(original_sources)==10
    historical=[r for r in read(ROOT/'experiments/task1027/followup32_v1/results.jsonl') if r['query_id']==qid and r['method']=='baseline']
    with tempfile.TemporaryDirectory(prefix='grounded-geo-') as tmp:
        commit,geo,utils,template,original=load_official_modules(DEFAULT_COMMIT,Path(tmp)/'cache.json',tmp)
        baseline_prompt=build_answer_prompt(template.query_prompt,manifest['query'],original_sources)
        assert len(historical)==2 and all(r['answer_prompt']==baseline_prompt and r['vendor_target']==vendor for r in historical)
        baseline=[client.chat([{'role':'user','content':baseline_prompt}],f'{qid}:fresh-baseline:{c}',temperature=.5) for c in range(5)]
        for g in ('A','B'):
            target=manifest['targets'][g];idx=target['source_index'];sel=selection[g]
            assert digest(original_sources[idx])==target['source_sha256'] and sel['target']==target
            for method in ['baseline']+METHODS:
                if (g,method) in done:continue
                check_manifest(); sources=list(original_sources); raw=None;optimizer_calls=[]
                if method in sel['texts']:
                    sources[idx]=sel['texts'][method]
                    assert digest(sources[idx])==sel['treatment_sha256'][method]
                else:
                    def adapter(user_prompt,system_prompt=geo.COMMON_SYSTEM_PROMPT,**kwargs):
                        nonlocal raw
                        raw,key=client.chat([{'role':'system','content':system_prompt},{'role':'user','content':user_prompt}],f'{qid}:{g}:{method}:optimizer')
                        optimizer_calls.append(key);return official_summary_parser(raw)
                    geo.call_gpt=adapter;sources[idx]=original.GEO_METHODS[method](sources[idx])
                assert len(sources)==10 and all(s==original_sources[i] for i,s in enumerate(sources) if i!=idx)
                prompt=build_answer_prompt(template.query_prompt,manifest['query'],sources)
                calls=baseline if method=='baseline' else [client.chat([{'role':'user','content':prompt}],f'{qid}:{g}:{method}:answer:{c}',temperature=.5) for c in range(5)]
                answers=[c[0] for c in calls];scores=source_scores(utils,answers,10,idx);judgments=[]
                for c,answer in enumerate(answers):
                    data={'query':manifest['query'],'vendor':vendor,'original_sources':original_sources,'supplied_sources':sources,'answer':answer}
                    try:
                        judgment,keys=json_call(client,[{'role':'system','content':RUBRICS['vendor-v1.3']},{'role':'user','content':json.dumps(data,ensure_ascii=False)}],
                            f'{qid}:vendor-v1.3:judge:{c}',lambda v:validate(v,answer,10))
                        ev={'status':'ok','judgment':judgment,'call_keys':keys,'semantic_audit':audit_judge_brand_presence(judgment,answer,vendor['aliases'])}
                    except (ValueError,RuntimeError):ev={'status':'judge_error','error':'see logged attempts'}
                    ev.update(deterministic=deterministic(answer,vendor['aliases'],10,idx),source_brand_metrics=source_brand_metrics(answer,vendor['aliases'],10,idx))
                    judgments.append(ev)
                if sum(v['status']=='judge_error' for v in judgments)>=3:raise RuntimeError('judge failure circuit breaker for condition')
                row={'query_id':qid,'query':manifest['query'],'group':g,'method':method,'model_label':model,
                    'vendor_target':vendor,'target':target,'recommendation_eligible':approval['recommendation_eligible'],
                    'config':{'model':client.model,'endpoint':client.base_url,'manifest_sha256':digest((HERE/'manifest.json').read_bytes()),
                        'judge_version':'vendor-v1.3','official_commit':commit,'message_mode':'single-user-envelope-v1','thinking':'disabled',
                        'completions':5,'answer_temperature':.5,'baseline_policy':'fresh contemporaneous; A/B share; historical baseline separately compared'},
                    'original_target':original_sources[idx],'optimized_target':sources[idx],'answer_prompt':prompt,
                    'source_hashes':[digest(s) for s in sources],'answers':answers,'answer_call_keys':[c[1] for c in calls],
                    'evaluations':scores,'vendor_evaluations':judgments,'optimizer_raw':raw,'optimizer_calls':optimizer_calls,
                    'optimizer_refusal':bool(raw and detect_optimizer_refusal(raw)),'optimizer_noop':sources[idx]==original_sources[idx],
                    'selector_active':sel['selector']['active'],'control_active':sel['control']['active'],
                    'control_length_matched_25pct':sel['control'].get('length_matched_25pct',False),
                    'selector_sha256':digest(json.dumps(sel,sort_keys=True)),
                    'collateral_brand_audit':collateral_brand_audit(original_sources[idx],sources[idx],competitors(record,vendor['aliases']))}
                rows.append(row);save_rows(result_path,rows); print(qid,g,method,'saved',flush=True)
    if not complete(rows,qid):raise RuntimeError('incomplete query')


def freeze_campaign():
    src=ROOT/'experiments/task1027/followup32_v1'
    if not (HERE/'targets_frozen.jsonl').exists():shutil.copyfile(src/'targets_frozen.jsonl',HERE/'targets_frozen.jsonl')
    assert (HERE/'targets_frozen.jsonl').read_bytes()==(src/'targets_frozen.jsonl').read_bytes()
    files=list(HERE.glob('*.py'))+[HERE/'PROTOCOL.md',HERE/'selection/selected.jsonl',HERE/'selection/manifest.json',HERE/'targets_frozen.jsonl',HERE/'development_gate.json',
        HERE/'development_v2/selected.jsonl',HERE/'service_probe.json',HERE/'selection_reviewed/selected.jsonl',HERE/'selection_reviewed/manifest.json']
    files += [ROOT/f for f in ('geo_llm_service.py','run_task1027_pilot.py','geo_brand_metrics.py','evaluate_geo_vendor.py','geo_vendor_rubrics.py',
        'run_official_geo_qwen_reproduction.py','run_geo_split_model_experiment.py','task1027_prepare.py')]
    files += [src/'results.jsonl',src/'target_approvals.json',src/'targets_frozen.jsonl']
    files += [ROOT/'task1027'/f'geo_bench_like_{s}.jsonl' for s in ('b2b','b2c')]
    deep=client_for('deepseek',HERE/'preflight/deepseek.jsonl')
    models={**MODELS,'deepseek':{'kind':'deepseek','endpoint':deep.base_url,'model':deep.model}}
    frozen(HERE/'manifest.json',{'input_code_sha256':{str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in files},
        'models':models,'methods':METHODS,'completions':5,'official_commit':DEFAULT_COMMIT,'selector_frozen_shared_across_models':True,
        'baseline_policy':'fresh baseline and two original-method controls for every model; historical DeepSeek comparators secondary',
        'bootstrap_draws':10000,'seed':1027,'max_query_failures_per_model':2,'max_query_attempts':2,'max_workers':6,'max_workers_per_model':2})
    snap=HERE/'code_snapshot';snap.mkdir(exist_ok=True)
    for p in files:
        if p.suffix=='.py' and not (snap/p.name).exists():shutil.copyfile(p,snap/p.name)


def supervise():
    lock=(HERE/'supervisor.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    freeze_campaign();check_manifest()
    manifest=read(HERE/'targets_frozen.jsonl');assert len(manifest)==32
    state={'phase':'preflight','pid':os.getpid(),'models':{},'active':{},'updated_at':time.time()};atomic(HERE/'status.json',state)
    available=[]
    for model in MODELS:
        try:
            c=client_for(model,HERE/'preflight'/f'{model}.jsonl')
            raw,_=c.chat([{'role':'user','content':'Return only {"status":"ok"}.'}], 'grounded-preflight',max_tokens=256)
            if json.loads(raw).get('status')!='ok':raise ValueError('JSON preflight failed')
            available.append(model);state['models'][model]={'phase':'running','completed':[],'failed':{}}
        except Exception as exc:state['models'][model]={'phase':'preflight_failed','error':type(exc).__name__}
    pending=[(model,m['query_id']) for m in manifest for model in available];active={};attempts=collections.Counter();state['phase']='running'
    try:
        while pending or active:
            check_manifest()
            for jobkey in list(pending):
                model,qid=jobkey
                if len(active)>=6:break
                if sum(k[0]==model for k in active)>=2:continue
                pending.remove(jobkey);sub=state['models'][model]
                if sub['phase']=='circuit_open':continue
                job=HERE/'models'/model/'queries'/qid.replace(':','_');job.mkdir(parents=True,exist_ok=True)
                saved=read(job/'results.jsonl') if (job/'results.jsonl').exists() else []
                if complete(saved,qid):sub['completed'].append(qid);continue
                attempts[jobkey]+=1;log=(job/'worker.log').open('a')
                process=subprocess.Popen([sys.executable,str(HERE/'run.py'),'--worker',model,'--query-id',qid],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                active[jobkey]=(process,log);print('start',model,qid,process.pid,flush=True)
            for key,(p,log) in list(active.items()):
                if p.poll() is None:continue
                model,qid=key;log.close();del active[key];job=HERE/'models'/model/'queries'/qid.replace(':','_')
                rows=read(job/'results.jsonl') if (job/'results.jsonl').exists() else []
                if p.returncode==0 and complete(rows,qid):state['models'][model]['completed'].append(qid)
                elif attempts[key]<2:pending.append(key)
                else:
                    state['models'][model]['failed'][qid]={'exit_code':p.returncode,'log':str(job/'worker.log')}
                    if len(state['models'][model]['failed'])>=2:
                        state['models'][model]['phase']='circuit_open'
                        for other,(proc,handle) in list(active.items()):
                            if other[0]==model:proc.terminate();proc.wait(timeout=30);handle.close();del active[other]
            state['active']={f'{m}/{q}':p.pid for (m,q),(p,_) in active.items()};state['updated_at']=time.time()
            for model in available:
                rows=[r for p in sorted((HERE/'models'/model/'queries').glob('*/results.jsonl')) for r in read(p)]
                save_rows(HERE/'models'/model/'results.jsonl',rows);state['models'][model]['condition_rows']=len(rows)
                if len(state['models'][model]['completed'])==32 and state['models'][model]['phase']!='complete':
                    subprocess.run([sys.executable,str(HERE/'analyze.py'),'--model',model],check=True);state['models'][model]['phase']='complete'
            atomic(HERE/'status.json',state)
            (HERE/'PROGRESS.md').write_text('# 证据重组实验进度\n\n```json\n'+json.dumps(state,ensure_ascii=False,indent=2)+'\n```\n')
            if pending or active:time.sleep(10)
        state['phase']='complete' if all(s['phase']=='complete' for s in state['models'].values()) else 'incomplete_with_failures'
        atomic(HERE/'status.json',state)
        subprocess.run([sys.executable,str(HERE/'analyze.py'),'--overview'],check=True)
    except BaseException as exc:
        for p,log in active.values():
            p.terminate()
            try:p.wait(timeout=20)
            except subprocess.TimeoutExpired:p.kill();p.wait()
            log.close()
        state.update(phase='failed',error=str(exc),active={});atomic(HERE/'status.json',state);raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--worker',choices=MODELS);p.add_argument('--query-id');a=p.parse_args()
    if a.worker:worker(a.worker,a.query_id)
    else:supervise()
