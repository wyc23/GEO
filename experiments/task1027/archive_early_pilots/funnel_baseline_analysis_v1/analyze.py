"""No network or generation: natural SERP availability and saved baseline conversion."""
import collections
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from task1027_prepare import canonical_id
from evaluate_geo_vendor import deterministic
from geo_brand_metrics import source_brand_metrics, source_scores
from run_official_geo_qwen_reproduction import load_official_modules, DEFAULT_COMMIT
from run_geo_split_model_experiment import build_answer_prompt

OUT = Path(__file__).resolve().parent
ROLES = ['official_product_page', 'merchant_listing', 'third_party_review_or_buying_guide', 'forum_or_discussion']
BATCHES = ['formal_20261031_full9', 'followup32_v1']


def read(path):
    with Path(path).open() as f:
        return [json.loads(x) for x in f if x.strip()]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def jsonl(name, rows):
    (OUT/name).write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows))


def weights(n, draws=10000):
    return np.random.default_rng(1027).multinomial(n, np.ones(n)/n, size=draws)


def estimate(values, cluster_ids, denominator=None, draws=10000):
    """Ratio of totals, resampling entire queries; zero denominators remain missing."""
    qids = sorted(set(cluster_ids))
    num = np.array([sum(v for v,q in zip(values,cluster_ids) if q==qid) for qid in qids], float)
    den = np.array([sum(v for v,q in zip(denominator or [1]*len(values),cluster_ids) if q==qid) for qid in qids], float)
    w = weights(len(qids), draws)
    d = w@den
    samples = (w@num)[d>0]/d[d>0]
    return {'estimate': float(num.sum()/den.sum()) if den.sum() else None,
            'ci95': np.quantile(samples,[.025,.975]).tolist() if len(samples) else [None,None],
            'numerator':float(num.sum()), 'denominator':float(den.sum()),
            'queries':len(qids), 'undefined_bootstraps':int(sum(d==0))}


def natural_summary(records):
    groups = collections.defaultdict(list)
    for r in records:
        for fields in [(),('segment',),('journey_stage',),('product',),('segment','journey_stage'),('segment','product'),('segment','journey_stage','product')]:
            groups[tuple((k,r[k]) for k in fields)].append(r)
    result=[]
    for key, rows in groups.items():
        for role in ROLES+['out_of_scope_or_unclear']:
            counts=[sum(s['category']==role for s in r['sources']) for r in rows]
            first=[min([s['source_rank'] for s in r['sources'] if s['category']==role], default=None) for r in rows]
            ranks=[x for x in first if x is not None]
            result.append({'stratum':dict(key),'role':role,'queries':len(rows),
                'appearance_probability':sum(c>0 for c in counts)/len(rows), 'mean_count':float(np.mean(counts)),
                'first_rank_histogram':dict(collections.Counter(map(str,first))),
                'first_rank_conditional_mean':float(np.mean(ranks)) if ranks else None,
                'first_rank_conditional_quantiles':np.quantile(ranks,[.25,.5,.75]).tolist() if ranks else None,
                'absent_queries':sum(x is None for x in first)})
    return result


def funnel(rows):
    q=[r['query_id'] for r in rows]
    c=[int(r['cited']) for r in rows]
    p=[int(r['cited'] and r['pawc']>0) for r in rows]
    m=[int(r['cited'] and r['pawc']>0 and r['brand']) for r in rows]
    j=[int(r['cited'] and r['pawc']>0 and r['brand'] and r['joint']) for r in rows]
    return {'n_answer_target_rows':len(rows), 'citation':estimate(c,q),
        'pawc':estimate([r['pawc'] for r in rows],q),
        'conditional_pawc':estimate([r['pawc'] if r['cited'] else 0 for r in rows],q,c),
        'positive_pawc_given_citation':estimate(p,q,c),
        'brand_given_citation_positive_pawc':estimate(m,q,p),
        'joint_given_citation_positive_pawc_brand':estimate(j,q,m),
        'marginal_brand':estimate([int(r['brand']) for r in rows],q),
        'marginal_joint':estimate([int(r['joint']) for r in rows],q),
        'nested_end_to_end':estimate(j,q),
        'breaks':dict(collections.Counter('not_cited' if not r['cited'] else 'cited_zero_pawc' if not r['pawc']>0
            else 'cited_without_brand' if not r['brand'] else 'brand_elsewhere_without_joint' if not r['joint'] else 'joint'
            for r in rows))}


