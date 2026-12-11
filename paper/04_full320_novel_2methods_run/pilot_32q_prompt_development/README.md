# `pilot_32q_prompt_development` — 32 题先导快速迭代实验数据与日志

本子目录保存了在正式启动 320 题全量实验前，我们在 **32 道分层抽样先导题（`selected_32_manifest.jsonl`）** 上开发并定型两种原创无 Query 方法（`our_blind_entity_struct_v1` 与 `our_brand_fact_anchor_v1`）时的完整过程数据。若合作者在撰写论文时需要展示 **Method Development / Pilot Validation**，可直接引用本目录数据。

## 文件说明

| 文件名 | 内容说明 |
|---|---|
| `REPORT_CN.md` | 32 题先导实验的完整设计思路与指标对比报告。 |
| `selected_32_manifest.jsonl` | 32 道先导题的题目元数据与靶点配置清单。 |
| `summary_iter32.json` | 32 题先导实验的配对 Bootstrap 统计汇总 JSON。 |
| `run.log` | 先导实验运行日志。 |
| `results_pilot32_new_methods.jsonl.zst` | 32 题先导实验的完整改写文本、生成回答与评测得分 JSONL（`zstd -d` 解压后约 `12 MB`）。 |
| `intermediate_pilot32_service_calls.tar.zst` | 32 道先导题的逐题中间目录与底层 LLM API 原始请求/响应日志 `service_calls.jsonl`。 |
