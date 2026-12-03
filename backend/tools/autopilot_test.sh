#!/usr/bin/env bash
# Quota-proof final runs on the PINNED model gemini-3.5-flash-lite (strict, no fallback): waits for quota, re-records Kesar and
# verifies the chain, then runs the TEST split (1 run/alert + injection clean twins) resuming after 429/503 until every case is done.
# Start ONLY after the engine freeze:  nohup bash tools/autopilot_test.sh > results/autopilot_test.log 2>&1 &
cd "$(dirname "$0")/.." && source .venv/bin/activate
export EVAL_STRICT_MODEL=1 MODEL=gemini-3.5-flash-lite MODEL_CHALLENGER=gemini-3.5-flash-lite MODEL_FALLBACK=gemini-3.5-flash-lite
OUT=results/test-r1
probe() { PYTHONPATH=. python - <<'P'
import httpx,sys
from prahari.config import load_config
c=load_config()
try:
    r=httpx.post(c.base_url,json={"model":c.model,"messages":[{"role":"user","content":'Reply JSON {"ok":true}'}],"response_format":{"type":"json_object"}},headers={"Authorization":"Bearer dummy"},timeout=60)
    sys.exit(0 if r.status_code==200 else 1)
except Exception: sys.exit(1)
P
}
until probe; do echo "$(date -u) pinned model has no quota yet"; sleep 600; done
if [ ! -f replays/.kesar_done ]; then
  mkdir -p replays/_prev && cp replays/kesar-latest.* replays/_prev/ 2>/dev/null
  until python -m prahari.run kesar --emit replays/kesar-latest.jsonl && python tools/verify_chain.py replays/kesar-latest.chain.jsonl signer/pubkey.pem; do
    echo "$(date -u) kesar failed (quota?); retry in 10 min"; sleep 600; done
  touch replays/.kesar_done; echo "== kesar done $(date -u)"
fi
while true; do
  python -m eval.run_eval --split test --systems prahari,baseline --runs 1 --provider gemini --concurrency 2 --out $OUT/ > $OUT.last.log 2>&1
  cat $OUT.last.log >> $OUT.run.log; tail -2 $OUT.last.log
  if tail -5 $OUT.last.log | grep -q "'errors': 0"; then break; fi
  echo "$(date -u) errors remain (quota?); retry in 15 min"; sleep 900
done
python -m eval.report $OUT && echo "== TEST done $(date -u)"
