#!/usr/bin/env bash
# Evaluates the do-nothing baseline and two local models on all 30 scenarios, then writes
# results/RESULTS.md and the README results. Roughly 20-40 minutes on a laptop.
#   bash scripts/run_eval.sh
set -euo pipefail
cd "$(dirname "$0")/.."
for m in qwen2.5:7b llama3.2:3b; do
  ollama list | grep "^$m" >/dev/null || { echo "Missing model $m: run 'ollama pull $m'"; exit 1; }
done
dispute-agent eval --model do-nothing --label baseline
dispute-agent eval --model llama3.2:3b --label llama3.2-3b
dispute-agent eval --model qwen2.5:7b --label qwen2.5-7b
dispute-agent report results/baseline.json results/llama3.2-3b.json results/qwen2.5-7b.json > results/RESULTS.md
python3 scripts/update_readme.py
echo; cat results/RESULTS.md
