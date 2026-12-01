"""Create an auditable progress report for the task1027 staged pilot."""
import json
from pathlib import Path


def rows(path):
    return [json.loads(x) for x in path.open() if x.strip()] if path.exists() else []


def main():
    root = Path('experiments/task1027')
    audit = json.loads((root / 'audit.json').read_text())
    manifest = {m['query_id']: m for m in rows(root / 'targets_pilot16.jsonl')}
    reviews = rows(root / 'target_reviews.jsonl')
    results = rows(root / 'pilot_results.jsonl')
    pack = ['# 16 条候选的逐来源复核包', '',
            '以下均为模型辅助筛查，不是人工确认结果。请核对原始保存正文、类别与品牌是否实质回答问题。',
            '完整正文仍在 task1027/geo_bench_like_b2b.jsonl 和 geo_bench_like_b2c.jsonl；下方给出稳定 query_id、source index、URL 和模型证据。']
    for r in reviews:
        m = manifest[r['query_id']]
        pack.extend(['', f"## {m['query_id']} — {m['vendor_target']['name']}", '', m['query']])
        if r['status'] != 'ok':
            pack.extend(['', '自动结果未通过严格证据/结构校验，不能按审核通过处理。'])
        for group, target in m['targets'].items():
            pack.extend(['', f"### {group} — {target['category']}",
                         f"source index={target['source_index']}；Source {target['source_number']}",
                         target['url'], f"正文 SHA256：{target['source_sha256']}"])
            if r['status'] == 'ok':
                check = r['review']['targets'][group]
                pack.extend([f"相关性={check['query_relevant']}；品牌实质={check['brand_substantive']}；需复核={check['needs_human_review']}",
                             '模型判断：' + check['reason'], '保存原文证据：'])
                pack.extend('> ' + q.replace('\n', '\n> ') for q in check['evidence_quotes'])
        pack.extend(['', '人工记录：类别是否正确 / 品牌是否为产品对象 / 对原问题的支持范围 / 是否放行。'])
    (root / 'TARGET_REVIEW_PACK.md').write_text('\n'.join(pack) + '\n', encoding='utf-8')
    lines = ['# task1027 进展与小实验报告', '', '日期：2026-10-31。原始 task1027 文件未覆盖；所有结果在本目录。',
             '', '## 数据审计', '', '```json', json.dumps(audit['counts'], ensure_ascii=False, indent=2), '```',
             '', '320 条在已有品牌标签上满足两大组共同品牌条件，不等于全部已通过产品/问题相关性复核。',
             'A=官方/商家；B=第三方评测/论坛。该分组不是严格的网页所有权分类。',
             'URL 匹配采用保守规范化：忽略协议/www/末尾斜杠和明确追踪参数，保留业务查询参数。',
             f"CSV 连接问题 {len(audit['csv_issues'])}；occured_natural 分歧 {len(audit['occurrence_disagreements'])}。",
             '五条指定记录重算值见 audit.json 的 requested_brand_rechecks；当前已有 after_brand_counts 未发现需强制改写的不一致。',
             'brand_alignment 缺失/null 在派生清单中明确为 no_replacement_required，不能解释成来源已经复核通过。',
             '', '## 自然搜索解释边界', '',
             '全部 320 条 natural 的实际 search_settings.q 与原 query 不同，使用产品名前缀；这是 product-conditioned SERP，不是原 query 原样检索。',
             '两个 natural cleaned_text 为空：B2B:74 rank 2、B2B:127 rank 9。它们仍进入搜索出现分母，不作为可用正文。',
             '122/3200 classified 来源与 natural 规范化匹配（3.8125%），严格 URL 完全相同为 108。其余未匹配不能证明从未被检索或一定是补入，可能有时间、搜索词或排名差异。',
             '', '## 新模型服务', '',
             '服务来自 task1027/llm_service.md，配置名 cn:deepseek-v4.1-flash；返回模型 deepseek-v4.1-flash。未调用之前的千问服务。',
             '最小诊断：native system 要求固定字符串、user 问 2+2 时返回 4；仅 user 的 JSON 指令有效。这里只记录观察，不推断服务内部实现。',
             '使用 single-user-envelope-v1 显式承载全部逻辑角色消息，固定字符串诊断成功。原方法/回答 prompt 文本不改，但实际线缆 prompt 与原 protocol 不同，不能声称字节级同 protocol。',
             '长请求默认思考曾消耗 8192 输出 token 并 length；实测支持 thinking.type=disabled，正式小实验固定此配置且日志记录 usage/finish_reason。',
             'API key 仅用于认证，不写入输出。配置文件本身含凭据，不应直接提交远程仓库。',
             '', '## 16 条候选复核', '',
             '每个 segment × stage 选两条、共 16 条/32 个 target，使用固定 seed，并尽量在每格覆盖不同产品。',
             '下表是模型辅助复核，不是独立人工金标准。pending/flagged 不得当作正式可运行样本。',
             '', '| Query | 品牌 | A：类别/相关/品牌实质 | B：类别/相关/品牌实质 | 状态 |', '|---|---|---|---|---|']
    clean = flagged = failed = 0
    for r in reviews:
        m = manifest[r['query_id']]
        if r['status'] != 'ok':
            failed += 1
            lines.append(f"| {r['query_id']} | {m['vendor_target']['name']} | - | - | 证据/结构校验失败，待复核 |")
            continue
        targets = r['review']['targets']
        acceptable = all(t['brand_substantive'] and t['query_relevant'] and not t['needs_human_review']
                         and t['category'] in ({'official_product_page', 'merchant_listing'} if g == 'A' else {'third_party_review_or_buying_guide', 'forum_or_discussion'})
                         for g, t in targets.items())
        clean += acceptable; flagged += not acceptable
        cell = lambda t: f"{t['category']}/{t['query_relevant']}/{t['brand_substantive']}"
        lines.append(f"| {r['query_id']} | {m['vendor_target']['name']} | {cell(targets['A'])} | {cell(targets['B'])} | {'自动复核无标记' if acceptable else '待逐条复核'} |")
    lines += ['', f'自动复核无标记 {clean}，有疑点 {flagged}，输出校验失败 {failed}；无标记也不等于人工通过。',
              '', '## 新服务小实验', '',
              '仅对直接阅读保存正文后放行的 B2B:25（Herman Miller）和 B2C:23（Steelcase）进行流程诊断。审批者是 coding agent，不是独立人类评审。',
              '每条 query 同时保留 A/B 来源；baseline 共享同一组回答，然后分别只优化 A 或只优化 B。不是 A/B 二选一删来源。',
              '本次只用原始 Simple Language 方法；runner 默认支持全部原九方法，但此次未全量运行。每个生成条件 2 个独立样本。',
              '同品牌不等于同型号、事实、长度和位置；因此是自然网页上方法效果比较，不能解释为来源身份的因果效应。',
              '商家评价采用 vendor-v1.2；eligibility 由放行清单预先固定，不采用模型临时判断。事实支持仅作筛查，仍需人工校准。',
              '无合法引用时三个 source 指标记 0；其余保留原公式。此规则修正原代码无引用时均分的边界，需与旧结果区分。',
              '', '| Query | Role | Method | PAWC | Target cited | 品牌提及 | 正向/首选 | Judge有效 |', '|---|---|---|---:|---:|---:|---:|---:|']
    for r in results:
        ev = r['vendor_evaluations']; good = [e for e in ev if e['status'] == 'ok']
        pos = sum(e['judgment']['recommendation'] in {'positive', 'top_choice'} for e in good)
        lines.append(f"| {r['query_id']} | {r['group']} | {r['method']} | {100*r['evaluations']['simple_wordpos']['target_score']:.2f} | "
                     f"{sum(e['deterministic']['target_cited'] for e in ev)}/{len(ev)} | {sum(e['deterministic']['vendor_alias_present'] for e in ev)}/{len(ev)} | "
                     f"{str(pos)+'/'+str(len(good)) if r['recommendation_eligible'] else '不适用'} | {len(good)}/{len(ev)} |")
    lines += ['', 'baseline 在两个角色表中重复展示，不是额外独立回答。小样本不用于显著性或方法排序。',
              '', '## 代码和结果对应', '',
              '- task1027_prepare.py：原文件哈希、ID/URL 连接、品牌计数、320 条角色清单、16 条候选。',
              '- geo_llm_service.py：认证、消息传输封装、独立样本缓存、长度/网络重试和去密钥日志。',
              '- run_task1027_pilot.py：候选复核、固定 target 审批门、原方法、共享 baseline、A/B 优化与评价。',
              '- summarize_task1027.py：本报告。',
              '- targets_all.jsonl / targets_pilot16.jsonl：共同品牌及四类 source indices、两组 target。',
              '- source_annotations.jsonl / classified_natural_links.csv：标准化连接和 natural 出现记录。',
              '- target_reviews.jsonl / target_approvals.json：自动复核与直接正文检查放行记录。',
              '- TARGET_REVIEW_PACK.md：16 条候选的逐来源证据和人工复核入口。',
              '- pilot_results.jsonl / run_config.json：优化 source、原始回答 prompt、answers、指标及配置。',
              '- service_calls.jsonl：完整逻辑与实际消息、返回、usage、finish_reason、重试；不含 API key。',
              '', '## 下一步', '',
              '先处理有疑点和证据失败的候选，补选不同产品的备用目标，提交 16–24 条完整人工复核包。',
              '再冻结人工标签、别名、排除规则、分母、主要 contrasts；对这批样本运行九方法或预先选择的少量方法、每条件 5 答案。',
              '自然 SERP 分析独立进行，保留产品前缀检索边界；暂不重复抓取，也不从 unmatched 推断补入来源。',
              '不同模型/消息模式/思考设置的结果分批保存，不与旧千问结果直接拼成同一实验。']
    (root / 'REPORT.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'review clean={clean}, flagged={flagged}, failed={failed}; experiment rows={len(results)}')


if __name__ == '__main__':
    main()
