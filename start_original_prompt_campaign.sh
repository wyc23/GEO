#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
session="geo-original"
mkdir -p "$root/.geo_runs"

if tmux has-session -t "$session" 2>/dev/null; then
  echo "tmux session '$session' already exists" >&2
  exit 1
fi

tmux new-session -d -s "$session" -n tunnel \
  "ssh -F /dev/null -o StrictHostKeyChecking=accept-new -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -J wyc@172.23.161.237 -p 2203 -N -L 18000:127.0.0.1:8000 -L 18001:127.0.0.1:8001 wyc@202.120.5.15"

for _ in $(seq 1 30); do
  if curl -fsS --max-time 2 http://127.0.0.1:18000/v1/models >/dev/null \
    && curl -fsS --max-time 2 http://127.0.0.1:18001/v1/models >/dev/null; then
    break
  fi
  sleep 1
done

curl -fsS --max-time 5 http://127.0.0.1:18000/v1/models >/dev/null
curl -fsS --max-time 5 http://127.0.0.1:18001/v1/models >/dev/null

for target in official b2b b2c; do
  tmux new-window -t "$session" -n "$target" \
    "cd '$root' && ./run_original_prompt_experiment.sh '$target' 2>&1 | tee -a '.geo_runs/${target}_campaign.log'"
done

tmux new-window -t "$session" -n supervisor \
  "cd '$root' && '$root/../../miniconda3/envs/geo/bin/python' supervise_original_prompt_campaign.py 2>&1 | tee -a '.geo_runs/supervisor.log'"

"$root/../../miniconda3/envs/geo/bin/python" "$root/campaign_status.py"
echo "Attach with: tmux attach -t $session"
