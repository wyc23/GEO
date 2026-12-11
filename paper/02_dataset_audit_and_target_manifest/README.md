# `02_dataset_audit_and_target_manifest` — 3,200 篇网页静态质量审计、双靶点清单与中间调用日志

在正式运行全量 GEO 实验前，我们对全部 **`320 题 × 10 条网页 = 3,200 篇网页`** 执行了一次**确定性规则 + DeepSeek (`temperature = 0`) 结构化原句引证校验**的静态质量审计，并为每道题锁定了跨全部实验统一使用的 **目标品牌 (`vendor_target`)**、**A 组靶点（品牌官网 / 商家售卖页）** 与 **B 组靶点（第三方测评 / 社区论坛页）**。

本目录包含该阶段的全部汇总 CSV、正式实验靶点清单 `targets_all_reselected_v1.jsonl`、完整审计 JSONL 以及审计过程中的全部底层 LLM API 原始交互日志。

## 文件清单与阅读指南

| 文件名 | 格式 / 规模 | 具体内容与怎么看 |
|---|---|---|
| `REPORT_CN.md` | Markdown | **审计方法与分级结论报告**：详细说明三级相关性评分（`rel ∈ {0, 1, 2}`）、品牌讨论深度（`sub`）与四级题目质量分层（`Tier 1` ~ `Tier 4`）的定义及分布。 |
| `targets_all_reselected_v1.jsonl` | 未压缩 JSONL（`320` 行） | **【核心实验输入清单】** 全量 320 题正式实验实际使用的冻结靶点配置文件！每行指定该题的 `query_id`、质量层级 `best_tier`、目标品牌 `vendor_target.name`、A 组靶点下标 `targets.A.source_index`（0-based）与 B 组靶点下标 `targets.B.source_index`（0-based）。 |
| `queries_320_audit_summary.csv` | Excel / CSV（`320` 行） | **题目级质量总表**：直接用 Excel / Pandas 打开，查看每道题的 `best_tier`、有效相关网页数、默认靶点与重选后最优 A/B 靶点配对详情。 |
| `sources_3200_audit_detail.csv` | Excel / CSV（`3,200` 行） | **网页级质量明细表**：每一行对应 `320 × 10` 中的单篇网页，包含字符长度、分配类别 vs LLM 核验类别、相关性得分 `query_relevance_score (0/1/2)`、原文证据摘录 `evidence_quote`（经代码逐字存在性校验）及中文判定理由 `reason_cn`。 |
| `summary_stats.json` | JSON | 各质量层级题数汇总（`Tier1_Gold_Both_Rel2`: `96` 题；`Tier2_Good_Both_RelGe1`: `144` 题；两者合计高质量集 `Clean 240` 题；连同 `Tier3/Tier4` 共 `ALL 320` 题）。 |
| `audit_results_320q_3200sources.jsonl.zst` | Zstd JSONL（`320` 行） | 完整的机器可读审计主记录（含 `deterministic_sources` 与 `llm_sources` 全量嵌套结构），解压：`zstd -d audit_results_320q_3200sources.jsonl.zst`。 |
| `run.log` / `status.json` | 纯文本 / JSON | 静态审计运行过程的实时进度时间线日志与完成状态快照（`320/320` 成功，`0` 失败）。 |
| `audit_worker_llm_calls.tar.zst` | Zstd Tarball（18 个线程日志） | **【底层中间日志】** 审计阶段 18 个并发 Worker 发起的每一次底层 LLM API 请求报文与原始 JSON 响应（包括遇到 503 自动重试、引文校验打回重跑的完整过程记录）。解压：`tar --use-compress-program=zstd -xf audit_worker_llm_calls.tar.zst`。 |

## 论文分析常用的三个样本口径筛选方法

在后续实验结果表或 CSV 中，通过 `best_tier` 字段即可一键筛选论文所需的三个标准分析口径：
1. **`ALL_320_ITT`（全库无过滤总集，`N = 320`）**：包含全部 320 题（Intention-to-Treat 最保守全样本口径）；
2. **`CLEAN_240_T1_T2`（双边高质量可用集，`N = 240`）**：筛选 `best_tier` 以 `"Tier1"` 或 `"Tier2"` 开头的题目（A、B 两个靶点网页均与查询相关且具备实质品牌内容）；
3. **`GOLD_96_T1`（双边完美黄金集，`N = 96`）**：筛选 `best_tier == "Tier1_Gold_Both_Rel2"` 的题目（A、B 双靶点相关性均得满分 `2` 分）。
