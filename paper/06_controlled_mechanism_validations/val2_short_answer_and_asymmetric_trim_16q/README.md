# `val2_short_answer_and_asymmetric_trim_16q` — 短回答长度控制（`~109 词`）与非对称低相关源截短实验

本目录存放在同一批 `16` 道代表题（保留 10 条 Source 且锁定 `optimized_target` 不重跑优化器）上，针对 Answer 生成端测试的两种机制策略数据：
1. **`short_answer_120w`（控制短回答长度）**：在官方 `query_prompt` 中约束回答为 `90–130` 词（4–6 句，实测基线均长 `108.5` 词），测试零和句子席位竞争效应（并运行全新短回答 `baseline`）；
2. **`trim_lowrel_sources`（非对称截短低相关非靶点源）**：保持靶点 A/B 与高相关竞争页（`rel=2`）原长不变，仅把非靶点中 `rel=0` 截短至 `≤600` 字符、`rel=1` 截短至 `≤1,200` 字符（并运行全新截短后 `baseline`）。*注：关于该策略引入的非对称长度偏置及其公平修正实验，请对照旁边的 `../val3_uniform_extractive_clean_all10_16q/` 阅读。*

## 文件说明

| 文件名 | 内容说明 |
|---|---|
| `comparison_2strategies_summary.csv` | **【可直接用 Excel 打开】** 10 种方法 × A/B 两组在【原设】、【策略 1：短回答】、【策略 2：非对称截短低相关源】三种设定下的完整四维结果表。 |
| `comparison_2strategies_summary.json` | 配对 Bootstrap 统计汇总 JSON（含各设定下回答平均词数统计）。 |
| `01_strategy2_method_and_results_CN.md` | 策略二（`trim_lowrel_sources`）低相关源识别依据、`trunc_clean` 截断算法详解与偏置讨论文档。 |
| `02_asymmetric_trim_160_sources_before_after.csv` | 160 条网页在策略二下的审计得分、截断动作及截断前后全文对照 CSV 表。 |
| `results_short_answer_120w_16q.jsonl.zst` | 策略 1（短回答模式）全部 `352` 行完整回答与评测明细 JSONL（`zstd -d` 解压）。 |
| `results_trim_lowrel_sources_16q.jsonl.zst` | 策略 2（非对称截短模式）全部 `352` 行完整回答与评测明细 JSONL（`zstd -d` 解压）。 |
| `intermediate_short_answer_service_calls.tar.zst` | 策略 1 逐题底层 LLM API 原始调用日志 `service_calls.jsonl`。 |
| `intermediate_trim_lowrel_service_calls.tar.zst` | 策略 2 逐题底层 LLM API 原始调用日志 `service_calls.jsonl`。 |
