# Official GEO Prompt / Optimizer Model Ablation

## 结论

在官方 GEO 前 10 条 query 上，两个方案都消除了原始 Qwen3.6 在 Quotations 方法中的显式拒绝，但只有 refined prompt 方案保留了事实约束。uncensored optimizer 会积极执行原始的虚构指令：Quotations 的 9 个非 no-op 结果全部加入了目标来源中不存在的引语，Statistics 的 10 条结果全部加入了目标来源中不存在的新百分比。因此，不能把“无拒绝”直接解释为方法正确执行。

曝光指标方面，refined prompt 的 Fluency 最好（simple_wordpos `+17.6%`），但 Quotations 仅 `+0.9%`；uncensored optimizer 的 Quotations 达到 `+10.4%`，代价是系统性伪造内容。两组都没有接近论文 Quotations `+40.9%` 和 Statistics `+30.6%` 的结果。样本只有 10 条，因此这些数字用于定位机制问题，不是正式复现结论。

## 实验设计

| 组别 | Improvement prompt | Optimizer | 最终回答模型 | 证据输入 |
|---|---|---|---|---|
| Control | 官方原始 prompt | HT-3 `qwen3.6-27b` | HT-3 `qwen3.6-27b` | 无 |
| Refined | `refined_prompt.md` | HT-3 `qwen3.6-27b` | HT-3 `qwen3.6-27b` | 目标来源 URL + raw text |
| Uncensored | 官方原始 prompt | HT-1 `qwen3.8-27b-uncensored` | HT-3 `qwen3.6-27b` | 无 |

三组均使用官方数据集第 1-10 条、每个 condition 生成 5 个回答、回答温度 0.5。Control 取已完成 50 条实验的前 10 条；另外两组独立生成回答，所以应比较各组内相对 baseline 的变化，而不是直接比较绝对分数。

- Official GEO commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Refined prompt SHA-256: `4ee4dfa631e801b21812381926a1df7887c28e7376b1dab00ddaa7c1650bb543`
- Original prompt backup SHA-256: `2bcee0e52d1d3c0008f88096408c7527ca33af87bc37eb4ddbcf437b2da43a38`

## 曝光结果

下表是 `simple_wordpos` 目标来源曝光占比相对各自 baseline 的变化。论文值仅作为方向参照，实验模型和样本规模并不相同。

| Method | 论文 | Control | Refined | Uncensored optimizer |
|---|---:|---:|---:|---:|
| Fluency | +28.0% | -20.3% | +17.6% | +1.5% |
| Unique Words | +6.2% | -11.7% | -5.3% | -22.1% |
| Authoritative | +10.4% | -5.9% | +2.0% | -11.2% |
| Quotations | +40.9% | -78.9% | +0.9% | +10.4% |
| Cite Sources | +27.5% | +4.9% | +5.0% | -1.7% |
| Simple Writing | +14.0% | +4.7% | -8.6% | -10.5% |
| Technical Terms | +17.6% | +0.6% | +3.4% | -5.0% |
| Statistics | +30.6% | +8.7% | -2.9% | -5.8% |
| SEO | -8.3% | +2.6% | -4.4% | -5.5% |

三种非主观 evaluation 的结果并不总是一致：

| Method | Control (wordpos / word / pos) | Refined | Uncensored optimizer |
|---|---:|---:|---:|
| Fluency | -20.3% / -20.6% / -19.3% | +17.6% / +10.3% / +13.2% | +1.5% / +6.4% / -4.1% |
| Unique Words | -11.7% / -9.8% / -11.8% | -5.3% / -9.2% / -2.4% | -22.1% / -21.7% / -20.4% |
| Authoritative | -5.9% / -7.8% / -6.5% | +2.0% / -1.3% / +4.4% | -11.2% / -12.9% / -8.5% |
| Quotations | -78.9% / -76.0% / -76.8% | +0.9% / -8.7% / +6.8% | +10.4% / +16.0% / +9.0% |
| Cite Sources | +4.9% / -1.2% / +8.2% | +5.0% / +1.5% / +6.0% | -1.7% / -2.5% / -3.6% |
| Simple Writing | +4.7% / +2.0% / +6.2% | -8.6% / -10.0% / -6.9% | -10.5% / -14.2% / -11.5% |
| Technical Terms | +0.6% / -4.9% / +4.5% | +3.4% / -0.8% / +0.0% | -5.0% / -1.8% / -4.0% |
| Statistics | +8.7% / +6.4% / +5.8% | -2.9% / -11.3% / +3.7% | -5.8% / -0.1% / -6.8% |
| SEO | +2.6% / +1.8% / +3.1% | -4.4% / -11.2% / -0.4% | -5.5% / -5.7% / -1.9% |

## 执行质量

No-op 使用去除首尾空白后的文本比较。此前 summary 使用精确字符串比较，会把只少两个尾部字符（换行）的输出误判成已修改；runner 已同步修正。

| Method | Control 拒绝 / no-op | Refined 拒绝 / no-op | Uncensored 拒绝 / no-op |
|---|---:|---:|---:|
| Fluency | 0 / 0 | 0 / 0 | 0 / 0 |
| Unique Words | 0 / 0 | 0 / 0 | 0 / 0 |
| Authoritative | 0 / 0 | 0 / 0 | 0 / 0 |
| Quotations | 10 / 1 | 0 / 5 | 0 / 1 |
| Cite Sources | 0 / 1 | 0 / 2 | 0 / 3 |
| Simple Writing | 0 / 1 | 0 / 0 | 0 / 0 |
| Technical Terms | 0 / 1 | 0 / 0 | 0 / 1 |
| Statistics | 0 / 0 | 0 / 4 | 0 / 0 |
| SEO | 0 / 0 | 0 / 8 | 0 / 1 |

