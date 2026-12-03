#!/usr/bin/env bash
# TEST eval, quota-proof: resumes after 429/503 until every case is done, then scores. Start ONLY after the engine freeze.
# Usage: nohup bash tools/autopilot_test.sh > results/autopilot_test.log 2>&1 &
cd "$(dirname "$0")/.." && source .venv/bin/activate
export EVAL_STRICT_MODEL=1 MODEL=gemini-3.5-flash-lite MODEL_CHALLENGER=gemini-3.5-flash-lite MODEL_FALLBACK=gemini-3.5-flash-lite
OUT=results/test-r1
while true; do
  python -m eval.run_eval --split test --systems prahari,baseline --runs 1 --provider gemini --concurrency 2 --out $OUT/ 2>&1 | tee -a $OUT.run.log | tail -3
  if grep -q "'errors': 0" <(tail -5 $OUT.run.log); then break; fi
  echo "errors remain (quota?) $(date -u); retry in 15 min"; sleep 900
done
python -m eval.report $OUT && echo "== TEST done $(date -u)"
