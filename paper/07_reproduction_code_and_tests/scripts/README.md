# `scripts` — 实验执行与统计分析核心 Python 脚本说明

本目录包含本次研究全部阶段的 Python 代码（不含任何 API Key 或本地密钥配置）。合作者在撰写论文的方法与实验设置章节时，可重点查阅下表标注为 **【核心】** 的脚本：

## 核心脚本导览表

| 脚本文件名 | 对应实验阶段 | 具体职责说明 |
|---|---|---|
| `geo_brand_metrics.py` | **【核心】评价指标实现** | 实现商业品牌归因确定性指标：完整词边界品牌正则匹配（`Explicit Brand Mention`）、排除悬空句首标号的**品牌+靶点网页同句联合引用率（`Same-Sentence Brand-Source Joint Citation`）**及辅助品牌加权代理指标。 |
| `run_task1027_full320_objective.py` | **【核心】全量原版 8 方法主实验 & 5 指标统一评测函数** | 1. 加载原版 GEO 官方仓库（commit `c9e985f`）的 `geo_functions.py`、`utils.py` 与 `query_prompt`；<br>2. 定义全项目通用的确定性 5 指标计算入口 `evaluate_objective_metrics()` 及无歧义品牌别名表 `SAFE_UNAMBIGUOUS_ALIASES`；<br>3. 执行 `03_full320_legacy_8methods_run` 的全量 320 题实验。 |
| `run_task1027_fast_iter32.py` | **【核心】2 种原创方法 Prompt 定义 & 32 题先导实验** | 定义我们提出的 **`OUR_BLIND_ENTITY_STRUCT_PROMPT`（新方法 A）** 与 **`OUR_BRAND_FACT_ANCHOR_PROMPT`（新方法 B）**、代码块干净提取函数 `clean_fenced_extract()`、线程安全客户端 `QoderClient` 及 `paired_bootstrap_ci()`（10,000 次配对 Bootstrap 置信区间）。 |
| `run_task1027_full320_new_methods.py` | **【核心】全量 320 题新方法主实验** | 在全部 `320` 道商业题 × A/B 双靶点组上运行 `baseline`、`our_blind_entity_struct_v1` 与 `our_brand_fact_anchor_v1`，产出 `04_full320_novel_2methods_run`。 |
| `analyze_task1027_unified_10methods.py` | **【核心】全量 10 方法合并统计与合规审计** | 将 `03`（原版 8 方法）与 `04`（原创 2 方法）在 5 大子集切面上统一计算四维统计量与 Bootstrap 95% CI，并对 `6,400` 次改写执行拒答率、前缀污染率、新增未核实 `%` 统计数及品牌词频审计，产出 `05_unified_10methods_tables_and_csvs`。 |
| `run_task1027_full_dataset_audit.py` | 数据集静态审计 | 对 `320 × 10 = 3,200` 篇网页做相关性与品牌讨论深度审计并重选最优 A/B 双靶点，产出 `02_dataset_audit_and_target_manifest`。 |
| `analyze_task1027_full320_objective.py` | 原版 8 方法专项统计 | 针对原版 8 种老方法生成题目级配对差值表与诊断分析。 |
| `run_task1027_5sources_validation.py`<br>`analyze_task1027_5sources_validation.py` | 受控验证实验一 | 定义 16 道分层代表题 `REPRESENTATIVE_16_QIDS`，执行并统计 `5 Sources vs 10 Sources` 受控对比实验（`06/.../val1_*`）。 |
| `run_task1027_answer_len_and_source_trim.py`<br>`analyze_task1027_answer_len_and_source_trim.py` | 受控验证实验二 | 执行并统计 `short_answer_120w`（`~109` 词短回答控制）与 `trim_lowrel_sources`（非对称截短低相关源）实验（`06/.../val2_*`）。 |
| `run_task1027_extractive_clean_experiment.py`<br>`analyze_task1027_extractive_clean_experiment.py` | 受控验证实验三 | 实现无损连续分块 `segment_into_lossless_blocks()`、双上限程序化校验重构 `validate_and_reconstruct()`，对全部 160 条网页公平抽取清洗并从头重跑全部 10 种 GEO 方法（`06/.../val3_*`）。 |
| 其余辅助脚本（`geo_llm_service.py`, `task1027_prepare.py`, `run_official_geo_qwen_reproduction.py`, `watch_and_failover_to_opencode.py` 等） | 基础设施与早期准备 | 提供 JSON 解析、服务配置抽象（密钥文件仅从本地忽略路径读取）、官方 GEO 模块加载器及长任务守护支持。 |
