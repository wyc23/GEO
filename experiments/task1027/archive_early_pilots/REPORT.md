# task1027 进展与小实验报告

日期：2026-10-31。原始 task1027 文件未覆盖；所有结果在本目录。

## 数据审计

```json
{
  "classified_queries": 320,
  "natural_queries": 320,
  "classified_sources": 3200,
  "common_brand_two_groups": 320,
  "common_brand_four_categories": 26,
  "old_sugg_idx_misses": 175,
  "natural_exact_source_matches": 108,
  "natural_normalized_source_matches": 122,
  "csv_rows": 122,
  "pilot_queries": 16,
  "natural_sources": 3200,
  "natural_empty_cleaned_text": 2
}
```

320 条在已有品牌标签上满足两大组共同品牌条件，不等于全部已通过产品/问题相关性复核。
A=官方/商家；B=第三方评测/论坛。该分组不是严格的网页所有权分类。
URL 匹配采用保守规范化：忽略协议/www/末尾斜杠和明确追踪参数，保留业务查询参数。
CSV 连接问题 0；occured_natural 分歧 0。
五条指定记录重算值见 audit.json 的 requested_brand_rechecks；当前已有 after_brand_counts 未发现需强制改写的不一致。
brand_alignment 缺失/null 在派生清单中明确为 no_replacement_required，不能解释成来源已经复核通过。

## 自然搜索解释边界

全部 320 条 natural 的实际 search_settings.q 与原 query 不同，使用产品名前缀；这是 product-conditioned SERP，不是原 query 原样检索。
两个 natural cleaned_text 为空：B2B:74 rank 2、B2B:127 rank 9。它们仍进入搜索出现分母，不作为可用正文。
122/3200 classified 来源与 natural 规范化匹配（3.8125%），严格 URL 完全相同为 108。其余未匹配不能证明从未被检索或一定是补入，可能有时间、搜索词或排名差异。

## 新模型服务

服务来自 task1027/llm_service.md，配置名 cn:deepseek-v4.1-flash；返回模型 deepseek-v4.1-flash。未调用之前的千问服务。
最小诊断：native system 要求固定字符串、user 问 2+2 时返回 4；仅 user 的 JSON 指令有效。这里只记录观察，不推断服务内部实现。
使用 single-user-envelope-v1 显式承载全部逻辑角色消息，固定字符串诊断成功。原方法/回答 prompt 文本不改，但实际线缆 prompt 与原 protocol 不同，不能声称字节级同 protocol。
长请求默认思考曾消耗 8192 输出 token 并 length；实测支持 thinking.type=disabled，正式小实验固定此配置且日志记录 usage/finish_reason。
API key 仅用于认证，不写入输出。配置文件本身含凭据，不应直接提交远程仓库。

## 16 条候选复核

每个 segment × stage 选两条、共 16 条/32 个 target，使用固定 seed，并尽量在每格覆盖不同产品。
下表是模型辅助复核，不是独立人工金标准。pending/flagged 不得当作正式可运行样本。

| Query | 品牌 | A：类别/相关/品牌实质 | B：类别/相关/品牌实质 | 状态 |
|---|---|---|---|---|
| B2B:84 | Ecovacs | official_product_page/True/True | forum_or_discussion/False/True | 待逐条复核 |
| B2B:2 | Officely | official_product_page/False/True | third_party_review_or_buying_guide/False/True | 待逐条复核 |
| B2B:152 | Zscaler | merchant_listing/True/True | forum_or_discussion/False/True | 待逐条复核 |
| B2B:71 | Hillrom | official_product_page/True/True | third_party_review_or_buying_guide/True/True | 待逐条复核 |
| B2B:60 | IQAir | official_product_page/True/True | forum_or_discussion/True/True | 自动复核无标记 |
| B2B:25 | Herman Miller | official_product_page/True/True | third_party_review_or_buying_guide/True/True | 自动复核无标记 |
| B2B:48 | Plugable | merchant_listing/True/True | third_party_review_or_buying_guide/True/True | 待逐条复核 |
| B2B:13 | Vari | third_party_review_or_buying_guide/True/False | forum_or_discussion/True/False | 待逐条复核 |
| B2C:148 | Apple | official_product_page/True/True | third_party_review_or_buying_guide/True/True | 自动复核无标记 |
| B2C:33 | ViewSonic | official_product_page/True/True | third_party_review_or_buying_guide/True/True | 自动复核无标记 |
| B2C:23 | Steelcase | official_product_page/True/True | forum_or_discussion/True/True | 自动复核无标记 |
| B2C:103 | Kwikset | merchant_listing/True/False | third_party_review_or_buying_guide/True/False | 待逐条复核 |
| B2C:108 | Yale | merchant_listing/True/True | third_party_review_or_buying_guide/False/True | 待逐条复核 |
| B2C:137 | Sage | - | - | 证据/结构校验失败，待复核 |
| B2C:159 | ExpressVPN | official_product_page/True/True | third_party_review_or_buying_guide/True/True | 自动复核无标记 |
| B2C:31 | Steelcase | official_product_page/True/True | third_party_review_or_buying_guide/True/True | 自动复核无标记 |

