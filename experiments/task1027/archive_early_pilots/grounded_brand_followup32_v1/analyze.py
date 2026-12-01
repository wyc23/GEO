"""Paired ITT/active effects, same-model controls, and historical DeepSeek bridge."""
import argparse
import collections
import json
from pathlib import Path
import numpy as np
from core import ROOT,HERE,read,digest,atomic


def mean_metric(row,name):
    if name=='pawc':return row['evaluations']['simple_wordpos']['target_score']
    ev=row['vendor_evaluations']
    if name=='brand':return float(np.mean([v['deterministic']['vendor_alias_present'] for v in ev]))
    if name=='joint':return float(np.mean([v['source_brand_metrics']['target_brand_cocited'] for v in ev]))
    if name=='citation':return float(np.mean([v['deterministic']['target_cited'] for v in ev]))
    raise ValueError(name)


def interval(pairs):
    if not pairs:return {'queries':0,'target_pairs':0,'mean':None,'ci95':[None,None]}
    groups=collections.defaultdict(list)
    for q,delta in pairs:groups[q].append(delta)
    qids=sorted(groups);num=np.array([sum(groups[q]) for q in qids]);den=np.array([len(groups[q]) for q in qids])
    w=np.random.default_rng(1027).multinomial(len(qids),np.ones(len(qids))/len(qids),size=10000)
    samples=(w@num)/(w@den)
    return {'queries':len(qids),'target_pairs':len(pairs),'mean':float(num.sum()/den.sum()),
        'ci95':np.quantile(samples,[.025,.975]).tolist(),'query_ids':qids,'query_sum_delta':num.tolist(),'query_pair_counts':den.tolist()}


