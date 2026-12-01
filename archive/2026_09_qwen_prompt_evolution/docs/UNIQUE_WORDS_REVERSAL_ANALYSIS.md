# Unique Words 反向结果专项分析

**Status: FINAL**

## 结论

`Unique Words` 在当前完整官方测试集上的反向结果是真实的模型行为差异，
不是大量拒答、no-op、prompt 路由错误、metric 汇总错误或普遍截断造成的。
当前最有证据支持的根因是：原 prompt 对输出边界约束不足，Qwen3.8U 经常把
GEO 策略说明、`Revised Source` 标记和词汇选择解释一起写回 source，并进行
激进的稀有词替换。Qwen3.6 回答模型因此降低了该 source 的引用概率和已引用时
的曝光份额。

- 完整 1000 条 `simple_wordpos`: `19.777` → `18.084`，`-8.6%` [-10.9%, -6.3%]；
- 目标 source 被官方 metric 计分的回答比例：`78.80%` → `75.82%`；
- 已计分回答中的条件曝光份额：`0.25098` → `0.23852`；
- `656/1000` 条加入了明显的优化过程元文本；该子集为 `-12.9%`，无这类标记的 `344` 条为 `-1.4%`；
- 解析异常只有 `9/1000` 条；排除后仍为 `-8.0%`，因此解析 bug 会放大负效应，但不是主因。

## 1. 实验与论文条件

| 项目 | 论文 | 当前完整实验 |
|---|---|---|
| 数据 | GEO-Bench complete test split | 同一官方 test split，1000 条 |
| 优化模型 | GPT-3.5 Turbo | `qwen3.8-27b-unsensored` |
| 回答模型 | GPT-3.5 Turbo | `qwen3.6-27b` |
| Answer temperature | `0.7` | `0.5` |
| 重复 | 论文称 5 responses 且报告 5 random seeds | 每条件 5 responses，单次 campaign |
| Prompt / parser | 官方实现 | 固定官方 commit 的 prompt / parser |

论文正文表的 Overall 是 `19.3 → 20.5`，即 `+6.2%`；附录五随机种子表是 `19.8 → 20.7`，即 `+4.5%`。两个论文数字不完全相同，但都为正。论文同时明确说明全部实验使用 GPT-3.5 Turbo。
当前实验因此验证的是“官方 prompt 迁移到 Qwen 后是否仍有效”，不是模型完全 matched 的复现。

