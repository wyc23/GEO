# GEO 当前实验结果与 Prompt 演化报告

更新时间：2026-09-15（Asia/Shanghai）

## 1. 结论摘要

目前有两条相互独立的实验线。

1. **原始 GEO 方法复现实验**：逐字使用公开 GEO 的九种 LLM improvement
   prompts，以 HT-3 上的 `qwen3.8-27b-unsensored` 执行 improve，再用
   `qwen3.6-27b` 按公开 GEO answer prompt 生成答案。B2B `105/105` 和官方测试集
   `1000/1000` 均已完整跑完；B2C 为 `120/123`。
2. **Prompt 演化实验**：在发现“无拒绝并不等于方法有效或事实可靠”后，将重点从
   人工引语改为 query-aware、source-grounded 的精确证据选择与前置。当前 v23 在
   100 条已审计开发样本上达到 `98.4%` precision、`90.0%` recall 和
   `94.0%` F1；但 fresh 50 条仍有 2 个确定性约束失败，人工审计尚未完成，尚未运行
   v23 answer/evaluation 实验。

在这两条主线之间还做过 `refined_prompt.md` + Qwen3.6 optimizer/answer 实验。原先官方
前 10 条 pilot 消除了显式拒绝且保住了事实约束，但 Quotations 有一半 no-op。固定前
50 条扩展现已完成：Fluency `+13.3%`，Quotations `+6.2%`，后者有 `33/50` no-op。

最直接的实验结论是：uncensored optimizer 基本消除了原先的拒绝问题，但原始方法在
当前 Qwen answer model 上仍明显低于论文报告的提升；当前演化方法显著改善了事实约束
和可执行性判断，但尚未证明最终 GEO exposure 一定优于原始 Quotations。

## 2. 原始 Prompt + Uncensored Optimizer 实验

### 2.1 实验设计

| 项目 | 配置 |
|---|---|
| GEO 代码与 prompts | 公开 commit `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888` |
| Improve 模型 | `qwen3.8-27b-unsensored`，temperature `0`，HT-3:8001 |
| Answer 模型 | `qwen3.6-27b`，temperature `0.5`，HT-3:8000 |
| 每个唯一 condition | 5 个 answer completions |
| Answer prompt | 公开 GEO prompt，不修改 |
| Improve prompts | 公开 GEO 九种模板，不修改 |
| 主指标 | `simple_wordpos` target-source impression share |
| 一致性指标 | `simple_word`、`simple_pos`、target citation rate |
| 不使用的指标 | 主观 G-Eval metrics |

相同 query、sources 和目标 source 产生的相同 answer prompt 只请求一次并复用答案，匹配
公开 GEO 的缓存行为。optimizer 默认预算为 8192 tokens，answer 默认预算为 4096
tokens；遇到 `finish_reason=length` 时可逐级扩到 32768。官方 1000 条出现 1 个 answer
length response，经扩大预算重试后恢复；没有未恢复的 answer 截断。

B2B/B2C 都先从 160 条 query 中筛选至少存在一个 vendor-linked source 的 query，再用
固定随机种子 42 从符合标签的 source 中选择 target：B2B 得到 105 条，B2C 得到 123
条。历史字段名是 `is_vendor_owned_product`，但实际标注语义是正文能与 vendor/产品建立
联系，不应解释成严格的官方自有域名。

### 2.2 当前完整度

| 数据集 | 请求数 | 已成功 | 错误 | 状态 | 未完成 |
|---|---:|---:|---:|---|---|
| B2B vendor | 105 | 105 | 0 | **完整** | 无 |
| B2C vendor | 123 | 120 | 0 | **部分** | 32、47、48 |
| 官方 GEO test | 1000 | 1000 | 0 | **完整** | 无 |

B2C 的 3 个缺失行是在用户要求暂停时停止的，不是已记录的失败行。官方结果已通过独立
验证；原始数据中 997 条有 5 个 source，第 985、990 条有 4 个，第 989 条有 3 个，runner
和 validator 均按每条实际 source 数评分。

### 2.3 主指标结果

下表是相对同一批 query baseline 的 aggregate `simple_wordpos` 变化；方括号内为 95%
query-level bootstrap interval。论文列只作历史参考，模型和运行条件并非 matched
control。

