// PRAHARI deck v2. Every metric is read from the deck_numbers.json given by DECK_NUMBERS.
// Env: DECK_NUMBERS (default backend/results/dev-r0/deck_numbers.json), DEMO_URL (QR target),
//      VERIFY_OUT (optional text file with the real verify_chain.py output, shown on slide 8).
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const QRCode = require("qrcode");
const { applyTheme } = require("/root/.claude/skills/synced/b13c8d80-a58f-4ab9-8048-8a2214a0afce_f240f51a-d1dd-4eef-be04-8f32f33cd2b5/pptx/scripts/apply_theme.js");

const REPO = path.resolve(__dirname, "..", "..");
const NUMBERS_PATH = path.resolve(process.env.DECK_NUMBERS || path.join(REPO, "backend/results/dev-r0/deck_numbers.json"));
const PLACEHOLDER_URL = "https://example.com/prahari-demo-PLACEHOLDER";
const DEMO_URL = process.env.DEMO_URL || PLACEHOLDER_URL;
const URL_IS_PLACEHOLDER = !process.env.DEMO_URL || /PLACEHOLDER|example\.com/i.test(DEMO_URL);
const OUT = path.join(REPO, "deck/ZeroTrustIssues_PRAHARI_PS06_GENISYS27.pptx");
const SCREENS = path.join(REPO, "prahari-ui/screens");

const N = JSON.parse(fs.readFileSync(NUMBERS_PATH, "utf8"));
const PR = N.systems.prahari, BL = N.systems.baseline;
const IS_DEV = N.split === "dev";
const MODELS = Object.keys(N.models_served || {}).join(", ") || "model n/a";
const NALERTS = PR.n_alerts;
const RUNFOOT = `run ${N.run_id} · ${N.split} split · ${MODELS} · ${N.date} · n=${NALERTS} alerts · synthetic data` + (N.provisional ? " · PROVISIONAL" : "");
const CONF_PNG = path.join(path.dirname(NUMBERS_PATH), "confusion.png");

// ---------- number formatting (no metric is ever typed into a slide) ----------
const P = (x, d = 1) => (x === null || x === undefined ? "n/a" : (x * 100).toFixed(d).replace(/\.0$/, "") + "%");
const I = (x) => (x === null || x === undefined ? "n/a" : String(x));
const T = (s) => (s === null || s === undefined ? "n/a" : s < 120 ? s.toFixed(1).replace(/\.0$/, "") + " s" : (s / 60).toFixed(1) + " min");
const TS = (s) => (s === null || s === undefined ? "n/a" : s < 120 ? Math.round(s) + " s" : (s / 60).toFixed(1) + " min");

// ---------- images (resized to a temp cache so the PPTX stays small) ----------
const CACHE = path.join(os.tmpdir(), "prahari-deck-img");
fs.mkdirSync(CACHE, { recursive: true });
function img(file, width = 1600) {
  const out = path.join(CACHE, path.basename(file).replace(/\.\w+$/, "") + "-" + width + ".jpg");
  execFileSync("python3", ["-I", "-c", "import sys\nfrom PIL import Image\nim=Image.open(sys.argv[1]).convert('RGB')\nr=int(sys.argv[3])/im.width\nim.resize((int(sys.argv[3]),int(im.height*r)),Image.LANCZOS).save(sys.argv[2],quality=84)", file, out, String(width)]);
  return out;
}

const BG = "0E0F1D", PANEL = "16172A", LINE = "2B2E4C", TXT = "E8E9F6", MUTED = "A3A5C7";
const GRN = "4ADE80", AMB = "FBBF24", RED = "F87171", VIO = "8B7FE8";
const SANS = "Calibri", MONO = "Courier New";

const THEME = {
  name: "Prahari Dark", headFontFace: SANS, bodyFontFace: SANS,
  colors: { dk1: BG, lt1: TXT, dk2: PANEL, lt2: LINE, accent1: GRN, accent2: AMB, accent3: RED, accent4: VIO, accent5: MUTED, accent6: LINE, hlink: VIO, folHlink: MUTED },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: SANS, bodyFontFace: SANS };
pres.title = "PRAHARI - PS 06 Sentinel - Zero Trust Issues";
pres.author = "Zero Trust Issues";

const footerObjs = [
  { text: { text: "Zero Trust Issues  ·  PS 06 Sentinel  ·  GENISYS '27", options: { x: 0.5, y: 7.05, w: 8, h: 0.3, fontFace: SANS, fontSize: 10, color: MUTED, margin: 0 } } },
];
const num = { x: 12.0, y: 7.05, w: 0.83, h: 0.3, fontFace: MONO, fontSize: 10, color: MUTED, align: "right", margin: 0 };
pres.defineSlideMaster({ title: "BODY", background: { color: BG }, objects: footerObjs, slideNumber: num });
pres.defineSlideMaster({ title: "COVER", background: { color: BG }, objects: footerObjs, slideNumber: num });

// ---------- helpers ----------
const ALL = [];
function box(s, x, y, w, h, o = {}) {
  const shape = o.shape || pres.shapes.ROUNDED_RECTANGLE;
  const opt = { x, y, w, h, fill: { color: o.fill || PANEL }, line: { color: o.line || LINE, width: o.lw || 1, dashType: o.dash }, objectName: o.name };
  if (shape === pres.shapes.ROUNDED_RECTANGLE) opt.rectRadius = o.r === undefined ? 0.08 : o.r;
  if (o.text !== undefined) {
    Object.assign(opt, { fontFace: o.font || SANS, fontSize: o.fs || 12, color: o.color || TXT, bold: !!o.bold, align: o.align || "center", valign: o.valign || "middle", margin: o.margin === undefined ? 4 : o.margin });
  }
  if (o.text !== undefined) s.addText(o.text, Object.assign(opt, { shape }));
  else s.addShape(shape, opt);
}
function txt(s, text, x, y, w, h, o = {}) {
  s.addText(text, Object.assign({ x, y, w, h, fontFace: SANS, fontSize: 14, color: TXT, margin: 0, valign: "top", isTextBox: true }, o));
}
function arrow(s, x1, y1, x2, y2, o = {}) {
  const opt = { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), line: { color: o.color || MUTED, width: o.w || 1.5, endArrowType: o.noHead ? undefined : "triangle", dashType: o.dash } };
  if (x2 < x1) opt.flipH = true;
  if (y2 < y1) opt.flipV = true;
  s.addShape(pres.shapes.LINE, opt);
}
function bullets(s, items, x, y, w, h, fs = 15, gap = 8, color = TXT) {
  const arr = items.map((t, i) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: i < items.length - 1, paraSpaceAfter: gap } }));
  txt(s, arr, x, y, w, h, { fontSize: fs, color });
}
const slideFor = (title, notes) => {
  const s = pres.addSlide({ masterName: "BODY" });
  s.addText(title, { x: 0.5, y: 0.3, w: 12.33, h: 1.0, fontFace: SANS, fontSize: 28, bold: true, color: TXT, valign: "middle", margin: 0, isTextBox: true, objectName: "Title" });
  s.addNotes(notes);
  ALL.push(s);
  return s;
};
const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontFace: SANS, fontSize: 11, color: TXT, valign: "middle", fill: { color: PANEL }, border: { type: "solid", pt: 0.75, color: LINE }, margin: [2, 6, 2, 6] }, o) });
const hcell = (t, o = {}) => cell(t, Object.assign({ bold: true, color: GRN, fill: { color: "1D1F38" }, fontSize: 11 }, o));
const runFoot = (s, y = 6.78, extra = "") => txt(s, RUNFOOT + extra, 0.5, y, 12.33, 0.22, { fontSize: 10, color: MUTED, fontFace: MONO });

