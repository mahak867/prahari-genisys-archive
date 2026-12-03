#!/usr/bin/env bash
# Render deck: build PPTX, validate, convert to PDF in deck/, and PNG previews in $PNG_DIR (default /tmp/prahari-deck-png).
# Env: DECK_NUMBERS, DEMO_URL, VERIFY_OUT (see FINALISE.md)
set -e
S=$(ls -d /root/.claude/skills/synced/*/pptx/scripts | head -1)
HERE=$(cd "$(dirname "$0")" && pwd)
DECK=$(cd "$HERE/.." && pwd)
PNG_DIR=${PNG_DIR:-/tmp/prahari-deck-png}
NAME=ZeroTrustIssues_PRAHARI_PS06_GENISYS27
cd "$HERE"
[ -d node_modules ] || npm install --no-audit --no-fund
NODE_PATH="$HERE/node_modules" node build.js
python3 "$S/office/validate.py" "$DECK/$NAME.pptx" | tail -3
mkdir -p "$PNG_DIR"; rm -f "$PNG_DIR"/*.png
cp "$DECK/$NAME.pptx" "$PNG_DIR/$NAME.pptx"
(cd "$PNG_DIR" && python3 "$S/office/soffice.py" --headless --convert-to pdf "$NAME.pptx" >/dev/null 2>&1)
cp "$PNG_DIR/$NAME.pdf" "$DECK/$NAME.pdf"
pdftoppm -png -r 80 "$DECK/$NAME.pdf" "$PNG_DIR/s"
ls "$PNG_DIR"/s-*.png