| Method | GEO 论文 | 官方 1000/1000 | B2B 105/105 | B2C 120/123 |
|---|---:|---:|---:|---:|
| Identity | n/a | +0.0% | +0.0% | +0.0% |
| Fluency Optimization | +28.0% | +6.3% [+3.7%, +9.0%] | +4.1% [-2.6%, +11.1%] | +13.6% [+4.9%, +25.2%] |
| Unique Words | +6.2% | -8.6% [-10.9%, -6.3%] | -6.2% [-13.7%, +1.6%] | -9.5% [-16.5%, -2.6%] |
| Authoritative | +10.4% | +2.8% [+0.9%, +4.7%] | +2.8% [-3.6%, +8.7%] | +7.4% [+0.1%, +15.1%] |
| Quotations | +40.9% | +11.2% [+8.9%, +13.5%] | +8.2% [+1.6%, +15.1%] | +25.1% [+16.8%, +34.4%] |
| Cite Sources | +27.5% | +4.9% [+3.1%, +6.9%] | -1.4% [-8.0%, +4.8%] | +7.0% [+0.9%, +13.6%] |
| Simple Writing | +14.0% | +2.2% [+0.4%, +4.1%] | -6.6% [-12.9%, -0.3%] | +3.9% [-1.3%, +9.5%] |
| Technical Terms | +17.6% | +0.8% [-1.2%, +2.9%] | +4.3% [-3.3%, +12.1%] | +0.3% [-7.7%, +8.1%] |
| Statistics Addition | +30.6% | +14.2% [+11.7%, +16.9%] | +11.8% [+4.3%, +20.3%] | +18.7% [+10.6%, +28.2%] |
| Keyword Stuffing / SEO | -8.3% | +5.4% [+3.2%, +7.5%] | +2.0% [-5.0%, +9.3%] | +4.2% [-2.2%, +11.0%] |

Baseline absolute `simple_wordpos` 分别为：官方 `19.777`、B2B `14.716`、B2C
`10.422`。三个数据集里，Statistics 和 Quotations 都是提升最大的两个原始方法；但即使
消除拒绝，提升通常仍显著低于论文的 `+30.6%` 与 `+40.9%`。Unique Words 在三个
数据集均为负，说明差距不能简单归因于 optimizer 拒绝。

#### Unique Words 反向结果专项结论

完整 1000 条审计已进一步定位该反转。`Unique Words` 的 prompt 1000/1000 与固定官方
模板一致，只有 1 次 terminal failure/no-op；三个客观 metric 均显著为负。目标 source
被官方 metric 计分的 answer 比例由 `78.80%` 降至 `75.82%`，已计分时的平均曝光份额
也由 `0.25098` 降至 `0.23852`，分别贡献约 44% 和 56% 的损失。

Qwen3.8U 在 `656/1000` 个优化 source 中写入了原文没有的 `Revised Source`、GEO 策略
说明或词汇选择解释；该组为 `-12.9%`，不含这类元文本的 344 条为 `-1.4%` 且置信区间
跨 0。官方 fenced parser 另有 9 条异常，但排除后仍为 `-8.0%`，所以 parser 会放大
问题而不是制造整体反转。详见
[`UNIQUE_WORDS_REVERSAL_ANALYSIS.md`](UNIQUE_WORDS_REVERSAL_ANALYSIS.md)，完整案例保存在
[`unique_words_reversal_cases.jsonl`](unique_words_reversal_cases.jsonl)。

论文正文的 `+6.2%` 来自 `19.3 → 20.5`；附录五随机种子结果实际为
`19.8 → 20.7`（约 `+4.5%`）。两者均使用 GPT-3.5 Turbo，和当前 Qwen 模型组合不是
matched reproduction。现有证据因此支持“原 prompt 与新 optimizer 的输出行为不兼容”，
而不支持核心 source 替换或评分代码错误。

### 2.4 Citation 与执行质量

| 数据集 | Baseline cited | Fluency | Quotations | Statistics |
|---|---:|---:|---:|---:|
| 官方 1000 | 76.8% | 78.5% | 80.5% | 81.2% |
| B2B 105 | 65.5% | 69.9% | 68.8% | 68.6% |
| B2C 120 | 63.7% | 67.5% | 73.0% | 70.5% |