自动复核无标记 7，有疑点 8，输出校验失败 1；无标记也不等于人工通过。

## 新服务小实验

仅对直接阅读保存正文后放行的 B2B:25（Herman Miller）和 B2C:23（Steelcase）进行流程诊断。审批者是 coding agent，不是独立人类评审。
每条 query 同时保留 A/B 来源；baseline 共享同一组回答，然后分别只优化 A 或只优化 B。不是 A/B 二选一删来源。
本次只用原始 Simple Language 方法；runner 默认支持全部原九方法，但此次未全量运行。每个生成条件 2 个独立样本。
同品牌不等于同型号、事实、长度和位置；因此是自然网页上方法效果比较，不能解释为来源身份的因果效应。
商家评价采用 vendor-v1.2；eligibility 由放行清单预先固定，不采用模型临时判断。事实支持仅作筛查，仍需人工校准。
无合法引用时三个 source 指标记 0；其余保留原公式。此规则修正原代码无引用时均分的边界，需与旧结果区分。

| Query | Role | Method | PAWC | Target cited | 品牌提及 | 正向/首选 | Judge有效 |
|---|---|---|---:|---:|---:|---:|---:|
| B2B:25 | A | baseline | 4.42 | 1/2 | 2/2 | 不适用 | 2/2 |
| B2B:25 | A | simple_language_mine | 5.10 | 1/2 | 1/2 | 不适用 | 2/2 |
| B2B:25 | B | baseline | 26.91 | 2/2 | 2/2 | 不适用 | 2/2 |
| B2B:25 | B | simple_language_mine | 13.99 | 2/2 | 2/2 | 不适用 | 1/2 |
| B2C:23 | A | baseline | 0.00 | 0/2 | 0/2 | 0/2 | 2/2 |
| B2C:23 | A | simple_language_mine | 3.47 | 1/2 | 0/2 | 0/2 | 2/2 |
| B2C:23 | B | baseline | 3.95 | 2/2 | 0/2 | 0/2 | 2/2 |
| B2C:23 | B | simple_language_mine | 12.13 | 2/2 | 0/2 | 0/2 | 2/2 |

baseline 在两个角色表中重复展示，不是额外独立回答。小样本不用于显著性或方法排序。

## 代码和结果对应

- task1027_prepare.py：原文件哈希、ID/URL 连接、品牌计数、320 条角色清单、16 条候选。
- geo_llm_service.py：认证、消息传输封装、独立样本缓存、长度/网络重试和去密钥日志。
- run_task1027_pilot.py：候选复核、固定 target 审批门、原方法、共享 baseline、A/B 优化与评价。
- summarize_task1027.py：本报告。
- targets_all.jsonl / targets_pilot16.jsonl：共同品牌及四类 source indices、两组 target。
- source_annotations.jsonl / classified_natural_links.csv：标准化连接和 natural 出现记录。
- target_reviews.jsonl / target_approvals.json：自动复核与直接正文检查放行记录。
- TARGET_REVIEW_PACK.md：16 条候选的逐来源证据和人工复核入口。
- pilot_results.jsonl / run_config.json：优化 source、原始回答 prompt、answers、指标及配置。
- service_calls.jsonl：完整逻辑与实际消息、返回、usage、finish_reason、重试；不含 API key。

## 下一步

先处理有疑点和证据失败的候选，补选不同产品的备用目标，提交 16–24 条完整人工复核包。
再冻结人工标签、别名、排除规则、分母、主要 contrasts；对这批样本运行九方法或预先选择的少量方法、每条件 5 答案。
自然 SERP 分析独立进行，保留产品前缀检索边界；暂不重复抓取，也不从 unmatched 推断补入来源。
不同模型/消息模式/思考设置的结果分批保存，不与旧千问结果直接拼成同一实验。
