#!/usr/bin/env bash
# Waits for the pinned model's daily free-tier quota to return, then (1) re-records the Kesar demo run, (2) runs dev-r2.
# Usage: nohup bash tools/autopilot_pinned.sh > results/autopilot.log 2>&1 &
cd "$(dirname "$0")/.." && source .venv/bin/activate
export EVAL_STRICT_MODEL=1 MODEL=gemini-3.5-flash-lite MODEL_CHALLENGER=gemini-3.5-flash-lite MODEL_FALLBACK=gemini-3.5-flash-lite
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
until probe; do date -u; echo "pinned model not available yet"; sleep 600; done
echo "== quota back $(date -u)"
mkdir -p replays/_prev && cp replays/kesar-latest.* replays/_prev/ 2>/dev/null
python -m prahari.run kesar --emit replays/kesar-latest.jsonl && python tools/verify_chain.py replays/kesar-latest.chain.jsonl signer/pubkey.pem
echo "== kesar done $(date -u)"
for i in 1 2 3; do   # resumable; retry errored cases a few times
  python -m eval.run_eval --split dev --systems prahari,baseline --runs 1 --provider gemini --concurrency 2 --out results/dev-r2/ && break
done
echo "== dev-r2 done $(date -u)"
