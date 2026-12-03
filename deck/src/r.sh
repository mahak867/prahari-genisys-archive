set -e
S=/root/.claude/skills/synced/b13c8d80-a58f-4ab9-8048-8a2214a0afce_f240f51a-d1dd-4eef-be04-8f32f33cd2b5/pptx/scripts
cd /tmp/claude-0/-home-user/ccdafb93-6b0b-537e-893a-665d7a081e11/scratchpad/b
NODE_PATH=$PWD/node_modules node build.js
python3 $S/office/validate.py /home/user/genisys/deck/ZeroTrustIssues_PRAHARI_PS06_GENISYS27.pptx | tail -3
cp /home/user/genisys/deck/ZeroTrustIssues_PRAHARI_PS06_GENISYS27.pptx d.pptx
python3 $S/office/soffice.py --headless --convert-to pdf d.pptx >/dev/null 2>&1
rm -f s-*.jpg; pdftoppm -jpeg -r 80 d.pdf s; ls $PWD/s-*.jpg