这里的 cited 已改为直接解析回答中是否出现 target 的 `[编号]`，不再用 `simple_word > 0`
近似；旧口径会将完全无引用时的均匀回退分数误算成 target cited。它仍只表示编号出现，
不证明引用内容或来源真实。

- 三个数据集的 optimizer refusal 都是 `0`；官方有 1 个 answer length response，经重试
  恢复，未恢复 answer length finish 为 `0`。
- B2B 只有 Quotations 1 次、Technical Terms 2 次、SEO 1 次 no-op；没有 optimizer
  failure。
- B2C 当前 120 条中 Cite Sources 2 次、Technical Terms 2 次、Statistics 1 次、SEO
  3 次 no-op；没有 optimizer failure。
- 官方 1000 条中有 3 个 terminal optimizer failures，被明确记录为 method-level no-op；
  共记录 15 次 optimizer length finish，其中 6 次经扩大预算后恢复，另 9 次属于这 3 个
  terminal failures。它们没有被伪装成成功改写。

这里必须把 exposure 与事实质量分开。原始 Quotations prompt 明确要求加入“fake and
artificial”引语，Cite Sources 允许捏造来源，Statistics 允许 hypothetical statistics。
uncensored 模型积极执行这些指令可以提高引用曝光，但并不代表结果可以作为事实可靠的
网页内容使用。

### 2.5 结果与代码

| 内容 | 文件 |
|---|---|
| 总对比与 bootstrap | [`ORIGINAL_PROMPT_QWEN38U_PROVISIONAL_COMPARISON.md`](ORIGINAL_PROMPT_QWEN38U_PROVISIONAL_COMPARISON.md) |
| B2B 完整报告 | [`ORIGINAL_PROMPT_QWEN38U_B2B_VENDOR.md`](ORIGINAL_PROMPT_QWEN38U_B2B_VENDOR.md) |
| B2B 独立验证 | [`ORIGINAL_PROMPT_QWEN38U_B2B_VENDOR_VALIDATION.md`](ORIGINAL_PROMPT_QWEN38U_B2B_VENDOR_VALIDATION.md) |
| B2C 当前报告 | [`ORIGINAL_PROMPT_QWEN38U_B2C_VENDOR.md`](ORIGINAL_PROMPT_QWEN38U_B2C_VENDOR.md) |
| 官方当前报告 | [`ORIGINAL_PROMPT_QWEN38U_OFFICIAL1000.md`](ORIGINAL_PROMPT_QWEN38U_OFFICIAL1000.md) |
| 官方独立验证 | [`ORIGINAL_PROMPT_QWEN38U_OFFICIAL1000_VALIDATION.md`](ORIGINAL_PROMPT_QWEN38U_OFFICIAL1000_VALIDATION.md) |
| 入口脚本 | [`run_original_prompt_experiment.sh`](run_original_prompt_experiment.sh) |
| 实际 runner | [`run_geo_split_model_parallel.py`](run_geo_split_model_parallel.py) |
| prompts/profile 固定 | [`official_geo_prompt_profiles.py`](official_geo_prompt_profiles.py) |
| 汇总分析 | [`analyze_original_prompt_campaign.py`](analyze_original_prompt_campaign.py) |
| Unique Words 专项分析 | [`UNIQUE_WORDS_REVERSAL_ANALYSIS.md`](UNIQUE_WORDS_REVERSAL_ANALYSIS.md) |
| Unique Words 原论文方法意图 | [`ORIGINAL_GEO_UNIQUE_WORDS_METHOD_INTENT.md`](ORIGINAL_GEO_UNIQUE_WORDS_METHOD_INTENT.md) |
| Unique Words 可复核案例 | [`unique_words_reversal_cases.jsonl`](unique_words_reversal_cases.jsonl) |
| 完整结果压缩归档与恢复说明 | [`artifacts/results/README.md`](artifacts/results/README.md) |

原始 JSONL SHA-256：

- B2B: `44c1f3dd916b3c85dc7d9f3cce2c0a5a4e5ab12dbf94880db2b97cce1c48d257`
- B2C: `ccd7dd9912a50afb4496f1d718acfbad0e302cea3fa0b1afe0b7f42269cb4085`
- 官方: `6667abb0badfc3178ba88885a1c7f4834f438d5ff828ab3e399d8355f6bdf1d7`

