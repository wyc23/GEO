# `05_unified_10methods_tables_and_csvs` — 开箱即用的全量统计汇总表与题目级配对宽表（供 R / Python / Stata / Excel 直接绘图建模）

为了让合作者**无需先解压解析几百 MB 的原始 JSONL 就能立刻开始画论文图表、做回归/方差分析、算子集显著性检验**，本目录提供全部 **未压缩、可直接用 Excel / Pandas / R 打开** 的宏观汇总表与题目级细粒度明细宽表（UTF-8 with BOM 编码，Excel 打开中文零乱码）。

## 文件清单与推荐使用场景

| 文件名 | 行数 / 粒度 | 具体内容与适用分析场景 |
|---|---|---|
| `01_unified_320_10methods_5metrics_summary.csv` | `100` 行汇总表（`5` 大子集 × `A/B` 两组 × `10` 种方法） | **【论文主表直接数据源】** 涵盖 `ALL_320_ITT (N=320)`、`CLEAN_240_T1_T2 (N=240)`、`GOLD_96_T1 (N=96)`、`B2B_160 (N=160)`、`B2C_160 (N=160)` 五大样本切面上全部 10 种方法（2 新 + 8 旧）在 5 项核心指标上的 `baseline_mean`、`method_mean`、`delta_pp`、`ci95_low`、`ci95_high`、`rel_pct` 与 `sig_95`。 |
| `02_unified_10methods_summary.json` | JSON | 与 `01_*.csv` 对应的结构化 JSON，并额外附带 `new_methods_execution_audit`（拒答率、前缀污染率、新增未核实百分比审计、网页内品牌词频次增幅统计）。 |
| `06_unified_10methods_per_query_paired_deltas_6400rows.csv` | **`6,400` 行题目级配对差值表**（`320` 题 × `2` 组 × `10` 方法） | **【强烈推荐：合作者自定义统计建模/画箱线图/小提琴图/分阶段分析首选表！】**<br>每一行代表 **1 道题 × 1 个靶点组（A 或 B）× 1 种优化方法**，直接给出了：<br>• 题目全部元数据：`query_id`, `segment` (`B2B`/`B2C`), `product`, `journey_stage`（购买四阶段）, `best_tier`, `is_clean_240` (`True`/`False`), `is_gold_96` (`True`/`False`), `vendor_brand`, `target_category`；<br>• 优化器行为特征：`original_target_chars`, `optimized_target_chars`, `optimizer_refusal`, `optimizer_noop`；<br>• 全部 5 项指标的**同批次配对基线分 `base_*`、优化后分 `opt_*` 与净提升百分点 `delta_*_pp`**！<br>合作者用这一个 CSV 就能在几行代码内按任意维度（如按 4 个 `journey_stage`、按产品品类、按网页原长度分桶、做 Wilcoxon 符号秩检验或混合效应回归）自由切片分析！ |
| `07_all_7680_condition_rows_flat_metrics.csv` | **`7,680` 行全条件平铺指标表** | 包含 `03` 目录全部 `5,760` 行（原版 8 方法 + baseline）与 `04` 目录全部 `1,920` 行（新方法 2 种 + baseline）的平铺特征与全部 5 项核心指标 + 4 项辅助指标（`aux_target_cited_pct`, `aux_brand_pawc_proxy_pct`, `aux_ext_alias_*`）及 5 遍回答平均词数 `mean_answer_words_5completions`。 |
| `03_legacy_8methods_detailed_subsets_summary.csv` | 汇总 CSV | 原版 8 种老方法在更多细分诊断子集上的专项汇总表。 |
| `04_legacy_8methods_detailed_summary.json` | JSON | 原版 8 种老方法的专项诊断 JSON（含连带竞品品牌提及变化审计）。 |
| `05_legacy_8methods_per_query_paired_deltas_5120rows.csv` | `5,120` 行 CSV | 原版 8 种老方法单独导出的题目级配对差值表（已被 `06_*_6400rows.csv` 超集完整覆盖）。 |

## 重要方法学提示（配对基线说明）
由于原版 8 方法（`cohort == "legacy_8methods"`）与新提出的 2 种方法（`cohort == "novel_2methods"`）是在不同批次运行的全量 320 题实验，**每个批次都各自独立运行了完全不改写任何网页的同批次无优化 `baseline`**。计算任何方法的提升量 `delta_*_pp`、相对涨幅与显著性检验时，请始终与该方法各自批次的配对 `base_*` 进行配对比较（`06_*_6400rows.csv` 中每一行的 `base_*` 与 `delta_*_pp` 已经严格按同批次配对对齐完毕，可直接使用）。
