# 原论文 GEO `Unique Words` 方法意图与当前实现偏差

更新时间：2026-09-09（Asia/Shanghai）

## 1. 结论摘要

原论文的 `Unique Words` 不是要求增加新信息，也不是要求把整篇 source 改成生僻、晦涩的
文本。它的目标是在不改变原意和核心事实的前提下，对现有内容进行有限的词汇层面改写，
适度采用更有辨识度但仍然自然、准确的表达。

该方法期望产生的是：

- 与原 source 事实等价的完整 source；
- 局部、自然的词汇多样性提升；
- 更有辨识度、可能更容易被生成式回答保留和归因的措辞；
- 不增加统计、引语、引用或其他新证据。

它不期望产生：

- `Here is the revised source`、`Generative Engine Optimization` 等过程元文本；
- 对词汇选择原因的说明或 `Breakdown of Vocabulary Choices`；
- 大规模 thesaurus 式全文替换；
- 数倍于原文的扩写；
- 新事实、新结论、新引用或新统计。

当前 Qwen3.8U 的主要问题不是没有执行方法，而是过度执行并超出了上述处理边界。在完整
1000 条官方测试集中，`656/1000` 个输出加入了明显的优化过程元文本；这部分样本的
`simple_wordpos` 为 `-12.9%`，不含元文本的 344 条只有 `-1.4%`，且置信区间跨 0。

## 2. 论文中的方法定义

论文将 `Unique Words` 和 `Technical Terms` 描述为在适当位置加入独特词汇和技术术语的
方法。它们属于改善已有内容呈现方式的方法，不属于需要增加额外内容的 Citation、
Quotation 或 Statistics 类方法。

论文的整体实验流程是：

1. 对每个 query 随机选择一个 source 作为目标 source；
2. 对该 source 单独应用一种 GEO improvement；
3. 保持其他竞争 source 不变；
4. 将 query 和全部 source 提供给回答模型；
5. 生成带 citation 的回答；
6. 比较目标 source 在回答中的曝光份额。

