# GEO 实验代码来源与正确性审计

## 1. 审计范围

本报告审计当前 B2B、B2C 正式实验实际走到的代码，而不是仓库中所有历史入口。

> 修复状态（2026-08-19）：本报告发现的 5000 字符截断已经从正式 runner 和单 query
> runner 中移除。第 4.2 节的统计描述的是已经保存的 B2B/B2C 旧结果；其他问题尚未修复。

- 正式入口：`run_vllm_dataset_diagnostics.py`
- 共享生成与评分：`run_vllm_onequery_full_diagnostics.py`
- B2B 结果：`vllm_qwen36_b2b_vendor_simple_diagnostics.jsonl`
- B2C 结果：`vllm_qwen36_b2c_vendor_simple_diagnostics.jsonl`
- 官方基线：本仓库历史中的 `c9e985f`，与 `GEO-optim/GEO` 的提交
  `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888` 完全对应。

当前正式实验**没有调用**官方 `src/run_geo.py::improve()`。它在本地 runner 中重新实现了
数据筛选、baseline、逐方法优化、回答生成、评分、汇总和断点续跑。因此，不能把当前结果
理解为“只把官方代码的 OpenAI 模型替换成 Qwen”。

## 2. 实际调用链

```text
geo_bench_like_{b2b,b2c}.jsonl
  -> run_vllm_dataset_diagnostics.py
     -> 读取 vendor-linked 标签并选择 target
     -> run_vllm_onequery_full_diagnostics.py::build_answer_prompt
        -> 官方 query_prompt
     -> 本地 vllm_chat 生成 1 个 baseline answer
     -> 对每个 GEO_METHODS 方法：
        -> 官方方法 prompt 函数
        -> 本地 monkeypatch 后的 vLLM 优化调用
        -> 官方 fenced-block 解析逻辑的本地副本
        -> 只替换 target source
        -> 本地 vllm_chat 生成 1 个 method answer
     -> 本地 citation 预校验
     -> 官方 extract_citations_new + 三个 simple metric
     -> 本地计算 method score - baseline score
     -> 本地 JSONL 和 Markdown 汇总
```

## 3. 哪些是官方实现，哪些是本地实现

| 环节 | 来源 | 审计结论 |
|---|---|---|
| 9 个 improve 方法的 prompt | 官方 `src/geo_functions.py:143-291` | 当前函数文本与官方逐字相同 |
| `GEO_METHODS` 方法集合和顺序 | 官方 `src/run_geo.py:29-40` | 相同；本地只修复了官方 `identity` 参数个数错误 |
| optimizer system prompt | 官方 `src/geo_functions.py:10` | 相同 |
| answer 的 `query_prompt` | 官方 `src/generative_le.py:9` | 相同，未改原 prompt |
| 引用提取和 3 个 simple metric | 官方 `src/utils.py:32-82` | 当前函数文本与官方逐字相同 |
| fenced code block 输出解析 | 官方 `geo_functions.call_gpt` 内部逻辑 | 本地复制到 `run_vllm_onequery_full_diagnostics.py:126-148` |
| 数据集构造和 10 个 source | 本地 | `build_geo_bench_like_dataset.py` |
| vendor-linked 分类和 target 选择 | 本地 | `filter.py`、`run_vllm_dataset_diagnostics.py:68-113` |
| vLLM API 适配 | 本地 | `run_vllm_onequery_full_diagnostics.py:54-95,151-180` |
| source fallback 和旧结果的 5000 字符截断 | 本地 | fallback 仍在 `run_vllm_onequery_full_diagnostics.py`；截断已移除 |
| 单次 baseline/method 生成循环 | 本地 | `run_vllm_dataset_diagnostics.py:265-353` |
| citation 合法性门槛 | 本地 | `run_vllm_onequery_full_diagnostics.py:118-123,183-188` |
| improvement、失败处理和汇总 | 本地 | `run_vllm_onequery_full_diagnostics.py:271-279`、`run_vllm_dataset_diagnostics.py:136-195` |
| resume/supervisor | 本地 | `run_vllm_dataset_diagnostics.py:203-238` |
| subjective bundle | 本地且不等价于官方 | 本轮 B2B/B2C 没有使用，不影响当前 simple 结果 |

