#!/usr/bin/env bash
# Rebuild site/ (static hosting bundle, deck-independent) from the current Kesar replay.
# Output: site/index.html (prahari-ui/index.html + a default-replay redirect), site/replays/{kesar-latest.jsonl,kesar-latest.chain.jsonl,pubkey.pem}
# Serve:  python3 -m http.server -d site   ->  http://localhost:8000/   (opens in REPLAY mode with in-browser chain verification)
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="$ROOT/site"
RP="$ROOT/backend/replays"
for f in kesar-latest.jsonl kesar-latest.chain.jsonl; do [ -s "$RP/$f" ] || { echo "missing $RP/$f" >&2; exit 1; }; done
[ -s "$ROOT/backend/signer/pubkey.pem" ] || { echo "missing backend/signer/pubkey.pem" >&2; exit 1; }
rm -rf "$OUT"; mkdir -p "$OUT/replays"
cp "$RP/kesar-latest.jsonl" "$RP/kesar-latest.chain.jsonl" "$OUT/replays/"
cp "$ROOT/backend/signer/pubkey.pem" "$OUT/replays/pubkey.pem"
# index.html = the UI unchanged, plus one inline script: with no query string, default to the recorded Kesar replay.
# (Any explicit ?replay= / ?demo=1 / ?ws= still wins.)
python3 - "$ROOT/prahari-ui/index.html" "$OUT/index.html" <<'PY'
import sys
src, dst = sys.argv[1:3]
h = open(src, encoding="utf-8").read()
inj = ('<script>/* site default: open the recorded Kesar run in REPLAY mode */'
       'if(!location.search)history.replaceState(null,"","?replay=replays/kesar-latest.jsonl&chain=replays/kesar-latest.chain.jsonl&pubkey=replays/pubkey.pem"+location.hash);</script>\n')
i = h.index("<script")
open(dst, "w", encoding="utf-8").write(h[:i] + inj + h[i:])
PY
touch "$OUT/.nojekyll"
echo "site/ built: $(du -sh "$OUT" | cut -f1)"; ls -R "$OUT"
