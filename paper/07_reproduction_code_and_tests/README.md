# `07_reproduction_code_and_tests` — 全套实验执行脚本、确定性评测器与单元测试代码

本目录完整打包了生成 `paper/` 中全部审计数据、实验结果与统计图表的 Python 源代码及 `37` 项自动化单元测试，方便合作者核查每一个算法实现细节（如分句分词、`PAWC` 归一化、词边界正则品牌匹配、Bootstrap 重采样种子等）。

## 子目录说明
- [`scripts/`](./scripts)：全部数据准备、静态质量审计、实验执行器与统计汇总脚本（详见 `scripts/README.md`）。
- [`tests/`](./tests)：覆盖确定性曝光指标、品牌同句联合引用指标、分块无损重构等的单元测试套件（详见 `tests/README.md`）。

## 运行单元测试验证评测器正确性
在仓库任意位置执行（仅依赖 Python 标准库 `unittest`、`numpy`、`nltk`）：
```bash
python3 -m unittest discover -s paper/07_reproduction_code_and_tests/tests
```
（共 `37` 项测试，全部通过 `OK`。）
