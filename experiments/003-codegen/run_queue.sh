#!/bin/bash
# Spike 003 extra runs: runs sequentially after VLM test run and model downloads are finished (to avoid GPU conflict).
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python
mkdir -p out

echo "[$(date +%H:%M)] bekleniyor: VLM test koşusu ve indirmeler"
while pgrep -f "run_judge.py data test" >/dev/null || pgrep -f "ollama pull" >/dev/null; do sleep 30; done
echo "[$(date +%H:%M)] başlıyor"

# record the model identity (to avoid falling into the Thinking/Instruct trap again)
for m in qwen3-coder:30b gpt-oss:20b qwen3:30b-a3b; do
  f="out/identity_$(echo "$m" | tr ':/' '__').txt"
  { echo "# $m  $(date)"; ollama list | grep -E "^NAME|^$m"; ollama show "$m"; } > "$f" 2>&1
done

run() {  # model cap
  echo "##### $1 cap=$2 $(date +%H:%M)"
  $PY run_spike.py "$1" 10 1 "$2" > "out/log_$(echo "$1" | tr ':/' '__')_cap$2.txt" 2>&1
  tail -1 "out/log_$(echo "$1" | tr ':/' '__')_cap$2.txt"
}
run qwen3-coder:30b 9000
run gpt-oss:20b 9000
run gpt-oss:20b 20000
run qwen3:30b-a3b 20000
echo "##### KUYRUK BITTI $(date +%H:%M)"
