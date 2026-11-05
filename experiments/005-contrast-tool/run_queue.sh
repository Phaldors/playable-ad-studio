#!/bin/bash
cd "$(dirname "$0")" || exit 1
PY=../../.venv/bin/python
for m in gemma4:26b qwen3:30b-a3b qwen3-vl:32b-instruct; do
  echo "##### $m $(date +%H:%M)"
  $PY run.py "$m" > "log_$(echo $m | tr ':/' '__').txt" 2>&1
  tail -1 "log_$(echo $m | tr ':/' '__').txt"
done
echo "##### BITTI $(date +%H:%M)"
