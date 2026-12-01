# Query-Aware & Brand-Anchored 受控证据重组协议 v1

## 样本、目的与时间

在2026-11-12启动下一阶段研究。逐字复用 followup32_v1/targets_frozen.jsonl 的32条query、共同品牌和A/B目标，别名采用历史approval覆盖后的冻结别名。每条十个cleaned_text全部保留，每次只变一个目标页。历史16/32-query产物均为只读输入。

检验query导引头、目标品牌的相关原文前移，以及一般位置移动对来源与品牌曝光的作用。原文事实不保证真实；本处理不合成任何新事实措辞。来源、顺序、固定prompt均进行逐query核对。

## Selector及开发门

先在32条之外的4条开发query上运行8个靶点，逐例复核并运行单测，通过development_gate.json后才能选择正式样本。development和development_v2保存两次尝试。正式选择也在任何新答案生成前完成64个靶点冻结。

用DeepSeek语义Selector从确定性分句候选中仅返回ID：候选须包含显式冻结品牌别名、没有已知竞品词；最多3段、合计180空白分隔词。模型额外排除其他命名品牌、无用营销和依赖缺失上文的片段。每个片段保存exact substring、start/end（Unicode字符，左闭右开）、相关理由和调用key。确定性代码验证offset、首次出现、重复、交叠、长度与已知竞品，并拒绝任意新增文字。

这是模型语义选择加确定性文字校验，不宣称纯规则可以证明query相关性。显式品牌及保守选择会有漏检；inactive表示本规则未选出可用证据，不证明整页没有隐含或代词关联证据。Selector只调用DeepSeek，输出在三个回答模型之间完全共享，避免跨模型选择差异。

正式64靶点选择完成后、任何正式答案生成之前，编码代理逐个阅读所有active片段与query；仅允许剔除不满足规则的已有候选，不补造或扩选新片段。实际剔除了6个涉及泛化服务描述、弱支持、拼接引语或缺失指代的片段，理由与原输出均保留在selection_reviewed/manifest.json和review_selection.py；最终17/64靶点active。正式active分母采用该生成前冻结的复核结果，同时保留模型原始20/64计数。这是代理复核，不是独立人工标注。原始选择记录不覆盖。

## 四个主要条件

1. baseline：不变十页。三个模型都重新生成五个当期回答。A/B共用同五个baseline，历史DeepSeek基线只作额外桥接。
2. query_header：目标页顶部加统一 `Question context: {原始query}\n\n`，其余正文逐字不变。不得加入品牌声明或推荐性指令。
3. brand_evidence_movement：同一头；选中原文片段按原顺序前移至头后正文最前部，依据原始offset移除首次出现。剩余文字保序且逐字不改，只添加段落间空白。已知竞品原句不被选择、完整保留。
4. non_target_movement_control：同一头；在同页字符位置后半部，排除核心片段后，穷举最多六个连续候选句组合，选择与证据词数最接近者，按误差、原始位置、句数确定性打破平局。控制句只是未选中的证据，不保证与query无关或不提目标品牌。保存词数差，并预定义误差<=25%的匹配子集。

若Selector inactive，两种movement的输入均等于header，仍各生成五个独立回答进入ITT。若无控制候选，control等于header，明确control_active=false；active定义仅由目标证据决定。配对的active与active且control可用且长度匹配两个子集都按生成前选择冻结，不按结果删样本。

无改写的确定性检查包括原始片段offset/首次出现、非空白字符守恒和已知竞品原句保留。措辞不变不能保证邻接上下文意义完全不变，需同时看例子与旁及审计。

## 模型及原版对照

- DeepSeek：task1027/llm_service.md，single-user-envelope-v1，thinking.type=disabled。
- HT-3:8000：服务实测qwen3.6-27b，262144上下文。
- HT-3:8001：服务实测qwen3.8-27b-uncensored，262144上下文。仅选canonical模型ID，不把拼写别名当另一个模型。
- Qwen同样single-user-envelope-v1，vLLM正确关闭thinking的参数为chat_template_kwargs.enable_thinking=false，并检查返回无reasoning_content。SSH本地转发仅绑定127.0.0.1:38000/38001。

每模型每query每条件五次独立请求，temperature=0.5；优化/Selector/judge为0。使用与followup32相同固定GEO commit的回答prompt；每条baseline prompt逐字对账。初始max_tokens8192、截断/空回复重试至32768；不截输入。每个模型独立缓存，sample_id区分五次draw；baseline只在A/B间复用，其他条件即使文本一样也独立生成。

为控制时间与服务变化，三个模型都当期重跑原版simple_language_mine和technical_terms_mine，使用原始query-blind/brand-blind提示词及解析政策；不增加新的原版Citing Sources条件。它们是现有基准，不属于零改写处理，可能拒绝或引入措辞变化，需如实标记。

主比较：movement对baseline、header、control、同模型当期两个原方法；另报告header对baseline、control对header。DeepSeek额外对比followup32旧原方法与旧baseline，并报告当期baseline减旧baseline，以及方法增益的跨时差分。直接新旧对比仍受时间/服务内部变化影响；同模型当期对照帮助解释。Qwen不借用DeepSeek历史答案作基线。

## 评价和统计

复用现有source_scores（非法ID过滤、无合法引用为零）、显式品牌deterministic、source_brand_metrics同句联合、vendor-v1.3、原网页/新网页事实支持与竞品旁及审计。评分与rubric代码哈希固定。各模型自己judge；跨模型judge绝对值不视为可直接互换的金标准，主效果以确定性指标为重点。

五个回答先在query-role内取均值，再做同query配对。10,000次query-cluster bootstrap同时抽取query的两个role，种子1027。报告全部预定义比较的ITT、active、active且控制词数匹配子集及样本量。区间逐项、未进行多重比较校正。active效应描述条件性处理，不能代替全样本ITT。

来源PAWC、品牌提及和同句联合是曝光指标，不等于推荐或支持归属。推荐使用冻结query适用性、格式及语义可用分母；judge失败与显式品牌分歧单列。原文支持不证明现实真实性；空claims不等于完美事实准确率。

## 规模、记录与监督

每模型32query × (5 baseline + 2 roles × 5 methods × 5 draws) = 最多1760个独立回答；三模型最多5280个回答和约5280次综合judge，另含384次原版优化、64次正式Selector及开发/预检/重试。baseline A/B评价可命中同一请求缓存。资源需求明显大于上一轮，最多六个query worker、每模型两个；无追加扩样。

完整保存logical/wire prompt、原始返回、usage、finish_reason、attempts、实际改写页、十页哈希、回答与逐回答评价。凭据只从原服务文件读取，日志不包含API key。manifest固定输入与代码SHA256，原32-query manifest字节一致；code_snapshot保存执行代码。

每个条件原子落盘，重启从已完成条件及精确请求缓存续跑；query最多两次尝试，同模型两个最终失败打开熔断，不再发送该模型请求，其他模型可以继续。一个条件>=3/5 judge格式失败也中止该query。输入/代码变化中止监督器。

每模型32条完成自动生成models/<model>/REPORT.md、analysis.json；全批结束生成REPORT.md。状态以status.json、PROGRESS.md与worker日志为准。尚未完成时不写成最终效果结论。
