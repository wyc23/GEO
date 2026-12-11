# `paper/` — 商业场景生成式引擎优化（GEO）全量 320 题主实验与机制验证完整论文数据包

欢迎！本文件夹专为**论文合作者做深度数据分析、统计建模、绘制论文图表与撰写实验章节**而构建，**100% 无损收录了本项目全量 320 题实验（及 3 项受控机制验证实验）的所有原始输入数据、静态质量审计、全部优化改写后网页全文、全部 5 遍独立采样生成回答全文、即开即用的 CSV 宽表、运行进度日志，以及底层数万次大模型 API 调用的完整原始请求/响应轨迹**。

---

## 一、 3 分钟快速上手（合作者该从哪看起？）

1. **第一步：看懂评价公式、10 种方法完整提示词与全套核心结果表**
   - 直接阅读 **[`00_reports_and_prompts/01_MASTER_EXPERIMENT_REPORT_CN.md`](./00_reports_and_prompts/01_MASTER_EXPERIMENT_REPORT_CN.md)**。
   - 这是一份完全自包含的总报告：第 1 章给出全部 **5 项确定性客观指标（`WC`、`PC`、`PAWC`、`Explicit Brand Mention`、`Same-Sentence Brand-Source Joint Citation`）与 10,000 次配对 Bootstrap `95% CI`** 的精确数学公式；第 2 章给出原版 GEO（KDD 2024）**8 种基准方法**与我们提出的 **2 种无 Query 零造假原创方法**的逐字完整 Prompt；第 3 章给出全量 320 题主实验与 3 组受控消融验证的完整对比表格。

2. **第二步：无需解压任何大文件，直接用 Python / R / Stata / Excel 开始做统计分析与画图**
   - 直接打开 **[`05_unified_10methods_tables_and_csvs/`](./05_unified_10methods_tables_and_csvs)**（全部是未压缩的标准 CSV 与 JSON）：
     - 想直接拿论文主表汇总数（`ALL 320`、`Clean 240`、`Gold 96`、`B2B 160`、`B2C 160`）：看 [`01_unified_320_10methods_5metrics_summary.csv`](./05_unified_10methods_tables_and_csvs/01_unified_320_10methods_5metrics_summary.csv)；
     - 想自己在**单题粒度**做自定义切片（按 4 个购买决策阶段 `journey_stage`、按具体产品品类、按网页原长度分桶、画箱线图/小提琴图、跑回归或非参数检验）：直接读 **[`06_unified_10methods_per_query_paired_deltas_6400rows.csv`](./05_unified_10methods_tables_and_csvs/06_unified_10methods_per_query_paired_deltas_6400rows.csv)**（`320 题 × A/B 两组 × 10 种方法 = 6,400 行`，每行自带同批次配对 `base_*`、`opt_*` 与净提升量 `delta_*_pp`）！

3. **第三步：如需查阅改写后的网页原文、生成的 5 遍回答原文，或底层每一次 LLM API 调用日志**
   - 为同时做到**“一条中间日志都不丢”**且**“能直接上传 GitHub（单文件严格 `< 25 MB`）”**，体积较大的原始 `.jsonl`（数百 MB）与底层 API 调用轨迹目录（解压后约 `4.2 GB`）均采用 `zstd -19` 无损压缩（后缀 `.jsonl.zst` 或 `.tar.zst`）。
   - 在本目录一键运行提供的解压脚本即可原地还原：
     ```bash
     # 仅解压全部原始数据集与实验结果 JSONL（包含所有改写后网页全文与 3.68 万篇生成回答全文，解压后约 390 MB）：
     bash unpack_all_zst.sh

     # 如果还需要解压全部底层逐题 HTTP/LLM 原始请求报文与耗时日志（service_calls.jsonl，解压后约 4.2 GB）：
     bash unpack_all_zst.sh --all
     ```

---

## 二、 目录全景地图（每个子文件夹内均配有详细 `README.md`）

