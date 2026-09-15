# GEO 当前交接说明

更新时间：2026-09-15（Asia/Shanghai）

当前仓库有三条需要区分的实验线：

1. 原始 GEO prompts + `qwen3.8-27b-unsensored` optimizer + `qwen3.6-27b`
   answer model 的 split-model 复现实验。
2. `refined_prompt.md` + `qwen3.6-27b` 的官方前 50 条实验。
3. 从 Quotations 方法发展出的 grounded evidence prompt 演化（v1-v23）。

总报告见 [`CURRENT_GEO_EXPERIMENT_REPORT.md`](CURRENT_GEO_EXPERIMENT_REPORT.md)，
完整结果归档见 [`artifacts/results/README.md`](artifacts/results/README.md)。

## 1. 原始 Prompt Split-Model 实验

实验配置：

- improve：HT-3:8001 的 `qwen3.8-27b-unsensored`，temperature 0；
- answer：HT-3:8000 的 `qwen3.6-27b`，temperature 0.5；
- prompts：公开 GEO commit `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888` 的原始模板；
- 每个唯一 condition 生成 5 个 answers；
- evaluation：`simple_wordpos`、`simple_word`、`simple_pos`，不运行主观 G-Eval。

当前完成度：

| 数据集 | 结果 | 状态 |
|---|---:|---|
| 官方 GEO test | 1000/1000 | 完整，1000 ok |
| B2B vendor | 105/105 | 完整，105 ok |
| B2C vendor | 120/123 | 部分，未运行 dataset line 32、47、48 |

关键入口：

- `run_original_prompt_experiment.sh`：统一启动入口；
- `run_geo_split_model_parallel.py`：并发 runner、重试、缓存和评分；
- `official_geo_prompt_profiles.py`：固定公开 prompts 与模型 profile；
- `analyze_original_prompt_campaign.py`：汇总和 bootstrap；
- `validate_geo_experiment.py`：独立结果验证。

官方 1000 条结果中，Statistics 为 `+14.2%`、Quotations 为 `+11.2%`、Fluency
为 `+6.3%`，均低于论文同名方法；Unique Words 为 `-8.6%`。专项审计确认 source
替换和 metric 主流程工作正常，主要异常来自 optimizer 在 `656/1000` 条输出中加入了
`Revised Source` 或策略解释等元文本。详见
[`UNIQUE_WORDS_REVERSAL_ANALYSIS.md`](UNIQUE_WORDS_REVERSAL_ANALYSIS.md)。

## 2. Refined Prompt 实验

[`refined_prompt.md`](refined_prompt.md) 为九种方法提供 query-aware、source-grounded
约束，optimizer 和 answer model 都使用 `qwen3.6-27b`。官方固定前 50 条已完成，0 query
error：Fluency `+13.3%`，Authoritative `+13.2%`，Quotations `+6.2%`。Quotations
仍有 `33/50` no-op，说明事实约束消除了拒绝和大部分虚构，但未解决“安全地不修改”的问题。

结果归档为
`artifacts/results/official_geo_refined_qwen36_first50_diagnostics.jsonl.zst`，报告见
[`OFFICIAL_GEO_REFINED_QWEN36_FIRST50_REPORT.md`](OFFICIAL_GEO_REFINED_QWEN36_FIRST50_REPORT.md)。

## 3. Grounded Prompt 演化

当前冻结版本是 [`evolved_prompt_v23.md`](evolved_prompt_v23.md)。它不再要求生成
人工引语，而是识别 query-answerable evidence，并在不添加新事实的前提下重排 target
source。v1-v23 的设计、筛选、失败案例和验证均保留在 `PROMPT_EVOLUTION_LOG.md` 及对应
`EVOLVED_PROMPT_*.md` 报告中。

v23 在 100 条已审计开发样本上达到 98.4% precision、90.0% recall、94.0% F1；fresh
50 条仍有两个确定性约束失败且人工审计未完成。目前还没有 v23 的正式 answer/evaluation
campaign，因此不能把筛选指标解释为最终 GEO exposure 提升。

## 4. 历史 B2B/B2C vLLM 实验

较早的单模型实验仍保留用于回归和结果格式参考：

- `vllm_qwen36_b2b_vendor_simple_diagnostics.jsonl`；
- `vllm_qwen36_b2c_vendor_simple_diagnostics.jsonl`；
- `EXPERIMENT_RESULTS_GUIDE.md`；
- `analyze_vllm_results.py`。

B2C 快照现在是 160 个唯一 dataset line、122 个 ok、38 个 skipped，不再缺 line 2。
当前 runner 已去掉历史上的 source `[:5000]` 字符截断；旧结果的配置和解释以各自报告为准。

## 5. 结果与版本控制

未压缩 JSONL 通常很大，默认通过 `.gitignore` 留在本地。六组用于复核主报告的完整结果
以 `.jsonl.zst` 形式提交到 `artifacts/results/`；运行 `./restore_archived_results.sh`
可以恢复到仓库根目录并自动校验 SHA-256。中间 prompt 筛选 JSONL 没有删除，只是不纳入
Git 历史；相应代码和 Markdown 报告均已保留。

## 6. 后续工作

1. 如需补齐原始 B2C campaign，只重跑 line 32、47、48，并重新生成总报告和 checksum。
2. 对 v23 fresh 50 做人工审计，修复两个确定性约束失败后冻结新版本。
3. 只有通过 held-out 审计后，再运行 v23 answer/evaluation campaign，并与原始
   Quotations 进行相同 query、相同 answer model 的配对比较。