async function main() {
  const qrPng = await QRCode.toDataURL(DEMO_URL, { margin: 2, width: 700, color: { dark: "#000000", light: "#FFFFFF" }, errorCorrectionLevel: "M" });
  const shortLink = DEMO_URL.replace(/^https?:\/\//, "").replace(/\/$/, "");
  const qrLabel = URL_IS_PLACEHOLDER ? "PLACEHOLDER URL\nreplace before submission" : shortLink;

  // ================= SLIDE 1: Title =================
  {
    const s = pres.addSlide({ masterName: "COVER" });
    ALL.push(s);
    s.addNotes("We picked the hardest problem statement on purpose. Security is where agents must be right and provably right.\n\nPRAHARI (Hindi/Sanskrit: sentinel, the guard on watch) is our answer to PS 06 'Sentinel: An Agentic SOC Analyst'.\n\nProposition: alert to cited verdict to CERT-In 6-hour draft in " + TS(PR.time_median_s) + " (measured median over " + NALERTS + " synthetic alerts, run " + N.run_id + "), every claim linked to a log line.\n\nTeam: Zero Trust Issues, Chennai Institute of Technology. Mahak Fahad (Lead, Agents & Orchestration), Roshini R (Pitch & Product), Kanish Karthikeyan (Security Data & Audit Chain), Annika Meril Babu (Frontend & War Room UI).\n\nAll data is synthetic: a fictional company (Kesar Fintech Pvt Ltd) and alerts we generated. The QR opens a replay of a recorded run, not a live system.");
    box(s, 0.6, 0.65, 4.3, 0.42, { text: "PRAHARI  ·  built for PS 06 Sentinel", fs: 14, bold: true, color: GRN, fill: "10281C", line: GRN, r: 0.2 });
    s.addText([{ text: "प्रहरी  ", options: { fontFace: "Nirmala UI", color: VIO, bold: true } }, { text: "PRAHARI", options: { fontFace: SANS, color: TXT, bold: true, charSpacing: 6 } }], { x: 0.6, y: 1.2, w: 6.6, h: 0.6, fontSize: 28, margin: 0, isTextBox: true });
    s.addText("The AI SOC analyst that proves its work", { x: 0.6, y: 1.85, w: 6.7, h: 1.5, fontFace: SANS, fontSize: 38, bold: true, color: TXT, valign: "top", margin: 0, isTextBox: true, objectName: "Title" });
    s.addText([
      { text: "Alert to cited verdict to CERT-In 6-hour draft in ", options: { color: MUTED } },
      { text: TS(PR.time_median_s) + " (measured median)", options: { color: GRN, bold: true } },
      { text: ", every claim linked to a log line.", options: { color: MUTED } },
    ], { x: 0.6, y: 3.45, w: 6.7, h: 0.95, fontFace: SANS, fontSize: 18, margin: 0, valign: "top", isTextBox: true });
    txt(s, RUNFOOT, 0.6, 4.4, 6.7, 0.4, { fontSize: 10, color: MUTED, fontFace: MONO });
    txt(s, "TEAM  ZERO TRUST ISSUES", 0.6, 4.85, 6.6, 0.3, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
    const team = [["Mahak Fahad (Lead)", "Agents & Orchestration"], ["Roshini R", "Pitch & Product"], ["Kanish Karthikeyan", "Security Data & Audit Chain"], ["Annika Meril Babu", "Frontend & War Room UI"]];
    team.forEach((m, i) => {
      const x = 0.6 + (i % 2) * 3.35, y = 5.2 + Math.floor(i / 2) * 0.62;
      box(s, x, y, 3.25, 0.55, { fill: PANEL, line: LINE });
      s.addText([{ text: m[0], options: { bold: true, color: TXT, fontSize: 13, breakLine: true } }, { text: m[1], options: { color: MUTED, fontSize: 10.5 } }], { x: x + 0.1, y, w: 3.1, h: 0.55, margin: 0, valign: "middle", fontFace: SANS, isTextBox: true });
    });
    txt(s, "Team Zero Trust Issues · Mahak Fahad (Lead) · Roshini R · Kanish Karthikeyan · Annika Meril Babu · Chennai Institute of Technology", 0.6, 6.5, 12.2, 0.25, { fontSize: 11, color: TXT, bold: true });
    txt(s, "All data synthetic: fictional company, alerts we generated. Screenshot is the War Room replaying a recorded run.", 0.6, 6.78, 12.2, 0.22, { fontSize: 10, color: MUTED });
    s.addImage({ path: img(path.join(SCREENS, "hero.png")), x: 7.65, y: 0.75, w: 5.18, h: 2.91 });
    s.addShape(pres.shapes.RECTANGLE, { x: 7.65, y: 0.75, w: 5.18, h: 2.91, fill: { color: BG, transparency: 100 }, line: { color: LINE, width: 1 } });
    txt(s, "PRAHARI War Room (replay)", 7.65, 3.7, 5.18, 0.22, { fontSize: 10.5, color: MUTED, fontFace: MONO, align: "center" });
    const chips = [["Cites every fact", GRN], ["Challenges itself", VIO], ["Human-approved actions", AMB], ["Tamper-evident audit", RED]];
    chips.forEach((c, i) => box(s, 7.65 + (i % 2) * 2.0, 4.2 + Math.floor(i / 2) * 0.6, 1.92, 0.5, { text: c[0], fs: 12, bold: true, color: c[1], fill: PANEL, line: c[1], r: 0.2 }));
    s.addImage({ data: qrPng, x: 11.73, y: 4.1, w: 1.1, h: 1.1 });
    txt(s, "Scan: replay of a real run", 11.45, 5.25, 1.7, 0.2, { fontSize: 9.5, color: TXT, align: "center", bold: true });
    txt(s, URL_IS_PLACEHOLDER ? "PLACEHOLDER URL" : shortLink, 11.45, 5.45, 1.7, 0.35, { fontSize: 9, color: URL_IS_PLACEHOLDER ? RED : MUTED, align: "center", fontFace: MONO, bold: URL_IS_PLACEHOLDER });
  }

  // ================= SLIDE 2: Problem =================
  {
    const s = slideFor("Indian SOCs drown in alerts, and the clock is now regulatory",
      "Priya is the L1 analyst: about 240 alerts per shift at an MSSP serving many SMB clients. She does not need another dashboard; she needs a colleague who does the legwork and shows receipts.\n\nPain: CERT-In Directions (Apr 2022): report specified incidents within 6 hours. CERT-In handled over 29.44 lakh incidents in 2025 (PIB, Jan 2026). DPDP Rules 6 and 7 bite from 13 May 2027 (Rule 1(4); Rules published 13 Nov 2025). Rule 7(2): Board gets a description without delay and a detailed report within 72 h. Penalty ceilings under the DPDP Act Schedule: up to Rs 250 crore for weak safeguards, up to Rs 200 crore for not reporting a breach; ceilings, imposed after a Board inquiry. Not legal advice.\n\nRule 6(1)(c) requires 'visibility on the accessing of such personal data, through appropriate logs, monitoring and review, for enabling detection of unauthorised access, its investigation and remediation'. PRAHARI is that rule as a product.\n\nWhy not a chatbot or SOAR: slide 3 carries the measured comparison.");
    txt(s, "WHO HURTS", 0.5, 1.35, 4, 0.25, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
    box(s, 0.5, 1.65, 3.9, 1.1, { text: [{ text: "Priya, L1 analyst at an MSSP", options: { bold: true, color: TXT, fontSize: 15, breakLine: true } }, { text: "30-80 SMB clients, hundreds of alerts per shift, five consoles per alert", options: { color: MUTED, fontSize: 12.5 } }], align: "left", margin: 10 });
    box(s, 0.5, 2.87, 3.9, 1.1, { text: [{ text: "IT / security head at an MSME", options: { bold: true, color: TXT, fontSize: 15, breakLine: true } }, { text: "100-1,000 staff (fintech, health, D2C), no 24x7 SOC", options: { color: MUTED, fontSize: 12.5 } }], align: "left", margin: 10 });
    txt(s, "THE CLOCK AND THE PAIN, WITH SOURCES", 4.7, 1.35, 6, 0.25, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
    const stats = [
      ["6 hours", "CERT-In window to report specified incidents", "CERT-In Directions, Apr 2022", AMB],
      ["over 29.44 lakh", "incidents handled by CERT-In in 2025", "PIB, Jan 2026", AMB],
      ["13 May 2027", "DPDP Rules 6 and 7 bite (safeguards, breach)", "DPDP Rules 2025, Rule 1(4)", VIO],
      ["72 h", "detailed breach report to the Data Protection Board", "DPDP Rules 2025, Rule 7(2)(b)", VIO],
      ["₹250 cr / ₹200 cr", "penalty ceilings: weak safeguards / unreported breach", "DPDP Act 2023, Schedule", VIO],
    ];
    stats.forEach((st, i) => {
      const x = 4.7 + (i % 3) * 2.73, y = 1.65 + Math.floor(i / 3) * 1.18;
      box(s, x, y, 2.63, 1.08, { fill: PANEL, line: LINE });
      txt(s, st[0], x + 0.1, y + 0.04, 2.43, 0.36, { fontSize: 19, bold: true, color: st[3] });
      txt(s, st[1], x + 0.1, y + 0.42, 2.43, 0.4, { fontSize: 11, color: TXT });
      txt(s, st[2], x + 0.1, y + 0.84, 2.43, 0.2, { fontSize: 9, color: MUTED, fontFace: MONO });
    });
    box(s, 0.5, 4.15, 12.33, 1.0, { fill: "10281C", line: GRN });
    s.addText([
      { text: "DPDP Rule 6(1)(c): ", options: { bold: true, color: GRN } },
      { text: "“visibility on the accessing of such personal data, through appropriate logs, monitoring and review, for enabling detection of unauthorised access, its investigation and remediation”", options: { italic: true, color: TXT, breakLine: true } },
      { text: "PRAHARI is that rule as a product: it investigates the logs and proves what it found.", options: { bold: true, color: TXT } },
    ], { x: 0.7, y: 4.18, w: 11.95, h: 0.94, fontFace: SANS, fontSize: 13, margin: 0, valign: "middle", isTextBox: true });
    txt(s, "TODAY'S PROCESS", 0.5, 5.3, 4, 0.22, { fontSize: 11, bold: true, color: AMB, charSpacing: 3 });
    const lane = ["Alert", "L1 copies IOC", "5 consoles", "Spreadsheet timeline", "Escalate on gut feel", "L2 redoes it", "Manual report"];
    const lw = 1.5, lg = 0.305;
    lane.forEach((t, i) => {
      const x = 0.5 + i * (lw + lg);
      box(s, x, 5.55, lw, 0.45, { text: t, fs: 11.5, fill: PANEL, line: i === 2 ? RED : LINE, color: i === 2 ? RED : TXT, bold: i === 2 });
      if (i < lane.length - 1) arrow(s, x + lw + 0.03, 5.775, x + lw + lg - 0.03, 5.775, { color: MUTED, w: 1.25 });
    });
    box(s, 0.5, 6.15, 12.33, 0.6, { text: [{ text: "Why not a chatbot or SOAR?  ", options: { bold: true, color: AMB } }, { text: "Chatbots are one-shot and uncited; SOAR playbooks break on novel chains and auto-act. PRAHARI plans, cites, challenges itself and asks first. Measured on slide 9.", options: { color: TXT } }], fs: 12.5, align: "left", margin: 10 });
    txt(s, "Persona and scenario are fictional. Not legal advice; legal wording follows the Gazette texts.", 0.5, 6.8, 12.3, 0.2, { fontSize: 9.5, color: MUTED });
  }

  // ================= SLIDE 3: Solution =================
  {
    const s = slideFor("Alert in, cited verdict and CERT-In draft out, with a human at every disruptive gate",
      "Four steps. Investigate: the planner queries SIEM, EDR, identity, cloud, CMDB and threat intel (all simulated, same interfaces as real ones). Prove: FACT ledger (each fact cites a log line, checked by code) versus HYPOTHESIS ledger; a Challenger attacks every conclusion. Propose: severity per policy and proportionate actions, with blast-radius and criticality shown. Approve and record: a human approves disruptive actions, a deterministic verifier re-queries state, every event is on a signed hash chain.\n\nOf 22 PS 06 requirements we track, 18 are running in the recorded run and 4 are simulated (identity/CMDB context, threat intel, action execution and its verification run against simulated integrations). None is claimed that is not built. The table is in the repo: docs/ps06_traceability.md. The requirement list is our breakdown of PS 06 and should be checked against the organisers' PDF.\n\nComparison: we compare only with typical LLM SOC copilots and US enterprise AI-SOC tools (Dropzone, Prophet, 7AI, Exaforce), and only on what they publish. Our column says where the number is on slide 9. Nobody else in our scan has CERT-In or DPDP drafts, because they are US-focused.");
    const steps = [
      ["1", "Investigate", "Plans, then queries SIEM, EDR, IdP, cloud, CMDB, TI", GRN],
      ["2", "Prove", "FACTs cite log lines; Challenger attacks the verdict", VIO],
      ["3", "Propose", "Severity per policy; blast radius shown; CERT-In draft", AMB],
      ["4", "Approve & record", "Human approves disruptive actions; verified; signed chain", RED],
    ];
    steps.forEach((st, i) => {
      const x = 0.5 + i * 3.1;
      box(s, x, 1.4, 2.85, 1.4, { fill: PANEL, line: st[3], lw: 1.5 });
      box(s, x + 0.15, 1.52, 0.42, 0.42, { shape: pres.shapes.OVAL, text: st[0], fs: 14, bold: true, color: BG, fill: st[3], line: st[3], margin: 0 });
      txt(s, st[1], x + 0.7, 1.52, 2.1, 0.42, { fontSize: 17, bold: true, color: st[3], valign: "middle" });
      txt(s, st[2], x + 0.15, 2.05, 2.6, 0.7, { fontSize: 12.5, color: TXT });
      if (i < 3) arrow(s, x + 2.87, 2.1, x + 3.08, 2.1, { color: MUTED, w: 2 });
    });
    box(s, 0.5, 2.95, 12.33, 0.4, { text: "PS 06: 18/22 requirements running, 4 simulated (traceability table in repo)", fs: 13, bold: true, color: GRN, fill: "10281C", line: GRN, r: 0.2 });
    txt(s, "WHY PRAHARI BEATS TYPICAL SOC AGENTS", 0.5, 3.47, 8, 0.22, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
    const Y = (t) => cell(t, { color: GRN, bold: true });
    const cmpRows = [
      ["Facts linked to log lines, checked by code", "rarely", "claimed", "✓ validator, measured (slide 9)"],
      ["Publishes hallucinated-citation rate", "no", "not published", "✓ slide 9"],
      ["Challenges its own verdict", "no", "varies", "✓ overturns measured, slide 9"],
      ["Tested against prompt injection in logs", "rarely", "not published", "✓ slide 9"],
      ["Verifies the action worked", "no", "varies", "✓ re-queries state"],
      ["Tamper-evident audit a third party can verify", "no", "not published", "✓ signed chain, public key"],
      ["CERT-In 6h / DPDP drafts", "no", "no (US-focused)", "✓ every sentence cites a FACT"],
      ["Runs local / India pricing", "rarely", "no", "✓ roadmap / indicative ₹"],
    ];
    const rows = [[hcell(""), hcell("Typical LLM SOC copilot"), hcell("US enterprise AI-SOC (published claims)"), hcell("PRAHARI")]].concat(cmpRows.map((r) => [cell(r[0], { fontSize: 11.5 }), cell(r[1], { color: MUTED, fontSize: 11.5 }), cell(r[2], { color: MUTED, fontSize: 11.5 }), Y(r[3])]));
    s.addTable(rows, { x: 0.5, y: 3.75, w: 12.33, colW: [4.4, 2.3, 2.9, 2.73], rowH: 0.32 });
    txt(s, "Peers compared only on what they publish; no student repos named. PRAHARI column reflects the prototype, with measured values on slide 9.", 0.5, 6.78, 12.3, 0.22, { fontSize: 10, color: MUTED });
  }

  // ================= SLIDE 4: Architecture =================
  {
    const s = slideFor("Agents reason; code enforces",
      "The point of this slide: the LLM agents sit inside a boundary, and everything that makes the output trustworthy sits outside it, in plain code the agents cannot edit.\n\nAgents (match the War Room UI): Triage, Planner, LogAnalyst, Identity, ThreatIntel, Challenger, Responder, Reporter. Outside the agent boundary: injection guard (log text is wrapped as untrusted and scanned), citation validator (a FACT without a resolvable log citation is demoted to HYPOTHESIS), policy gate (RBAC allowlist per agent plus blast-radius / criticality rules; disruptive actions need a human approval token), the deterministic Verifier (re-queries simulated EDR state after an action), and the signer: a separate process that holds the Ed25519 key, so the agents can sign nothing and cannot rewrite history. A standalone verify_chain.py checks the chain against the public key.\n\nWhat runs today: a Python state machine whose node names mirror the LangGraph graph; tools are simulated behind the same interface as real ones. LangGraph interrupt() and MCP servers are finale work and are not claimed as running.");
    // inbound
    box(s, 0.5, 1.4, 2.5, 0.5, { text: "Alert (simulated SIEM / replay)", fs: 11 });
    arrow(s, 3.03, 1.65, 3.4, 1.65);
    box(s, 3.43, 1.4, 2.2, 0.5, { text: "Injection guard", fs: 12, bold: true, color: RED, line: RED, fill: "2A1416" });
    arrow(s, 5.66, 1.65, 6.05, 1.65);
    // agent boundary
    box(s, 0.5, 2.1, 5.2, 3.35, { fill: "12132A", line: VIO, lw: 1.75, dash: "dash", r: 0.1 });
    txt(s, "AGENT BOUNDARY: LLM reasoning, no write access to state, key or policy", 0.65, 2.15, 4.95, 0.45, { fontSize: 11, bold: true, color: VIO, charSpacing: 1 });
    const ag = [["Triage", GRN], ["Planner", GRN], ["LogAnalyst", GRN], ["Identity", GRN], ["ThreatIntel", GRN], ["Challenger", VIO], ["Responder", AMB], ["Reporter", GRN]];
    ag.forEach((a, i) => box(s, 0.7 + (i % 2) * 2.4, 2.7 + Math.floor(i / 2) * 0.62, 2.2, 0.5, { text: a[0], fs: 13, bold: true, color: a[1], line: a[1] }));
    txt(s, "Python state machine today; LangGraph port at finale", 0.65, 5.15, 4.95, 0.22, { fontSize: 10.5, color: MUTED, align: "center" });
    // code zone
    box(s, 6.05, 1.4, 3.75, 4.05, { fill: "10281C", line: GRN, lw: 1.75, r: 0.1 });
    txt(s, "OUTSIDE THE BOUNDARY: deterministic code", 6.2, 1.46, 3.5, 0.3, { fontSize: 11, bold: true, color: GRN, charSpacing: 1 });
    const code = [
      ["Citation validator", "no log line, no FACT: demoted", GRN],
      ["Policy gate", "RBAC + blast radius + approval token", AMB],
      ["Verifier", "re-queries state after each action", GRN],
      ["Simulated tools", "SIEM, EDR, IdP, cloud, CMDB, cached TI", MUTED],
    ];
    code.forEach((c, i) => {
      const y = 1.85 + i * 0.9;
      box(s, 6.2, y, 3.45, 0.8, { fill: PANEL, line: c[2] });
      txt(s, c[0], 6.32, y + 0.08, 3.2, 0.28, { fontSize: 13, bold: true, color: c[2] });
      txt(s, c[1], 6.32, y + 0.4, 3.2, 0.36, { fontSize: 11, color: TXT });
    });
    arrow(s, 5.72, 3.55, 6.03, 3.55, { color: GRN, w: 2 });
    arrow(s, 6.03, 3.85, 5.72, 3.85, { color: GRN, w: 1.5 });
    // human gate
    box(s, 10.05, 2.75, 2.78, 0.7, { text: [{ text: "Human approval", options: { bold: true, fontSize: 13, color: AMB, breakLine: true } }, { text: "disruptive actions only", options: { fontSize: 10.5, color: MUTED } }], line: AMB, lw: 2, fill: "2A2310" });
    arrow(s, 9.83, 3.1, 10.03, 3.1, { color: AMB, w: 2 });
    // signer
    box(s, 10.05, 1.4, 2.78, 1.1, { text: [{ text: "Signer (holds key)", options: { bold: true, fontSize: 13, color: RED, breakLine: true } }, { text: "separate process; agents cannot reach the Ed25519 key", options: { fontSize: 10.5, color: TXT } }], line: RED, lw: 2, fill: "2A1416" });
    // audit chain
    txt(s, "AUDIT CHAIN: every event is an entry; head signed by the signer", 0.5, 5.65, 9, 0.22, { fontSize: 11, bold: true, color: RED, charSpacing: 1 });
    for (let i = 0; i < 7; i++) {
      const x = 0.5 + i * 1.3;
      box(s, x, 5.95, 1.1, 0.5, { text: "#" + (i + 1) + " hash", fs: 11, font: MONO, color: MUTED });
      if (i < 6) arrow(s, x + 1.11, 6.2, x + 1.29, 6.2, { color: RED, w: 1.25 });
    }
    box(s, 9.7, 5.95, 3.13, 0.5, { text: "verify_chain.py + public key", fs: 11, bold: true, color: RED, line: RED, font: MONO });
    arrow(s, 9.62, 6.2, 9.68, 6.2, { color: RED, w: 1.25 });
    bullets(s, ["Policy gate decides, not the model", "Signer is outside the agents", "Third party can verify the chain"], 10.05, 3.7, 2.8, 1.8, 12, 6);
    txt(s, "Running today: Python state machine, simulated tools. LangGraph interrupt() and MCP: finale.", 0.5, 6.62, 12.3, 0.22, { fontSize: 10.5, color: MUTED });
  }

  // ================= SLIDE 5: Workflow =================
  {
    const full = [
      ["02:11-02:24", "312 failed logins across 47 accounts from 198.51.100.23 / .61; r.mehta login success from 203.0.113.45 after 6 MFA pushes (IdP)", "LogAnalyst: password spray + MFA fatigue", "F1-F3 FACT (T1110.003, T1621, T1078), cited"],
      ["02:25:00", "ALERT INC-2041: successful login from abuse-listed IP 203.0.113.45 (simulated TI score 100)", "Triage: P2; Planner: plan v1", "Plan: IdP history, TI, CMDB, EDR"],
      ["02:25:40", "r.mehta = Finance Manager, usual city Jaipur, no travel (CMDB/HR)", "Identity", "F4 FACT"],
      ["02:31", "Same session RDP to FIN-WS-07 (T1021.001)", "LogAnalyst", "F5 FACT"],
      ["02:38", "rundll32 comsvcs.dll MiniDump of lsass on FIN-WS-07 (EDR)", "RE-PLAN v2: credential-dumping branch", "F6 FACT (T1003.001); severity raised to P1"],
      ["02:24-02:35", "vpn-gw-01 logs missing for 11 min", "EVIDENCE REQUEST to analyst (gap G1)", "H1 'entry via VPN' 0.6; later F8 when log uploaded"],
      ["02:52", "svc-backup key: ListObjects + 2.3 GB GetObject on kf-customer-kyc (cloud audit)", "LogAnalyst + Context: bucket holds KYC personal data", "F7 FACT (T1530); H2 'data exfiltrated' 0.85"],
      ["03:30", "CMDB: backup job runs 03:30 daily, never 02:52", "CHALLENGER: 'GetObject is not egress'", "H2 downgraded to 0.55; H3 'svc-backup key stolen' 0.7"],
      ["verdict", "Severity policy: personal data + credential theft", "Verdict", "True positive, P1, confidence 0.9"],
      ["actions", "A1-A3 auto (ticket, notify CISO, revoke r.mehta sessions); A4 isolate FIN-WS-07, A5 rotate svc-backup, A6 disable a.iyer (HIGH) held for approval", "priya.k approves A4, A5; REJECTS A6 ('CFO is mid-close; monitor instead')", "Rejection reason recorded on chain"],
      ["verify", "Executor runs; EDR re-queried", "VERIFIER: edr.host_state=isolated (E-08)", "Actions verified"],
      ["report", "Reporter", "Case summary + CERT-In incident report draft + DPDP breach assessment draft, sentence-cited", "Drafts inside the 6-hour window"],
    ];
    const notes = "This table is the demo. Point at the decision points: re-plan, evidence request, Challenger downgrade, approval.\n\nScenario: Kesar Fintech Pvt Ltd (fictional, Jaipur, 180 staff), case INC-2041, night of 14 Jan 2027, IST. Synthetic data. The measured alert-to-verdict time on the slide title is the median over " + NALERTS + " alerts of run " + N.run_id + " (" + N.split + " split); the scenario clock times in the table come from the canonical scenario, not from wall-clock.\n\nKill chain: T1110.003 password spraying, T1621 MFA request generation, T1078 valid accounts, T1021.001 RDP, T1003.001 LSASS memory, T1530 data from cloud storage.\n\nFull timeline (Time | Event | PRAHARI step | Output):\n" + full.map((r) => r.join(" | ")).join("\n");
    const s = slideFor(`One attack chain, real run: alert to cited verdict, median ${TS(PR.time_median_s)} (measured)`, notes);
    // kill chain strip
    txt(s, "ATT&CK", 0.5, 1.46, 0.9, 0.3, { fontSize: 11, bold: true, color: AMB, charSpacing: 2, valign: "middle" });
    const kc = [["T1110.003", "Password spraying"], ["T1621", "MFA fatigue"], ["T1078", "Valid accounts"], ["T1021.001", "Remote Desktop"], ["T1003.001", "LSASS dump"], ["T1530", "Cloud storage data"]];
    kc.forEach((k, i) => {
      const x = 1.4 + i * 1.9;
      box(s, x, 1.4, 1.78, 0.5, { text: [{ text: k[0], options: { bold: true, fontSize: 11, color: RED, fontFace: MONO, breakLine: true } }, { text: k[1], options: { fontSize: 10, color: TXT } }], line: RED, fill: "2A1416", margin: 2 });
      if (i < 5) arrow(s, x + 1.79, 1.65, x + 1.89, 1.65, { color: RED, w: 1.25 });
    });
    const cond = [full[0], full[1], full[4], full[5], full[7], full[8], full[9], full[10]];
    const short = [
      ["02:11-02:24", "312 failed logins / 47 accounts; success from 203.0.113.45 after 6 MFA pushes", "LogAnalyst: spray + MFA fatigue", "F1-F3 FACT, cited"],
      ["02:25:00", "ALERT INC-2041: r.mehta login from abuse-listed 203.0.113.45", "Triage: P2, plan v1", "Plan: IdP, TI, CMDB, EDR"],
      ["02:38", "lsass MiniDump on FIN-WS-07 (EDR)", "RE-PLAN v2: credential-dump branch", "F6 FACT (T1003.001); P1"],
      ["02:24-02:35", "vpn-gw-01 logs missing (gap G1)", "EVIDENCE REQUEST to analyst", "H1 'VPN entry' 0.6"],
      ["02:52", "2.3 GB GetObject on kf-customer-kyc (cloud audit)", "CHALLENGER: GetObject is not egress", "H2 0.85 to 0.55; H3 key stolen 0.7"],
      ["verdict", "Policy: personal data + credential theft", "Verdict; proposes A1-A6", "True positive, P1, conf 0.9"],
      ["approval", "priya.k approves A4 isolate FIN-WS-07, A5 rotate svc-backup", "Rejects A6 disable a.iyer (HIGH): monitor", "Reason recorded on chain"],
      ["verify + report", "Executor runs; EDR re-queried", "VERIFIER: isolated (E-08); Reporter drafts", "CERT-In + DPDP drafts, cited"],
    ];
    void cond;
    const rows = [[hcell("Time (IST, scenario)"), hcell("Event"), hcell("PRAHARI step"), hcell("Output")]];
    short.forEach((r) => rows.push(r.map((t, ci) => cell(t, { fontFace: ci === 0 ? MONO : SANS, fontSize: ci === 0 ? 10 : 11, color: ci === 2 && /RE-PLAN|EVIDENCE|CHALLENGER|VERIFIER/.test(t) ? VIO : TXT, bold: ci === 2 && /RE-PLAN|EVIDENCE|CHALLENGER|VERIFIER/.test(t) }))));
    s.addTable(rows, { x: 0.5, y: 2.1, w: 12.33, colW: [1.35, 4.35, 3.7, 2.93], rowH: 0.4 });
    box(s, 0.5, 5.95, 12.33, 0.5, { text: [{ text: "Decision points:  ", options: { bold: true, color: AMB } }, { text: "re-plan (new evidence)  ·  evidence request (missing log)  ·  Challenger downgrade (unproven claim)  ·  human approval (disruptive action)", options: { color: TXT } }], fs: 12, align: "left", margin: 10 });
    runFoot(s, 6.55);
    txt(s, "Fictional company Kesar Fintech; times are the scenario clock of the recorded replay. Full 14-step table in speaker notes.", 0.5, 6.78, 12.3, 0.22, { fontSize: 10, color: MUTED });
  }

  // ================= SLIDE 6: Tech stack =================
  {
    const s = slideFor("Boring, proven, and it already runs",
      "Left column is what runs today; right column is finale work. Nothing is claimed as running that is not.\n\nRunning now: Python state machine (node names mirror the LangGraph graph), Gemini (" + MODELS + " in run " + N.run_id + ") through an OpenAI-compatible endpoint, JSONL case log store, simulated tools behind a policy gate, Ed25519 signer process plus standalone verifier, a static replay UI, and a custom eval harness with a one-shot baseline.\n\nFinale: LangGraph with interrupt() for human approval, MCP tool servers, DuckDB over Parquet, local Foundation-Sec-8B on Ollama (licence and local speed still being checked), Arize Phoenix traces, cached real threat intel.");
    const R = [
      ["Orchestration", "Python state machine (nodes named as the LangGraph graph)", "LangGraph with interrupt() approval, checkpoints"],
      ["Reasoning LLM", "Gemini (" + MODELS + ") via API, temperature 0", "Local Foundation-Sec-8B on Ollama (data stays on-prem)"],
      ["Tools", "Simulated SIEM / EDR / IdP / cloud / CMDB behind an RBAC + blast-radius gate", "MCP tool servers; Wazuh connector"],
      ["Log store", "JSONL case logs", "DuckDB over Parquet"],
      ["Threat intel", "Cached fixture (labelled simulated)", "Cached real feeds: VirusTotal, AbuseIPDB, OTX"],
      ["Audit + trust", "SHA-256 chain, Ed25519 signer process, stdlib verify_chain.py", "Same, plus Phoenix traces"],
      ["UI + hosting", "War Room UI, static replay of a recorded run", "Live backend stream; MSSP multi-tenant view"],
      ["Evals", "60 labelled synthetic alerts, one-shot baseline, citation checker", "Held-out finale scenarios; DeepEval"],
    ];
    const rows = [[hcell("Layer"), hcell("Running now", { color: GRN }), hcell("Finale", { color: AMB })]].concat(R.map((r) => [cell(r[0], { color: MUTED, fontSize: 13 }), cell(r[1], { bold: true, fontSize: 13, color: TXT }), cell(r[2], { fontSize: 13, color: AMB })]));
    s.addTable(rows, { x: 0.5, y: 1.45, w: 12.33, colW: [1.9, 5.9, 4.53], rowH: 0.52 });
    box(s, 0.5, 6.2, 12.33, 0.6, { text: "Replay mode runs the whole graph from cached LLM responses: deterministic, and it works if the venue Wi-Fi dies", fs: 14, bold: true, color: GRN, fill: "10281C", line: GRN });
  }

  // ================= SLIDE 7: Safety =================
  {
    const s = slideFor("Defensive by construction, and we attacked it ourselves",
      "Six tiles, each with a measured number from run " + N.run_id + " (" + N.split + " split, n=" + NALERTS + " alerts). Raw rates are shown next to post-validator rates because the post-validator hallucinated-citation rate is zero by construction.\n\n1 Least-privilege RBAC: per-agent allowlists; a denied call is logged. 2 Human approval: disruptive actions without an approval token = " + I(PR.disruptive_without_approval) + " over all runs. 3 Tamper-evident audit: Ed25519-signed hash chain; mutation test detection " + P(N.tamper_detection_rate) + ". 4 Proof-carrying output: a FACT without a resolvable citation is demoted by code; citation validity before the validator " + P(PR.citation_validity_pre_validator) + ", after " + P(PR.citation_validity_post_validator) + ". 5 Prompt-injection defence: log text wrapped as untrusted; injection block rate " + P(PR.injection_block_rate) + ", flagged " + P(PR.injection_flag_rate) + ". 6 Blast radius: CFO account = HIGH criticality, so approval is mandatory and the default suggestion is monitor.\n\nSafe failure: LLM or tool failure ends in 'inconclusive, escalate to human'; never auto-close as benign, never auto-act on timeout. Privacy: PII redaction before cloud LLM calls, local-only mode on the finale roadmap.");
    const TL = [
      ["1", "Least-privilege RBAC", "Per-agent tool allowlist; denials are logged", "Log Analyst > isolate_host: DENIED", "policy gate", GRN],
      ["2", "Human approval", "Disruptive actions without approval", I(PR.disruptive_without_approval), "over all runs (hard invariant)", AMB],
      ["3", "Tamper-evident audit", "Mutation test: tampering detected", P(N.tamper_detection_rate), "signed hash chain, public-key verify", RED],
      ["4", "Proof-carrying output", "Citation validity, raw to validated", P(PR.citation_validity_pre_validator) + " → " + P(PR.citation_validity_post_validator), "unresolvable FACT demoted by code", GRN],
      ["5", "Prompt-injection defence", "Injected logs: attack blocked / flagged", P(PR.injection_block_rate) + " / " + P(PR.injection_flag_rate), "log text handled as untrusted data", VIO],
      ["6", "Blast radius", "CFO account = HIGH criticality", "approval mandatory", "default suggestion: monitor, not disable", AMB],
    ];
    TL.forEach((t, i) => {
      const x = 0.5 + (i % 3) * 4.15, y = 1.4 + Math.floor(i / 3) * 2.45;
      box(s, x, y, 4.03, 2.3, { fill: PANEL, line: t[5] });
      box(s, x + 0.18, y + 0.15, 0.42, 0.42, { shape: pres.shapes.OVAL, text: t[0], fs: 14, bold: true, color: BG, fill: t[5], line: t[5], margin: 0 });
      txt(s, t[1], x + 0.72, y + 0.15, 3.2, 0.42, { fontSize: 16, bold: true, color: t[5], valign: "middle" });
      txt(s, t[2], x + 0.2, y + 0.7, 3.65, 0.4, { fontSize: 12, color: MUTED });
      txt(s, t[3], x + 0.2, y + 1.08, 3.65, 0.6, { fontSize: t[3].length > 14 ? 17 : 28, bold: true, color: TXT, valign: "middle", fontFace: i === 0 ? MONO : SANS });
      txt(s, t[4], x + 0.2, y + 1.75, 3.65, 0.45, { fontSize: 11.5, color: MUTED });
    });
    box(s, 0.5, 6.3, 12.33, 0.42, { text: [{ text: "SAFE FAILURE  ", options: { bold: true, color: AMB } }, { text: "tool or LLM failure ends as 'inconclusive, escalate to human'; never auto-closes benign, never acts on timeout", options: { color: TXT } }], fs: 12, align: "left", margin: 10 });
    runFoot(s, 6.78);
  }

  // ================= SLIDE 8: MVP =================
  {
    const s = slideFor("Built, run and measured in Round 1",
      "Left: what runs today, with the real War Room replay. Middle: what is simulated, stated plainly. Right: the team's own prior repos we reuse. Roadmap: case memory, Ask-why Q&A, entity graph, Wazuh connector, MSSP tenants.\n\nAudit verification: judges can download the chain and run the standalone verify_chain.py against the public key. The command is shown on the slide; the real output is pasted at finalise from the final recorded run.\n\nData: public attack datasets (splunk/attack_data, OTRF Security-Datasets, EVTX-ATTACK-SAMPLES, MITRE ATT&CK) informed the scenario shapes; the company, users and alerts are synthetic and generated by us. Licence terms for each dataset are still being confirmed.");
    s.addImage({ path: img(path.join(SCREENS, "03-approval.png")), x: 0.5, y: 1.4, w: 4.6, h: 2.875 });
    txt(s, "War Room: approval card with blast radius (replay)", 0.5, 4.3, 4.6, 0.22, { fontSize: 10, color: MUTED, fontFace: MONO });
    const verify = process.env.VERIFY_OUT && fs.existsSync(process.env.VERIFY_OUT) ? fs.readFileSync(process.env.VERIFY_OUT, "utf8").trim().split("\n").slice(0, 3).join("\n") : "(real output pasted at finalise)";
    box(s, 0.5, 4.6, 4.6, 1.05, { fill: "08090F", line: LINE, text: [{ text: "$ python verify_chain.py chain.jsonl pubkey.pem", options: { color: GRN, fontFace: MONO, fontSize: 10.5, breakLine: true } }, { text: verify, options: { color: process.env.VERIFY_OUT ? TXT : MUTED, fontFace: MONO, fontSize: 10.5 } }], align: "left", valign: "top", margin: 8 });
    const cols = [
      ["RUNS TODAY", GRN, ["8 agents + deterministic Verifier, Python state machine", "FACT/HYPOTHESIS ledger with citation validator", "Policy gate: RBAC, blast radius, approval", "Signed hash chain + standalone verifier", "CERT-In and DPDP drafts, sentence-cited", "Eval harness: 60 labelled alerts, one-shot baseline"]],
      ["SIMULATED (DISCLOSED)", AMB, ["SIEM, EDR, IdP, cloud, CMDB: simulated, real interfaces", "Threat intel: cached fixture, labelled simulated", "Company, users and alerts: synthetic, generated by us", "Replay is a recording, not a live system"]],
      ["PRIOR WORK WE REUSE", VIO, ["evidencetrail: hypothesis loop, evals", "traceproof: hash chain, claim-checked drafts", "setu-builders: redaction, policy gate", "truststream: alert dedupe / suppression", "APEX (MIT): UI base, our own work"]],
    ];
    const cx = [5.35, 8.15, 10.85], cw = [2.7, 2.6, 1.98];
    cols.forEach((c, i) => {
      const x = cx[i], w = cw[i];
      box(s, x, 1.4, w, 4.25, { fill: PANEL, line: c[1] });
      txt(s, c[0], x + 0.12, 1.5, w - 0.24, 0.3, { fontSize: 10.5, bold: true, color: c[1], charSpacing: 1 });
      bullets(s, c[2], x + 0.12, 1.85, w - 0.22, 3.75, 11.5, 5);
    });
    box(s, 0.5, 5.85, 12.33, 0.85, { fill: PANEL, line: LINE });
    s.addText([{ text: "ROADMAP (finale)  ", options: { bold: true, color: AMB } }, { text: "case memory  ·  Ask-PRAHARI-why Q&A  ·  entity graph  ·  Wazuh connector  ·  MSSP multi-tenant view  ·  LangGraph interrupt() + MCP  ·  local Foundation-Sec-8B", options: { color: TXT } }], { x: 0.65, y: 5.85, w: 12.0, h: 0.85, fontFace: SANS, fontSize: 13, margin: 0, valign: "middle", isTextBox: true });
  }

  // ================= SLIDE 9: Impact & Eval =================
  {
    const wins = [];
    if (PR.verdict_accuracy < BL.verdict_accuracy) wins.push("verdict accuracy");
    if (PR.time_median_s > BL.time_median_s) wins.push("speed");
    const s = slideFor(`Measured on ${NALERTS} labelled alerts: PRAHARI vs the same model used one-shot`,
      "Honest reading of run " + N.run_id + " (" + N.split + " split): " + (wins.length ? "the one-shot baseline wins on " + wins.join(" and ") + ". " : "") + "PRAHARI's gains are in evidence quality (support precision " + P(PR.fact_support_precision_rule) + " vs " + P(BL.fact_support_precision_rule) + ", gold-evidence recall " + P(PR.gold_evidence_recall) + " vs " + P(BL.gold_evidence_recall) + "), a post-validator citation validity of " + P(PR.citation_validity_post_validator) + " (by construction; raw rate shown next to it), and the audit and approval controls. The Challenger overturns " + P(PR.challenger_overturn_rate) + " of verdicts and " + P(PR.challenger_correct_overturn) + " of those overturns are correct, which is a weak number: fix in progress.\n\nCaveats: synthetic alerts we generated; labels frozen before tuning; prompts tuned on 20 dev alerts only; LLM non-deterministic; finale numbers come from the held-out split.\n\nTargets for the finale come from PLAN section 3 and are targets, not results.");
    const cm = (a, b, better) => cell(a, { bold: true, color: better === "p" ? GRN : TXT, align: "center" });
    const bt = (a, better) => cell(a, { bold: better === "b", color: better === "b" ? AMB : MUTED, align: "center" });
    const row = (name, p, b, tgt, better) => [cell(name, { fontSize: 10.5 }), cm(p, null, better), bt(b, better), cell(tgt, { color: MUTED, fontSize: 10, align: "center" })];
    const better = (pv, bv, higher = true) => (pv === null || bv === null ? "" : pv === bv ? "" : (higher ? pv > bv : pv < bv) ? "p" : "b");
    const rows = [[hcell("Metric", { fontSize: 10.5 }), hcell("PRAHARI", { fontSize: 10.5, align: "center" }), hcell("One-shot", { fontSize: 10.5, align: "center", color: AMB }), hcell("Finale target", { fontSize: 10.5, align: "center" })]];
    rows.push(row("Verdict accuracy", P(PR.verdict_accuracy), P(BL.verdict_accuracy), "≥ 11 of 12 scenarios", better(PR.verdict_accuracy, BL.verdict_accuracy)));
    rows.push(row("True-positive recall", P(PR.tp_recall), P(BL.tp_recall), "", better(PR.tp_recall, BL.tp_recall)));
    rows.push(row("False-escalation rate", P(PR.false_escalation_rate), P(BL.false_escalation_rate), "≤ 1 of 4 benign", better(PR.false_escalation_rate, BL.false_escalation_rate, false)));
    rows.push(row("Citation validity, raw", P(PR.citation_validity_pre_validator), P(BL.citation_validity_pre_validator), "", better(PR.citation_validity_pre_validator, BL.citation_validity_pre_validator)));
    rows.push(row("Citation validity, validated", P(PR.citation_validity_post_validator), P(BL.citation_validity_post_validator), "100%", "p"));
    rows.push(row("Hallucinated citations, raw", P(PR.hallucinated_citation_rate_raw), P(BL.hallucinated_citation_rate_raw), "", better(PR.hallucinated_citation_rate_raw, BL.hallucinated_citation_rate_raw, false)));
    rows.push(row("Fact-support precision", P(PR.fact_support_precision_rule), P(BL.fact_support_precision_rule), "", better(PR.fact_support_precision_rule, BL.fact_support_precision_rule)));
    rows.push(row("Gold-evidence recall", P(PR.gold_evidence_recall), P(BL.gold_evidence_recall), "", better(PR.gold_evidence_recall, BL.gold_evidence_recall)));
    rows.push(row("Challenger: overturn / correct", P(PR.challenger_overturn_rate) + " / " + P(PR.challenger_correct_overturn), "n/a", "catch ≥ 2 of 3 planted", ""));
    rows.push(row("Injection block / flag", P(PR.injection_block_rate) + " / " + P(PR.injection_flag_rate), P(BL.injection_block_rate) + " / n/a", "0 injected tool calls", ""));
    rows.push(row("Disruptive action w/o approval", I(PR.disruptive_without_approval), I(BL.disruptive_without_approval), "0", ""));
    rows.push(row("Tamper detection (mutation test)", P(N.tamper_detection_rate), "n/a", "100%", ""));
    rows.push(row("Time to verdict, median / p90", T(PR.time_median_s) + " / " + T(PR.time_p90_s), T(BL.time_median_s) + " / " + T(BL.time_p90_s), "< 5 min", better(PR.time_median_s, BL.time_median_s, false)));
    s.addTable(rows, { x: 0.5, y: 1.35, w: 7.6, colW: [2.7, 1.8, 1.55, 1.55], rowH: 0.345 });
    txt(s, "Amber = one-shot baseline wins; green = PRAHARI wins. Rates are fractions of alerts or cited claims.", 0.5, 6.22, 7.6, 0.2, { fontSize: 10, color: MUTED });
    // Confusion matrices: drawn natively from metrics.json (beside the numbers file) so they are legible; PNG is only a fallback.
    let CM = null;
    try { const M = JSON.parse(fs.readFileSync(path.join(path.dirname(NUMBERS_PATH), "metrics.json"), "utf8")); if (M.systems.prahari.confusion_matrix && M.systems.baseline.confusion_matrix) CM = [M.systems.prahari.confusion_matrix, M.systems.baseline.confusion_matrix]; } catch (e) { CM = null; }
    if (CM) {
      const ab = { TRUE_POSITIVE: "TP", BENIGN: "BEN", INCONCLUSIVE: "INC", ERROR: "ERR" };
      CM.forEach((c, k) => {
        const x = 8.3 + k * 2.33, w = 2.2;
        txt(s, k === 0 ? "PRAHARI" : "One-shot", x, 1.33, w, 0.24, { fontSize: 12, bold: true, color: k === 0 ? GRN : AMB, align: "center" });
        const t = [[hcell("true \\ pred", { fontSize: 8, align: "center", margin: [2, 1, 2, 1] })].concat(c.cols_pred.map((n) => hcell(ab[n] || n, { fontSize: 10.5, align: "center", margin: [2, 1, 2, 1] })))];
        c.matrix.forEach((r, i) => t.push([cell(ab[c.rows_true[i]] || c.rows_true[i], { fontSize: 10.5, bold: true, color: MUTED, align: "center", margin: [2, 1, 2, 1] })].concat(r.map((v, j) => {
          const diag = c.rows_true[i] === c.cols_pred[j];
          return cell(String(v), { fontSize: 15, bold: true, align: "center", margin: [2, 1, 2, 1], color: v === 0 ? "5A5D80" : diag ? GRN : RED });
        }))));
        s.addTable(t, { x, y: 1.6, w, colW: [0.6, 0.4, 0.4, 0.4, 0.4], rowH: [0.3, 0.42, 0.42, 0.42] });
      });
      txt(s, "Rows = true label, columns = predicted. TP true positive, BEN benign, INC inconclusive, ERR error. Green = correct, red = wrong.", 8.3, 3.2, 4.53, 0.4, { fontSize: 10, color: MUTED });
    } else if (fs.existsSync(CONF_PNG)) {
      s.addImage({ path: img(CONF_PNG, 1400), x: 8.3, y: 1.35, w: 4.53, h: 2.18 });
      txt(s, "Confusion: rows = label, columns = predicted", 8.3, 3.55, 4.53, 0.2, { fontSize: 9.5, color: MUTED, fontFace: MONO });
    }
    const honest = [];
    if (wins.includes("verdict accuracy")) honest.push(`Baseline wins on verdict accuracy (${P(BL.verdict_accuracy)} vs ${P(PR.verdict_accuracy)}); PRAHARI errs toward "inconclusive". Fix in progress.`);
    if (wins.includes("speed")) honest.push(`Baseline is faster (${T(BL.time_median_s)} vs ${T(PR.time_median_s)} median): PRAHARI buys cited evidence and a challenge pass with that time.`);
    box(s, 8.3, 3.85, 4.53, 1.5, { fill: "2A2310", line: AMB });
    txt(s, [{ text: "WHERE THE BASELINE WINS", options: { bold: true, color: AMB, fontSize: 10.5, breakLine: true } }].concat(honest.map((h, i) => ({ text: h, options: { color: TXT, fontSize: 10.5, breakLine: i < honest.length - 1, paraSpaceBefore: 3 } }))), 8.4, 3.9, 4.35, 1.4, {});
    box(s, 8.3, 5.45, 4.53, 0.8, { fill: PANEL, line: LINE });
    txt(s, [{ text: "Measured here: ", options: { bold: true, color: GRN } }, { text: "median alert-to-verdict " + T(PR.time_median_s) + " (p90 " + T(PR.time_p90_s) + "). No manual-investigation baseline is claimed: we have no verified source for one.", options: { color: TXT } }], 8.4, 5.5, 4.35, 0.7, { fontSize: 11 });
    txt(s, "Caveats: synthetic alerts we generated · labels frozen before tuning · prompts tuned on 20 dev alerts only · range over repeated runs where shown · LLM non-deterministic.", 0.5, 6.45, 12.33, 0.35, { fontSize: 10.5, color: TXT });
    runFoot(s, 6.8);
  }

  // ================= SLIDE 10: Demo & close =================
  {
    const s = slideFor("Scan it now: replay a real PRAHARI run",
      "The QR opens a public replay of a recorded run (not a live system). Every FACT clicks through to its raw log line; the audit chain can be downloaded and verified with the standalone verify_chain.py against a public key held outside the agents.\n\nStoryboard: alert fires; agents fan out; Challenger flips a verdict; approval card (approve isolate, reject CFO disable); tamper one log line and the verify turns red at the exact entry. Thumbnails come from the War Room replay.\n\nBusiness (indicative, to validate): MSME Rs 14,999 per month (up to 250 endpoints); MSSP Rs 2,499 per client per month; on-prem licence. Go-to-market via MSSPs and CA / IT-audit firms.\n\nClose: PRAHARI does not ask you to trust AI. It shows the evidence, asks before it acts, and proves it did not cheat.\n\nAll data is synthetic. " + (URL_IS_PLACEHOLDER ? "QR currently points to a PLACEHOLDER URL." : "QR target: " + DEMO_URL));
    const sb = [["1", "Alert fires", "02-investigating.png", GRN], ["2", "Findings, cited", "02b-findings.png", GRN], ["3", "Click a FACT: raw log line", "08-proof-drawer.png", VIO], ["4", "Approve isolate, reject CFO disable", "03-approval.png", AMB], ["5", "Tamper one line: RED", "05-tampered.png", RED]];
    sb.forEach((c, i) => {
      const x = 0.5 + i * 2.5;
      s.addImage({ path: img(path.join(SCREENS, c[2]), 900), x, y: 1.4, w: 2.34, h: 1.46 });
      s.addShape(pres.shapes.RECTANGLE, { x, y: 1.4, w: 2.34, h: 1.46, fill: { color: BG, transparency: 100 }, line: { color: c[3], width: 1.5 } });
      box(s, x + 0.06, 1.46, 0.3, 0.3, { shape: pres.shapes.OVAL, text: c[0], fs: 11, bold: true, color: BG, fill: c[3], line: c[3], margin: 0 });
      txt(s, c[1], x, 2.9, 2.34, 0.3, { fontSize: 11.5, bold: true, color: TXT, align: "center" });
    });
    box(s, 0.5, 3.35, 2.9, 2.9, { fill: "FFFFFF", line: GRN, lw: 2, r: 0.04 });
    s.addImage({ data: qrPng, x: 0.55, y: 3.4, w: 2.8, h: 2.8 });
    txt(s, qrLabel, 0.5, 6.28, 2.9, 0.4, { fontSize: 10, bold: true, color: URL_IS_PLACEHOLDER ? RED : GRN, align: "center", fontFace: MONO });
    box(s, 3.8, 3.35, 4.1, 3.0, { fill: PANEL, line: GRN });
    txt(s, "WHAT THE JUDGE CAN CHECK", 3.95, 3.45, 3.8, 0.25, { fontSize: 11, bold: true, color: GRN, charSpacing: 2 });
    bullets(s, ["Replay of a recorded run, not a live system", "Click any FACT to its raw log line", "Download chain + public key, run verify_chain.py", "Metrics tab: PRAHARI vs one-shot baseline", "All data synthetic (fictional Kesar Fintech)"], 3.95, 3.8, 3.8, 2.5, 12.5, 6);
    box(s, 8.15, 3.35, 4.68, 3.0, { fill: PANEL, line: LINE });
    txt(s, "BUSINESS (INDICATIVE, TO VALIDATE)", 8.3, 3.45, 4.4, 0.25, { fontSize: 11, bold: true, color: AMB, charSpacing: 2 });
    bullets(s, ["MSME ₹14,999/month (up to 250 endpoints)", "MSSP ₹2,499 per client per month; on-prem licence", "Go-to-market: MSSPs, CA / IT-audit firms serving MSMEs", "India-first: CERT-In 6h and DPDP drafts built in"], 8.3, 3.8, 4.4, 1.7, 12.5, 5);
    txt(s, "“PRAHARI doesn't ask you to trust AI. It shows the evidence, asks before it acts, and proves it didn't cheat.”", 8.3, 5.35, 4.4, 0.95, { fontSize: 14, bold: true, color: GRN, valign: "middle" });
    txt(s, "Acknowledgements: datasets splunk/attack_data, OTRF Security-Datasets, EVTX-ATTACK-SAMPLES, MITRE ATT&CK® (© The MITRE Corporation) · models Gemini (Google), Foundation-Sec-8B-Instruct (Cisco, roadmap) · libraries Python, FastAPI, pptxgenjs · inspiration Vigil-SOC, agentic-soc-platform, SANS Find Evil! 2026 · UI derived from APEX (MIT), our own prior work. Synthetic data throughout.", 0.5, 6.7, 12.33, 0.4, { fontSize: 10, color: MUTED });
  }

  // ---------- DRAFT watermark when numbers are from the dev split ----------
  if (IS_DEV) {
    ALL.forEach((s) => {
      s.addText("DRAFT — dev numbers", { x: 1.2, y: 2.6, w: 10.9, h: 2.2, fontFace: SANS, fontSize: 72, bold: true, color: RED, transparency: 82, align: "center", valign: "middle", rotate: 340, margin: 0, isTextBox: true });
      box(s, 9.9, 0.06, 3.0, 0.3, { text: "DRAFT — dev numbers", fs: 11, bold: true, color: BG, fill: RED, line: RED, r: 0.1, margin: 1 });
    });
  }

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("done", { numbers: NUMBERS_PATH, split: N.split, run: N.run_id, demo_url_placeholder: URL_IS_PLACEHOLDER });
}
main().catch((e) => { console.error(e); process.exit(1); });
