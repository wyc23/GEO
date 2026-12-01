# GEO v2 数据与实验执行评估

评估日期：2026-10-09。输入为 `geo_v2.zip`，只读检查，未修改压缩包、原数据或实验代码，未发起模型推理。本报告评估实验设计与实现可行性，不构成对文档引用文献的独立复核。

## 1. 结论

可以启动固定 context 下的 baseline、来源曝光到商家曝光的转化分析，以及 grounded 内容优化 pilot。但是不能直接把 v2 当作自然 SERP top-10，也不能把文件名中的 v2 当作已经完成的 Matched Query V2。

建议先补齐标签和评价器，跑 32 条分层 query 的四条件 pilot，通过质量门后才扩大。不要直接照旧跑全量九方法：新的研究重点是来源到商家转化与可核验证据处理，而不是再次比较九种原始改写提示词。

## 2. 压缩包与实际数据

压缩包包含两份 JSONL、三份研究 Markdown 和一份品牌曝光指标 DOCX。三份 Markdown 的研究框架一致：RQ1a 研究自然搜索候选可达性，RQ1b 研究固定来源后的转化，RQ2 研究匹配后的 B2B/B2C 异质性，RQ3 研究证据需求、来源角色与内容处理的交互。

DOCX 中的指标主要是品牌提及率和提及次数，不能替代 source citation、PAWC 或推荐质量。其“提及率”应实现为每个 answer 是否至少提及一次品牌，再对 answers 求平均；词出现次数单独作为曝光计数。否则多次重复品牌名可能使所谓百分率超过 100%。本地一个模型的重复回答不等同于六个商业平台的曝光。

| 检查项 | B2B | B2C |
|---|---:|---:|
| Query 数 | 160 | 160 |
| 产品数 | 10 | 10 |
| 每个决策阶段 query 数 | 40 | 40 |
| Source 总数 | 1,600 | 1,600 |
| 每条 query 的 source 数 | 全部 10 | 全部 10 |
| 非空 cleaned_text | 1,600 | 1,600 |
| 同一 query 内重复 URL | 0 | 0 |
| 实际包含全部四类来源的 query | 160 | 160 |
| 至少一个 official_product_page 的 query | 160 | 160 |
| 唯一 URL 数 | 554 | 536 |
| raw/cleaned 哈希不匹配 | 0 | 0 |
| sugg_idx 指向官方页面 | 100 | 57 |
| body_truncated 明确为 true | 188 | 332 |
| body_truncated 字段缺失 | 1,295 | 1,141 |

四类来源及数量：

| 类别 | B2B | B2C |
|---|---:|---:|
| official_product_page | 731 | 569 |
| merchant_listing | 379 | 269 |
| third_party_review_or_buying_guide | 283 | 517 |
| forum_or_discussion | 207 | 245 |

每条记录的 category_counts 与实际 sources 一致；query 在各自数据集中均唯一；sugg_idx 均在有效范围内。

正文规模（字符，不是 tokenizer token）：

| 指标 | B2B | B2C |
|---|---:|---:|
| 单 source 中位数 / P95 / 最大 | 3,520 / 10,000 / 24,000 | 3,840 / 11,656 / 24,000 |
| 单 query 十个 source 合计中位数 | 38,513.5 | 40,792.5 |
| 合计 P95 / 最大 | 73,270 / 91,765 | 82,849 / 130,307 |

冻结标识：

- zip SHA256：`f12d9214172957f8c8ffa430a757fc44a387ca588a0b39c532aacd459bdaee5e`
- B2B JSONL SHA256：`0f00cbdb21cc34adfd0c6391f2852e1111efab291726802f1d839a160315ffda`
- B2C JSONL SHA256：`f619c1fd9014e3e749c91da1656f451b22d11509c20217b3bdf757fc65b845e5`

## 3. 需要在实验前纠正的边界

### 3.1 这是经过来源覆盖修复的面板

retrieval_summary 包含补搜、按类别替换、历史 source 复用以及 assistant body review。所有 query 均人为达到四类来源覆盖，且 3,200 个 source 的 retrieval 对象均没有 rank/serp_rank/position 字段。

因此 sources 的数组位置只能称 context position，不能称自然 SERP rank。官方来源覆盖率 100% 是构造结果，不是搜索引擎的自然发现率。现有数据可用于 RQ1b/RQ3；RQ1a 需要另采同引擎、同时间窗、原始 query 的完整 SERP 快照，保存失败项，不用补搜结果替换原始前十。

自然 SERP 面板和 curated 四类别 context 面板必须分开命名、分开分析。v2 还不能证明四种类别的自然频率或自然搜索缺席。

### 3.2 Query 没有变成 Matched Panel

两份 v2 的 query 集合与仓库对应旧版完全相同。B2B 行顺序改变，B2C 行顺序相同。因此不能用行号把旧答案或旧标签直接 join 到 B2B v2，也不能把旧答案当作新 sources 的 baseline。