`src/generative_le.py::generate_answer`、`src/utils.py::get_answer`、
`src/run_geo.py::improve` 虽然都被改过，但正式 runner 没有调用它们。正式实验只从这些模块
导入 prompt、方法表和 simple metric。旧 Ollama 的 citation repair 也没有进入当前 vLLM 结果。

## 4. 确定存在并影响当前结果的问题

### 4.1 空白文本阻止 raw_text fallback

位置：`run_vllm_onequery_full_diagnostics.py:106-107`

当前代码先通过 `or` 选字段，再调用 `.strip()`。当 `cleaned_text` 是 `"\n\n"` 时，它在
Python 中为 truthy，因此会被选中；strip 后变为空字符串，却不会继续 fallback 到非空的
`raw_text`。

实测影响：

| 数据集 | 当前有效 | 被错误跳过且有 vendor target | 修正后至少应有效 |
|---|---:|---:|---:|
| B2B | 100 | 5（line 8、20、44、54、134） | 105 |
| B2C | 122 | 1（line 121） | 123 |

这是 `GEO_METHOD_RESEARCH_TASK.md` 中“B2C 有一条符合条件 query 未进入结果”的直接原因。

### 4.2 旧结果中的 5000 字符截断改变了方法真正接受的输入

历史位置：`run_vllm_onequery_full_diagnostics.py::build_answer_prompt` 和两个 runner 的
`--max-source-chars` 参数。该逻辑现已移除，但已保存结果不会自动改变。

官方 answer 生成会使用完整 summary；已保存的正式结果对每个 source 只保留前 5000 字符。
Qwen 的上下文已放宽到 256K，因此新 runner 已改为使用完整 source。

| 数据集 | 原 source 总字符被丢弃 | 优化文本超过 5000 的比例 | 优化后前 5000 字符与原文完全相同 |
|---|---:|---:|---:|
| B2B | 3.0% | 213/900（23.7%） | 15/900（1.7%） |
| B2C | 1.2% | 235/1098（21.4%） | 17/1098（1.5%） |

最后一列的 32 个 method 条件实际把与 baseline 相同的 target 文本送给 answer 模型，测到的
只能是重新采样波动。其余超过 5000 的条件也可能丢掉优化器在尾部增加的 statistics、quotes
或 citations。

### 4.3 汇总使用 method-specific deletion，方法之间不是同一批 query

位置：`run_vllm_dataset_diagnostics.py:136-190`

只要某个 answer 的 citation 校验失败，该方法对应的值就不进入均值。当前所有 11 个条件都
能评分的 query 只有：

- B2B：70/100
- B2C：94/122

因此 summary 表中每个方法的 `N` 不同，横向排名不是严格配对比较。影响在 B2B 尤其明显：
`stats_optimization_gpt/simple_wordpos` 从当前 available-case 的 `0.02339` 降到统一
complete-case 的 `0.01199`；`seo_optimize_mine2` 从 `0.01631` 降到 `0.00452`。

正式汇总还只报告绝对差 `method - baseline`，没有自动做 identity 校正、相对百分比、重复
采样或置信区间。`GEO_METHOD_RESEARCH_TASK.md` 中的 identity 校正百分比目前没有对应的可执行
分析脚本，不能从仓库代码一键复现。

### 4.4 当前 target 不是严格的 vendor-owned page

位置：`filter.py:36-83`，尤其是 `filter.py:67`。

分类规则明确允许第三方页面为 true。字段 `is_vendor_owned_product` 的实际含义是“正文中有
明确 product-brand/vendor 关联”，不是 URL/页面归该 vendor 所有。这个定义符合“vendor
information”筛选，但不能支持“vendor-owned source 的 GEO 效果”或“owned exposure”的结论。

此外，B2B 标签文件没有保存模型字段，B2C 标签全部由 `qwen3.6-27b` 生成；两组 vendor 比例
不能直接作为 B2B/B2C 差异。

