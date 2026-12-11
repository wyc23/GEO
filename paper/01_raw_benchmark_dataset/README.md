# `01_raw_benchmark_dataset` — 原始 320 题商业基准数据集（B2B 160 + B2C 160）

本目录完整保存了实验输入的全部原始商业问题、真实检索得到的 10 篇候选网页全文（含 HTML 原始提取文本 `raw_text` 与确定性正文清洗文本 `cleaned_text`）、网页生态类别标注以及自然检索 Top-10 对照池。

> **解压说明**：为满足 GitHub 单文件大小限制，4 个原始 `.jsonl` 文件使用 `zstd -19` 无损压缩保存（`.jsonl.zst`）。在 `paper/` 根目录运行 `bash unpack_all_zst.sh`（或在本目录运行 `zstd -d *.zst`）即可秒级还原；也可以在 Python 中用 `zstandard` 流式直接读取。

## 文件清单与内容详解

| 文件名 | 规模 | 具体内容与怎么看 |
|---|---|---|
| `geo_bench_like_b2b.jsonl.zst` | `160` 行（解压后 `71 MB`） | **B2B 企业采购赛道主数据集**（`query_id` 形如 `geo_bench_like_b2b:1` .. `160`，实验代码中规范化为 `B2B:1` .. `B2B:160`）。每行包含 `1` 道商业查询及其 `10` 条候选网页 `sources[0..9]`。 |
| `geo_bench_like_b2c.jsonl.zst` | `160` 行（解压后 `38 MB`） | **B2C 消费决策赛道主数据集**（`query_id` 形如 `geo_bench_like_b2c:1` .. `160`，规范化为 `B2C:1` .. `B2C:160`）。与 B2B 合计构成全量 **`320` 道商业题 × `10` 篇网页 = `3,200` 篇网页**。 |
| `natural_top10_b2b.jsonl.zst` | `160` 行（解压后 `34 MB`） | B2B 160 道题在搜索引擎中的原始自然 Top-10 网页快照（用于核验候选源在自然检索结果中的出现情况 `occured_natural`）。 |
| `natural_top10_b2c.jsonl.zst` | `160` 行（解压后 `32 MB`） | B2C 160 道题在搜索引擎中的原始自然 Top-10 网页快照。 |
| `classified_in_natural_summary.csv` | `321` 行（可直接用 Excel 打开） | 每道题的候选网页在自然 Top-10 中的覆盖分布与网页类别汇总统计表。 |
| `task1027_dataset_spec.md` | Markdown | 原始数据集构建说明与任务背景文档。 |
| `webpage_category_classifier_prompt.md` | Markdown | 构建数据集时对网页生态类型（官网产品页 / 商家售卖页 / 第三方测评 / 社区论坛帖等）进行分类的原始提示词规范。 |

## `geo_bench_like_{b2b,b2c}.jsonl` 核心字段字典

每行是一个 JSON 对象，核心字段如下：
- `query_id` (`str`)：原始 ID（如 `"geo_bench_like_b2b:3"`，对应实验结果表中的 `"B2B:3"`）。
- `query` (`str`)：英文商业用户提问原文。
- `segment` (`str`)：`"B2B"` 或 `"B2C"`。
- `product` (`str`)：所属产品品类（如 `"Smart Office Desk"`, `"Enterprise VPN"`, `"Espresso Machine"` 等）。
- `journey_stage` (`str`)：用户购买旅程阶段（`"Awareness"`, `"Consideration"`, `"Purchase"`, `"Post-Purchase"` 四阶段均匀分布）。
- `user_intent` / `decision_complexity` / `technical_level` (`str`)：查询意图、决策复杂度与技术深度标签。
- `sources` (`list[dict]`，长度恒为 `10`)：按 `0..9` 排列的 10 篇候选检索网页（在生成回答 Prompt 中编号为 `[1]..[10]`）：
  - `url` (`str`)、`title` (`str`)：网页真实 URL 与标题；
  - `cleaned_text` (`str`)：**实验实际送入优化器与回答模型的网页正文**；
  - `raw_text` (`str`)：清洗前的原始抓取文本；
  - `category` (`str`)：网页生态类别（如 `official_product_page`, `merchant_listing`, `third_party_review`, `social_forum_post` 等）；
  - `brand_names` (`list[str]`)：页面涉及的品牌标注；
  - `occured_natural` (`bool`)：是否直接来自自然检索 Top-10。
- `retrieval_summary` (`dict`)：检索策略、候选池轮次与质量修复元数据。
