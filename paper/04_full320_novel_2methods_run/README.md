# `04_full320_novel_2methods_run` — 全量 320 题我们提出的 2 种原创方法完整数据与中间日志

本目录完整保存了**我们新提出的两种无 Query 先验（Query-Free）、零事实捏造（Zero-Hallucination）GEO 优化方法 + 同批次配对无优化 `baseline`** 在全量 `320` 道商业题上的全部优化后网页全文、5 遍独立生成回答全文、逐篇回答句子级评分明细、全部 320 题底层 API 调用轨迹，以及前期 32 题方法设计先导实验（`pilot_32q_prompt_development/`）的全部记录。

## 两种原创方法代号对照
1. **`our_blind_entity_struct_v1`（新方法 A：纯盲零先验实体结构化改写）**：输入仅单篇网页文本 `{summary}`（连目标品牌名都不传入，函数签名与原版 GEO 8 种方法 100% 相同），自动在页首提炼以具体实体为主语的高密度结构化事实摘要，并将正文中模糊代词替换为明确产品/品牌主语。
2. **`our_brand_fact_anchor_v1`（新方法 B：品牌事实卡置顶 + 正文主语锚定）**：输入网页文本 `{summary}` + 品牌方已知自身品牌名 `{brand}`（仍完全未知用户提问 `query`），自适应保护官网/第三方横评语态，在顶部构建 `{brand}` 多维事实卡并在正文消除 `{brand}` 的代词指代漏损。

## 实验规模速览
- **覆盖题目**：`320` 题（`B2B:1..160` + `B2C:1..160`）× `2` 个靶点组（`A` 官网/售卖页，`B` 测评/论坛页）
- **覆盖条件**：同批次配对 `baseline` + `our_blind_entity_struct_v1` + `our_brand_fact_anchor_v1` = 每组 `3` 个条件
- **总记录行数**：`320 × 2 × 3 = 1,920` 行完整实验记录（包含 `1,280` 次新方法网页改写，拒答率 `0.0%`，零失败）

## 文件清单与怎么看

| 文件名 / 子目录 | 格式 / 体积 | 具体内容与使用方法 |
|---|---|---|
| `campaign_config.json` | JSON | 全量运行冻结配置（靶点清单 SHA256、方法列表、温度 `0.0 / 0.5`、`completions = 5` 等）。 |
| `status.json` / `run.log` / `failover_watchdog.log` | JSON / 文本日志 | 全量运行完成状态（`320/320` 完成，`0` 失败）、逐题进度时间戳日志及长跑端点自动守护切换日志。 |
| `results_full320_novel_2methods_1920rows.jsonl.zst` | Zstd JSONL（约 `7.7 MB`，解压后 `60 MB`，共 `1,920` 行） | **【新方法全量主结果文件】** 字段结构与 `03_full320_legacy_8methods_run` 100% 对齐，包含全部 `1,280` 篇新方法优化后的网页全文 `optimized_target`、每个条件下 `5` 遍完整回答 `answers[0..4]`、单篇回答指标明细 `objective_evaluations` 及 5 项核心指标均值 `five_metrics_pct`。 |
| `intermediate_per_query_logs_and_service_calls_B2B_160q.tar.zst` | Zstd Tarball（约 `5 MB`） | **【B2B 160 题底层中间 API 调用全记录】** 解压后为 `B2B_1/` .. `B2B_160/`，内含每题独立的 `results.jsonl` 与记录每一次 LLM 完整输入 Prompt、耗时、状态码和原始返回内容的 `service_calls.jsonl`。 |
| `intermediate_per_query_logs_and_service_calls_B2C_160q.tar.zst` | Zstd Tarball（约 `4 MB`） | **【B2C 160 题底层中间 API 调用全记录】** 解压后为 `B2C_1/` .. `B2C_160/`，包含全部 B2C 题目的底层 `service_calls.jsonl`。 |
| `pilot_32q_prompt_development/` | 子文件夹（配有独立 `README.md`） | 扩展至 320 题全量实验之前，在 32 道分层抽样题上进行的快速迭代开发实验结果与中间调用日志。 |