def analyze(model):
    folder=HERE/'models'/model;rows=read(folder/'results.jsonl')
    index={(r['query_id'],r['group'],r['method']):r for r in rows};assert len(index)==len(rows)
    selections={(r['query_id'],r['group']):r for r in read(HERE/'selection_reviewed/selected.jsonl')}
    old={(r['query_id'],r['group'],r['method']):r for r in read(ROOT/'experiments/task1027/followup32_v1/results.jsonl')}
    effects=[]
    comparisons=[('query_header','baseline'),('brand_evidence_movement','baseline'),('brand_evidence_movement','query_header'),
        ('brand_evidence_movement','non_target_movement_control'),('non_target_movement_control','query_header'),
        ('brand_evidence_movement','simple_language_mine'),('brand_evidence_movement','technical_terms_mine'),
        ('simple_language_mine','baseline'),('technical_terms_mine','baseline')]
    for subset in ('ITT','active','active_length_matched_control'):
        for group in ('all','A','B'):
            keys=[(q,g) for (q,g),s in selections.items() if (group=='all' or group==g)
                and (subset=='ITT' or s['selector']['active'])
                and (subset!='active_length_matched_control' or (s['control']['active'] and s['control'].get('length_matched_25pct',False)))]
            for method,reference in comparisons:
                for metric in ('pawc','brand','joint','citation'):
                    pairs=[(q,mean_metric(index[q,g,method],metric)-mean_metric(index[q,g,reference],metric)) for q,g in keys
                           if (q,g,method) in index and (q,g,reference) in index]
                    effects.append({'subset':subset,'group':group,'method':method,'reference':reference,'metric':metric,**interval(pairs)})
            if model=='deepseek':
                for reference in ('baseline','simple_language_mine','technical_terms_mine'):
                    for metric in ('pawc','brand','joint','citation'):
                        pairs=[(q,mean_metric(index[q,g,'brand_evidence_movement'],metric)-mean_metric(old[q,g,reference],metric)) for q,g in keys if (q,g,'brand_evidence_movement') in index]
                        effects.append({'subset':subset,'group':group,'method':'brand_evidence_movement','reference':'historical_'+reference,'metric':metric,**interval(pairs)})
                        if reference!='baseline':
                            pairs=[(q,(mean_metric(index[q,g,'brand_evidence_movement'],metric)-mean_metric(index[q,g,'baseline'],metric))-
                                (mean_metric(old[q,g,reference],metric)-mean_metric(old[q,g,'baseline'],metric))) for q,g in keys if (q,g,'brand_evidence_movement') in index]
                            effects.append({'subset':subset,'group':group,'method':'movement_minus_fresh_baseline','reference':'historical_'+reference+'_minus_historical_baseline','metric':metric,**interval(pairs)})
    drift=[]
    if model=='deepseek':
        for g in ('A','B'):
            for metric in ('pawc','brand','joint','citation'):
                pairs=[(q,mean_metric(r,metric)-mean_metric(old[q,g,'baseline'],metric)) for (q,group,m),r in index.items() if group==g and m=='baseline']
                drift.append({'group':g,'metric':metric,**interval(pairs)})
    judges={}
    for method in {r['method'] for r in rows}:
        vs=[(r,v) for r in rows if r['method']==method for v in r['vendor_evaluations']]
        unique={k:v for r in rows if r['method']==method for k,v in zip(r['answer_call_keys'],r['vendor_evaluations'])}
        eligible=[(r,v) for r,v in vs if r['recommendation_eligible']]
        usable=[(r,v) for r,v in eligible if v['status']=='ok' and v['semantic_audit']['usable_for_recommendation_summary']]
        judges[method]={'answer_target_records':len(vs),'unique_answer_requests':len(unique),
            'unique_judge_error':sum(v['status']!='ok' for v in unique.values()),
            'semantic_review_unique':sum(v.get('semantic_audit',{}).get('status')=='review_required' for v in unique.values()),
            'eligible_answer_target_records':len(eligible),'usable_eligible_records':len(usable),
            'positive_or_top_choice_usable_count':sum(v['judgment']['recommendation'] in ('positive','top_choice') for r,v in usable),
            'original_support_claim_counts':dict(collections.Counter(c['original_support'] for r,v in vs if v['status']=='ok' for c in v['judgment']['claims'])),
            'supplied_support_claim_counts':dict(collections.Counter(c['supplied_support'] for r,v in vs if v['status']=='ok' for c in v['judgment']['claims']))}
    quality={}
    for method in {r['method'] for r in rows}:
        subset=[r for r in rows if r['method']==method]
        quality[method]={'targets':len(subset),'optimizer_refusal':sum(r['optimizer_refusal'] for r in subset),
            'optimizer_noop':sum(r['optimizer_noop'] for r in subset),
            'other_brand_count_changed':sum(r['collateral_brand_audit']['other_brand_count_changed'] for r in subset)}
    logs=[c for p in (folder/'queries').glob('*/service_calls.jsonl') for c in read(p)]
    result={'model':model,'result_sha256':digest((folder/'results.jsonl').read_bytes()),'effects':effects,'baseline_drift':drift,
        'judge_descriptive':judges,'collateral':quality,'queries_saved':len({r['query_id'] for r in rows}),
        'condition_rows':len(rows),'expected_condition_rows':384,'length_attempts':sum(a.get('finish_reason')=='length' for c in logs for a in c.get('attempts',[])),
        'bootstrap_draws':10000,'seed':1027,'confidence_intervals':'pointwise query-cluster percentile; no multiplicity correction'}
    atomic(folder/'analysis.json',result)
    lines=[f'# {model} 受控证据重组实验','',f"保存 {result['queries_saved']} query、{len(rows)}/384 个条件记录。每 query 五次回答先取均值，A/B 同 query 成组 bootstrap 10000 次。",'',
        '主比较使用当前同模型 baseline 与当前重跑原版三种条件（baseline、Simple Language、Technical Terms）。DeepSeek 另列与旧32条结果的直接配对差及基线差分，时间/后端版本变化仍需保留解释。',
        '所有模型共用答案生成前冻结的 DeepSeek Selector；跨模型差别反映回答及 judge，而不混入不同 Selector。active 基于原文证据选择，不基于答案表现；inactive 仍有五次独立请求进入 ITT。',
        '无证据时 movement/control 等于 query_header 的输入，但独立回答会有随机差异。控制组只是未选中的后半部片段，并非保证无关；25%词数匹配子集额外报告。','',
        '| 子集 | role | 对照 | PAWC 差(pp) [95%CI] | 品牌提及差(pp) [95%CI] | 同句联合差(pp) [95%CI] | query数 |',
        '|---|---|---|---|---|---|---:|']
    for subset in ('ITT','active','active_length_matched_control'):
        for group in ('A','B'):
            for ref in ('baseline','query_header','non_target_movement_control','simple_language_mine','technical_terms_mine'):
                es=[next(e for e in effects if e['subset']==subset and e['group']==group and e['method']=='brand_evidence_movement' and e['reference']==ref and e['metric']==m) for m in ('pawc','brand','joint')]
                values=['NA' if e['mean'] is None else f"{100*e['mean']:+.2f} [{100*e['ci95'][0]:+.2f}, {100*e['ci95'][1]:+.2f}]" for e in es]
                lines.append('| '+' | '.join([subset,group,ref,*values,str(es[0]['queries'])])+' |')
    lines+=['','全部角色汇总、逐 query 配对差、历史桥接与 judge/竞品统计见 analysis.json。','',
        '确定性结构操作保证被移动片段来自原文且不改写措辞。它不证明原网页事实真实，也不证明选择器语义永远正确；开发样本纠错、抽样复核与完整原文应结合阅读。',
        '竞品计数/原句保留不等同于语义归属完全不变；移动可能改变邻接上下文。来源 PAWC、品牌点名、同句共现均不等于推荐或事实支持。',
        'vendor-v1.3 的格式失败和语义复核记录保留，推荐分母使用冻结适用性标签和可用判断，不能把失败当负面。未做独立人工 judge 准确率验证。',
        '结果只有在明确的 movement-vs-header、movement-vs-control 以及原方法对照同时支持时，才讨论证据组织机制；不能由单一指标变化直接归因于品牌锚定。',
        '完整输入、返回、重试、finish_reason、usage 在 queries/*/service_calls.jsonl；每个条件的完整 source/answer 与四层评价在 results.jsonl。']
    (folder/'REPORT.md').write_text('\n'.join(lines)+'\n')


def overview():
    state=json.loads((HERE/'status.json').read_text());sel=read(HERE/'selection_reviewed/selected.jsonl')
    lines=['# 下一阶段：受控证据重组实验总结','',f"当前状态：{state['phase']}。32 query、64 个角色靶点；冻结的 Selector active 为 {sum(s['selector']['active'] for s in sel)}/64。",'',
        '研究把证据组织、query导引头和简单位置移动分开比较，三个模型分别生成同模型对照与评价。原历史实验产物未改写。','']
    for model,s in state['models'].items():
        lines.append(f"- {model}：{s['phase']}，完成 {len(s.get('completed',[]))}/32；详细结果 models/{model}/REPORT.md。")
    lines+=['','主协议见 PROTOCOL.md；可复算代码与输入哈希见 manifest.json；开发纠错与校验见 DEVELOPMENT_REPORT.md；模型原始选择见 selection/selected.jsonl，生成前复核后的证据与offset见 selection_reviewed/selected.jsonl。',
        '如有模型失败，不用其他模型结果补齐；status.json 与各 worker 日志保留失败原因。阶段结论以各模型实际完成的配对结果为准。']
    (HERE/'REPORT.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model');p.add_argument('--overview',action='store_true');args=p.parse_args()
    if args.model:analyze(args.model)
    if args.overview:overview()
