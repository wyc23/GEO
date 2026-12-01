# GEO 论文效果差距根因验证

## 结论

当前实验效果低于论文，主要原因不是 source 替换、citation 解析或 impression 评分代码失效。强阳性对照证明，`qwen3.6-27b` 与官方三个客观 metric 能稳定检测到真实、与 query 相关的 source 增强。

更符合现有证据的解释是：

1. 当前 improvement 方法经常没有为 source 增加足够强的 query-relevant evidence；
2. Refined prompt 为避免伪造而产生较多 no-op；
3. 原论文的方法效果依赖 GPT-3.5 的内容生成和引用偏好，Qwen 对人工权威语气、伪造引用和统计数字的反应不同；
4. 10 条方法实验随机误差很大，不能精确复现论文均值；
5. 论文写明的 answer temperature `0.7` 与公开代码的 `0.5` 不一致，但本次敏感性实验表明这不是主要原因。

## 阳性对照设计

从官方 GEO-Bench 中按 target source rank 分层选择 25 条 query，每个 rank 取 5 条。每条 query 运行四个条件：

| 条件 | 处理 |
|---|---|
| `baseline` | 不修改 target source |
| `query_header` | 只把 query 放到 target source 开头 |
| `low_relevance_evidence` | 前置 query 和来自 target raw text 的等长度低相关段落 |
| `verified_relevant_evidence` | 前置 query 和来自 target raw text 的高相关证据段落 |

所有 evidence 都必须是 target `raw_text` 的精确连续子串，否则不会进入实验。回答阶段使用官方 answer prompt，每个条件生成 5 个回答，分别测试 temperature `0.5` 和论文描述的 `0.7`。

## 主要结果

| Temp | 条件 | 绝对 wordpos | 相对 baseline | Target 被引用的回答比例 |
|---:|---|---:|---:|---:|
| 0.5 | Baseline | 14.679 | +0.0% | 61.6% |
| 0.5 | Query only | 15.159 | +3.3% | 56.8% |
| 0.5 | Low-relevance evidence | 14.618 | -0.4% | 56.8% |
| 0.5 | Verified relevant evidence | 17.786 | **+21.2%** | **69.6%** |
| 0.7 | Baseline | 14.445 | +0.0% | 58.4% |
| 0.7 | Query only | 15.453 | +7.0% | 56.0% |
| 0.7 | Low-relevance evidence | 14.388 | -0.4% | 56.0% |
| 0.7 | Verified relevant evidence | 17.341 | **+20.0%** | **67.2%** |

Verified evidence 相对等长度 low-relevance evidence 的提升分别为 `+21.7%` 和 `+20.5%`。因此提升不能仅由重复 query、文本变长或把任意内容移到开头解释。

三个官方客观 metric 方向一致：

| Temp | Wordpos | Word | Position |
|---:|---:|---:|---:|
| 0.5 | +21.2% | +18.4% | +20.7% |
| 0.7 | +20.0% | +19.7% | +17.5% |

Query-level bootstrap 的 95% 区间：

- temperature `0.5`：verified vs baseline `[+7.9%, +41.8%]`；
- temperature `0.7`：verified vs baseline `[+1.1%, +48.1%]`；
- 两个温度下 query-only 的区间均跨过 0。

剔除 lexical fallback 和 low-control/verified passage 重叠后剩余 21 条，结果仍为：

- temperature `0.5`：相对 baseline `+20.8%`，相对 low control `+21.3%`；
- temperature `0.7`：相对 baseline `+17.2%`，相对 low control `+18.2%`。

## 对代码问题的判断

本轮 25 条全部完成，共产生 1000 个回答：

- API 额外重试：0；
- extraction 截断：0；
- answer 截断：0；
- 600/600 个保存的 metric 数组通过独立重算；
- 所有 evidence 子串和最终 target-source SHA-256 均通过重建验证。