现有数据没有 evidence_need、pair_id、panel 或 decision_constraint 字段。产品与阶段相同不代表证据需求相同，例如“企业部署基础设施”与“个人是否需要该产品”不是有效的任务匹配。

可以把这 320 条定义为 Curated Context Panel，在 product × stage 内描述 segment-associated differences。正式 RQ2 仍需要审核配对关系，必要时另建计划中的 64 条 Matched pilot。标签中 B2B 125 条、B2C 128 条同时有 technical 和 non-technical，不能直接把 tags 当作无冲突的协变量。

### 3.3 官方页面类别不等于完整所有权标签

已有类别混合了发布者身份和页面功能。官方页面可作为 owned target 的候选，但仍要核验域名所有者与 query 产品的关系。第一条 B2B 的官方类别示例是 Skedda 智能办公技术文章，涉及办公管理软件和桌位传感器，不应未经核验就视为智能桌硬件厂商。

补充独立字段：publisher_control、publisher_owner、vendor_linkage、evidence_subjects、page_function。第三方页面可能讨论多个品牌；不能从最终 answer 推荐谁反向选择 target vendor。

若沿用 sugg_idx，B2B 有 60/160、B2C 有 103/160 指向非官方类别。新 vendor-owned 实验应在核验后的合格来源中用固定 seed 选 target，保存全部候选和选择规则；没有合格 target 的 query 仍进入 baseline，只退出 target treatment 分母。

### 3.4 来源正文已有截取，不是推理输出截断

3,200 个 source 中 520 个明确标记 body_truncated=true，占 16.25%；另 2,436 个没有此字段，不能认定未截取。全部 cleaning_metadata 声称 reviewed_extractive_body、非 summary，且哈希通过，但哈希只证明保存内容一致，不证明原网页完整或事实真实。

cleaned_text 是 raw_text 连续子串的 source 为 B2B 1,332、B2C 1,400；其余可能由多个原文片段组成，不能仅据此认定是生成改写。应核对选中的 evidence span 与冻结正文，必要时抽样检查原网页，不要求为了固定 context 实验把每页重新抓取。实验结论限定为保存的 excerpt context。

## 4. 现有代码哪些能复用

| 文件 | 可复用 | 新研究适配要求 |
|---|---|---|
| run_geo_split_model_experiment.py | 任意非空 source 集合、拆分优化/回答模型、原 prompt、请求日志、长度重试 | 增加新面板身份、严格 target manifest、商家 outcome，不覆盖历史配置 |
| run_geo_split_model_parallel.py | 分片并发执行 | 独立输出目录，检查断点键与 config/hash 绑定，控制两服务共享 GPU 压力 |
| run_official_geo_qwen_reproduction.py | 官方 protocol 校准、原方法和指标对照 | 当前显式要求 5 个 sources，不能直接跑 v2 十来源 |
| run_evolved_prompt_v20_answers.py | baseline/header/movement/duplication 四条件与处理日志 | build_payloads 显式要求 5 个 sources，需适配十来源；screen/manual 需在新正文上重新生成 |
| src/utils.py | simple_word/simple_pos/simple_wordpos | 用 n=10，保存全部逐来源/逐 completion 数组；新增独立 vendor evaluator |

代码定位：split-model 的 build_answer_prompt 在第 186 行，现有四条件 payload 在 v20 runner 第 127 行，官方 runner 五来源校验在第 591 行，基础指标在 src/utils.py 第 47/60/72 行。

当前 answer prompt 用 Source N 加正文，没有自动附加 title、URL 或 publisher_control。正文可能隐含品牌身份，但单独改 metadata 不会形成可观察干预。来源身份控制实验必须建立独立、显式可见的 metadata prompt profile，不能悄悄更改原 GEO 复现 prompt。

四条件识别边界也要明确：header 对照控制标题影响；duplication 对比 movement 同时包含长度/重复差异。这些条件本身不能证明“超越位置效应”。若要比较 query-aware 选择与一般位置效应，应新增等长度、同位置的非 query-aware 证据前移对照。pilot 可先用四条件做可行性检查，正式机制实验再增加该对照。

## 5. 推荐执行顺序与成本

### A 冻结和标签阶段

不调用 answer 模型。保留 zip 原件，解压到独立 inputs 目录，生成 manifest，绑定 query 文本、query_id、source 正文/hash 和代码 commit。不能仅以旧行号作为主键。

建立 query evidence_need 与 recommendation_eligible；建立 source 所有权/品牌别名表；抽样复核相关性、页面角色及品牌映射。保存不确定标签，不强行将全部来源划成单一品牌。冻结 treatment target 和人工审核规则后才查看结果。

### B 最小四条件 pilot

