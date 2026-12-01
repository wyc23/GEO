# 运行与复核

全部新代码、配置、日志和结果都保存在本目录；只读复用仓库中已有的指标与原GEO模块。旧结果不改写。

```bash
# 在仓库根目录，使用geo环境
python -m unittest discover -s experiments/task1027/grounded_brand_followup32_v1 -p 'test_*.py'

# 开发阶段已经执行并保存，gate已记录直接复核。
# 以下从精确缓存恢复已冻结的正式Selector；不创建新答案。
python experiments/task1027/grounded_brand_followup32_v1/prepare.py --mode formal
python experiments/task1027/grounded_brand_followup32_v1/review_selection.py

# 启动/断点恢复，已有监督器持锁时不可重复启动。
python -u experiments/task1027/grounded_brand_followup32_v1/run.py

# 完成后的离线配对分析（不调用模型）
python experiments/task1027/grounded_brand_followup32_v1/analyze.py --model deepseek
python experiments/task1027/grounded_brand_followup32_v1/analyze.py --model qwen36
python experiments/task1027/grounded_brand_followup32_v1/analyze.py --model qwen38u
```

HT-3需要保持本机SSH转发：38000→HT-3:8000、38001→HT-3:8001，监听127.0.0.1。端口失效会触发失败记录与熔断；恢复连接后可按相同冻结配置续跑。Qwen身份与上下文、实际无thinking预检记录见 service_probe.json 和 preflight/。

主要入口：

- PROTOCOL.md：条件、Selector、active定义、同模型对照、基线桥接、bootstrap与解释边界。
- development_gate.json / DEVELOPMENT_REPORT.md：4条开发query、原文校验和复核。
- selection/：原始模型选择；selection_reviewed/：生成前最终复核、删去片段及原因。
- targets_frozen.jsonl：与旧32条manifest字节一致。
- manifest.json / code_snapshot/：实际代码、输入、协议哈希及快照；运行中不可编辑这些被冻结的文件。
- status.json / PROGRESS.md / supervisor.log：真实运行进度。
- models/<model>/queries/<query>/service_calls.jsonl：完整逻辑/wire prompt、raw response、usage、截断及重试。
- models/<model>/results.jsonl：实际网页、原文、完整answer、逐回答指标、judge及竞品审计。
- models/<model>/analysis.json / REPORT.md：完整配对差与中文报告，模型完成后自动产生。

新结果中的 baseline 是当前同模型重跑；DeepSeek分析另读取历史原版结果进行配对和时间漂移检查。Qwen主比较仅使用本模型新生成数据。
