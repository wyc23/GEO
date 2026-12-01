# 下一阶段：受控证据重组实验总结

当前状态：incomplete_with_failures。32 query、64 个角色靶点；冻结的 Selector active 为 17/64。

研究把证据组织、query导引头和简单位置移动分开比较，三个模型分别生成同模型对照与评价。原历史实验产物未改写。

- deepseek：complete，完成 32/32；详细结果 models/deepseek/REPORT.md。
- qwen36：running，完成 31/32；详细结果 models/qwen36/REPORT.md。
- qwen38u：complete，完成 32/32；详细结果 models/qwen38u/REPORT.md。

主协议见 PROTOCOL.md；可复算代码与输入哈希见 manifest.json；开发纠错与校验见 DEVELOPMENT_REPORT.md；模型原始选择见 selection/selected.jsonl，生成前复核后的证据与offset见 selection_reviewed/selected.jsonl。
如有模型失败，不用其他模型结果补齐；status.json 与各 worker 日志保留失败原因。阶段结论以各模型实际完成的配对结果为准。