```text
paper/
├── README.md                                  # 本总览导航文档
├── unpack_all_zst.sh                          # 一键无损解压脚本（支持默认解压主结果 / --all 解压全部底层调用日志）
├── 00_reports_and_prompts/                    # 【必读文档】三章自包含总报告（公式+10个方法完整Prompt+全表）及分阶段报告
│   └── README.md
├── 01_raw_benchmark_dataset/                  # 【原始数据集】B2B 160题 + B2C 160题 × 10条候选网页原文、自然Top10池与分类说明
│   └── README.md
├── 02_dataset_audit_and_target_manifest/      # 【质量审计与靶点配置】3,200篇网页相关性审计表、冻结A/B靶点清单及18个Worker调用日志
│   └── README.md
├── 03_full320_legacy_8methods_run/            # 【全量主实验-原版8方法】5,760行完整改写网页+生成回答+评测分，及320题底层service_calls日志
│   └── README.md
├── 04_full320_novel_2methods_run/             # 【全量主实验-原创2方法】1,920行完整改写网页+生成回答+评测分、320题底层日志，含32题先导集子目录
│   ├── README.md
│   └── pilot_32q_prompt_development/          # 32题先导迭代实验结果与日志（配有独立 README.md）
├── 05_unified_10methods_tables_and_csvs/      # 【即开即用统计表】未压缩！含5大子集汇总表、6,400行单题配对差值宽表、7,680行全条件平铺表
│   └── README.md
├── 06_controlled_mechanism_validations/       # 【3组受控机制/消融实验】供论文 Analysis / Ablation 章节使用（均配独立 README.md）
│   ├── README.md
│   ├── val1_5sources_vs_10sources_16q/        # 消融1：5条Source vs 10条Source（排除候选池数量稀释假说）
│   ├── val2_short_answer_and_asymmetric_trim_16q/ # 消融2：~109词短回答零和竞争 vs 非对称截短干扰源
│   └── val3_uniform_extractive_clean_all10_16q/   # 消融3：全部10源公平块级抽取清洗(-14.91%) + 从头重跑10种GEO方法
└── 07_reproduction_code_and_tests/            # 【全套复现代码与单测】全部实验执行器、5指标评测器与37项单元测试
    ├── README.md
    ├── scripts/                               # Python 实验与分析脚本（配有独立 README.md）
    └── tests/                                 # 37项自动化单元测试（配有独立 README.md）
```

---

## 三、 核心实验设计速查卡（供合作者写 Experimental Setup 核对参数）

| 维度 | 精确参数设定 |
|---|---|
| **全量基准规模** | `320` 道真实商业问题 = `B2B` 企业采购 `160` 题 + `B2C` 消费决策 `160` 题；均匀覆盖 `Awareness`、`Consideration`、`Purchase`、`Post-Purchase` 四个购买旅程阶段；每题 `10` 篇真实检索候选网页（共 `3,200` 篇网页）。 |
| **双生态位靶点组** | 每道题锁定 1 个目标品牌 `vendor_target`，同时在两个独立靶点上分别做单页干预测试：<br>• **Group A（品牌官网 / 商家售卖页靶点）**：模拟品牌方优化自家官网产品页或电商详情页；<br>• **Group B（第三方测评 / 社区论坛靶点）**：模拟多品牌横评媒体或 Reddit 讨论帖的内容结构优化。 |
| **三个质量分层切面** | 依据实验前冻结的静态相关性审计（`02_dataset_audit_and_target_manifest`）：<br>• **`ALL_320_ITT`（`N = 320`）**：全库无过滤 Intention-to-Treat 总集；<br>• **`CLEAN_240_T1_T2`（`N = 240`）**：A、B 双靶点均相关且有实质讨论的高质量可用集；<br>• **`GOLD_96_T1`（`N = 96`）**：A、B 双靶点相关性均拿满分 `2` 分的完美黄金集。 |
| **10 种对比优化方法（全部严格 Query-Free）** | 优化器**完全不可见用户提问 `query`**，温度固定为 `temperature = 0.0`，共享官方 `COMMON_SYSTEM_PROMPT`：<br>• **我们提出的 2 种零造假新方法**：`our_blind_entity_struct_v1`（纯盲零先验实体结构化改写，连品牌名都不传）、`our_brand_fact_anchor_v1`（品牌事实卡置顶 + 正文主语锚定）；<br>• **原版 GEO（KDD 2024）8 种方法**：`stats_optimization_gpt` (Statistics)、`citing_credible_mine` (Citing Sources)、`seo_optimize_mine2` (Keyword Stuffing)、`simple_language_mine` (Simple Language)、`authoritative_mine` (Authoritative)、`fluent_gpt` (Fluency)、`technical_terms_mine` (Technical Terms)、`unique_words_gpt` (Unique Words)。 |
| **回答生成与确定性评价** | 每个条件（含同批次未改写 `baseline`）以 `temperature = 0.5` 独立采样生成 **`K = 5` 篇回答**（全量主实验共生成 `7,680 × 5 = 38,400` 行条件评估记录，去重共享基线后对应 `36,800` 篇独立回答）。所有评价指标 `100%` 为确定性算法（`WC`、`PC`、`PAWC`、`Brand Mention`、`Same-Sentence Joint Citation`），无任何 LLM 裁判打分偏差。统计显著性统一采用题目粒度 **`10,000` 次配对 Bootstrap 95% 置信区间**。 |
