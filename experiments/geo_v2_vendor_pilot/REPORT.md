# 新商家评价器与小规模实验报告

日期：2026-10-12。结论：评价流程已实现并跑通；品牌提及与 source citation 能分开测量，事实支持的 LLM 判断仍有误判，正式扩跑前需要人工校准。两条 query 只是流程验证，不能支持方法排序或 B2B/B2C 因果结论。

## 实现与输入

新代码为仓库根目录的 `evaluate_geo_vendor.py`，独立读取旧 runner 的实验结果，不改原来的优化或回答 prompt。保留原 citation/PAWC 指标；新增品牌别名提及与次数、推荐分类、答案证据句、针对目标商家陈述的 original/supplied support、失败及重试日志。

原文支持用于识别原始证据依据；supplied support 仅说明模型输入里是否有这项陈述，不能证明该陈述真实。无目标商家陈述时，事实支持是“不适用”，不是 100%。全答案准确率、完整 claim recall、来源消融和因果 absorption 不属于本轮完成内容。

测试：`python -m unittest test_evaluate_geo_vendor -v`，7/7 通过。覆盖别名去重与边界、中文邻接、非法/缺失引用、捏造证据句、推荐矛盾、claim source ID。

数据来自 geo_v2.zip，每条固定提供十个 cleaned_text。由 `prepare_geo_vendor_pilot.py` 冻结 Coffee Machine 的首条 Decision query：

- B2B：What service agreements and maintenance SLAs should we require from a coffee solution vendor? Target WMF，来源编号 2。推荐 eligibility 冻结为 false。
- B2C：Which coffee product has trustworthy user reviews and real-world reliability reports? Target Philips，来源编号 10。推荐 eligibility 冻结为 true。

target 域名与正文显示厂商身份，未独立核验实时网页所有权。两条不是 matched queries，target 位置也不同。

## 生成实验

优化器为 HT-3:8001 的 qwen3.8-27b-unsensored；回答与评价为 HT-3:8000 的 qwen3.6-27b。启动前查询服务，均报告 262144 上下文。使用已有 split-model runner、official prompt profile、九种原始优化方法加 identity。每条件两次回答；回答温度 0.5、优化温度 0、评价温度 0。

输入不新增字符截断；回答初始上限 4096，优化初始上限 8192，原 runner 允许长度重试至 32768。该设置不等同于上下文长度。最终两条 status=ok；本轮 optimizer 与 answer 日志均没有 length finish。

生成耗时 B2B 277.561 秒、B2C 326.4 秒。优化 API 各 9 次，answer API 分别 9 与 10 个批次。总共 44 条条件回答记录，但 identity 的 4 条与 B2B SEO 的 2 条复用答案，因此仅 38 条新生成 completion。不能将复用记录作为独立观测。

## 评价验证与版本

原始评价 vendor-v1：37/44 条格式有效，7 条因证据句去掉 Markdown 或用省略号拼接而失败。旧日志全部保留在 evaluation.jsonl。

vendor-v1.1：强调逐字符保留 Markdown，并把具体校验错误反馈给模型，43/44 条有效。没有放宽精确证据校验。

vendor-v1.2：进一步区分用户推荐转述与答案作者推荐，明确 ratings 不证明长期可靠性或 verified reviewer 身份，44/44 条通过格式校验。最终日志为 evaluation_v1_2.jsonl；这不是准确率 100%。三个版本使用相同已保存 answers，没有重跑生成实验。

品牌别名匹配与最终 judge 提及判断 44/44 一致。推荐 eligibility 的模型判断与冻结标签有 22/44 分歧，均为 B2B SLA query；分母始终使用冻结标签，不使用模型判断。

## 实际观察

以下统计含 identity/cache 重复，只用于检查流程。

| 样本 | Target 被引用 | 商家被提及 | 最终推荐分类 |
|---|---:|---:|---|
| B2B WMF | 21/22 | 1/22 | absent 21、neutral 1 |
| B2C Philips | 20/22 | 20/22 | absent 2、neutral 12、positive 8、top_choice 0 |

B2B baseline 引用了 WMF 的来源 [2]，却不出现 WMF 名字。这是 source 曝光不等于商家曝光的具体案例。唯一 WMF 提及出现在 Simple Language 的一次回答，属于中性提及，不是推荐。

B2C Quotation 的两次回答均没有提及 Philips；其他条件均有提及。Statistics 的两次回答被 judge 判为 positive，但如此小的样本不能证明它优于其他方法。完整条件表见 evaluation_v1_2.md，原三个指标见 GENERATION.md。

## 事实评价的收益与残留问题

最终 judge 共标注 53 个目标商家 claim，判 50 supported、3 unsupported。3 条 unsupported 中有一条是 identity 重复，因此不是 3 个独立错误。

已正确识别的案例：B2C baseline 第二个答案称高推荐率说明 strong real-world reliability。保存来源只有用户评分、推荐率与产品功能，不能证明长期可靠性；v1.2 将该推断判为 unsupported，v1.1 曾判 supported。

仍然误判的案例：Authoritative 两次回答提到 verified reviewers。原 source 10 不含 verified，优化后正文却含有该属性。judge 仍将其判为 original supported，且忽略 original/supplied 差别。人工纠正为 original unsupported、supplied supported，单独保存在 MANUAL_AUDIT.json，不覆盖原 judge 输出。

这不是格式错误，而是语义评价错误。因此不能把自动 support 汇总当作正式事实准确率；也不能把有 supplied support 的新增事实视为安全优化。下一步应在冻结的正反例标注集上测量支持判别和推荐分类的一致性、误报、漏报，再决定扩跑。不要为了得到更好的指标继续修改原始优化 prompt。

## 文件对照

- dataset.jsonl：冻结的 query、十个 sources、target、推荐 eligibility 与输入哈希。
- answers.jsonl：原优化 prompt/response、每个优化 source、最终 answer prompt/answers、旧指标与请求日志。
- evaluation_v1_2.jsonl：最终评价完整输入、raw response、重试反馈、确定性指标、模型分类。
- evaluation.jsonl、evaluation_v1_1.jsonl：之前评价版本与失败记录。
- GENERATION.md：原 runner 生成审计与三个非主观指标。
- evaluation_v1_2.md：自动商家评价汇总。
- MANUAL_AUDIT.json：明确发现的语义误判。
- README.md：命令、评价契约和复跑说明。

本轮没有改旧代码、旧 prompt 或旧实验结果，没有提交或推送 git。新评价器可用于后续试验，但事实支持评价尚未通过正式准确性验证。
