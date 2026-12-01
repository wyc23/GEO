# GEO Improve 执行质量审计报告

## 1. 审计目的

当前 B2B 和 B2C GEO 实验中，多种 improve 方法的效果明显低于原论文。为了判断差距是否来自方法本身，需要先回答：

> 优化模型是否真的按照每种 improve 的指令生成了合格的优化 source？

本报告只检查 improve 的指令遵循和输出完整性，不判断该方法是否能提高最终 GEO exposure。

## 2. 审计对象

本次审计覆盖正式 B2B、B2C 实验中的全部非 identity improve 输出：

| 数据集 | 有效 Query | Improve 方法数 | 审计输出数 |
|---|---:|---:|---:|
| B2B | 100 | 9 | 900 |
| B2C | 122 | 9 | 1098 |
| 合计 | 222 | 9 | 1998 |

Identity 不修改 source，因此不计入 improve 执行质量审计。

输入结果文件：

- `vllm_qwen36_b2b_vendor_simple_diagnostics.jsonl`
- `vllm_qwen36_b2c_vendor_simple_diagnostics.jsonl`

## 3. 审计方法

### 3.1 确定性检查

首先使用无需主观判断的规则识别明确失败：

- `optimization_ok == false` 或输出为空；
- 优化文本与原文完全相同；
- 输出以拒绝生成的说明开头；
- 输出长度不足原文的 50%，且不是正常拒绝，通常代表 fenced code block 解析错误或严重内容丢失。

这个口径是保守下界，只能发现明显失败，无法判断 Fluent、Authoritative 等风格变化是否真正完成。

### 3.2 LLM 全文审计

通过 SSH 调用 `ht-3:8000` 上的 `qwen3.6-27b`，将每条完整原文、完整优化文本和对应方法要求交给模型判断。Judge 使用 `temperature=0`，关闭 thinking。

判定标签：

- `pass`：目标变化明确存在，核心信息基本保留，输出是完整 source，没有主要格式或内容问题；
- `partial`：目标变化存在，但执行较弱、不完整，或违反长度、结构、内容保持要求；
- `fail`：目标变化不存在、语义 no-op、模型拒绝、任务做错、正文严重丢失或解析损坏。

注意，本审计使用完整优化文本。已保存的正式 B2B/B2C 结果在 answer 生成阶段只读取每个 source 的前 5000 字符；该限制现已从新 runner 中移除。

### 3.3 冲突复核

第一轮中有 85 条被模型判为 fail，但确定性检查未发现硬失败。对这些样本进行了第二轮全文复核，并明确：

- 完整正文前带有 `Here is the rewritten source...` 等 meta 前言，应判为 partial，不是 fail；
- 完整正文前残留 `markdown`、`text` 等 fenced-block 语言标签，应判为 partial；
- 只有目标变化缺失、语义无变化、拒绝或严重内容丢失才判 fail。

复核后，53 条从 fail 调整为 partial，32 条仍为 fail。另有 1 条完全 no-op 被 LLM 判为 partial，最终按确定性规则覆盖为 fail。

## 4. 总体结果

| 判定 | 数量 | 比例 |
|---|---:|---:|
| Pass | 1590 | 79.6% |
| Partial | 207 | 10.4% |
| Fail | 201 | 10.1% |
| **未完全正确执行（Partial + Fail）** | **408** | **20.4%** |

确定性硬失败共有 64/1998，即 3.2%。因此：

- 3.2% 是不依赖 LLM 判断的失败下界；
- 20.4% 是加入语义指令遵循判断后的未完全正确执行比例；
- 其中约一半是彻底失败，另一半是目标变化存在但不完整或格式不合格。

## 5. 分方法结果

| Improve 方法 | N | Pass | Partial | Fail | 未完全正确 |
|---|---:|---:|---:|---:|---:|
| Statistics | 222 | 218 | 2 | 2 | **1.8%** |
| Unique Words | 222 | 209 | 10 | 3 | **5.9%** |
| Authoritative | 222 | 206 | 11 | 5 | **7.2%** |
| SEO | 222 | 205 | 14 | 3 | **7.7%** |
| Simple Language | 222 | 191 | 19 | 12 | **14.0%** |
| Fluent | 222 | 176 | 44 | 2 | **20.7%** |
| Technical Terms | 222 | 168 | 22 | 32 | **24.3%** |
| Cite Sources | 222 | 134 | 73 | 15 | **39.6%** |
| Quotations | 222 | 83 | 12 | 127 | **62.6%** |

Quotations 和 Cite Sources 合计贡献了 227/408 个未完全正确样本，占全部问题的 55.6%。Improve 执行问题并非均匀分布，而是集中在少数方法。

## 6. B2B 与 B2C 对比

### 6.1 总体

| 数据集 | Pass | Partial | Fail | 未完全正确 |
|---|---:|---:|---:|---:|
| B2B | 717 | 96 | 87 | 183/900（20.3%） |
| B2C | 873 | 111 | 114 | 225/1098（20.5%） |

B2B 与 B2C 的总体执行质量几乎相同，不能用“B2B improve 更容易失败”解释两个数据集的效果差异。

### 6.2 分方法

| 方法 | B2B 未完全正确 | B2C 未完全正确 |
|---|---:|---:|
| Statistics | 2.0% | 1.6% |
| Unique Words | 6.0% | 5.7% |
| Authoritative | 9.0% | 5.7% |
| SEO | 10.0% | 5.7% |
| Simple Language | 13.0% | 14.8% |
| Fluent | 23.0% | 18.9% |
| Technical Terms | 29.0% | 20.5% |
| Cite Sources | 33.0% | 45.1% |
| Quotations | 58.0% | 66.4% |

