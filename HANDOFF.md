# GEO 项目当前交接与目录结构说明 (`HANDOFF.md`)

更新时间：2026-12-01（Asia/Shanghai）

---

## 一、 核心结论与主入口报告

- **自包含终极实验总报告（含 5 项指标数学公式、原创方法完整英文提示词、320 题全量 10 方法四维对比大表及 3 项受控机制验证实验）**：
  - [`TASK1027_FINAL_REPORT_CN.md`](TASK1027_FINAL_REPORT_CN.md)
- **全量与验证实验 CSV 汇总表**：
  - 320 题 × 10 方法 × 5 指标汇总表：[`experiments/task1027/full320_unified_10methods_analysis_v1/unified_320_10methods_5metrics_summary.csv`](experiments/task1027/full320_unified_10methods_analysis_v1/unified_320_10methods_5metrics_summary.csv)
  - 3,200 篇网页全量质量审计明细表：[`experiments/task1027/full_dataset_audit_v1/sources_3200_audit_detail.csv`](experiments/task1027/full_dataset_audit_v1/sources_3200_audit_detail.csv)
  - 5 条 Source vs 10 条 Source 受控对比表：[`experiments/task1027/validation_5sources_vs_10sources_32q_v1/comparison_5vs10_summary.csv`](experiments/task1027/validation_5sources_vs_10sources_32q_v1/comparison_5vs10_summary.csv)
  - 控制短回答长度 vs 截短低相关干扰 Source 对比表：[`experiments/task1027/validation_answer_len_and_source_trim_16q_v1/comparison_2strategies_summary.csv`](experiments/task1027/validation_answer_len_and_source_trim_16q_v1/comparison_2strategies_summary.csv)

---

## 二、 整理后的仓库目录结构

1. **根目录核心脚本（`task1027` 主实验线与复现入口）**
   - **数据集质检与准备**：`task1027_prepare.py`、`run_task1027_full_dataset_audit.py`
   - **全量 320 题实验运行器**：
     - 原版 8 方法全量评测：`run_task1027_full320_objective.py`
     - 原创 2 方法快速迭代（32 题）与全量评测（320 题）：`run_task1027_fast_iter32.py`、`run_task1027_full320_new_methods.py`
   - **3 项受控机制验证实验运行器**：
     - `5 vs 10` 条 Source 对比：`run_task1027_5sources_validation.py`
     - 短回答约束 & 截短低相关干扰源对比：`run_task1027_answer_len_and_source_trim.py`
   - **确定性指标计算与统计分析**：
     - 指标核心库：`geo_brand_metrics.py`、`evaluate_geo_vendor.py`
     - 统计汇总脚本：`analyze_task1027_full320_objective.py`、`analyze_task1027_unified_10methods.py`、`analyze_task1027_5sources_validation.py`、`analyze_task1027_answer_len_and_source_trim.py`
   - **单元测试**：`test_geo_brand_metrics.py`、`test_evaluate_geo_vendor.py`、`test_task1027*.py`

2. **`artifacts/`（纳入 Git 版本控制的压缩完整原始结果）**
   - [`artifacts/task1027/`](artifacts/task1027/)：存放 `task1027` 全部核心实验的 `.jsonl.zst` 压缩档（共 `32.4 MB`，含全部改写后网页 `optimized_target` 与 5 遍回答全文）及 `SHA256SUMS`。在仓库根目录运行 `./restore_task1027_results.sh` 即可一键解压还原并自动校验哈希。
   - [`artifacts/results/`](artifacts/results/)：2026-09 阶段 Qwen 复现实验的 `.jsonl.zst` 归档（通过 `./restore_archived_results.sh` 还原）。

3. **`experiments/task1027/`（实验分析报告、CSV 表格与本地运行目录）**
   - `full_dataset_audit_v1/`：320 题 / 3,200 篇网页相关性与品牌实质性审计结果与靶点重选清单
   - `full320_8methods_objective_v1/` & `full320_8methods_analysis_v1/`：原版 8 方法全量实验与根因分析报告
   - `full320_our_new_methods_v1/`：2 种原创零造假方法 320 题全量实验
   - `full320_unified_10methods_analysis_v1/`：10 种方法终极合并统计与中文报告
   - `validation_5sources_vs_10sources_32q_v1/`：5 条 vs 10 条 Source 受控对比实验
   - `validation_answer_len_and_source_trim_16q_v1/`：控制短回答长度 vs 截短低相关 Source 受控对比实验
   - `archive_early_pilots/`：早期小样本探索阶段（Phase 1/2 及 32 题初探）归档记录

4. **`archive/2026_09_qwen_prompt_evolution/`（历史阶段归档）**
   - 完整保留了 2026-09 阶段本地 vLLM Qwen 模型复现及 Quotations 提示词 `v1~v23` 演化的全部历史报告（`docs/`，含原 `CURRENT_GEO_EXPERIMENT_REPORT.md`）与脚本（`scripts/`）。

5. **`releases/`（本地离线外发包目录，已在 `.gitignore` 忽略）**
   - 存放本地生成的便携式 `.zip` 汇报压缩包，不上传 GitHub。

---

## 三、 密钥安全保护规则

所有本地模型网关配置文件（`task1027/llm_service*.md`）均已在 `.gitignore` 中使用通配符严格屏蔽，永不纳入 Git 提交。新环境中只需参照代码中的 `ServiceClient` 格式在本地自建 `task1027/llm_service_opencode.md` 即可运行。
