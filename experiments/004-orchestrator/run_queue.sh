#!/bin/bash
cd "$(dirname "$0")" || exit 1
PY=../../.venv/bin/python
for m in gemma4:26b qwen3:30b-a3b qwen3-vl:32b-instruct; do
  echo "##### $m $(date +%H:%M)"
  $PY orch.py "$m" 2 > "out_log_$(echo $m | tr ':/' '__').txt" 2>&1
  tail -2 "out_log_$(echo $m | tr ':/' '__').txt"
done
for d in gemma4_26b qwen3_30b-a3b qwen3-vl_32b-instruct; do
  echo "##### kapılar $d $(date +%H:%M)"
  $PY gates_stage.py $d 2>&1 | tail -1
done
echo "##### BITTI $(date +%H:%M)"
