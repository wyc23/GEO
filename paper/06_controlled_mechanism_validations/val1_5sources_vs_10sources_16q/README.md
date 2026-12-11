# `val1_5sources_vs_10sources_16q` — 检索池规模受控验证实验（`5 Sources` vs `10 Sources`）

本目录存放 **5 条候选网页（对齐原版 GEO 论文设置）vs 10 条候选网页（我们的标准商业检索设置）** 在 `16` 道分层代表题上的受控对比数据。实验中 100% 锁定已生成的 `optimized_target` 文本不变，仅将输入候选源缩减为 `5` 条（Target A + Target B + 3 条均匀抽样竞争源），并运行了全新的 5-Source 无优化 `baseline`。

## 文件说明

| 文件名 | 内容说明 |
|---|---|
| `comparison_5vs10_summary.csv` | **【可直接用 Excel 打开】** 10 种方法 × A/B 两组在 `5 Sources` 与同题 `10 Sources` 下的全部 5 项指标四维对比总表。 |
| `comparison_5vs10_summary.json` | 机器可读配对 Bootstrap 统计汇总 JSON（含 `query_ids` 列表、`src5`、`src10` 与 `diff_5_minus_10`）。 |
| `status.json` | 运行完成状态记录。 |
| `results_5sources_16q_352rows.jsonl.zst` | 5-Source 实验完整生成记录（`16 题 × 2 组 × 11 条件 = 352` 行，每行含 5 遍生成回答全文与评测明细；`zstd -d` 解压）。 |
| `intermediate_5sources_service_calls.tar.zst` | 16 道题在 5-Source 实验中的逐题中间目录与底层 LLM API 调用日志 `service_calls.jsonl`。 |
