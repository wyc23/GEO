# `03_full320_legacy_8methods_run` — 全量 320 题原版 GEO 8 种基准方法完整数据与中间日志

本目录完整保存了**原版 GEO 论文（Aggarwal et al., KDD 2024）官方代码库全部 8 种单页优化方法 + 同批次无优化 `baseline`** 在全量 `320` 道商业题（A/B 双靶点组）上的**全部改写后网页全文、全部 5 遍独立采样生成回答全文、单篇回答细粒度句子级引用打分，以及全部 320 道题的底层 LLM API 逐次调用原始日志**。

## 实验规模速览
- **覆盖题目**：`320` 题（`B2B:1..160` + `B2C:1..160`）× `2` 个靶点组（`A` 官网/售卖页，`B` 测评/论坛页）
- **覆盖条件**：`baseline` + 8 种原版方法（`fluent_gpt`, `unique_words_gpt`, `authoritative_mine`, `citing_credible_mine`, `simple_language_mine`, `technical_terms_mine`, `stats_optimization_gpt`, `seo_optimize_mine2`）= 每组 `9` 个条件
- **总记录行数**：`320 × 2 × 9 = 5,760` 行完整实验记录（包含 `5,120` 次单页优化器改写 + 每条件 `5` 遍独立回答采样）

## 文件清单与怎么看

| 文件名 | 格式 / 体积 | 具体内容与使用方法 |
|---|---|---|
| `campaign_config.json` | JSON | 本次全量运行的冻结实验超参数（官方 GEO commit `c9e985f2...`、输入数据集 SHA256、优化器温度 `0.0`、回答采样温度 `0.5`、`completions = 5` 等）。 |
| `status.json` / `run.log` | JSON / 文本日志 | 全量 320 题运行完成状态（`completed_count: 320, failed_count: 0`）与按时间顺序打印的逐题完成监控日志。 |
| `results_full320_legacy_8methods_5760rows.jsonl.zst` | Zstd JSONL（约 `19 MB`，解压后 `167 MB`，共 `5,760` 行） | **【主结果全量文件】** 包含每一道题、每一组（`A`/`B`）、每一种方法（含 `baseline`）的：<br>1. `optimizer_raw` & `optimized_target`：**优化器原始输出全文与解析后的优化网页全文**（`baseline` 行该字段为 `null`）；<br>2. `answers`（长度 `5` 的字符串列表）：**5 遍独立生成的完整 AI 搜索回答原文**；<br>3. `objective_evaluations`（长度 `5` 的字典列表）：每篇回答单独计算的确定性曝光分数与品牌共现明细；<br>4. `five_metrics_pct`：5 遍回答平均后的 5 项核心指标百分比（`1_word_count_pct`, `2_pos_count_pct`, `3_pawc_pct`, `4_brand_mention_pct`, `5_same_sentence_joint_pct`）及辅助扩展别名指标。 |
| `intermediate_per_query_logs_and_service_calls_B2B_160q.tar.zst` | Zstd Tarball（约 `8 MB`） | **【B2B 160 题底层中间过程全量日志】** 解压后为 `B2B_1/` .. `B2B_160/` 共 160 个子目录，每个子目录内含：<br>• `results.jsonl`：该题独立落盘的断点续跑中间结果；<br>• `service_calls.jsonl`：**该题向大模型发送的每一次原始 Prompt 消息体（`messages` / `wire_messages`）、请求 SHA256、HTTP 状态码、单次推理耗时（`wall_seconds`）、`finish_reason` 与模型原始返回文本（`content`）**。 |
| `intermediate_per_query_logs_and_service_calls_B2C_160q.tar.zst` | Zstd Tarball（约 `6 MB`） | **【B2C 160 题底层中间过程全量日志】** 解压后为 `B2C_1/` .. `B2C_160/` 共 160 个子目录，结构与上面完全一致。之所以拆为 B2B 和 B2C 两个压缩包，是为了确保每个文件远小于 GitHub 100 MB 限制。 |

## 快速读取示例（Python）

如果你已运行根目录 `bash unpack_all_zst.sh`，可以直接读取解压后的 `.jsonl`；或者无需解压直接用 `zstandard` 流式读取：

```python
import json, subprocess

# 直接通过系统 zstd 流式读取 5,760 行主结果，无需占用额外磁盘
proc = subprocess.Popen(["zstd", "-dc", "results_full320_legacy_8methods_5760rows.jsonl.zst"], stdout=subprocess.PIPE, text=True)
for line in proc.stdout:
    row = json.loads(line)
    if row["query_id"] == "B2B:3" and row["group"] == "A" and row["method"] == "stats_optimization_gpt":
        print("PAWC:", row["five_metrics_pct"]["3_pawc_pct"])
        print("Optimized webpage preview:", row["optimized_target"][:300])
        print("Answer #1 preview:", row["answers"][0][:300])
        break
```