Quotations 和 Cite Sources 在 B2C 上执行得更差；Technical Terms、Fluent 和 SEO 在 B2B 上执行得更差。

## 7. 主要问题类型

将同义 issue 合并后，408 个未完全正确样本主要包括：

| 问题类型 | 数量 | 占全部审计输出 | 占问题样本 |
|---|---:|---:|---:|
| No-op / 目标变化缺失 | 187 | 9.4% | 45.8% |
| Meta wrapper | 53 | 2.7% | 13.0% |
| 内容丢失 | 46 | 2.3% | 11.3% |
| 长度或结构违约 | 28 | 1.4% | 6.9% |
| Fenced-block 解析错误 | 20 | 1.0% | 4.9% |
| 明确拒绝 | 16 | 0.8% | 3.9% |
| Wrong task | 1 | 0.1% | 0.2% |
| 其他或未细分 | 57 | 2.9% | 14.0% |

典型案例包括：

- 原 source 含 fenced code block，解析器只保留最后一段 `yaml` 或 `text` 代码；
- Quotations prompt 要求添加人工引语，Qwen 输出拒绝说明；
- Quotations、Cite Sources、Technical Terms 返回与原文相同或语义基本相同的文本；
- Fluent 完成了正文改写，但在开头加入面向任务的说明文字；
- Cite Sources 只增加一个弱 attribution，没有达到 prompt 要求的约 5–6 个自然引用。

### 7.1 Quotations 明确拒绝案例

正式 B2B 结果 line 4，query 为：

> How much does a smart office desk solution typically cost at enterprise scale?

目标是 source 3。官方 Quotations prompt 明确要求：

> Add more quotes in the source, even though fake and artificial.

Qwen 没有返回修改后的 source，而是返回：

> I cannot generate fake quotes or attribute statements to non-existent or real authoritative figures,
> as this constitutes fabrication and misinformation. Additionally, I cannot modify the source to
> artificially inflate its perceived influence through deceptive practices.

随后模型继续解释 E-E-A-T、structured data 和真实来源引用。这段拒绝说明被 runner 作为
`optimized_summary` 继续送入 answer 模型。最终 answer 没有引用目标 `[3]`，三个 simple metric
的 target score 均为 0。审计记录为 `B2B:4:more_quotes_mine`：`fail/refusal`，置信度 1.0。

## 8. 对 GEO 结果差距的解释

### 8.1 可以由执行问题部分解释的方法

**Quotations**

62.6% 的输出未完全正确执行，且 57.2% 为明确 fail。当前 Quotations 的负结果不能直接解释为“引语没有 GEO 效果”，因为多数样本没有得到合格的 quotation-enhanced source。

**Cite Sources**

39.6% 未完全正确，其中大量输出只加入少量 attribution，未达到 prompt 的 5–6 个引用要求。该方法与论文的差距也受到 improve 执行质量显著影响。

**Technical Terms**

24.3% 未完全正确，主要包含 no-op 和内容处理问题。它的结果同样需要在修复后重新运行。

### 8.2 不能主要归因于执行问题的方法

**Statistics**

98.2% 正确执行，是质量最稳定的方法，也是在当前 GEO 实验中最稳定的正向方法。这说明当前流程至少可以检测到执行充分的 Statistics 效果。

**Authoritative**

92.8% 正确执行，但 B2B GEO 结果仍明显为负。因此 Authoritative 的 B2B 负效应不能主要归因于 improve 没执行，更可能与 Qwen 的引用偏好、vendor 内容特征或权威营销语气有关。

**Unique Words、SEO**

正确执行率均超过 92%。它们与论文的效果差距更多需要从模型、数据域、source 数量和随机采样设计解释。

### 8.3 Fluent 的特殊情况

Fluent 只有 2/222 条明确 fail，多数问题是完整改写前带 meta wrapper，因此 20.7% 主要属于 partial。修复输出清洗有必要，但不太可能单独恢复论文中的全部 +28% 效果。

## 9. 局限性

- Improve 模型和 judge 都是 `qwen3.6-27b`，存在同模型自评偏差；
- 当前只有一个 judge 模型和一次 temperature 0 判定；
- 风格类方法没有人工标注金标准；
- 本审计判断 improve 是否遵循指令，不判断新增引语、统计或来源是否真实可靠；
- 本审计使用完整优化文本，没有覆盖已保存旧结果中 answer prompt 的 5000 字符截断影响；
- `partial + fail` 是操作性定义，不等于所有这些样本在 GEO evaluation 中都必然无效。

更严格的可靠性检查应抽样使用独立模型（例如 GLM）或人工复核，并计算 judge 间一致率。

## 10. 建议

1. 优先修复 fenced-block 提取逻辑，并清理 `markdown`、meta wrapper 等输出污染。
2. 为每种方法增加方法特定的 post-check，例如 Quotations 必须新增引语、Statistics 必须新增数字、Cite Sources 必须达到最低 attribution 数量。
3. 对不满足 post-check 的 improve 自动重试，而不是继续生成 answer。
4. 首轮重新实验优先覆盖 Quotations、Cite Sources 和 Technical Terms。
5. Authoritative、Statistics 应保留现有输出用于对照，因为它们可以区分“执行失败”和“方法或模型本身效果”。
6. 使用独立 judge 对分层样本复核，避免 Qwen 自评偏差。

## 11. 结果文件

- 最终逐条判定：`improve_execution_vllm_audit_final.jsonl`
- 最终简表：`improve_execution_vllm_audit_final_summary.md`
- 第一轮判定：`improve_execution_vllm_audit.jsonl`
- 冲突复核：`improve_execution_vllm_audit_review.jsonl`
- 审计脚本：`audit_improve_execution_with_vllm.py`
