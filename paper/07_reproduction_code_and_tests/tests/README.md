# `tests` — 自动化单元测试套件说明

本目录包含验证评测指标计算、数据预处理、提示词包装与统计逻辑准确性的 `unittest` 测试文件（共 `37` 个测试用例）：

| 测试文件名 | 校验内容 |
|---|---|
| `test_geo_brand_metrics.py` | 验证明确品牌提及率（大小写不敏感 + 严格英文词边界防误判）、同句品牌+靶点引用联合绑定率（含悬空句首 `[1]` 过滤、多标号 `[2][6]` 解析）的边界正确性。 |
| `test_official_geo_qwen_reproduction.py` | 验证原版 GEO 官方曝光指标（`WC`、`PC`、`PAWC`）、零引用安全归零修正及代码块提取解析器 `official_summary_parser` 的一致性。 |
| `test_geo_split_model_experiment.py` | 验证生成式搜索回答 Prompt 拼接（`[1]..[10]` 编号映射）与评测流水线。 |
| `test_task1027_pipeline.py` | 验证 `task1027` 商业数据集 ID 规范化（`geo_bench_like_b2b:1 -> B2B:1`）、靶点校验与配对统计计算。 |
| `test_geo_llm_service.py` | 验证 HTTP 重试状态管理与鲁棒 JSON 解析函数 `parse_json()`。 |

运行命令：
```bash
python3 -m unittest discover -s . -v
```