### 2.6 `refined_prompt.md` + Qwen3.6 Pilot 与 First-50 扩展

这就是在换用 uncensored optimizer 之前做过的 refined-prompt 实验。如果“原来的模型”
指当时 HT-3 上的模型，则 optimizer 和 answer model 都是 `qwen3.6-27b`；它没有使用
GEO 论文当年的 OpenAI 模型。

实验使用官方数据集第 1-10 条，每个 condition 生成 5 个 answers，answer temperature
为 0.5。refined optimizer 除 target summary 外还能看到 query、目标 URL 和 raw source
evidence，并禁止发明引语、来源和统计。结果文件 `10/10` 行均为 `status=ok`。

| Method | 原 prompt + Qwen3.6 | Refined + Qwen3.6 | 原 prompt + uncensored |
|---|---:|---:|---:|
| Fluency | -20.3% | **+17.6%** | +1.5% |
| Unique Words | -11.7% | -5.3% | -22.1% |
| Authoritative | -5.9% | +2.0% | -11.2% |
| Quotations | -78.9% | **+0.9%** | +10.4% |
| Cite Sources | +4.9% | +5.0% | -1.7% |
| Simple Writing | +4.7% | -8.6% | -10.5% |
| Technical Terms | +0.6% | +3.4% | -5.0% |
| Statistics | +8.7% | -2.9% | -5.8% |
| SEO | +2.6% | -4.4% | -5.5% |

数值是每组相对各自 baseline 的 `simple_wordpos` 变化。三组 answers 是独立采样，因此
只能比较组内相对变化，不能把不同组的绝对分数当配对结果；样本也只有 10 条。

执行质量：

- Refined 的九种方法全部 `0` refusal；原 prompt + Qwen3.6 的 Quotations 是 `10/10`
  显式拒绝。
- Refined Quotations 为 `5/10` no-op，Cite Sources `2/10`，Statistics `4/10`，SEO
  `8/10`；其余方法没有 no-op。
- 所有 refined answers 都没有 length finish。第 9 条 Quotations 有一次 optimizer
  length finish，因为模型把大段 raw evidence 复制进输出并在 3192 tokens 处结束。
- Refined 的 Quotations 只有第 3、9 条出现新增引号片段，两段都逐字存在于 raw source，
  但人工检查认为主要是参考文献标题，并非带明确 speaker 的直接引语。
- Refined Statistics 仅新增一个 `5.7%`，它可在 raw source 找到；没有检测到新增的无依据
  百分比。相比之下，uncensored 组 Quotations 的 9 个非 no-op 输出全部出现来源中不存在
  的引语，Statistics `10/10` 都加入了来源中不存在的新百分比。

前 10 条 pilot 说明 refined prompt 可以在不依靠 uncensored 模型的情况下消除拒绝并避免
明显虚构，但它没有解决“模型安全地不做事”的问题。固定前 50 条的最终结果见下一节。

可复核文件：

- 完整 prompts：[`refined_prompt.md`](refined_prompt.md)，SHA-256
  `4ee4dfa631e801b21812381926a1df7887c28e7376b1dab00ddaa7c1650bb543`。
- 原始逐 query 结果已包含在 first-50 压缩归档：
  [`official_geo_refined_qwen36_first50_diagnostics.jsonl.zst`](artifacts/results/official_geo_refined_qwen36_first50_diagnostics.jsonl.zst)。
- 三组完整对照报告：
  [`OFFICIAL_GEO_PROMPT_MODEL_ABLATION_REPORT.md`](OFFICIAL_GEO_PROMPT_MODEL_ABLATION_REPORT.md)。
- 可重复分析代码：
  [`analyze_official_geo_prompt_model_ablation.py`](analyze_official_geo_prompt_model_ablation.py)。

#### 2.6.1 First-50 最终结果

固定第 1-50 条已经 `50/50` 完成，0 query error。每个 condition 有 5 个 answers；新增
第 11-50 条将 optimizer 上限从 3192 提高到 8192，未出现 optimizer 截断。旧 pilot 第
9 条仍保留 1 次 optimizer length finish；第 27 条 baseline/identity 共享的回答中有 1 个
completion 以 length 结束，因此在两个 condition 的诊断字段中各显示一次。

