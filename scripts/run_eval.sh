#!/usr/bin/env bash
# Evaluates two local models on all 30 scenarios (plus the do-nothing baseline once), then
# writes results/RESULTS.md and the README results. Roughly 20-40 minutes on a laptop.
#   bash scripts/run_eval.sh            # first run: results/llama3.2-3b.json, results/qwen2.5-7b.json
#   RUN=v2 bash scripts/run_eval.sh     # a later run: results/llama3.2-3b-v2.json, ...
#   TOOLS=workflow RUN=workflow bash scripts/run_eval.sh   # file_dispute runs the steps in code
#   TOOLS=workflow RUN=grounded bash scripts/run_eval.sh   # ...after the look-it-up-first guard
set -euo pipefail
cd "$(dirname "$0")/.."
SUFFIX="${RUN:+-$RUN}"
TOOLS="${TOOLS:-fine}"
for m in qwen2.5:7b llama3.2:3b; do
  ollama list | grep "^$m" >/dev/null || { echo "Missing model $m: run 'ollama pull $m'"; exit 1; }
done
[ -f results/baseline.json ] || dispute-agent eval --model do-nothing --label baseline
dispute-agent eval --model llama3.2:3b --tools "$TOOLS" --label "llama3.2-3b$SUFFIX"
dispute-agent eval --model qwen2.5:7b --tools "$TOOLS" --label "qwen2.5-7b$SUFFIX"
runs=(results/baseline.json)
for f in results/llama3.2-3b.json results/llama3.2-3b-v*.json results/llama3.2-3b-workflow.json \
         results/llama3.2-3b-grounded.json results/qwen2.5-7b.json results/qwen2.5-7b-v*.json \
         results/qwen2.5-7b-workflow.json results/qwen2.5-7b-grounded.json; do
  [ -f "$f" ] && runs+=("$f")
done
dispute-agent report "${runs[@]}" > results/RESULTS.md
python3 scripts/update_readme.py "llama3.2-3b$SUFFIX" "qwen2.5-7b$SUFFIX"
echo; cat results/RESULTS.md
