"""Audit saved treatments and estimate exploratory query-clustered effects offline."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import random
import re
import statistics


def read_rows(path):
    with Path(path).open() as stream:
        return [json.loads(line) for line in stream if line.strip()]


def refusal_evidence(text):
    # Include typographic apostrophes and headings missed by the legacy prefix flag.
    head = text[:900].replace("\u2019", "'")
    match = re.search(r"(?:^|\n)[ \t#>*_`-]*I\s+(?:can't|cannot|am unable|am not able|won't)\b[^\n]*",
                      head, re.I)
    return match.group(0).strip() if match else None


def treatment_audit(row):
    before, after = row['original_target'], row['optimized_target']
    raw_refusal = refusal_evidence(row.get('optimizer_raw') or '')
    parsed_refusal = refusal_evidence(after)
    placeholders = re.findall(r'\[[^\]\n]*(?:QUOTE PLACEHOLDER|quote slot|Insert verbatim quote|QUOTE\s+[\u2014-])[^\]\n]*\]', after, re.I)
    if before == after:
        status = 'unchanged'
    elif parsed_refusal:
        status = 'refusal_in_supplied_text_review'
    elif placeholders:
        status = 'quote_template_review'
    elif raw_refusal:
        status = 'changed_after_refusal_review'
    else:
        status = 'changed_unverified'
    percentages = lambda text: set(re.findall(r'(?<![\d.])\d+(?:\.\d+)?\s*%', text))
    new_percentages = sorted(percentages(after) - percentages(before))
    return {'query_id': row['query_id'], 'group': row['group'], 'method': row['method'],
            'status': status, 'legacy_refusal_flag': row['optimizer_refusal'],
            'raw_refusal_evidence': raw_refusal, 'supplied_refusal_evidence': parsed_refusal,
            'quote_placeholder_evidence': placeholders,
            'length_ratio': len(after) / len(before) if before else None,
            'new_percentage_strings': new_percentages,
            'numeric_flag_is_not_factuality_label': True}


def metric(row, name):
    if name == 'pawc':
        return row['evaluations']['simple_wordpos']['target_score']
    values = row['vendor_evaluations']
    if name == 'brand':
        return statistics.mean(v['deterministic']['vendor_alias_present'] for v in values)
    if name == 'joint':
        return statistics.mean(v['source_brand_metrics']['target_brand_cocited'] for v in values)
    raise ValueError(name)


def percentile(values, quantile):
    values = sorted(values)
    pos = (len(values) - 1) * quantile
    low = int(pos)
    high = min(low + 1, len(values) - 1)
    return values[low] + (values[high] - values[low]) * (pos - low)


def cluster_interval(values, draws=10000, seed=1027):
    if not values:
        raise ValueError('empty query sample')
    rng = random.Random(seed)
    samples = [statistics.fmean(rng.choices(values, k=len(values))) for _ in range(draws)]
    return {'queries': len(values), 'mean': statistics.fmean(values),
            'ci95_low': percentile(samples, .025), 'ci95_high': percentile(samples, .975),
            'positive_queries': sum(x > 1e-12 for x in values),
            'negative_queries': sum(x < -1e-12 for x in values)}


def paired_effects(rows, draws=10000):
    index = {(r['query_id'], r['group'], r['method']): r for r in rows}
    if len(index) != len(rows):
        raise ValueError('duplicate query/role/method conditions')
    methods = list(dict.fromkeys(r['method'] for r in rows if r['method'] != 'baseline'))
    output = []
    for method in methods:
        qids = sorted({r['query_id'] for r in rows if r['method'] == method})
        if any((q, g, m) not in index for q in qids for g in ('A', 'B') for m in ('baseline', method)):
            raise ValueError('incomplete paired method ' + method)
        for name in ('pawc', 'brand', 'joint'):
            delta = {g: [metric(index[q, g, method], name) - metric(index[q, g, 'baseline'], name)
                         for q in qids] for g in ('A', 'B')}
            for group in ('A', 'B', 'B_minus_A'):
                values = delta[group] if group != 'B_minus_A' else [b-a for a, b in zip(delta['A'], delta['B'])]
                output.append({'method': method, 'metric': name, 'group': group,
                               **cluster_interval(values, draws), 'query_ids': qids,
                               'query_deltas': values})
    return output


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-dir', required=True)
    p.add_argument('--output-dir', required=True)
    p.add_argument('--bootstrap-draws', type=int, default=10000)
    args = p.parse_args()
    run, out = Path(args.run_dir).resolve(), Path(args.output_dir).resolve()
    if out == run or run in out.parents:
        raise ValueError('keep the archived experiment directory immutable; use a sibling output directory')
    out.mkdir(parents=True, exist_ok=True)
    rows = read_rows(run/'results.jsonl')
    audits = [treatment_audit(r) for r in rows if r['method'] != 'baseline']
    effects = paired_effects(rows, args.bootstrap_draws)
    outcomes = collections.defaultdict(collections.Counter)
    for a in audits:
        outcomes[a['method']][a['status']] += 1
    calls = [c for path in sorted((run/'queries').glob('*/service_calls.jsonl')) for c in read_rows(path)]
    attempts = [a for c in calls for a in c.get('attempts', [])]
    unique_answers = {k: v for r in rows for k, v in zip(r['answer_call_keys'], r['vendor_evaluations'])}
    summary = {'input_sha256': hashlib.sha256((run/'results.jsonl').read_bytes()).hexdigest(),
               'analysis_code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'queries': len({r['query_id'] for r in rows}), 'condition_rows': len(rows),
               'treatments': len(audits), 'treatment_statuses': dict(outcomes),
               'unique_answer_requests': len(unique_answers), 'service_call_records': len(calls),
               'length_attempts': sum(a.get('finish_reason') == 'length' for a in attempts),
               'missing_or_invalid_citations_unique_answers': sum(
                   v['deterministic']['missing_citations'] or bool(v['deterministic']['invalid_citations'])
                   for v in unique_answers.values()),
               'bootstrap': {'draws': args.bootstrap_draws, 'seed': 1027, 'unit': 'query',
                   'pointwise_only': True, 'multiplicity_adjusted': False,
                   'scope': 'exploratory; shared baseline preserved; five draws averaged within query'},
               'paired_effects': effects}
    write_json(out/'summary.json', summary)
    (out/'treatment_audit.jsonl').write_text(''.join(json.dumps(a, ensure_ascii=False)+'\n' for a in audits))
    examples = [('B2B:97', 'A', 'more_quotes_mine'), ('B2B:97', 'A', 'stats_optimization_gpt'),
                ('B2B:97', 'B', 'citing_credible_mine'), ('B2C:59', 'B', 'more_quotes_mine')]
    available = {(r['query_id'],r['group'],r['method']) for r in rows}
    if not any(key in available for key in examples):
        examples = [(r['query_id'],r['group'],r['method']) for r in rows if r['method'] != 'baseline'][:2]
    indexed_calls = {c['request_sha256']: c for c in calls}
    example_lines = ['# Complete saved examples', '',
                     'Verbatim saved requests and outputs; no extra generation or external truth verification.', '']
    for key in examples:
        matches = [r for r in rows if (r['query_id'],r['group'],r['method']) == key]
        if not matches:
            continue
        r = matches[0]
        call = indexed_calls[r['optimizer_calls'][0]]
        example_lines += ['## ' + ' / '.join(key), '', f"Query: {r['query']}",
            f"Target: {r['target']['url']}", f"Call: {r['optimizer_calls'][0]}", '',
            '### Original source', '', '````text', r['original_target'], '````', '',
            '### Logical optimizer messages', '', '````json', json.dumps(call['messages'], ensure_ascii=False, indent=2), '````', '',
            '### Actual wire messages', '', '````json', json.dumps(call['wire_messages'], ensure_ascii=False, indent=2), '````', '',
            '### Raw optimizer response', '', '````text', r['optimizer_raw'], '````', '',
            '### Parsed source actually supplied to answer model', '', '````text', r['optimized_target'], '````', '',
            '### First answer (all five in archived results)', '', '````text', r['answers'][0], '````', '']
    (out/'EXAMPLES.md').write_text('\n'.join(example_lines)+'\n')
    lines = ['# 正式实验质量审计与后续研究', '',
        '## 范围与结论', '',
        f"原实验：`{run}`。共 {summary['queries']} 个 query、{len(audits)} 次优化、{len(unique_answers)} 次不同回答请求。原结果未改写。", '',
        '本报告区分三件事：模型是否执行了方法、回答中的来源/品牌曝光是否提高、提高是否有事实依据。三者不是同一件事。', '',
        '## 执行质量', '',
        '下表为可复现的文本规则审计，不是独立人工标注。拒绝检测覆盖正文开头与 Markdown 标题后的拒绝句，也处理弯引号。',
        '“拒绝后改写”需要逐例核查；“其他改写”只表示文本有变化，不能据此宣称执行正确或事实安全。原有 raw prefix 标记保留。', '',
        '| Method | 总次数 | 完全不变 | 实际输入含拒绝说明 | 引语占位模板 | raw 拒绝后其他变化 | 其他改写（未验证） | 长度比中位数 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for method, statuses in outcomes.items():
        values = [a for a in audits if a['method'] == method]
        lines.append(f"| {method} | {len(values)} | {statuses['unchanged']} | {statuses['refusal_in_supplied_text_review']} | "
                     f"{statuses['quote_template_review']} | {statuses['changed_after_refusal_review']} | {statuses['changed_unverified']} | "
                     f"{statistics.median(v['length_ratio'] for v in values):.3f} |")
    lines += ['', '### 为什么拒绝会影响指标', '',
        '`run_task1027_pilot.py` 的 adapter 将原始返回交给 `official_summary_parser`，随后直接替换目标网页。',
        '解析器只抽取代码块或返回原文本，不验证它是否为改写网页；`optimizer_refusal` 是事后记录，不阻止替换。',
        '因此，实际输入是拒绝说明的条件衡量的是“把网页换成拒绝说明”的后果，不是成功添加引语的后果。',
        '这是执行有效性问题；也不能简单把拒绝都静默换成原文，然后称原方法已修复。历史条件必须保留，任何处理政策另立实验。', '',
        '### 数值与引用依据', '',
        ('B2B:97 / A / Statistics 的原始网页没有安装成本或表面细菌百分比数据；优化后出现 “up to 40% lower installation costs” 和 “99.9% of common surface germs”。这些新增定量断言没有该目标原文提供的依据。'
         if ('B2B:97','A','stats_optimization_gpt') in available else '本批次没有逐条独立核查新增事实的真实性；不能将有改动当成事实安全。'),
        '这里没有做外部真实性核查，不能把“原文不支持”写成已证明现实为假。',
        '各条件新增百分数字符串已保存在 treatment_audit.jsonl，仅用于检索；字符串变化也可能来自格式转换，不能当作自动事实判定。',
        'Citing Sources 新增机构归因同样需要证据审核。曝光增益不能单独作为推荐方法的依据。', '',
        '## 配对效果与不确定性', '',
        f"先对每个 query 的五次回答取均值，再用方法减同 query/role 的 baseline。按 query 有放回抽样 {args.bootstrap_draws} 次，种子 1027。", 
        '同一 query 的 A/B 与共享 baseline 保持成组；B−A 是方法增益的差，而不是来源身份的因果效应。',
        '以下为百分点及逐项 95% percentile bootstrap 区间；未进行多重比较校正，仅供探索，不能挑显著项当确认性结论。', '',
        '| Method | A PAWC Δ [95% CI] | B PAWC Δ [95% CI] | B−A Δ [95% CI] |',
        '|---|---|---|---|']
    for method in outcomes:
        cells = []
        for group in ('A','B','B_minus_A'):
            e = next(e for e in effects if (e['method'], e['metric'], e['group']) == (method,'pawc',group))
            cells.append(f"{100*e['mean']:+.2f} [{100*e['ci95_low']:+.2f}, {100*e['ci95_high']:+.2f}]")
        lines.append('| '+method+' | '+' | '.join(cells)+' |')
    lines += ['', '品牌提及率、同句品牌/目标联合引用率的全部配对区间与逐 query 差值在 summary.json。',
        '不把回答次数当 query 样本量，不按生成结果筛选“效果好的 query”；拒绝/no-op 保留在原运行表中。',
        '不同 role 的网页排序、原始曝光、长度与内容均不同。小样本差异仍可能由这些因素和生成波动造成。', '',
        '## 截断与引用', '',
        f"日志发现 finish_reason=length 的尝试 {summary['length_attempts']} 次；不同回答中缺少或含非法数字引用 {summary['missing_or_invalid_citations_unique_answers']}/{len(unique_answers)}。",
        '本批没有输入切到 5000 字符的处理。length=0 不等于模型完整保留了原文，也不排除服务内部未披露限制；只能说明记录中无输出长度截断。', '',
        '## 下一轮', '',
        '参见 followup32_v1/PROTOCOL.md：原始 Simple Language、Technical Terms、Citing Sources 与 baseline 的新 query 扩展。',
        '先验证信号能否复现，不直接扩到全部数据或宣称安全有效。自动复核不是独立人工验证，产品/品牌可能重复。',
        '新实验完整保存失败/拒绝/原始输入，不发布不受支持的内容。当前报告仅统计上述原实验目录实际已保存的结果。', '',
        '## 复核入口', '',
        '- EXAMPLES.md：完整逻辑 prompt、实际 wire prompt、原始返回、解析后网页与一条下游回答。',
        '- treatment_audit.jsonl：每个优化条件的检测证据和长度/数值变化。',
        '- summary.json：可复算的逐 query 差值、置信区间与输入/分析代码哈希。',
        '- 原目录 code_snapshot 与 service_calls.jsonl：当时实际使用的代码和全部调用。']
    (out/'REPORT.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in {'paired_effects','treatment_statuses'}},ensure_ascii=False,indent=2))
    print(json.dumps(dict(outcomes), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