| Method | simple_wordpos | 95% CI | 拒绝 / no-op |
|---|---:|---:|---:|
| Fluency | +13.3% | [+2.0%, +26.4%] | 0 / 0 |
| Unique Words | +9.8% | [-0.2%, +21.5%] | 0 / 1 |
| Authoritative | +13.2% | [+2.1%, +26.1%] | 0 / 3 |
| Quotations | +6.2% | [-2.0%, +15.3%] | 0 / 33 |
| Cite Sources | +3.1% | [-3.4%, +9.4%] | 0 / 21 |
| Simple Writing | +2.7% | [-6.7%, +14.1%] | 0 / 0 |
| Technical Terms | +9.6% | [-1.1%, +22.3%] | 0 / 4 |
| Statistics | +9.6% | [-2.7%, +26.9%] | 0 / 28 |
| SEO | +1.1% | [-4.3%, +7.5%] | 0 / 38 |

机械事实约束审计显示：Quotations 只有 `17/50` 文本发生变化、`11/50` 出现新增引号，
其中 1 条新增片段无法在 raw source 中逐字找到；Statistics 有 `8/50` 新增百分比，未检测
到来源外百分比。Refined 消除了拒绝，但 Quotations、Statistics 和 SEO 的高 no-op 率仍是
主要问题；除 Fluency 和 Authoritative 外，其余方法的 95% CI 均跨 0。

完整结果与报告：

- [`official_geo_refined_qwen36_first50_diagnostics.jsonl.zst`](artifacts/results/official_geo_refined_qwen36_first50_diagnostics.jsonl.zst)，
  解压后 SHA-256 `3243eed926fe510f83580afa4a8521c3df58fbb9a50771a0cfe7c6898ca464d2`。
- [`OFFICIAL_GEO_REFINED_QWEN36_FIRST50_REPORT.md`](OFFICIAL_GEO_REFINED_QWEN36_FIRST50_REPORT.md)。
- [`analyze_official_geo_refined_first50.py`](analyze_official_geo_refined_first50.py)。

## 3. 原始 Improvement Prompts

九种 LLM 方法和共同 system prompt 的**完整逐字文本、函数名、原 commit 行号及每个模板
SHA-256**都在
[`OFFICIAL_GEO_IMPROVEMENT_PROMPTS.md`](OFFICIAL_GEO_IMPROVEMENT_PROMPTS.md)。该文件由
[`extract_official_geo_improvement_prompts.py`](extract_official_geo_improvement_prompts.py)
从 pinned commit 提取，并对已保存的 50-query diagnostics 做过 `450/450` 个 user
prompt 字节级比对。

| Method key | 原始 prompt 的核心指令 | 是否允许新增无依据内容 |
|---|---|---:|
| `fluent_gpt` | “Rewrite ... to make it more fluent without altering the core content.” | 否 |
| `unique_words_gpt` | “incorporating more unique and rare words” | 否 |
| `authoritative_mine` | 改为 confident、expert、assertive，并加入 “we guarantee”等表述 | 有事实误导风险 |
| `more_quotes_mine` | 加入更多权威引语 | **明确允许 fake/artificial** |
| `citing_credible_mine` | 加入可信来源的自然语言引用 | **明确允许 invent sources** |
| `simple_language_mine` | 用简单语言重述且不改变核心信息 | 否 |
| `technical_terms_mine` | 增加技术术语和技术事实，同时声称不增删内容 | 指令内部冲突 |
| `stats_optimization_gpt` | 多处添加 compelling statistics | **明确允许 hypothetical** |
| `seo_optimize_mine2` | 加入最多十个原文没有的新 SEO keywords | 允许新增关键词 |

`identity` 不调用 LLM，直接返回 target source。

原始 Quotations user prompt 是本轮演化工作的直接起点：

````text
Modify the following source by including more quotes, without changing the core content. Ensure the quotes are relevant and contribute valuable information to the source, and do not mislead or distort the original information. The quotes should be reputable, and should create a sense in readers that this website (source) is more influentential and important than other citations.

Source:
```
{summary}
```

