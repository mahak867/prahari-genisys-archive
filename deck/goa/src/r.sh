#!/usr/bin/env bash
# Render Goa R1 deck: build PPTX, validate, PDF in deck/goa/, PNG previews in $PNG_DIR.
set -e
S=$(ls -d /root/.claude/skills/synced/*/pptx/scripts | head -1)
HERE=$(cd "$(dirname "$0")" && pwd)
DECK=$(cd "$HERE/.." && pwd)
PNG_DIR=${PNG_DIR:-/tmp/goa-deck-png}
NAME=ZeroTrustIssues_PRAHARI_GoaBuildathon27_R1
cd "$HERE"
NM=${NODE_MODULES:-$HERE/../../src/node_modules}
NODE_PATH="$NM" node build.js
python3 "$S/office/validate.py" "$DECK/$NAME.pptx" | tail -3
mkdir -p "$PNG_DIR"; rm -f "${PNG_DIR:?}"/*.png
cp "$DECK/$NAME.pptx" "$PNG_DIR/$NAME.pptx"
(cd "$PNG_DIR" && python3 "$S/office/soffice.py" --headless --convert-to pdf "$NAME.pptx" >/dev/null 2>&1)
cp "$PNG_DIR/$NAME.pdf" "$DECK/$NAME.pdf"
pdftoppm -png -r 80 "$DECK/$NAME.pdf" "$PNG_DIR/s"
ls "$PNG_DIR"/s-*.png
