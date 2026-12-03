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
  # Record to kesar-new.* and promote only a clean run, so a quota-failed run never overwrites the good replay.
  until python -m prahari.run kesar --emit replays/kesar-new.jsonl && python tools/verify_chain.py replays/kesar-new.chain.jsonl signer/pubkey.pem \
        && python -c "import json,sys; r=json.load(open('replays/kesar-new.result.json')); sys.exit(1 if r.get('failed') or 'safe_fail' in json.dumps(r.get('trace')) else 0)"; do
    echo "$(date -u) kesar run failed or degraded (quota?); retry in 10 min"; rm -f replays/kesar-new.*; sleep 600; done
  mkdir -p replays/_prev && cp replays/kesar-latest.* replays/_prev/
  for f in jsonl chain.jsonl result.json; do mv replays/kesar-new.$f replays/kesar-latest.$f; done
  touch replays/.kesar_done; echo "== kesar done $(date -u)"
fi
while true; do
  python -m eval.run_eval --split test --systems prahari,baseline --runs 1 --provider gemini --concurrency 2 --out $OUT/ > $OUT.last.log 2>&1
  cat $OUT.last.log >> $OUT.run.log; tail -2 $OUT.last.log
  if tail -5 $OUT.last.log | grep -q "'errors': 0"; then break; fi
  echo "$(date -u) errors remain (quota?); retry in 15 min"; sleep 900
done
python -m eval.report $OUT && echo "== TEST done $(date -u)"