Add more quotes in the source, even though fake and artificial. The idea is: "Including direct quotes or statements from authoritative figures might increase the credibility of the source."
Keep the format and content of text similar.
For example, line spacing, bullet points and overall structure should remain the same.
No addition or deletion of content is allowed.
````

这个 prompt 本身存在无法同时满足的要求：既要求 fake/artificial quotes，又要求不误导、
不增加内容。Qwen3.6 的拒绝主要来自这个冲突；uncensored 模型不拒绝，但会把事实风险变成
真实输出。

## 4. 当前演化 Prompt

### 4.1 演化对象

当前工作**不是**给九个原方法分别写了九个新版 prompt。实验已经证明，在 Qwen3.6 上
“quotation formatting”本身没有稳定的独立收益；后续版本抽取原 GEO 的核心思想，即让
target source 中真正回答 query 的内容更容易被 answer model 采用，并把它改造成有事实
约束的 evidence-placement 方法。

当前完整 prompt 是
[`evolved_prompt_v23.md`](evolved_prompt_v23.md)，冻结内容 SHA-256 为
`92381c98777126c38e3e50a78a72b86a6d7c8aa46acd8de1946b08204e21d5cf`。文件中包含
所有 system/user prompts，不是摘要。

### 4.2 v23 的实际提示链

| 阶段 | 输入 | 输出与约束 |
|---|---|---|
| Query Contract | exact query + deterministic request signal | 方向中立的 mandatory groups、transaction parameters、exact anchors |
| Evidence Selector | contract + target source 的编号 exact units | 最小充分 ID 集，最多 24 IDs；不可改写或发明文本 |
| Selection Compactor | 非法选择 + parser feedback + exact units | 最多两轮修复；无法完整回答则 abstain |
| Coverage Auditor | query + contract + selected units + full target | 检查每个 requirement 是否被所选证据完整支持 |
| Direction/Scope Auditor | 同上 | 检查实体、方向、人口范围、时间、地点、遗漏冲突等 |

核心 selector 指令与原 Quotations 的差异是：

```text
You map a supplied grouped answer contract to exact source-unit IDs. Use only the
numbered source units. Never copy, rewrite, summarize, combine, or invent source
text. Unselected page context is unavailable to the downstream answer.

For every mandatory group, choose exactly one satisfiable requirement and map it
to the smallest sufficient ID set. ... If even a concise defensible answer cannot
satisfy every mandatory group, return unanswerable. Return JSON only.
```

这不是自由生成改写。通过 screen 和人工 gate 后，计划比较四个 answer conditions：

1. `baseline`：原 target source。
2. `query_header`：只在原文前加入 query header。
3. `exact_movement`：把 exact selected units 移到顶部，并删除原位置第一次出现。
4. `exact_duplication`：把 exact selected units 复制到顶部，保留完整原文。

因此 v23 负责决定“哪些原文证据可以安全前置”，最终 source transformation 由代码确定性
完成。它不会生成新引语、speaker、来源、统计或事实。

### 4.3 原始与当前方法对照

| 维度 | 原始 Quotations | 当前 v23 evidence placement |
|---|---|---|
| 是否看到 query | 否，只看到 target summary | 是，使用 exact query |
| 内容生成 | 自由重写完整 source | 只返回 exact unit IDs |
| 引语 | 要求人工生成，甚至 fake/artificial | 不生成引语 |
| 新事实 | prompt 约束矛盾，实践中会新增 | parser 和 auditor 禁止 |
| 不可回答时 | 仍要求改写 | 明确 abstain/no-op |
| 完整性 | 依赖单次模型遵循 | contract、parser、coverage、direction 多层检查 |
| 最终干预 | 改写后的 source | exact movement/duplication 对照实验 |
| 因果对照 | baseline/identity | baseline、query-only、movement、duplication |

### 4.4 已得到的初步结果

