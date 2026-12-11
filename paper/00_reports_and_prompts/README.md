# `00_reports_and_prompts` — 实验总报告、评测公式与全提示词文档目录

本目录集中存放了项目的自包含技术报告、全部 5 项评价指标的数学公式定义、全部 10 种 GEO 优化方法的逐字原始提示词（Exact Prompts）以及分阶段分析报告。**建议合作者分析数据前优先阅读 `01_MASTER_EXPERIMENT_REPORT_CN.md`。**

## 文件逐一说明与阅读指南

| 文件名 | 内容说明 | 怎么看 / 适合什么用途 |
|---|---|---|
| `01_MASTER_EXPERIMENT_REPORT_CN.md` | **【首选必读】三章自包含实验总报告** | 严格按论文写作逻辑分为三章：<br>• **Section 1**：语言引擎回答提示词、5 项客观指标（`WC`、`PC`、`PAWC`、`Explicit Brand Mention`、`Same-Sentence Brand-Source Joint Citation`）及 10,000 次配对 Bootstrap `95% CI` 的完整数学公式；<br>• **Section 2**：共享 `COMMON_SYSTEM_PROMPT`、原版 GEO（KDD 2024）全部 **8 种基准方法的逐字 User Prompt**、我们提出的 **2 种无 Query 零造假原创方法的完整 User Prompt** 及 `6,400` 次改写的合规审计表；<br>• **Section 3**：320 题全量主实验（含 `ALL 320`、`Clean 240`、`Gold 96`、`B2B 160` vs `B2C 160`）与全部 3 项受控机制验证实验的完整四维数据总表。 |
| `02_FULL_TECHNICAL_REPORT_CN.md` | 全流程技术主报告 | 在主实验与受控验证基础上，额外保留了核心机制对比解读与各原始结果文件的索引。 |
| `03_UNIFIED_320_10METHODS_REPORT_CN.md` | 320 题全量 10 方法合并专项报告 | 聚焦 `N=320` 全量实验中 10 种方法（2 新 + 8 旧）在各个子集和购买决策阶段（Awareness / Consideration / Purchase / Post-Purchase）的详细对比。 |
| `04_LEGACY_8METHODS_320_REPORT_CN.md` | 原版 8 方法在 320 题商业基准上的复现与失效分析报告 | 深入剖析原版 KDD 2024 的 8 种方法在真实长商业网页（10 Sources）上的表现、造假比例（`Statistics` 95.2% 页面虚构百分比）、拒答/前缀污染现象及连带品牌影响审计。 |
| `05_DATASET_QUALITY_AUDIT_REPORT_CN.md` | 320 题 × 10 源（3,200 篇网页）静态质量审计与靶点重选报告 | 解释为什么需要把数据划分为 `Tier 1 (Gold 96)`、`Tier 1+2 (Clean 240)` 与 `ALL 320 (ITT)`，以及双靶点（A 组官网/售卖页 vs B 组第三方测评/论坛页）的重选规则。 |
| `06_PILOT_32Q_PROMPT_DESIGN_REPORT_CN.md` | 32 题快速迭代集上的新方法设计演化报告 | 记录 `our_blind_entity_struct_v1` 与 `our_brand_fact_anchor_v1` 在扩展到全量 320 题之前的 32 题先导验证过程（可作为论文 Method Design / Pilot Motivation 参考）。 |