def association(rows, within=True):
    """Descriptive within-query multivariable linear associations, cluster bootstrap."""
    features=['source_number','log1p_words','brand_frequency','competitor_count']
    outcomes=['citation_rate','pawc','brand_rate','joint_rate']
    qids=sorted({r['query_id'] for r in rows})
    x=np.array([[r[f] for f in features] for r in rows],float)
    y=np.array([[r[f] for f in outcomes] for r in rows],float)
    if within:
        for q in qids:
            mask=np.array([r['query_id']==q for r in rows]); x[mask]-=x[mask].mean(0); y[mask]-=y[mask].mean(0)
    else:
        x-=x.mean(0)
    scale=x.std(0); scale[scale==0]=1; x/=scale
    if not within:
        x=np.column_stack([x,np.ones(len(rows))]);features+=['intercept']
    xx=[]; xy=[]
    for q in qids:
        mask=np.array([r['query_id']==q for r in rows]); xx.append(x[mask].T@x[mask]); xy.append(x[mask].T@y[mask])
    xx=np.array(xx); xy=np.array(xy)
    w=weights(len(qids)); a=np.einsum('bq,qij->bij',w,xx); b=np.einsum('bq,qij->bij',w,xy)
    beta=np.linalg.pinv(xx.sum(0))@xy.sum(0)
    sampled=np.linalg.pinv(a)@b
    return {'features':features,'outcomes':outcomes,'feature_sd':scale.tolist(),'within_query_demeaned':within,
        'coefficients_per_feature_sd':beta.tolist(),
        'ci95':np.quantile(sampled,[.025,.975],axis=0).tolist(),
        'rank':int(np.linalg.matrix_rank(xx.sum(0))), 'singular_bootstraps':int(sum(np.linalg.matrix_rank(a)<len(features))),
        'interpretation':('Descriptive within-query linear association; brand outcome shared across A/B has zero within-query contrast.' if within
            else 'Between-query association of mean target features; uncontrolled product/intent/role differences; not causal.')}