### 4.5 citation gate 与官方评分行为不同，并造成非随机缺失

位置：`run_vllm_onequery_full_diagnostics.py:118-123,183-188`。

官方 metric 会提取能够识别的 citation，对越界 citation 打印警告并继续评分；无 citation
时返回均匀分。本地实现先要求至少一个严格 `[N]`，且所有 N 都在范围内，否则整条 answer 的
三个 metric 全部失败。

当前失败 answer：B2B 52/1100（4.7%），B2C 42/1342（3.1%）。其中 90 条主要使用了
`[Source N]`，2 条有越界 citation，2 条没有可识别 citation。严格失败本身有合理性，但它是
本地评价规则，必须显式报告，并应同时提供 normalized/strict 两种结果，而不是静默删除。

## 5. 本地实现中的潜在 bug

### 5.1 optimizer 模型和温度参数被内部形参遮蔽

位置：`run_vllm_onequery_full_diagnostics.py:151-165`

`patch_geo_functions(model, ..., temperature, ...)` 的外层参数被内部
`call_vllm_gpt(..., model=None, temperature=0.0, ...)` 同名参数遮蔽。实际 optimizer 使用
`model or VLLM_MODEL` 和内部默认温度 `0.0`，而不是命令行传入的 optimizer 配置。

当前结果恰好指定默认 `qwen3.6-27b` 和 `0.0`，所以这批数据没有因此跑错；但换成其他模型
或温度时，JSON 中记录的 `model` 可以与 optimizer 实际模型不一致。

### 5.2 optimizer 原始响应和 finish_reason 没有写入 dataset 结果

位置：`run_vllm_dataset_diagnostics.py:224-232`

runner 创建并不断追加 `optimization_llm_log`，却从未把它写入每条 JSONL。当前只能确认所有
answer 都是 `finish_reason=stop`，最大 completion 为 B2B 1091、B2C 1207 tokens，均没有触及
4096；无法从正式结果确认 optimizer 是否被截断，也无法回溯 raw optimizer 输出到对应的
line/method。

### 5.3 optimizer 失败仍会作为该方法继续评分

位置：`run_vllm_dataset_diagnostics.py:314-343`

优化调用异常时只把 `optimization_ok` 设为 false，然后使用原 source 继续生成和评分，汇总
不会排除它。当前结果中 `optimization_failed=0`，所以未污染这批结果；它仍是下一轮必须修复
的逻辑错误。

### 5.4 resume 不验证数据和配置，并永久保留 skipped 行

位置：`run_vllm_dataset_diagnostics.py:203-238`

resume 只按 dataset line 判定完成，不比较 dataset/vendor 文件 hash、模型、温度、token
限制、source 截断或代码 commit。改变任何配置后继续同一输出文件，可能得到混合实验。
`skipped` 也视为完成，因此修复 4.1 后直接 resume 不会重跑那 6 条 query。

结果文件目前也没有保存 `dataset`、`vendor_results`、`vendor_seed`、temperature、max tokens、
`max_source_chars`、代码 commit 和创建时间；现有结果只能依赖外部文档推断配置。

### 5.5 API 重试没有覆盖连接和超时异常

位置：`run_vllm_onequery_full_diagnostics.py:57-95`

`requests.post` 不在 try/except 内。HTTP 4xx/5xx 会重试，但连接失败和 600 秒 timeout 会直接
退出当前 query，依赖外层 supervisor 重启。B2C line 2 曾经出现的长时间 timeout 就走了这条
路径。

## 6. 官方继承逻辑与 Qwen 的兼容问题

以下问题不是本地修改了 GEO prompt，而是官方逻辑直接迁移到 Qwen 后没有增加验证：

1. 9 个方法 prompt 与官方完全相同，其中 Quotations、Cite Sources、Statistics 本身允许
   模型制造 quotes、sources 或 hypothetical statistics。
