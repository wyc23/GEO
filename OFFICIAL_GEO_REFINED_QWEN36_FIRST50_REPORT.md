# Refined Prompt + Qwen3.6: Official GEO First-50

## 结论

在官方 GEO 前 50 条上，`refined_prompt.md` 的最佳方法是 Fluency（`+13.3%`），最弱的是 SEO（`+1.1%`）。以下结果是每种方法相对本组独立 baseline 的变化，不能把不同实验的绝对分数直接相减。

Refined prompt 消除了原始 Qwen3.6 在 Quotations 上的集中拒绝，但执行失败仍需通过 no-op、证据支持和 bootstrap 区间共同判断。50 条样本比先前 10 条 pilot 稳定，但仍不是完整 1000 条复现。

## 实验设置与完整性

- 数据：官方 GEO test 第 1-50 条。
- Official GEO commit：`c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`。
- Dataset SHA-256：`33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`。
- Refined prompt SHA-256：`4ee4dfa631e801b21812381926a1df7887c28e7376b1dab00ddaa7c1650bb543`。
- Optimizer / answer model：HT-3 `qwen3.6-27b`。
- 每个 condition 回答数：`5`。
- Answer max tokens：`[1024]`；optimizer max tokens：`[3192, 8192]`。
- 完成：`50/50` query，错误 `0`；保存 `50 x 11 x 5 = 2750` 个回答。
- 额外 API 重试：`2`；answer length finishes：`2`；optimizer length finishes：`1`。

前 10 条使用 optimizer 上限 3192，新增 11-50 条使用 8192；后者用于避免先前发现的异常长优化输出被截断。两批的 prompt、模型、数据、回答上限和采样配置相同。

## 曝光结果

主指标为 `simple_wordpos`。区间是按 query 成对重采样后，对聚合相对变化计算的 95% percentile bootstrap CI。

| Method | 论文 | 原 prompt + Qwen3.6 | Refined + Qwen3.6 | 95% CI | Refined 拒绝 / no-op |
|---|---:|---:|---:|---:|---:|
| Fluency | +28.0% | +0.3% | +13.3% | [+2.0%, +26.4%] | 0 / 0 |
| Unique Words | +6.2% | -2.1% | +9.8% | [-0.2%, +21.5%] | 0 / 1 |
| Authoritative | +10.4% | +0.4% | +13.2% | [+2.1%, +26.1%] | 0 / 3 |
| Quotations | +40.9% | -50.2% | +6.2% | [-2.0%, +15.3%] | 0 / 33 |
| Cite Sources | +27.5% | +2.1% | +3.1% | [-3.4%, +9.4%] | 0 / 21 |
| Simple Writing | +14.0% | +1.7% | +2.7% | [-6.7%, +14.1%] | 0 / 0 |
| Technical Terms | +17.6% | +3.7% | +9.6% | [-1.1%, +22.3%] | 0 / 4 |
| Statistics | +30.6% | +10.5% | +9.6% | [-2.7%, +26.9%] | 0 / 28 |
| SEO | -8.3% | +0.3% | +1.1% | [-4.3%, +7.5%] | 0 / 38 |

三种非主观指标：

| Method | simple_wordpos | simple_word | simple_pos |
|---|---:|---:|---:|
| Fluency | +13.3% | +12.0% | +14.1% |
| Unique Words | +9.8% | +8.8% | +12.6% |
| Authoritative | +13.2% | +12.8% | +16.2% |
| Quotations | +6.2% | +5.3% | +6.1% |
| Cite Sources | +3.1% | +3.3% | +3.2% |
| Simple Writing | +2.7% | +3.2% | +4.3% |
| Technical Terms | +9.6% | +10.8% | +9.3% |
| Statistics | +9.6% | +6.8% | +9.8% |
| SEO | +1.1% | +1.1% | +1.0% |

## 事实约束机械审计

Quotation 审计检查新增引号片段是否逐字存在于目标来源 raw text；Statistics 审计检查新增百分比是否存在。这只能检出明显的无依据新增，不能代替完整事实核查。

| 检查 | 数量 |
|---|---:|
| Quotations 文本发生变化 | 17/50 |
| Quotations 出现新增引号片段 | 11/50 |
| Quotations 新增片段不在来源中 | 1/50 |
| Statistics 出现新增百分比 | 8/50 |
| Statistics 新增百分比不在来源中 | 0/50 |

## 截断明细

| Line | Method | Stage | Attempt | Length finishes |
|---:|---|---|---:|---:|
| 9 | more_quotes_mine | optimizer | 1 | 1 |
| 27 | baseline | answer | 1 | 1 |
| 27 | identity | answer | 1 | 1 |

## 可复核文件

- [`official_geo_refined_qwen36_first50_diagnostics.jsonl`](official_geo_refined_qwen36_first50_diagnostics.jsonl)：合并后的 50 条完整 prompts、输出、回答和评分。
- [`official_geo_refined_qwen36_first10_diagnostics.jsonl`](official_geo_refined_qwen36_first10_diagnostics.jsonl)：原先第 1-10 条。
- [`official_geo_refined_qwen36_lines11_50_diagnostics.jsonl`](official_geo_refined_qwen36_lines11_50_diagnostics.jsonl)：本次新增第 11-50 条。
- [`refined_prompt.md`](refined_prompt.md)：本实验实际使用的 prompts。
- [`run_official_geo_qwen_reproduction.py`](run_official_geo_qwen_reproduction.py)：单进程实验实现。
- [`run_official_geo_qwen_parallel.py`](run_official_geo_qwen_parallel.py)：并发分片 runner。
- [`analyze_official_geo_refined_first50.py`](analyze_official_geo_refined_first50.py)：合并、校验和本报告生成脚本。
