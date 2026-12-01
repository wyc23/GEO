# `task1027_geo`：320 题商业 GEO 全量实验、原创方法与机制验证总目录

更新时间：2026-12-01（Asia/Shanghai）

本文件夹集中收纳了本轮商业场景 GEO（Generative Engine Optimization）研究项目的**终极自包含报告、全部实验与评测代码、单元测试以及压缩归档的完整原始生成结果**。

---

## 一、 子目录与核心文件导航

```text
task1027_geo/
├── FINAL_REPORT_CN.md      # 🌟 八章自包含终极实验总报告（指标数学公式 + 原创提示词 + 320题全量对比 + 3项机制验证）
├── README.md               # 本目录结构与复现导航说明
├── restore_results.sh      # 一键将 artifacts/*.jsonl.zst 解压还原并校验 SHA-256
├── scripts/                # 本轮全部实验运行器、指标计算核心库与统计分析脚本（28 个 .py）
├── tests/                  # 确定性指标、校准、跑批与统计分析单元测试（6 个测试文件，31 项断言）
└── artifacts/              # 纳入 Git 版本控制的 8 份核心完整原始结果压缩包（.jsonl.zst + SHA256SUMS）
```

> **关联数据与汇总表目录**：
> - 原始输入数据集与分类提示词：[`../task1027/`](../task1027/)（注：本地 API 密钥文件 `llm_service*.md` 已由 `.gitignore` 严格拦截屏蔽）
> - 各实验产出的 Excel `.csv` 四维汇总表与分阶段报告：[`../experiments/task1027/`](../experiments/task1027/)

---

## 二、 常用一键命令（在仓库根目录执行）

1. **一键解压还原全部原始实验数据并校验 SHA-256**：
   ```bash
   ./task1027_geo/restore_results.sh
   ```
2. **运行全部单元测试**：
   ```bash
   python3 -m unittest discover -s task1027_geo/tests
   ```
3. **复现统计分析汇总表**：
   ```bash
   python3 task1027_geo/scripts/analyze_task1027_unified_10methods.py
   python3 task1027_geo/scripts/analyze_task1027_5sources_validation.py
   python3 task1027_geo/scripts/analyze_task1027_answer_len_and_source_trim.py
   ```