def main():
    inputs=[ROOT/'task1027'/f'{prefix}_{seg}.jsonl' for prefix in ('natural_top10','geo_bench_like') for seg in ('b2b','b2c')]
    inputs += [ROOT/'experiments/task1027'/b/f for b in BATCHES for f in ('results.jsonl','targets_frozen.jsonl','target_approvals.json')]
    before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    natural=[r for p in inputs[:2] for r in read(p)]
    classified={canonical_id(r['query_id']):r for p in inputs[2:4] for r in read(p)}
    assert len(natural)==len(classified)==320
    for r in natural:
        assert len(r['sources'])==10 and sorted(s['source_rank'] for s in r['sources'])==list(range(1,11))
        assert all(s['category'] in ROLES+['out_of_scope_or_unclear'] for s in r['sources'])
    natural_stats=natural_summary(natural); save('natural_summary.json',natural_stats)
    conditioned=sum(all(s['search_settings']['q']==r['product']+' '+r['query'] for s in r['sources']) for r in natural)
    targets=[]; all_sources=[]; observations=[]; all_observations=[]; seen=set()
    with tempfile.TemporaryDirectory() as tmp:
        _,_,utils,template,_=load_official_modules(DEFAULT_COMMIT,Path(tmp)/'cache.json',tmp)
        for batch in BATCHES:
            path=ROOT/'experiments/task1027'/batch
            baseline={(r['query_id'],r['group']):r for r in read(path/'results.jsonl') if r['method']=='baseline'}
            manifest=read(path/'targets_frozen.jsonl')
            for m in manifest:
                qid=m['query_id']; assert qid not in seen; seen.add(qid)
                a,b=baseline[qid,'A'],baseline[qid,'B']; rec=classified[qid]
                assert a['answers']==b['answers'] and a['answer_call_keys']==b['answer_call_keys'] and len(a['answers'])==5
                texts=[s['cleaned_text'] for s in rec['sources']]
                assert a['answer_prompt']==b['answer_prompt']==build_answer_prompt(template.query_prompt,m['query'],texts)
                scores=source_scores(utils,a['answers'],10,0)['simple_wordpos']['per_completion_scores']
                assert np.allclose(scores,a['evaluations']['simple_wordpos']['per_completion_scores'],rtol=0,atol=1e-12)
                aliases=a['vendor_target']['aliases']; assert aliases==b['vendor_target']['aliases']
                for idx,s in enumerate(rec['sources']):
                    obs=[]
                    for c,answer in enumerate(a['answers']):
                        d=deterministic(answer,aliases,10,idx)
                        obs.append({'query_id':qid,'source_number':idx+1,'completion':c,'answer_key':a['answer_call_keys'][c],
                            'cited':d['target_cited'],'pawc':scores[c][idx], 'brand':d['vendor_alias_present'],
                            'joint':source_brand_metrics(answer,aliases,10,idx)['target_brand_cocited']})
                    source={'query_id':qid,'batch':batch,**{k:m[k] for k in ('segment','product','journey_stage')},
                        'source_number':idx+1,'url':s['url'],'category':s['category'],'source_sha256':hashlib.sha256(texts[idx].encode()).hexdigest(),
                        'words':len(texts[idx].split()),'log1p_words':float(np.log1p(len(texts[idx].split()))),
                        'characters':len(texts[idx]),'log1p_characters':float(np.log1p(len(texts[idx]))),
                        'brand_frequency':deterministic(texts[idx],aliases,10,idx)['vendor_occurrences'],
                        'competitor_count':len({b.casefold() for b in s['brand_names'] if b.casefold() not in {v.casefold() for v in aliases}
                            and deterministic(texts[idx],[b],10,idx)['vendor_alias_present']}),
                        'citation_rate':sum(o['cited'] for o in obs)/5, 'pawc':float(np.mean([o['pawc'] for o in obs])),
                        'conditional_pawc':float(np.mean([o['pawc'] for o in obs if o['cited']])) if any(o['cited'] for o in obs) else None,
                        'brand_rate':sum(o['brand'] for o in obs)/5,'joint_rate':sum(o['joint'] for o in obs)/5}
                    all_sources.append(source)
                    all_observations.extend(obs)
                    for g,t in m['targets'].items():
                        if t['source_index']==idx:
                            assert baseline[qid,g]['target']==t and baseline[qid,g]['original_target']==texts[idx]
                            targets.append({**source,'group':g})
                            for o in obs:
                                observations.append({**o,'group':g,'segment':m['segment'],'journey_stage':m['journey_stage']})
    assert len(seen)==48 and len(all_sources)==480 and len(targets)==96 and len(observations)==480
    jsonl('all_480_sources.jsonl',all_sources); jsonl('all_2400_answer_source_observations.jsonl',all_observations)
    jsonl('target_source_features.jsonl',targets); jsonl('target_answer_funnel.jsonl',observations)
    funnels={g:funnel([r for r in observations if g=='all' or r['group']==g]) for g in ('all','A','B')}
    strata={}
    for field in ('segment','journey_stage'):
        for value in sorted({r[field] for r in observations}):
            for group in ('A','B'):
                strata[f'{field}={value}/{group}']=funnel([r for r in observations if r[field]==value and r['group']==group])
    save('funnel.json',{'overall':funnels,'strata':strata})
    averaged=[]
    for q in sorted(seen):
        sub=[r for r in targets if r['query_id']==q]
        averaged.append({'query_id':q,**{k:float(np.mean([r[k] for r in sub])) for k in
            ('source_number','log1p_words','brand_frequency','competitor_count','citation_rate','pawc','brand_rate','joint_rate')}})
    associations={'target_within_query':association(targets),'all_sources_within_query':association(all_sources),
                  'between_query_mean_targets':association(averaged,within=False)}
    save('associations.json',associations)
    grouped={}
    for field in ('source_number','category','segment','journey_stage'):
        for value in sorted({r[field] for r in all_sources},key=str):
            sub=[r for r in all_sources if r[field]==value]; q=[r['query_id'] for r in sub]
            grouped[f'{field}={value}']={k:estimate([r[k] for r in sub],q) for k in ('citation_rate','pawc','joint_rate')}
            grouped[f'{field}={value}']['conditional_pawc']=estimate([r['pawc'] for r in sub],q,[r['citation_rate'] for r in sub])
    save('all_source_group_summary.json',grouped)
    assert before=={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    support=['geo_brand_metrics.py','evaluate_geo_vendor.py','run_official_geo_qwen_reproduction.py','run_geo_split_model_experiment.py','task1027_prepare.py']
    save('manifest.json',{'inputs_sha256':before,'code_sha256':sha(__file__),
        'support_code_sha256':{name:sha(ROOT/name) for name in support},'unit_test_sha256':sha(OUT/'test_analysis.py'),
        'numpy_version':np.__version__,'official_commit':DEFAULT_COMMIT,
        'zero_new_model_calls':True,'natural_queries':320,'product_conditioned_exact_match_queries':conditioned,
        'baseline_queries':48,'unique_baseline_answers':240,'supplied_sources':480,'answer_source_observations':2400,
        'bootstrap_draws':10000,'seed':1027,'historical_inputs_unchanged':True})
    lines=['# 两阶段基线漏斗与转化机制分析','',
        f'全量自然搜索 320 query、3,200 个结果；{conditioned}/320 的实际搜索词为 product + query（product-conditioned SERP）。生成分析使用两个批次不重复的 48 query、240 个 baseline 回答、480 个来源位置。全程零新增模型调用。','',
        '自然搜索与生成是两个不同条件下的阶段：生成使用人为类别齐全的十来源上下文，不是自然 Top-10 原样生成。不能将两个阶段的比例相乘当总体转化率。',
        '自然数据已有的 out_of_scope_or_unclear 保留在十个排名的分母，不强制归入四类；空文本也保留搜索可达性。First Rank 分布仅以出现时的排名描述，未出现单列。','',
        '| 自然来源角色 | 至少出现一次的 query 占比 | 每题平均条数 | 出现时 First Rank 均值 |','|---|---:|---:|---:|']
    for r in natural_stats:
        if not r['stratum']:
            lines.append(f"| {r['role']} | {r['appearance_probability']:.2%} | {r['mean_count']:.3f} | {r['first_rank_conditional_mean']:.2f} |")
    lines+=['','按 segment、四阶段、product 及其组合的完整出现率/条数/排名分布见 natural_summary.json。每一层都以 query 为分母。','',
        '| 目标组 | 来源引用率 | 总体 PAWC | 引用时 PAWC | 引用且 PAWC>0 后品牌提及率 | 再到同句联合引用率 |','|---|---:|---:|---:|---:|---:|']
    for g,f in funnels.items():
        keys=['citation','pawc','conditional_pawc','brand_given_citation_positive_pawc','joint_given_citation_positive_pawc_brand']
        lines.append('| '+g+' | '+' | '.join('NA' if f[k]['estimate'] is None else f"{f[k]['estimate']:.2%}" for k in keys)+' |')
    lines+=['','| 总体转化量 | 估计 | query-cluster 95%区间 |','|---|---:|---|']
    for k in ('citation','pawc','conditional_pawc','brand_given_citation_positive_pawc','joint_given_citation_positive_pawc_brand','nested_end_to_end'):
        e=funnels['all'][k];lines.append(f"| {k} | {e['estimate']:.2%} | [{e['ci95'][0]:.2%}, {e['ci95'][1]:.2%}] |")
    lines+=['','PAWC 是连续引用权重，不是二元通过事件。漏斗只以 PAWC>0 构造嵌套阶段，同时单列总体和引用条件下 PAWC。品牌可在没有引用目标网页时出现，所以也报告 marginal_brand 和 marginal_joint。',
        'A/B 共用同一 baseline 回答；Bootstrap 一次抽取整条 query，保留它的所有来源、两个靶点与五次回答，不把它们当独立样本。所有区间为 10,000 次 query-cluster percentile bootstrap，逐项探索性，未校正多重比较。','',
        '断层计数见 funnel.json：未引用、引用但零 PAWC、引用但未点名品牌、点名但不在目标引用同句、最终同句联合。它们是可观察位置，不是经过因果验证的心理机制。','',
        '480 个来源的全部引用率/总体 PAWC/条件 PAWC 在 all_480_sources.jsonl，2400个逐回答/来源观测在 all_2400_answer_source_observations.jsonl；从保存答案重新计算 pinned GEO 指标，并与历史矩阵逐值核对。',
        '此处480表示48题×10个来源位置，同一URL可能跨题重复，不表示480个独立网站。长度同时保存字符数和空白分词数；主关联模型使用log(1+词数)，无空格清洗文本的词数存在测量误差。',
        'associations.json 采用 query 固定效应的描述性线性关联，同时纳入位置、log(1+词数)、冻结品牌别名频次和同页已知竞品数，报告标准化系数与 query-cluster bootstrap 区间。已知竞品词表不代表穷尽现实所有品牌。',
        '同 query 的品牌总体提及率由同一个答案决定，A/B 目标之间没有变化，因此 query 内模型无法识别来源属性对总体提及的独立作用；接近零的系数不能解释为品牌机制无效。来源引用与联合引用可作 query 内关联。',
        '因此另提供48条query之间的模型：对每题两个靶点属性取均值，再分析其与品牌提及的关联。这是跨query描述性关联，仍受产品/意图等混杂，不能归因于某一个来源。全部480来源的query内关联也单独保存。',
        '排名、长度、品牌词与内容同时变化；关联不能证明移动或重复文字的因果效果，需后续受控重组实验。','',
        '运行：`python experiments/task1027/funnel_baseline_analysis_v1/analyze.py`。输入/代码 SHA256、样本与 bootstrap 配置见 manifest.json。历史输入计算前后哈希一致。']
    lines+=['','| 来源属性（增加1个样本标准差） | 靶点query内 PAWC关联(pp) [95%CI] | 靶点query内联合引用关联(pp) [95%CI] | 跨query品牌提及关联(pp) [95%CI] |',
            '|---|---|---|---|']
    for i,f in enumerate(associations['target_within_query']['features']):
        cells=[]
        for name,j in [('target_within_query',1),('target_within_query',3),('between_query_mean_targets',2)]:
            a=associations[name];cells.append(f"{100*a['coefficients_per_feature_sd'][i][j]:+.2f} [{100*a['ci95'][0][i][j]:+.2f}, {100*a['ci95'][1][i][j]:+.2f}]")
        lines.append('| '+f+' | '+' | '.join(cells)+' |')
    (OUT/'REPORT.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'queries':48,'sources':480,'conditioned':conditioned,'funnel':funnels},ensure_ascii=False))


if __name__=='__main__':
    main()
