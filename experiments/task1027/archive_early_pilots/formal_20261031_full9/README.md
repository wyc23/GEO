# 后台全九方法批次

配置和限制见 PROTOCOL.md。正式运行不等于已经完成人工验证。

- PROGRESS.md / status.json：自动更新进度、进程 PID、当前 query、失败与语义标记数量。
- results.jsonl：自动合并已落盘条件；运行中会增长。
- targets_frozen.jsonl / target_reviews_frozen.jsonl / target_approvals.json：生成前冻结的样本、target 和审核标签。
- screening_decisions.jsonl / screening_calls.jsonl：补齐分层样本的筛查记录。
- queries/B2B_n 或 B2C_n：逐 query 的 worker.log、service_calls.jsonl、pilot_results.jsonl 与配置。
- campaign.json / code_snapshot/：公开配置、输入和代码哈希、代码备份；不包含 API key。
- REPORT.md / summary.json：结束后自动生成的汇总与配对结果。
- supervisor.log / supervisor.pid：后台监督器日志和 PID。

恢复命令（在仓库根目录，用 geo 环境 Python）：

```bash
python -u run_task1027_campaign.py \
  --run-dir experiments/task1027/formal_20261031_full9 \
  --workers 2 --per-cell 2 --max-screen-per-cell 40 --completions 5
```

已有锁防止同一目录重复启动。代码或输入变更时会拒绝继续，不覆盖旧实验；不要为了恢复使用 git reset。复制旧代码时也不应覆盖用户更改，应在独立工作区恢复快照。

查看进度无需访问模型服务：读取 status.json 或 PROGRESS.md。重试依赖 query 内缓存，勿删除正在运行的目录。API key 仅从被 gitignore 的 task1027/llm_service.md 读取。
