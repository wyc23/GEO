# 2026-10-31 全九方法运行协议

本批次由用户明确授权后台执行。它是完整方法运行批次，不表示来源和评价已通过独立人工验证，也不是未见确认性实验。此前的诊断 query 可再次入选，但本目录请求与缓存独立，不沿用旧答案。

## 样本冻结

- 使用 task1027 classified 数据及已有共同品牌/role-specific target 清单。
- B2B/B2C × Awareness/Consideration/Decision/Usage，每格两条、优先不同产品，共 16 条。
- 保留旧 16 条候选的固定顺序，后续候选按 campaign-1027:query_id 的 SHA256 排序；每格最多检查 40 条。
- 已记录为当前 pair 不合格或范围存疑的候选不直接放行。
- 每对来源必须同时满足：A 属于官方/商家、B 属于评测/论坛；共同品牌为实质产品对象；支持原问题的实质方面；模型复核没有 needs_human_review 标记，且证据原文校验有效。
- 复核使用答案生成前的固定规则，不根据生成效果选择 query。缺额则中止并记录，不静默放宽条件。
- 自动复核不是独立人工复核。保存全筛选记录和排除原因，完整样本在生成前冻结。
- 推荐适用性采用答案生成前的 query 标签；已直接检查的旧 query 采用固定 override，其余为预先模型标签，均非独立人工金标准。

## 模型和处理

全部优化、回答与 LLM 评价使用 llm_service.md 指定服务，公开 endpoint/model 写入 campaign.json，API key 不落盘。使用已验证 single-user-envelope-v1，thinking=disabled，初始输出上限 8192，长度重试至 32768，不截取输入。原 GEO prompt 字符串来自固定 commit；传输封装不同于原论文协议。

每条 query 原始十个 sources 始终保留，固定共同品牌与 A/B target，分别只优化一个整页；其余九页不改。运行原始九方法：Fluency、Unique Words、Authoritative、Quotations、Citing Sources、Simple Language、Technical Terms、Statistics、SEO。基线不优化，每生成条件五次独立请求，温度 0.5；优化/评价温度 0。

每条 baseline 只生成五次，A/B 共用，不作为额外独立样本。Identity 与 baseline 完全相同，不额外发请求。优化 no-op 则复用 baseline 并标记。未出现 no-op 时，上限约 1520 个回答、288 次优化、1520 次综合评价，约 3328 次调用，另加筛选与重试。服务价格未知，不以返回的 credit=0 推断免费。

## 评价与解释

保留三个原 source 指标，过滤非法引用编号，无合法引用记零。新增品牌明确提及、计数和品牌/source 同句联合指标。联合指标采用不同引用去重口径，只与自身 baseline 比较，不直接从旧 PAWC 相减；负面提及也是曝光，不是推荐。

商家推荐和原文/实际输入事实支持使用 vendor-v1.3，均为探索性 LLM 标签；原始 JSON、校验失败、显式品牌语义分歧都保留，不把格式正确当成语义正确。没有品牌名不能从来源推断明确品牌曝光。无 claim 不等于 100% factuality。不能将来源支持当作现实真实性确认。

原始 Quotations、Citing Sources、Statistics 等有虚构内容风险，本批只作方法实验，不将无依据曝光提升写成有效、安全优化。记录 no-op、拒绝、改写、竞品变化、usage、finish_reason 和失败。

主要汇总为 query 内方法减 baseline；每个 role 分别报告绝对变化、aggregate ratio、引用率、品牌率与联合率。零 baseline 不强算相对变化；失败 query 明列且仅完整配对参与表格，评价失败不计为成功。重复回答不是独立 query。不凭不同网页的平均差异声称来源身份或 B2B/B2C 因果效应。

## 后台执行和恢复

默认两个 query worker 并行；每个 query 逐条件落盘。失败 query 最多重试一次，保留精确请求缓存；两个 query 最终失败时触发熔断，停止新调用。代码、输入、公开服务或协议发生变化时停止，防止混批。凭据轮换不写入配置哈希。

监督器定期原子更新 status.json、PROGRESS.md、results.jsonl。完成后自动输出 REPORT.md、summary.json；完整请求和原始输出在各 query 子目录。可按同一命令重启恢复；配置/代码变化须新建运行目录。用户要求后台运行，不依赖聊天窗口持续打开；不承诺离线通知或未经实际检查的持续人工监督。