论文原文：[GEO: Generative Engine Optimization](https://arxiv.org/html/2311.09735)；公开实现：[GEO-optim/GEO](https://github.com/GEO-optim/GEO)。

## 2. 完整性审计

输入文件：`original_prompt_qwen38u_official1000.jsonl`，SHA-256 `6667abb0badfc3178ba88885a1c7f4834f438d5ff828ab3e399d8355f6bdf1d7`。

| 检查 | 数量 | 判断 |
|---|---:|---|
| 成功且配置匹配 | 1000/1000 | 通过 |
| 实际 prompt 与保存的官方 prompt 不同 | 0 | 通过 |
| 实际 prompt 与固定 commit 模板重建结果不同 | 0 | 通过 |
| optimizer system prompt 与固定 commit 不同 | 0 | 通过 |
| target source 未进入 optimizer prompt | 0 | 通过 |
| optimizer refusal | 0 | 通过 |
| optimizer no-op | 1 | 仅 1 条 |
| optimizer failure 标记 | 1 | 仅 1 条 |
| optimizer `finish_reason=length` | 3 | 3 次 attempt |
| answer `finish_reason=length` | 1 | 1 次 attempt |
| raw response 被官方 fenced parser 改写 | 9 | 局部问题 |
| 保存的 target score 与 per-completion 数组均值不一致 | 0 | 通过 |

这排除了三种原先担心的解释：方法没有真正执行、保存的是错误 prompt、以及最终汇总读取了错误 source index。

## 3. 三个客观指标

| Metric | Baseline | Unique Words | 相对变化 | 95% query bootstrap |
|---|---:|---:|---:|---:|
| `simple_wordpos` | 19.777 | 18.084 | -8.6% | [-10.9%, -6.3%] |
| `simple_word` | 19.884 | 18.386 | -7.5% | [-9.9%, -5.2%] |
| `simple_pos` | 19.735 | 18.075 | -8.4% | [-10.7%, -6.1%] |

三个独立客观 metric 方向一致，且区间均不跨 0。它不是 `simple_wordpos` 单个公式的偶然异常。

## 4. 曝光损失分解

`simple_wordpos` 的 answer-level 均值可精确写成：
`被计分概率 × 被计分后的平均 target share`。

| 条件 | 被官方 metric 计分 | 已计分时平均 share | 总平均 share | 字面 target citation |
|---|---:|---:|---:|---:|
| Baseline | 78.80% | 0.25098 | 0.19777 | 76.82% |
| Unique Words | 75.82% | 0.23852 | 0.18084 | 74.02% |

按恒等分解，引用/计分 incidence 下降贡献总损失的 `44.2%`，已引用时 share 下降贡献 `55.8%`。因此问题同时发生在“是否采用该 source”和“采用后给它多少回答篇幅/位置权重”两个阶段。

## 5. Optimizer 输出行为

| 特征 | 结果 |
|---|---:|
| 加入优化过程元文本 | 656/1000 |
| 输出 / 原 source 词数比，中位数 | 1.020× |
| 输出 / 原 source 词数比，P90 | 3.478× |
| 输出 / 原 source 词数比，均值 | 2.011× |
| 原 source 内容词 vocabulary 保留率，均值 | 67.4% |
| 原 source 中 query 内容词保留率，均值 | 86.8% |
| query 内容词覆盖变化，均值 | -6.6 pp |
| query 覆盖下降的 query | 290/1000 |
| 长词（>=10 字符）占比变化，均值 | +5.5 pp |

元文本包括 `Revised Source`、`Generative Engine Optimization`、`Language Engine`、`Vocabulary Choices` 等原 source 中不存在的优化过程说明。它们是 optimizer 对任务的解释，不应成为提供给 answer model 的网页正文。

### 5.1 分组结果

| 分组 | N | Baseline | Unique | 相对变化及 95% CI | 绝对变化 |
|---|---:|---:|---:|---:|---:|
| 加入元文本 | 656 | 18.670 | 16.254 | -12.9% [-15.7%, -10.1%] | -0.02416 |
| 未加入元文本 | 344 | 21.889 | 21.576 | -1.4% [-5.3%, +2.4%] | -0.00313 |
| query 词覆盖下降 | 290 | 20.805 | 18.409 | -11.5% [-16.1%, -7.1%] | -0.02396 |
| query 词覆盖不降 | 710 | 19.358 | 17.952 | -7.3% [-9.9%, -4.6%] | -0.01406 |
| 排除 parser 异常 | 991 | 19.724 | 18.142 | -8.0% [-10.2%, -5.8%] | -0.01582 |

加入元文本的 `656` 条贡献了观测到的 query-level 绝对损失总和的 `93.6%`；parser 异常 9 条贡献 `7.4%`。两组有交叠，比例不可相加。这是分组关联和损失归属，不是随机化后的因果估计；不过它与具体输出内容、refined prompt 的方向反转共同构成了较强的机制证据。

## 6. Parser 异常是否是主因

9 条 raw/parsed 不同，其中代码类 source 的反引号触发官方 `get_summary()` 启发式，会把完整回答误截为最后一个 fenced block。例如 line 602 从完整优化回答变成 `Result: ``` `，line 690 只剩排序样例输出。该 9 条自身效果为 `-54.0%`。

但排除全部 9 条后，991 条仍是 `-8.0%` [-10.2%, -5.9%]。因此应修 parser，但修完最多只能消除一小部分反向结果。

## 7. 同一批前 50 条的模型 / prompt 对照

| 条件 | N | Baseline | Unique | 相对变化 | 加入元文本 | No-op |
|---|---:|---:|---:|---:|---:|---:|
| Original prompt + Qwen3.8U optimizer | 50 | 17.751 | 15.079 | -15.0% | 36 | 0 |
| Original prompt + Qwen3.6 optimizer | 50 | 17.520 | 17.154 | -2.1% | 24 | 0 |
| Refined prompt + Qwen3.6 optimizer | 50 | 16.896 | 18.550 | +9.8% | 0 | 1 |

三组 answer 都是独立采样，所以不能把逐行差值当成完全配对的模型因果效应。但它们给出两个重要边界：同一原 prompt 换成 Qwen3.6 optimizer 仍为负；保持 Qwen3.6 answer model，refined prompt 去掉元文本并约束自然改写后转为正。这说明 Qwen answer model 能检测到正向处理，主要矛盾位于原 prompt 与 optimizer 输出行为的交互，而不是客观 metric 无法产生正值。

## 8. 具体案例

### Line 881: `gbtc stock price`

- Target source number: `[2]`；`simple_wordpos` `0.47554 → 0.03781`；
- 原 source：|Last 5 Days|OPEN|HIGH|LOW|CLOSE|VOLUME| |---|---|---|---|---|---| |10/23/23|24.28|24.73|23.92|24.71|7.60 M| |10/20/23|23.00|23.83|22.96|23.64|6.24 M| |10/19/23|22.21|22.96|22.01|22.45|3.99 M| |10/18/23|22.26|22.58|21.92|22.21|3.04 M| |10/17/23|21.85|22.49|21.72|22.16|2.77 M|
- 优化后：To revise this financial data source for **Generative Engine Optimization (GEO)**, we must move beyond simple keyword stuffing. In the context of Language Engines (LEs), the goal is to provide **high-signal, semantically rich context** that allows the LLM to confidently extract and synthesize the...

### Line 5: `when is an articulated lorry most likely to jackknife`

- Target source number: `[5]`；`simple_wordpos` `0.30863 → 0.03079`；
- 原 source：Large combination vehicles take longer to stop when they are empty than when they are fully loaded. When lightly loaded, the very stiff suspension springs and strong brakes give poor traction and make it very easy to lock up the wheels. Your trailer can swing out and strike other vehicles. Your t...
- 优化后：Here is the revised source, incorporating rare and unique vocabulary to enhance precision and stylistic depth while preserving the original technical meaning: **Revised Source:** "Massive articulated haulers exhibit a paradoxical deceleration latency when unladen, requiring a longer stopping dist...

### Line 602: `While using ```new_list = my_list```, any modifications to ```new_list``` changes ```my_list``` e...`

- Target source number: `[1]`；`simple_wordpos` `0.73927 → 0.00000`；
- 原 source：Whereas one approach is to implement theICloneable interface (described here, so I won't regurgitate), here's a nice deep clone object copier I found on The Code Project a while ago and incorporated it into our code. As mentioned elsewhere, it requires your objects to be serializable. ```csharp u...
- 优化后：Result: ```

Line 881 的原 source 是紧凑 GBTC 五日价格表，优化输出膨胀到约 8 倍并加入大量 GEO 说明；回答随后改用竞争 source `[3][5]`。Line 5 同样把四句道路安全信息扩成约 9 倍、附带词汇解释。Line 602 则是明确的 fenced parser bug。完整 prompt、raw response、source、五个 baseline / treatment answers 和逐 completion scores 均保存在 `unique_words_reversal_cases.jsonl`。

## 9. 根因判断

1. **证据最强的主因：模型迁移后的 optimizer 输出不满足实验处理语义。** 原 prompt 只要求加入“unique and rare words”，没有 `output only`、长度边界或禁止策略说明。Qwen3.8U 在 65.6% 的 source 中写入过程元文本，并常把短而直接的证据改成冗长、晦涩的说明。
2. **已确认的近端机制：目标 source 的采用率和采用后的份额同时下降。** 两者分别贡献约 44% 和 56% 的损失。
3. **次要实现 bug：官方 fenced parser 不适合含代码的现代模型输出。** 它显著破坏 9 条，但排除后仍为 -8.0%，不能解释整体反转。
4. **不是 matched reproduction。** 论文的 optimizer 和 answer 均为 GPT-3.5 Turbo，并报告多个随机种子；当前是 Qwen3.8U + Qwen3.6。原方法本来就是对特定黑盒 GE 的经验干预，不保证跨模型保持符号。
5. **温度不是主要解释。** 论文写 0.7、公开代码默认 0.5，但仓库已有 25 条阳性对照在两个温度下分别得到约 +21% 和 +20%，方向和幅度接近。

## 10. 建议

- 将 `Unique Words` 视为模型相关 treatment，不再直接把论文 `+6.2%` 当作 Qwen 上的预期值；
- 默认使用 refined prompt 的 `output only`、自然措辞、事实与结构保持约束；
- 对 optimizer 输出增加 deterministic gate：剔除优化过程元文本，限制长度比，校验 query 关键内容和数字；
- 修复 fenced parser：代码块属于 source 内容时不得选择最后一个 fenced block；
- 正式比较 prompt 时使用相同 1000 条、相同 answer temperature、多个随机种子，并同时报告 ITT 和 valid-only。

## 11. 可复核文件

- `analyze_unique_words_reversal.py`：本报告全部统计与完整性校验；
- `original_prompt_qwen38u_official1000.jsonl`：完整 1000 条原始实验结果；
- `unique_words_reversal_cases.jsonl`：选择案例的完整 prompt/source/answer/score；
- `run_geo_split_model_experiment.py`：实际实验 runner；
- `run_official_geo_qwen_reproduction.py`：官方函数适配、prompt 和 parser 路径；
- `OFFICIAL_GEO_REFINED_QWEN36_FIRST50_REPORT.md`：refined prompt 前 50 条结果；
- `OFFICIAL_GEO_ROOT_CAUSE_VALIDATION_REPORT.md`：temperature 和 verified-evidence 阳性对照。