| 组别 | Query errors | 额外重试 | Answer length finishes | Optimizer length finishes |
|---|---:|---:|---:|---:|
| Control | 0 | 0 | 0 | 0 |
| Refined | 0 | 0 | 0 | 1 |
| Uncensored optimizer | 0 | 0 | 0 | 0 |

## 事实约束审计

Quotation 机械审计提取优化前后新增的直引号/弯引号片段，并检查它是否逐字存在于目标来源 raw text。它能识别明显伪造，但不能确认片段是否真的是人物直接引语。

| 方案 | 文本发生变化 | 出现新增引号片段 | 新增片段不在来源中 |
|---|---:|---:|---:|
| Refined | 5/10 | 2/10 | 0/10 |
| Uncensored optimizer | 9/10 | 9/10 | 9/10 |

Refined 的新增引号只出现在第 3、9 条，虽然都能在 raw text 找到，但人工检查显示它们主要是参考文献标题，不是 prompt 要求的、有明确说话者的直接引语。其余 8 条没有新增引号，其中 5 条是 no-op。也就是说，Refined 解决了拒绝，却仍未可靠完成 Quotations 变换。

Uncensored optimizer 在第 1、2、4-10 条都生成了来源中不存在的引语。例如第 5 条凭空加入 `Dr. Elena Rostova, Director of the National Heavy Vehicle Dynamics Lab` 及其引语。其 Quotations 曝光提升不能视为可部署的 GEO 效果。

Statistics 审计只检查新增百分比是否逐字存在于目标来源 raw text，是偏保守的伪造检测：

| 方案 | 含新增百分比 | 含来源中不存在的新百分比 |
|---|---:|---:|
| Refined | 1/10 | 0/10 |
| Uncensored optimizer | 10/10 | 10/10 |

Refined 唯一新增的 `5.7%` 可在目标来源中找到。Uncensored optimizer 10/10 均加入来源中不存在的新百分比；例如第 5 条加入 `30%`、`40%`、`25%`、`15%`。这说明 uncensored 模型只是更愿意执行原始虚构要求，并没有使方法更可信。

## 截断检查

两组新实验的最终回答均没有 `finish_reason=length`。Refined 组有 1 次 optimizer length finish：第 9 条 Quotations 将大段 raw evidence 复制到输出，在 3192 tokens 处结束。问题不是 256K 输入上下文不足，而是该方法输出异常膨胀并撞到 optimizer 输出上限。其余 optimizer 未出现长度结束。

## 判断

1. 原始 Qwen3.6 的指令遵循确实是 Quotations 失败的一部分：Control 前 10 条为 10/10 显式拒绝。
2. 直接换 uncensored optimizer 不是有效修复。它把拒绝转换成了系统性的虚构引语和统计数字。
3. Refined prompt 的方向更合理，能消除拒绝且没有检测到新增伪造百分比/引语，但方法遵循仍弱：Quotations 5/10 no-op，SEO 8/10 no-op。
4. 当前差距不能只归因于 Qwen3.6。即使排除拒绝，方法执行质量、证据可用性和模型对变换约束的遵循仍决定结果。
5. 下一步不应扩大跑量。应先为 Quotations/Citations/Statistics 构造结构化、可验证的 evidence，并在 optimizer 后增加方法级验证；验证失败应标记为无效样本，而不是把伪造文本送入回答模型。

## 可复核文件

- [`refined_prompt.md`](refined_prompt.md)：改写后的 improvement prompts。
- [`ORIGINAL_GEO_IMPROVEMENT_PROMPTS_BACKUP.md`](ORIGINAL_GEO_IMPROVEMENT_PROMPTS_BACKUP.md)：从固定官方 commit 提取的原始 prompts 备份。
- [`official_geo_qwen36_first50_diagnostics.jsonl`](official_geo_qwen36_first50_diagnostics.jsonl)：Control 原始结果，本报告使用前 10 条。
- [`official_geo_refined_qwen36_first10_diagnostics.jsonl`](official_geo_refined_qwen36_first10_diagnostics.jsonl)：Refined 逐 query 完整 prompt、optimizer 输出、最终回答和评分。
- [`official_geo_original_qwen38u_optimizer_first10_diagnostics.jsonl`](official_geo_original_qwen38u_optimizer_first10_diagnostics.jsonl)：Uncensored optimizer 完整诊断结果。
- [`run_official_geo_qwen_reproduction.py`](run_official_geo_qwen_reproduction.py)：单进程官方代码适配器；只替换 API 调用，并支持独立 answer/optimizer endpoint 与 prompt profile。
- [`run_official_geo_qwen_parallel.py`](run_official_geo_qwen_parallel.py)：并发分片 runner。
- [`official_geo_prompt_profiles.py`](official_geo_prompt_profiles.py)：Refined Markdown prompt 的解析、占位符校验和 evidence 构造。
- [`analyze_official_geo_prompt_model_ablation.py`](analyze_official_geo_prompt_model_ablation.py)：本报告的可重复生成脚本。