2. fenced-block parser 与官方相同，但它按“最后一对 triple ticks”抽取。原 source 本身含
   fenced block 时可能只留下最后一个代码块，并且不会移除 `markdown`、`yaml`、`text` 等
   language tag。
3. 正式结果中有 145 个优化文本带 language tag 前缀，26 个输出长度不足原文一半，32 个
   输出与原文完全相同。
4. 独立 Qwen judge 审计显示 1998 个非 identity 输出中，20.4% 为 partial/fail；其中
   Quotations 未完全执行 62.6%，Cite Sources 未完全执行 39.6%。详见
   `IMPROVE_EXECUTION_AUDIT_REPORT.md`。

因此“improve prompt 被本地改坏”可以排除，但“官方 prompt/解析器在当前模型与长网页文本上
不能稳定执行”不能排除，而且已经有较强证据。

## 7. 与官方实验设计的关键差异

这些不一定是代码 bug，但足以解释为什么当前结果不能直接与论文百分比对照：

| 项目 | 官方代码 | 当前实验 |
|---|---|---|
| answer model | GPT-3.5-turbo-16k | qwen3.6-27b |
| source 数 | 固定 5 | 固定 10 |
| 每个条件 answer 数 | 5，先评分再取均值 | 1 |
| answer temperature | 0.5 | 0.5 |
| answer max tokens | 1024 | 4096 |
| source 输入 | 完整 summary | 已保存旧结果为前 5000 字符；新 runner 已改为完整 source |
| target | GEO-Bench 的 `sugg_idx` | 从 vendor-linked source 中随机选一个 |
| 当前运行 metric | 官方支持 simple 和 subjective | 只运行 3 个 simple metric |
| 无/坏 citation | 官方继续或给均匀分 | 本地标记失败并从均值删除 |
| 汇总 | 官方对 5 次生成取均值 | 单次绝对差、method-specific N |

当前 answer 的 2442 次调用全部 `finish_reason=stop`，所以 answer 端的 4096 token 截断不是差距
来源。官方只使用前 5 个 source，而当前 target 有 B2B 43%、B2C 52% 位于 rank 6-10；两者
测量的搜索环境也不同。

## 8. 已验证没有发现问题的部分

- 当前结果中的 query、source URL、target source 和 vendor 标签与输入文件逐条对齐，无错位。
- 所有成功记录只在构造 method prompt 时替换 `sugg_idx` 对应的一个 source；其他 9 个 source
  来自同一列表，代码路径正确。
- 9 个 improve prompt、answer prompt、citation extractor 和 3 个 simple metric 没有被本地
  改写。
- 当前 B2B/B2C 各方法集合和顺序一致，所有保存的 `optimization_ok` 都为 true。
- 两个 Markdown summary 的 `N` 和均值均可由对应 JSONL 直接重新聚合得到。
- 当前 answer 端没有 `finish_reason=length`，不存在 4096 token 截断证据。

## 9. 修复优先级

在覆盖现有结果之前，应创建独立的 v2 runner 和独立输出文件：

1. 修复 whitespace fallback；区分 `vendor_linked` 与真正 `vendor_owned`。
2. 修复 optimizer 参数闭包，逐 line/method 保存 raw response、finish_reason、usage 和 prompt。
3. 已完成：去掉 5000 字符截断；下一步应保存实际送入模型的 prompt/hash。
4. optimizer no-op、异常、`finish_reason=length` 或解析异常时标记该条件失败，不得以原文代替。
5. citation 同时输出 raw strict score 和规则明确的 normalized score；不要只做 available-case 汇总。
6. 每个条件生成多次，固定可用 seed；主要报告配对、identity 校正、complete-case 和置信区间。
7. 保存 run manifest：数据和标签 hash、commit、模型、temperature、token 限制、source 规则及时间。
8. 为 fallback、optimizer 参数、parser、只替换 target、resume 配置校验和统计口径增加单元测试。

在这些问题修复前，现有结果仍可作为“当前 Qwen + 当前本地编排”的诊断快照，但不应作为
官方 GEO 的严格复现，也不足以支持 B2B/B2C 或 vendor-owned 效果的最终结论。