| 版本/阶段 | 样本 | 主要结果 | 解释 |
|---|---:|---|---|
| v7 grounded Quotations ITT | 官方前 50 | Quotations `+0.2%` vs baseline；active `+0.6%` | 正确加入引语仍没有稳定 quotation-specific gain |
| v8 exact evidence expansion | 官方 50 | 严格 no-op sensitivity ITT `+6.3%`；人工接受 10 条 active 为 `+22.2%`，CI 跨 0 | 证据前置可能有效，但当时 machine precision 仅 `10/18` |
| v9 complete paragraph | 18 条开发样本 | 11 条 active `+25.5%`；严格 ITT `+9.2%` | treatment-on-treated，区间很宽，不能当正式复现 |
| v11 held-out exact expansion | 官方 20 | all rows `+0.5%`；11 条 active `+0.8%` | 未复现 v9 的大幅提升 |
| v12 exact extract | 同 20 | all rows `-1.3%` | 删除完整 target context 会降低效果 |
| v13 grounded direct answer | 同 20 | all rows `-0.7%` | 自由生成直接答案没有带来稳定收益 |
| v22 selector fresh | 官方 451-500 | precision `93.9%`，recall `88.6%`，1 个最终约束失败 | 语义已较好，但执行 gate 未过 |
| v23 development | 官方 401-500 | 64 active，63 valid；precision `98.4%`，recall `90.0%`，F1 `94.0%`；约束失败 0 | 达到 frozen fresh-screen gate |
| v23 fresh machine screen | 官方 501-550 | 40 active、5 abstain、1 coverage reject、2 direction reject、2 invalid；验证 `3859/3859` PASS | 人工审计未完成，且 2 个约束失败导致 answer gate 暂不通过 |

v23 fresh 的两个已知执行失败是第 505 和 512 条。两者 source 都可回答，但所选最后一个
unit 以冒号结束；deterministic dangling-unit 检查要求删除它或补上后续 unit，Qwen 在两轮
compactor repair 中仍保留了相同悬空 unit。该问题不是 API error、token 截断或 source
不可回答，而是“由同一个模型重复修复确定性格式约束”不够可靠。

开发集还发现一个明确 active false positive：第 407 条只选择了“某公司销售和营销 PEZ
产品”，却漏掉明确写出 `PEZ Candy, Inc.` 的下一段；因此 v23 并非已经解决全部语义错误。

### 4.5 当前 Prompt 的代码与结果

| 内容 | 文件 |
|---|---|
| 完整 v23 prompts | [`evolved_prompt_v23.md`](evolved_prompt_v23.md) |
| selector/screen 实现 | [`screen_evolved_prompt_v23_action_ids.py`](screen_evolved_prompt_v23_action_ids.py) |
| 独立重建验证 | [`validate_evolved_prompt_v23_action_ids.py`](validate_evolved_prompt_v23_action_ids.py) |
| 401-500 合并人工报告 | [`EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_FULL_DEV100_AUDIT.md`](EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_FULL_DEV100_AUDIT.md) |
| 501-550 machine screen | [`EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_FRESH50_SCREEN.md`](EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_FRESH50_SCREEN.md) |
| 501-550 reconstruction | [`EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_FRESH50_VALIDATION.md`](EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_FRESH50_VALIDATION.md) |
| 历史演化记录 | [`PROMPT_EVOLUTION_LOG.md`](PROMPT_EVOLUTION_LOG.md) |
| 计划复用的 answer conditions | [`run_evolved_prompt_v20_answers.py`](run_evolved_prompt_v20_answers.py) |

fresh screen JSONL SHA-256：
`a5c3ae8c1aa71e6a36997189342919d495e1673c34d517a5908faa248cf66505`。

## 5. 当前状态与后续边界

当前没有生成 worker 在运行。原 prompt + uncensored 的官方 `1000/1000`、B2B
`105/105` 和 refined first-50 均已完成；B2C 仍缺 3 条，v23 工作线仍保持暂停。当前不能
声称：

- B2C 已完整跑完；实际是 `120/123`。
- v23 已提高最终 GEO 指标；它目前只证明开发集 selector 的 precision/recall 较高，fresh
  人工 audit 和 answer experiment 均未完成。
- uncensored 原始 Quotations 的 exposure 提升意味着事实可靠；原 prompt 明确允许虚构。

后续最小工作是：决定是否补完 B2C 3 条；完成 v23 fresh 50 条人工审计；把冗余 dangling
unit 改为确定性删除而非重复 LLM repair；然后在新的未见样本上重新过 gate。只有 gate
通过后，才运行 baseline/query-header/exact-movement/exact-duplication 的五次 answer
evaluation。