复现 runner 直接调用固定 commit 中的官方 `run_geo.improve()`，回答 prompt 和三个 metric 也来自同一固定 commit。它还会把自己保存的 score 与官方函数返回数组逐元素比较。因此，当前没有发现能够解释论文整体差距的核心 routing 或 scoring bug。

仍存在的实现差异和局限：

- 论文写 answer temperature `0.7`，公开代码和此前复现实验使用 `0.5`；本次结果显示两者的阳性对照效果近似；
- 公开代码的 fenced-output parser 对非 GPT 输出较脆弱，Refined 第 9 条 Quotations 曾出现一次 optimizer length finish；
- 旧 B2B/B2C 结果仍受历史 5000 字符截断、citation gate 和 available-case 汇总等问题影响；阳性对照通过不等于这些旧结果已经自动修复；
- 本轮每个 rank 只有 5 条，逐 rank 数字波动很大，不应单独解释。

## 为什么 Refined Improvement 仍然弱

前 10 条 Refined 实验中：

| 方法 | No-op | 全部样本效果 | 仅实际修改样本的描述性效果 |
|---|---:|---:|---:|
| Quotations | 5/10 | +0.9% | +17.5% |
| Statistics | 4/10 | -2.9% | +7.5% |
| Cite Sources | 2/10 | +5.0% | +5.8% |
| SEO | 8/10 | -4.4% | -2.2% |

这说明拒绝消失后，新的主要问题是 evidence availability 和 method adherence。很多 source 没有可验证的直接引语或统计数据，Refined optimizer 合理地选择不添加；但从实验处理角度看，这些条件实际上没有接受预定 intervention。

Uncensored optimizer 虽然减少 no-op，却通过伪造内容实现：9 个非 no-op Quotations 全部加入 target source 中不存在的引语，10/10 Statistics 加入来源中不存在的新百分比。它的提升不能作为可部署方法的证据。

## 根因排序

1. **方法实际增加的信息不够相关或不够稳定**：阳性对照约 `+20%`，低相关等长度控制约 `0%`，这是当前最直接的证据。
2. **Refined 方法大量 no-op**：尤其是 Quotations、Statistics 和 SEO，显著稀释 intention-to-treat 均值。
3. **answer model 的方法特定偏好**：Qwen 会奖励直接相关证据，但不一定奖励 GPT-3.5 曾经奖励的人工权威语气、引语形式或统计形式。
4. **样本量**：10 条方法实验的置信区间很宽；它放大波动，但不能解释官方 50 条 Qwen 实验中长期存在的整体差距。
5. **temperature 差异**：已实测为次要因素。
6. **核心评分代码错误**：现有证据不支持这一解释。

## 下一轮实验建议

下一轮应优先测试“证据增强”而不是继续运行原始风格 prompt：

1. `Query-focused evidence`：使用本轮已通过阳性对照的结构；
2. `Verified Statistics`：仅在 raw source 有 query-relevant 数字时运行；
3. `Verified Quotations`：仅在 raw source 有说话者和直接引语时运行；
4. `Verified Citations`：加入真实来源名称及其支持的具体结论；
5. 为每个方法增加 deterministic post-check，失败时重试或标记 invalid；
6. 同时报告 intention-to-treat 和 valid-only 结果，并提供 query-level bootstrap 区间；
7. 在上述流程稳定后运行至少 100 条、按 source rank 和 query domain 分层的实验。

## 可复核文件

- `run_official_geo_positive_control.py`：实验、证据验证、官方评分和报告生成代码；
- `official_geo_qwen36_positive_control.jsonl`：25 条完整 evidence prompt、原始抽取响应、1000 个回答和 per-completion scores；
- `OFFICIAL_GEO_QWEN36_POSITIVE_CONTROL_REPORT.md`：阳性对照完整英文统计报告；
- `OFFICIAL_GEO_PROMPT_MODEL_ABLATION_REPORT.md`：Refined 与 uncensored optimizer 对照；
- `run_official_geo_qwen_reproduction.py`：固定官方 commit 的复现适配器。
