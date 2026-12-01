# 新 query 扩展实验 v1

## 研究问题

已完成的 16-query 九方法实验是探索性研究。实际网页被拒绝说明替换、引语占位模板、无依据数值增加，应与有效优化分开解释。原目录不变。

本轮验证在未重复的 query 上，Simple Language、Technical Terms、Citing Sources 的来源曝光与品牌曝光变化能否复现。选择这三种方法依据先前结果，属于探索后的定向验证，不宣称预注册确认性结果。Citing Sources 可能增加无依据机构归因，必须审计，不能因曝光提高宣称安全有效。

## 样本

- 先冻结排除清单：旧 pilot16、pilot answers、phase2 answers、formal full9 answers 中出现过的 query 的并集。清单来源文件和内容哈希单独保存。
- 从剩余 task1027 classified 数据中选择 B2B/B2C × Awareness/Consideration/Decision/Usage，各四条不同产品，共 32 条。是 query 不重复，不保证产品、品牌或来源网页不重复。
- 使用既有共同品牌与 role-specific target；不按生成后的效果换 query 或 target。
- 在答案生成前按既有固定规则复核两个来源的角色、实质品牌信息与 query 相关性。保存 exact evidence 验证结果；不确定或已有范围问题不放行。每格最多检查 40 个候选，缺额则停止，不降标准。
- 自动复核不是独立人工金标准。冻结 manifest、审批、推荐适用性后才开始回答实验。
- A=official/merchant，B=review/forum；两个 role 原文位置、长度、内容不同，不声称因果 role 效应。

## 生成与评价

全部模型调用使用 task1027/llm_service.md 的服务；不用历史 HT/Qwen 服务。公开 endpoint/model、代码和输入哈希、传输 single-user-envelope-v1、thinking=disabled 均记录。无输入字符裁剪；输出初始 8192，长度重试上限 32768。

原始 GEO prompt 字符串、整体网页优化、十个来源、同一品牌和 target、回答温度 0.5 及每条件五次请求与前批一致。只改变样本和运行的方法子集，不修改改善提示词。每个 role 每个方法只替换目标一页，其他九页不动。baseline 每 query 只生成五次，A/B 共用；no-op 复用 baseline 并明确标记。

保存每个方法的完整 optimizer prompt、原始返回、解析后 source、全部 answer、judge 返回和失败记录。为保持原始运行政策可比，本批不悄悄加入拒绝转原文等兜底；任何拒绝或模板作为执行问题报告，不当成功优化。输出仅保存在研究仓库，不发布生成内容。

主要观察为每个 query 内方法相对 baseline 的绝对差：来源 PAWC、显式品牌提及、品牌与目标来源同句联合引用。先合并同 query 五次回答，再按 query bootstrap 10000 次；role interaction 保留同 query 配对。报告逐项区间与全部方法，不挑最好 query。区间未做多重比较校正，仍为探索性。

保留原三个来源指标及 vendor-v1.3 探索性评价；明确同句曝光不等于推荐，输入支持不等于外部真实性。评价格式失败、品牌显式名与 judge 分歧不藏在平均数中。内容质量审计与曝光并列，不将改写或数字字符串变化当作事实质量判定。

## 资源与监督

两个 query worker 并发。上限 1120 个不同回答请求、192 次优化、1120 次综合评价，约 2432 次调用，另加来源筛选与重试。价格未知，不把返回的 credit=0 当免费。不盲目扩到所有 320 条或所有方法。

每完成条件落盘，监督器原子汇总状态；query 失败重试一次，两个 query 最终失败熔断。代码、输入、公开服务或协议变化则停机。日志记录重试与 finish_reason；检查不到 length 只说明返回日志未报告长度截断，不保证服务内部无其他限制。

完成后自动生成 REPORT.md、summary.json，并在同级 followup32_analysis_v1 输出离线审计和 query 级区间。后台进程不依赖聊天连接，不承诺离线主动通知。若运行失败，状态与日志保留，不宣称完成。