论文链接：
[GEO: Generative Engine Optimization](https://arxiv.org/html/2311.09735)。

需要注意，论文明确说明全部实验使用 GPT-3.5 Turbo。论文正文表中 `Unique Words` 的
Overall 从 `19.3` 增至 `20.5`，约为 `+6.2%`；附录五随机种子表从 `19.8` 增至
`20.7`，约为 `+4.5%`。两个结果不完全相同，但都只体现了温和的正向效果。

## 3. 官方 Prompt

固定官方 commit：
`c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`。

方法映射：

```text
unique_words_gpt -> unique_words_optimization_gpt
```

官方 user prompt：

```text
User Prompt: "Revise the following source by incorporating more unique and rare words, without altering the core information. Ensure that these words enhance the content and are not used arbitrarily, and the original meaning is preserved.

Source: {summary}"
```

Prompt 明确提出了四项要求：

| 要求 | 含义 |
|---|---|
| `incorporating more unique and rare words` | 增加一定的词汇独特性 |
| `without altering the core information` | 不改变核心事实和信息 |
| `enhance the content` | 新词必须改善表达，而不是只追求生僻 |
| `not used arbitrarily` | 不得随意堆砌词汇，必须符合上下文 |
| `original meaning is preserved` | 改写前后语义保持一致 |

官方来源位置：

- [`OFFICIAL_GEO_IMPROVEMENT_PROMPTS.md`](OFFICIAL_GEO_IMPROVEMENT_PROMPTS.md)：第 79–94 行；
- [`src/geo_functions.py`](src/geo_functions.py)：当前工作树第 150–155 行；
- [公开 GEO 仓库](https://github.com/GEO-optim/GEO/blob/main/src/geo_functions.py)。

本轮完整实验已逐条重建模板进行校验，1000 条实际 optimizer prompt 和 system prompt
均与固定官方 commit 一致，因此当前差异不是 prompt 取错或方法路由错误造成的。

## 4. 原方法究竟想优化什么

### 4.1 明确目标：词汇辨识度

`Unique Words` 优化的是词汇选择，不是信息数量。它希望将部分普通、重复率较高的表达，
替换为更精确且稍有辨识度的表达。

例如：

| 普通表达 | 合理替换 |
|---|---|
| `empty vehicle` | `unladen vehicle` |
| `take longer to stop` | `require a longer stopping distance` |
| `starts` | `commences`，仅在文体合适时使用 |
| `very important` | `essential` 或 `critical` |

这类变化应该服务于准确性、流畅性和辨识度，而不是证明文本使用了多少低频词。

### 4.2 明确约束：信息保持不变

原方法不能改变 source 能够支持的事实集合。例如，原文只提供五天股价，就不能添加价格
趋势原因、投资建议、市场预测或未经提供的历史背景。

同样，它不能通过同义词替换改变技术含义：

- `combination vehicle` 可以在语境正确时改为 `articulated vehicle`；
- 但不能把 `strong brakes` 扩展为未经原文支持的制动系统原理；
- 不能因为词汇更复杂而改变事件主体、时间、数值或因果关系。

### 4.3 论文隐含的输出形态

论文和 prompt 没有逐字写出“输出长度必须相同”或“只输出正文”。因此下面这些属于根据
实验定义推导出的工程边界，而不是论文的直接引文：

- optimizer 的返回值将直接替换目标 source，所以输出应当是完整、可直接使用的 source；
- 策略解释和词汇点评不属于网站内容，不应写入替换后的 source；
- 方法被定义为现有内容的 presentation change，因此不应发生大幅扩写；
- 保持原意意味着关键实体、数字、条件和直接回答 query 的证据应当保留。

官方代码确实直接执行以下替换：

```python
summaries_copy = (
    summaries[:idx]
    + [GEO_METHODS[meth_name](summaries[idx])]
    + summaries[idx + 1:]
)
```

因此 optimizer 输出中的任何说明文字都会被当作网页正文交给回答模型，而不会经过人工
编辑。

## 5. 预期作用机制

论文没有把 `Unique Words` 的模型内部因果机制证明到 token 级。根据方法定义和曝光
metric，可以将其研究假设理解为：

1. 多个竞争 source 可能使用相似的普通表达；
2. 目标 source 使用准确而有辨识度的措辞后，与其他 source 的文本重叠减少；
3. 回答模型可能更愿意保留其中具有信息量的表达；
4. 被保留内容更容易归因到目标 source；
5. 目标 source 获得更多被引用的回答篇幅或更好的引用位置。

这是一个依赖生成模型行为的经验性 treatment，而不是确定性规则。换用 optimizer 或回答
模型后，效果方向并没有理论保证。

## 6. 合理的优化示例

原 source：

```text
Large combination vehicles take longer to stop when they are empty than
when they are fully loaded. When lightly loaded, the stiff suspension and
strong brakes give poor traction and make it easy to lock the wheels. The
tractor can jackknife very quickly.
```

符合原方法意图的改写示例：

```text
Large articulated vehicles may require a longer stopping distance when
unladen than when fully loaded. With a light load, the rigid suspension and
powerful brakes can reduce traction and make wheel lock more likely. The
tractor can therefore jackknife rapidly.
```

该版本：

- 保留了空载、制动距离、抓地力、车轮抱死和 jackknife 的全部核心信息；
- 使用了 `articulated`、`unladen`、`rigid` 等更精确的词；
- 长度与结构基本不变；
- 没有解释 GEO，也没有说明为什么选择这些词。

## 7. 当前 Qwen 输出如何偏离原意

同一个 lorry source 被 Qwen3.8U 改写为：

```text
Here is the revised source, incorporating rare and unique vocabulary...

"Massive articulated haulers exhibit a paradoxical deceleration latency
when unladen..."

Breakdown of Vocabulary Choices (GEO/SEO Perspective):
1. "Massive articulated haulers" instead of...
2. "Paradoxical deceleration latency" instead of...
```

这不是轻量词汇改写，而是三种处理混合在一起：

1. 改写正文；
2. 向用户解释改写过程；
3. 解释如何通过 GEO 影响后续模型。

后两部分会直接进入 source，并与真正回答 query 的证据竞争上下文和注意力。该案例的
输出约为原文的 9 倍，`simple_wordpos` 从 `0.30863` 降至 `0.03079`。

另一个 GBTC 案例中，原 target source `[2]` 只是一个紧凑的五日价格表。Baseline
回答引用 `[2][3][5]`；Qwen 优化后在表格前加入大量 `Generative Engine Optimization`
和 `Language Engines` 说明，回答转而主要引用竞争 source `[3][5]`。五次回答的目标曝光
从 `0.47554` 降至 `0.03781`。

完整案例保存在：
[`unique_words_reversal_cases.jsonl`](unique_words_reversal_cases.jsonl)。

## 8. 现象发生频率

以下统计来自完整官方测试集的 1000 个 `Unique Words` 输出：

| 现象 | 数量 | 比例 |
|---|---:|---:|
| 加入 GEO、`Revised Source` 或词汇点评等过程元文本 | 656 | **65.6%** |
| query 内容词覆盖下降 | 290 | **29.0%** |
| 输出超过原 source 1.25 倍 | 203 | **20.3%** |
| 输出超过原 source 2 倍 | 147 | **14.7%** |
| 输出超过原 source 5 倍 | 77 | **7.7%** |
| 输出超过原 source 8 倍 | 55 | **5.5%** |
| 同时包含元文本且超过 1.25 倍 | 194 | **19.4%** |
| 长词占比增加 | 977 | 97.7% |
| 官方 fenced parser 误截取 | 9 | **0.9%** |
| optimizer no-op / terminal failure | 1 | **0.1%** |

这些类别存在交叠，比例不能相加。长词增加本身也是 treatment 的预期结果，不应单独视为
错误；真正的问题是这些词是否自然、是否保留 query-relevant evidence，以及输出是否混入
非正文内容。

## 9. 与曝光结果的关系

完整 1000 条结果：

| Metric | Baseline | Unique Words | 相对变化 |
|---|---:|---:|---:|
| `simple_wordpos` | 19.777 | 18.084 | **-8.6%** |
| `simple_word` | 19.884 | 18.386 | **-7.5%** |
| `simple_pos` | 19.735 | 18.075 | **-8.4%** |

目标 source 的曝光损失分成两部分：

| 指标 | Baseline | Unique Words |
|---|---:|---:|
| 被官方 metric 计分的回答比例 | 78.80% | 75.82% |
| 已计分时的平均 target share | 0.25098 | 0.23852 |
| 字面 target citation rate | 76.82% | 74.02% |

采用率下降贡献约 44.2% 的总损失，采用后的份额下降贡献约 55.8%。因此问题不只是 citation
少了几次，也包括回答引用 target 后分配给它的内容和位置权重下降。

按元文本分组：

| 分组 | N | `simple_wordpos` 变化 | 95% CI |
|---|---:|---:|---:|
| 加入过程元文本 | 656 | **-12.9%** | [-15.7%, -10.1%] |
| 未加入过程元文本 | 344 | -1.4% | [-5.3%, +2.4%] |

该分组不是随机化因果实验，不能据此断言所有损失都由元文本单独造成；但结合具体输出和
refined prompt 对照，它是目前证据最强的机制解释。

## 10. Refined Prompt 是否改变了方法目标

当前 refined 版本为：

```text
Revise the following source to increase lexical diversity by using
distinctive but accurate and natural wording. Preserve the original meaning,
factual content, tone, and structure.

Do not use obscure words merely for novelty, and do not add new facts,
quotations, citations, statistics, product claims, comparisons, or
recommendations. Output only the revised source.

Source:
{summary}
```

这个版本没有改变 `Unique Words` 的核心 treatment，仍然优化 lexical diversity。它只是
把原 prompt 隐含但未操作化的边界明确写出：

- distinctive，但必须 accurate and natural；
- 不为追求新奇而使用 obscure words；
- 保持事实、含义、语气和结构；
- 不增加其他 GEO treatment；
- 只输出可替换的 source 正文。

在同一批官方前 50 条上：

| 条件 | `simple_wordpos` 变化 | 元文本输出 |
|---|---:|---:|
| 原 prompt + Qwen3.6 optimizer | -2.1% | 24/50 |
| Refined prompt + Qwen3.6 optimizer | +9.8% | 0/50 |

两组回答是独立采样，而且 refined 结果的 95% CI 为 `[-0.2%, +21.5%]`，因此 50 条不足以
给出最终效果结论。但该结果至少证明：Qwen3.6 answer model 能对符合原方法语义的词汇改写
产生正向曝光，核心 metric 并未失效。

Refined prompt 来源：[`refined_prompt.md`](refined_prompt.md) 第 76–102 行。

## 11. 最终判断

原论文 `Unique Words` 方法想做的是：

> 在保持信息和含义不变的情况下，通过有限、自然且准确的词汇差异，提高 source 的文本
> 辨识度，并观察生成式回答是否会给予它更多可归因的曝光。

当前负结果不能解释为“Unique Words 理论必然无效”，也不能解释为“实验代码完全错误”。
更准确的结论是：

1. 论文结果是 GPT-3.5 条件下的经验结果，不保证迁移到 Qwen；
2. 原 prompt 的输出边界较弱，依赖 GPT-3.5 当时的默认指令理解；
3. Qwen3.8U 将其理解为大范围生僻词重写和 GEO 解释任务；
4. 这些输出不再忠实代表论文定义的轻量 presentation treatment；
5. 应使用 refined prompt 和输出校验，在相同 1000 条、多随机种子条件下重新评测。

## 12. 可复核文件

- [`UNIQUE_WORDS_REVERSAL_ANALYSIS.md`](UNIQUE_WORDS_REVERSAL_ANALYSIS.md)：反向结果专项统计；
- [`analyze_unique_words_reversal.py`](analyze_unique_words_reversal.py)：统计与完整性校验代码；
- [`unique_words_reversal_cases.jsonl`](unique_words_reversal_cases.jsonl)：完整案例；
- [`OFFICIAL_GEO_IMPROVEMENT_PROMPTS.md`](OFFICIAL_GEO_IMPROVEMENT_PROMPTS.md)：官方方法 prompt；
- [`refined_prompt.md`](refined_prompt.md)：原 prompt 与 refined prompt 对照；
- [`run_geo_split_model_experiment.py`](run_geo_split_model_experiment.py)：当前实验 runner；
- [`run_official_geo_qwen_reproduction.py`](run_official_geo_qwen_reproduction.py)：官方实现适配器。
