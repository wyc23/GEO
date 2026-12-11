# `val3_uniform_extractive_clean_all10_16q` — 公平块级抽取清洗全部 10 源 + 全量重跑 10 种 GEO 方法实验

本目录存放为彻底消除 `val2` 策略二“非对称长度偏置”而设计的严格两阶段实验完整数据：
- **Stage 1（公平块级抽取清洗）**：对 `16` 道代表题的**全部 `160` 条网页（含 32 条 Target A/B 靶点网页与 128 条非靶点网页）**统一执行无损块切分 + 抽取式整块删除提示词 + 程序化双上限校验器（单篇硬上限 `≤12,000` 字符 + 7 档原始长度删除比例上限 + `covered_by` 对偶块保留校验），整体字符数净缩减 `-14.91%`（靶点 `-11.23%`，非靶点 `-15.78%`），零改写零摘要。
- **Stage 2（从头重跑全部 10 种 GEO 方法 + 全新 Baseline）**：由于靶点网页也经过了公平去冗清洗，在清洗后的靶点文本上从头重新运行全部 10 种 GEO 优化器（8 旧 + 2 新）及全新 5-completion `baseline`。

## 文件说明

| 文件名 | 内容说明 |
|---|---|
| `01_uniform_extractive_cleaning_report_CN.md` | **完整实验报告**：讲解无损分块与双上限校验协议、7 个长度档位清洗统计，以及与【未清洗原设】和【`val2` 非对称截短】的三方对照结论与全表。 |
| `comparison_extractive_clean_summary.csv` | **【可直接用 Excel 打开】** 10 种方法 × A/B 两组 × 5 项指标（默认未清洗 10 源 vs 公平块级抽取清洗 + 重跑 GEO）四维结果表。 |
| `comparison_extractive_clean_summary.json` | 含 `cleaning_audit` 统计与全部方法配对 Bootstrap 95% CI 的汇总 JSON。 |
| `02_160_sources_block_cleaning_detail.csv` | **【可直接用 Excel 打开】** 全部 `160` 条网页的角色、原长、清洗后长度、删除率、被删块 JSON 明细、`cleaned_text` 与 `original_text` 全字段表。 |
| `cleaned_160_sources_full.jsonl.zst` | Stage 1 全部 `160` 条网页的完整分块数组 `blocks`、`delete_blocks` 与重构文本 JSONL（`zstd -d` 解压）。 |
| `results_extractive_clean_geo_rerun_16q.jsonl.zst` | Stage 2 全量重跑 GEO 后的 `352` 行完整优化网页、5 遍回答与客观评测得分 JSONL（`zstd -d` 解压）。 |
| `run.log` / `status.json` | Stage 1 + Stage 2 全流程进度时间戳日志与完成状态（`16/16` 完成，`0` 失败）。 |
| `intermediate_stage1_cleaning_calls.tar.zst` | Stage 1 对 160 条网页执行块级抽取清洗及多轮程序化校验反馈修订的底层 LLM API 原始调用日志（`*_calls.jsonl`）。 |
| `intermediate_stage2_geo_rerun_calls.tar.zst` | Stage 2 在清洗后网页上重跑 10 种优化器与 5 遍回答生成的逐题底层 LLM API 原始调用日志（`service_calls.jsonl`）。 |