先取 32 条：2 segment × 4 stage × 每格 4 query，尽量跨产品与证据需求。选样在看 answer 前固定；标注未通过 owned target 核验的记录，不用看过结果后换样。

每条 baseline、query_header、exact_movement、exact_duplication，各 5 个独立回答，共最多 640 个答案。selector 先针对冻结 target 选已有 span，由确定性代码移动/复制，不让优化 LLM 重写事实。无可用证据的样本单独记 inactive/no-op，既报告全样本效果，也报告预定义 active 子组，不能静默丢弃。

先用约 8 条 baseline（40 答案）校准 evaluator 与运行记录，再完成 32 条。通过质量门后，全 320 条 baseline 是 1,600 个答案；若全样本都有合法 target，完整四条件上限为 6,400 个答案。以上是答案数量，不是 HTTP 请求数，不含 selector、评价、重试。

原九方法可作为少量、预先指定样本的 reproduction anchor，不作为主研究默认全量任务。

### C 评价与统计

- Source：直接解析引用编号，记录合法/非法/缺失；citation rate、overall PAWC、conditional PAWC，以及全部来源的曝光分布。
- Vendor：alias 匹配给出提及候选，独立结构化评价器区分中性比较、shortlist、正向/条件性推荐、首选、负面评价；保存证据句与置信度，人工校准。
- Quality：检查 span 精确来源、正文 hash、事实支持与引用支持。新增事实和无依据推荐必须作为质量问题，而非曝光收益。
- 用同一组 answers 算所有指标，不为每种 metric 重生成 answer。每个 answer 的 vendor rubric 合并一次请求，避免重复跑全部主观 prompt。
- 主对比用 query 内差值、query-cluster bootstrap；baseline=0 不硬算百分比。另报告 aggregate ratio。来源共享 URL 较多，做产品分层和共享 URL/域名敏感性分析；5 次 completion 不是 5 个独立 query。
- 不要求推荐的 query 不进入推荐率主分母，但仍进入提及与引用评价。缺失/非法引用单独报告，并报告预定义的零曝光敏感性结果，避免只保留成功答案。

质量门：span/索引/hash 完全一致，无静默输入或输出截断；评价人工校准通过；先报告 effect 与不确定性，不以 pilot 显著性作为唯一扩跑条件。

### D 根据 RQ 补实验

RQ1a：另采原始 SERP，只做检索和标签，不混入类别修复 sources。RQ2：建立/审核 64 条 matched pilot，若做 baseline 每条 5 答案为 320 个答案。

RQ3：16–24 query × 3 source roles × 2 content conditions × 5 completions，共 480–720 个答案。因果 source identity 对照保持同一事实正文，只改合规、可见的身份信息；对不同真实网页直接比较只能算自然来源关联，不能算身份因果效应。不得冒用真实机构身份，合成 metadata 明确标注为实验条件。正式样本量依据 pilot 的 query-cluster 方差评估。

## 6. 模型和运行配置

先复用过去的回答模型作为可比性锚点，但 HT 当前服务是否仍提供同一模型、是否 256k、GPU 负载与输出限额均需启动前重新查询，不能仅沿用此前端口记忆。本次没有检查远端服务。

必须用实际 tokenizer 计算完整 prompt token，而不是按字符推断，确保输入加输出预算在上下文内。保留有限的输出上限便于成本控制，遇 finish_reason=length 按预先规则提高预算并重试，最终仍 length 则标记失败，不当作完整答案评价。上下文长度与输出 token 上限是不同配置。

并发先测 2/4/8/16 的有效答案吞吐、耗时与错误率，再定值；max-num-seqs=128 不保证 128 并发最快。优化与回答服务若共享 GPU，不能独立无限加并发。总耗时与 token 成本在先导运行后按真实 usage 推算，现阶段不给虚假精确估计。

结果必须逐条落盘并可断点续跑；键包含 dataset hash、query_id、target hash、prompt hash、model/config、condition、completion。记录完整 prompt、优化前后 source、answers、finish_reason、usage、重试和评价结果，另保存数据流、质量审计、汇总 JSON 与 Markdown 报告。不记录 API key。

建议新实验使用独立 `experiments/geo_v2/` 目录，保存 inputs manifest、标签、配置、runner 引用、逐 query JSONL 与 reports。旧归档不动，旧结果不能与新 context 拼接成一个实验批次。

## 7. 当前完成状态

已完成：压缩包结构与研究路线阅读、DOCX 文本检查、全 320 条结构统计、3,200 source 哈希检查、类别覆盖与 target 审计、正文规模/截取标记检查、旧 query 集合对照及关键 runner 输入契约检查。

未完成：来源所有权独立复核、网页内容真实性/完整性复核、matched 配对、vendor evaluator 校准、远端模型检查、任何新答案生成。当前可以决定并实施 pilot，但不能称新研究实验已经跑完或数据已通过全部质量审核。
