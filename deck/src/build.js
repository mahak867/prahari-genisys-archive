const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/b13c8d80-a58f-4ab9-8048-8a2214a0afce_f240f51a-d1dd-4eef-be04-8f32f33cd2b5/pptx/scripts/apply_theme.js");

const BG = "0E0F1D", PANEL = "16172A", LINE = "2B2E4C", TXT = "E8E9F6", MUTED = "A3A5C7";
const GRN = "4ADE80", AMB = "FBBF24", RED = "F87171", VIO = "8B7FE8";
const SANS = "Calibri", MONO = "Courier New";
const OUT = "/home/user/genisys/deck/ZeroTrustIssues_PRAHARI_PS06_GENISYS27.pptx";
const D = "/tmp/claude-0/-home-user/ccdafb93-6b0b-537e-893a-665d7a081e11/scratchpad/b/";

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
pres.defineSlideMaster({
  title: "BODY", background: { color: BG }, objects: footerObjs, slideNumber: num,
});
pres.defineSlideMaster({
  title: "COVER", background: { color: BG }, objects: footerObjs, slideNumber: num,
});

// ---------- helpers ----------
function box(s, x, y, w, h, o = {}) {
  const shape = o.shape || pres.shapes.ROUNDED_RECTANGLE;
  const opt = { x, y, w, h, fill: { color: o.fill || PANEL }, line: { color: o.line || LINE, width: o.lw || 1 }, objectName: o.name };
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
  return s;
};
const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontFace: SANS, fontSize: 11, color: TXT, valign: "middle", fill: { color: PANEL }, border: { type: "solid", pt: 0.75, color: LINE }, margin: [2, 6, 2, 6] }, o) });
const hcell = (t) => cell(t, { bold: true, color: GRN, fill: { color: "1D1F38" }, fontSize: 11 });

// ================= SLIDE 1: Title =================
{
  const s = pres.addSlide({ masterName: "COVER" });
  s.addNotes("We picked the hardest problem statement on purpose. Security is where agents must be right and provably right.\n\nPRAHARI (Hindi/Sanskrit: sentinel, the guard on watch) is our name for PS 06 'Sentinel: An Agentic SOC Analyst'. One problem statement only: PS 06.\n\nProposition: an agentic SOC analyst for Indian MSMEs and MSSPs. It investigates alerts like a senior analyst, proves every finding with log evidence, asks a human before any disruptive action, and drafts the CERT-In report before the 6-hour clock runs out.\n\nTeam: Zero Trust Issues, Chennai Institute of Technology. Mahak Fahad (Team Lead, Agents & Orchestration), Roshini R (Pitch & Product), Kanish Karthikeyan (Security Data & Audit Chain), Annika Meril Babu (Frontend & War Room UI). Previously shipped by the team: an investigation agent with an eval harness, a hash-chained audit log, and a streaming alert-suppression pipeline.\n\nThe screenshot is the working prototype UI (scripted demo replay), not a production deployment.");
  box(s, 0.6, 0.75, 4.3, 0.42, { text: "PRAHARI  ·  built for PS 06 Sentinel", fs: 14, bold: true, color: GRN, fill: "10281C", line: GRN, r: 0.2, font: SANS });
  s.addText([{ text: "प्रहरी  ", options: { fontFace: "Nirmala UI", color: VIO, bold: true } }, { text: "PRAHARI", options: { fontFace: SANS, color: TXT, bold: true, charSpacing: 6 } }], { x: 0.6, y: 1.35, w: 6.6, h: 0.6, fontSize: 28, margin: 0, isTextBox: true });
  s.addText("The AI SOC analyst that proves its work", { x: 0.6, y: 2.0, w: 6.6, h: 1.7, fontFace: SANS, fontSize: 40, bold: true, color: TXT, valign: "top", margin: 0, isTextBox: true, objectName: "Title" });
  txt(s, "An agentic SOC analyst for Indian MSMEs and MSSPs: investigates like a senior analyst, cites evidence for every finding, asks before any disruptive action, drafts your CERT-In report inside the 6-hour window.", 0.6, 3.75, 6.6, 1.3, { fontSize: 16, color: MUTED });
  txt(s, "TEAM  ZERO TRUST ISSUES", 0.6, 5.2, 6.6, 0.3, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
  const team = [["Mahak Fahad", "Team Lead · Agents & Orchestration"], ["Roshini R", "Pitch & Product"], ["Kanish Karthikeyan", "Security Data & Audit Chain"], ["Annika Meril Babu", "Frontend & War Room UI"]];
  team.forEach((m, i) => {
    const x = 0.6 + (i % 2) * 3.35, y = 5.55 + Math.floor(i / 2) * 0.62;
    box(s, x, y, 3.25, 0.55, { fill: PANEL, line: LINE });
    s.addText([{ text: m[0], options: { bold: true, color: TXT, fontSize: 13, breakLine: true } }, { text: m[1], options: { color: MUTED, fontSize: 10.5 } }], { x: x + 0.1, y, w: 3.1, h: 0.55, margin: 0, valign: "middle", fontFace: SANS, isTextBox: true });
  });
  txt(s, "Chennai Institute of Technology, Chennai", 0.6, 6.82, 6.6, 0.22, { fontSize: 10.5, color: MUTED });
  s.addImage({ path: D + "hero.jpg", x: 7.55, y: 1.45, w: 5.28, h: 3.3 });
  s.addShape(pres.shapes.RECTANGLE, { x: 7.55, y: 1.45, w: 5.28, h: 3.3, fill: { color: BG, transparency: 100 }, line: { color: LINE, width: 1 } });
  txt(s, "Prototype preview (scripted demo)", 7.55, 4.82, 5.28, 0.25, { fontSize: 11, color: MUTED, fontFace: MONO, align: "center" });
  const chips = [["Cites every fact", GRN], ["Challenges itself", VIO], ["Human-approved actions", AMB], ["Tamper-evident audit", RED]];
  chips.forEach((c, i) => box(s, 7.55 + (i % 2) * 2.7, 5.35 + Math.floor(i / 2) * 0.55, 2.58, 0.45, { text: c[0], fs: 13, bold: true, color: c[1], fill: PANEL, line: c[1], r: 0.2 }));
}

// ================= SLIDE 2: Problem =================
{
  const s = slideFor("Indian SOCs drown in alerts, and the clock is now regulatory",
    "Walk through Priya, an L1 analyst at a Pune MSSP who has about 240 alerts per shift. She does not need another dashboard. She needs a colleague who does the legwork and shows receipts.\n\nWho hurts: L1/L2 analysts at an MSSP serving 30-80 SMB clients; and the IT/security head at a 100-1,000 employee MSME (fintech, health, D2C) with no 24x7 SOC.\n\nPain, with sources as reported: 76% of SOC leaders cite alert fatigue as the top challenge (Cybersecurity Insiders, 2025). About 70 minutes to investigate one alert, 56 minutes before any action (The Hacker News, 2025). CERT-In handled about 29.44 lakh incidents in 2025 versus 22.68 lakh in 2024 (as reported; we are re-checking the primary source). CERT-In directions of April 2022 require reporting specified incidents within 6 hours. DPDP Rules were notified in Nov 2025 with security-safeguard and breach-notification duties expected from about May 2027 and penalties up to Rs 250 crore under the Act; we are confirming exact commencement dates and cite them as expected, not final.\n\nToday's process: alert, L1 copies the IOC, opens five consoles (SIEM, EDR, IdP, cloud, threat-intel site), builds a spreadsheet timeline, escalates on gut feel, L2 redoes it, then a manual report.\n\nWhy not a chatbot or SOAR: chatbots are one-shot, hallucinate IOCs, have no action safety and no audit. SOAR playbooks are fixed if-then, break on novel chains, auto-act with no proportionality judgement and their logs can be edited. Prahari plans, re-plans, cites, asks for missing evidence, needs human approval for disruptive actions and keeps a hash-chained trail.");
  // personas
  txt(s, "WHO HURTS", 0.5, 1.4, 4, 0.25, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
  box(s, 0.5, 1.72, 4.0, 1.12, { text: [{ text: "L1/L2 analyst at an MSSP", options: { bold: true, color: TXT, fontSize: 15, breakLine: true } }, { text: "Serves 30-80 SMB clients, hundreds of alerts per shift", options: { color: MUTED, fontSize: 13 } }], align: "left", margin: 10 });
  box(s, 0.5, 2.96, 4.0, 1.12, { text: [{ text: "IT / security head at an MSME", options: { bold: true, color: TXT, fontSize: 15, breakLine: true } }, { text: "100-1,000 staff (fintech, health, D2C), no 24x7 SOC", options: { color: MUTED, fontSize: 13 } }], align: "left", margin: 10 });
  // stats grid
  txt(s, "PAIN, WITH SOURCES", 4.8, 1.4, 5, 0.25, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
  const stats = [
    ["76%", "of SOC leaders cite alert fatigue as top challenge", "Cybersecurity Insiders, 2025", RED],
    ["~70 min", "to investigate one alert; 56 min before any action", "The Hacker News, 2025", RED],
    ["6 hours", "CERT-In window to report specified incidents", "CERT-In directions, Apr 2022", AMB],
    ["29.44 lakh", "incidents handled by CERT-In in 2025 (22.68 lakh in 2024)", "CERT-In, as reported", AMB],
    ["~May 2027", "DPDP security and breach-notification duties begin", "DPDP Rules 2025 (to confirm)", VIO],
    ["up to ₹250 cr", "DPDP Act penalty ceiling", "DPDP Act (to confirm)", VIO],
  ];
  stats.forEach((st, i) => {
    const x = 4.8 + (i % 3) * 2.73, y = 1.72 + Math.floor(i / 3) * 1.24;
    box(s, x, y, 2.63, 1.12, { fill: PANEL, line: LINE });
    txt(s, st[0], x + 0.1, y + 0.05, 2.43, 0.4, { fontSize: 20, bold: true, color: st[3], fontFace: SANS });
    txt(s, st[1], x + 0.1, y + 0.45, 2.43, 0.42, { fontSize: 11, color: TXT });
    txt(s, st[2], x + 0.1, y + 0.87, 2.43, 0.22, { fontSize: 9, color: MUTED, fontFace: MONO });
  });
  // swimlane
  txt(s, "TODAY'S PROCESS", 0.5, 4.25, 4, 0.25, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
  const lane = ["Alert", "L1 copies IOC", "5 consoles", "Spreadsheet timeline", "Escalate on gut feel", "L2 redoes it", "Manual report"];
  const lw = 1.5, lg = 0.305;
  lane.forEach((t, i) => {
    const x = 0.5 + i * (lw + lg);
    box(s, x, 4.55, lw, 0.55, { text: t, fs: 12, fill: PANEL, line: i === 2 ? RED : LINE, color: i === 2 ? RED : TXT, bold: i === 2 });
    if (i < lane.length - 1) arrow(s, x + lw + 0.03, 4.825, x + lw + lg - 0.03, 4.825, { color: MUTED, w: 1.25 });
  });
  // comparison
  txt(s, "WHY NOT A CHATBOT OR FIXED AUTOMATION?", 0.5, 5.3, 8, 0.25, { fontSize: 12, bold: true, color: AMB, charSpacing: 3 });
  const cmp = [["Chatbot over logs", "One-shot, hallucinates IOCs, no action safety, no audit", RED], ["SOAR playbooks", "Fixed if-then, breaks on novel chains, editable logs", AMB], ["PRAHARI", "Plans, re-plans, cites, asks for evidence, human-approved, hash-chained", GRN]];
  cmp.forEach((c, i) => {
    const x = 0.5 + i * 4.15;
    box(s, x, 5.6, 4.03, 1.3, { fill: i === 2 ? "10281C" : PANEL, line: c[2] });
    txt(s, c[0], x + 0.15, 5.68, 3.7, 0.3, { fontSize: 15, bold: true, color: c[2] });
    txt(s, c[1], x + 0.15, 6.02, 3.7, 0.8, { fontSize: 13, color: TXT });
  });
}

// ================= SLIDE 3: Solution =================
{
  const s = slideFor("PRAHARI investigates, proves, proposes, and waits for you",
    "Every requirement in PS 06 maps to a component; the full traceability table is in our repo.\n\nFour steps. Investigate: the orchestrator plans an investigation and queries SIEM, EDR, identity, cloud, CMDB and threat intel. Prove: a FACT ledger (each fact links to a log line) versus a HYPOTHESIS ledger (confidence 0-1); a Challenger agent attacks every conclusion. Propose: severity per the customer's own policy and proportionate actions (ticket, notify, account verification, isolation). Approve and record: a human approves disruptive actions, execution is verified, and every step goes on a tamper-evident hash chain.\n\nPS 06 coverage grid (all mapped): ingest alerts; dynamic plan; triage, log analysis, identity/context, threat intel, summarisation and response coordination agents; correlate, timeline, affected entities; facts vs hypotheses; request missing evidence; severity per policy; proportionate actions; verify execution; auditable immutable logs; least-privilege RBAC; human approval; safe failure; strictly defensive scope; simulated integrations disclosed.\n\nDifferentiators: cites every fact, challenges itself, asks for missing evidence, human-approved actions, tamper-evident audit, CERT-In/DPDP draft in one click, runs local so data never leaves the premises.");
  const steps = [
    ["1", "Investigate", "Plans, then queries SIEM, EDR, IdP, cloud, CMDB, threat intel", GRN],
    ["2", "Prove", "FACTs cite log lines; HYPOTHESES carry confidence; Challenger attacks both", VIO],
    ["3", "Propose", "Severity per your policy; proportionate actions only", AMB],
    ["4", "Approve & record", "Human approves disruptive actions; verified; hash-chained", RED],
  ];
  steps.forEach((st, i) => {
    const x = 0.5 + i * 3.1;
    box(s, x, 1.5, 2.85, 2.1, { fill: PANEL, line: st[3], lw: 1.5 });
    box(s, x + 0.18, 1.68, 0.5, 0.5, { shape: pres.shapes.OVAL, text: st[0], fs: 16, bold: true, color: BG, fill: st[3], line: st[3], margin: 0 });
    txt(s, st[1], x + 0.82, 1.7, 1.95, 0.45, { fontSize: 18, bold: true, color: st[3], valign: "middle" });
    txt(s, st[2], x + 0.18, 2.4, 2.5, 1.1, { fontSize: 14, color: TXT });
    if (i < 3) arrow(s, x + 2.87, 2.55, x + 3.08, 2.55, { color: MUTED, w: 2 });
  });
  const chips = ["Cites every fact", "Challenges itself", "Asks for missing evidence", "Human-approved actions", "Tamper-evident audit", "CERT-In/DPDP draft in 1 click", "Runs local"];
  const cw = [1.75, 1.85, 2.5, 2.25, 2.1, 2.9, 1.2]; // sum 14.55 -> two rows
  let cx = 0.5, cy = 3.85;
  chips.forEach((c, i) => {
    const w = c.length * 0.1 + 0.45;
    if (cx + w > 12.85) { cx = 0.5; cy += 0.5; }
    box(s, cx, cy, w, 0.4, { text: c, fs: 12, color: GRN, fill: "10281C", line: GRN, r: 0.2, bold: true });
    cx += w + 0.15;
  });
  txt(s, "PS 06 COVERAGE: every requirement mapped to a component", 0.5, 4.95, 9, 0.25, { fontSize: 12, bold: true, color: AMB, charSpacing: 2 });
  const grp = [
    ["Ingest & plan", "ingest alerts · dynamic plan"],
    ["Investigate", "triage · log analysis · identity · threat intel"],
    ["Correlate", "timeline · entities · facts vs hypotheses"],
    ["Decide", "severity per policy · evidence requests · proportionate actions"],
    ["Control", "RBAC · human approval · verify execution"],
    ["Trust", "audit · immutable logs · safe failure · defensive only"],
  ];
  grp.forEach((g, i) => {
    const x = 0.5 + (i % 3) * 4.15, y = 5.27 + Math.floor(i / 3) * 0.86;
    box(s, x, y, 4.03, 0.76, { fill: PANEL, line: LINE });
    txt(s, "✓", x + 0.12, y + 0.05, 0.3, 0.3, { fontSize: 16, bold: true, color: GRN });
    txt(s, g[0], x + 0.45, y + 0.06, 3.5, 0.26, { fontSize: 13, bold: true, color: TXT });
    txt(s, g[1], x + 0.45, y + 0.33, 3.5, 0.4, { fontSize: 11, color: MUTED });
  });
}

// ================= SLIDE 4: Architecture =================
{
  const s = slideFor("One orchestrator, seven specialists, least-privilege tools, humans at the gates",
    "Emphasise that the orchestrator decides which agent to call next based on evidence. It is not a fixed pipeline.\n\nFlow: alert sources (SIEM webhook, Wazuh, CSV replay) go through the ingest and normaliser (OCSF/ECS) into the Orchestrator/Planner (LangGraph) which owns the plan and a shared case state (alerts, entities, facts, hypotheses, timeline, plan, budget). It dispatches seven specialist agents: Triage, Log Analyst, Identity & Asset Context, Threat Intel, Challenger (devil's advocate), Reporter and Response Coordinator. Agents reach the world only through MCP tool servers (siem, edr, idp, cloud, cmdb, ti, ticket, notify, response) behind an RBAC policy gate.\n\nColour legend: green = read-only tools, amber = write / low impact, red = disruptive and approval required. The Response Coordinator can only propose; the disruptive 'response' server is reachable only through the human approval gate, implemented as a LangGraph interrupt(), so the graph cannot physically reach the executor without it.\n\nState is checkpointed so any investigation can be replayed step by step. Every LLM call, tool call and decision is appended to a SHA-256 hash chain.");
  // row1
  box(s, 0.5, 1.45, 3.3, 0.5, { text: "Alert sources: SIEM webhook · Wazuh · CSV replay", fs: 11 });
  arrow(s, 3.83, 1.7, 4.17, 1.7);
  box(s, 4.2, 1.45, 2.6, 0.5, { text: "Ingest + Normaliser (OCSF/ECS)", fs: 11 });
  arrow(s, 5.5, 1.97, 5.5, 2.2);
  // agents
  const ag = ["Triage", "Log Analyst", "Identity & Asset Context", "Threat Intel", "Challenger", "Reporter", "Response Coordinator"];
  const aCol = [GRN, GRN, GRN, GRN, VIO, GRN, AMB];
  ag.forEach((a, i) => {
    const y = 2.2 + i * 0.435;
    box(s, 0.5, y, 2.25, 0.38, { text: a, fs: 11, line: aCol[i], bold: i === 4 || i === 6, color: i === 4 ? VIO : i === 6 ? AMB : TXT });
    arrow(s, 3.3, 2.6, 2.78, y + 0.19, { color: LINE, w: 1, noHead: false });
  });
  txt(s, "7 specialist agents", 0.5, 5.28, 2.25, 0.22, { fontSize: 10, color: MUTED, align: "center" });
  // orchestrator + state
  box(s, 3.3, 2.2, 2.7, 0.85, { text: [{ text: "Orchestrator / Planner", options: { bold: true, fontSize: 14, color: GRN, breakLine: true } }, { text: "LangGraph · plan · select · re-plan", options: { fontSize: 10.5, color: MUTED } }], line: GRN, lw: 2 });
  arrow(s, 4.65, 3.07, 4.65, 3.3);
  s.addText([{ text: "Shared Case State", options: { bold: true, fontSize: 12, color: TXT, breakLine: true } }, { text: "facts · hypotheses · timeline · plan · budget", options: { fontSize: 10, color: MUTED } }], { shape: pres.shapes.CAN, x: 3.3, y: 3.32, w: 2.7, h: 1.1, fill: { color: PANEL }, line: { color: VIO, width: 1.5 }, align: "center", valign: "middle", fontFace: SANS, margin: 2 });
  // approval gate
  arrow(s, 2.78, 4.99, 3.28, 4.99, { color: AMB, w: 2 });
  box(s, 3.3, 4.62, 2.7, 0.75, { text: [{ text: "Human approval gate", options: { bold: true, fontSize: 12, color: AMB, breakLine: true } }, { text: "LangGraph interrupt()", options: { fontSize: 10.5, color: MUTED } }], line: AMB, lw: 2, fill: "2A2310" });
  arrow(s, 6.03, 4.99, 6.67, 4.99, { color: RED, w: 2 });
  // MCP panel
  box(s, 6.7, 2.2, 2.95, 3.17, { fill: "12132A", line: LINE });
  txt(s, [{ text: "MCP tool servers", options: { bold: true, color: TXT, fontSize: 12, breakLine: true } }, { text: "RBAC policy gate · allowlist per agent", options: { color: MUTED, fontSize: 10 } }], 6.82, 2.25, 2.75, 0.5, {});
  const tools = [["siem", GRN], ["edr", GRN], ["idp", GRN], ["cloud", GRN], ["cmdb", GRN], ["ti", GRN], ["ticket", AMB], ["notify", AMB]];
  tools.forEach((t, i) => box(s, 6.82 + (i % 2) * 1.4, 2.85 + Math.floor(i / 2) * 0.46, 1.33, 0.38, { text: t[0], fs: 11, font: MONO, color: t[1], line: t[1] }));
  box(s, 6.82, 4.8, 2.73, 0.4, { text: "response (isolate/revoke)", fs: 10.5, font: MONO, color: RED, line: RED, fill: "2A1416" });
  arrow(s, 6.03, 2.62, 6.67, 2.62);
  // audit
  box(s, 0.5, 5.8, 2.1, 0.55, { text: "Audit chain (SHA-256)", fs: 11, bold: true, color: RED, line: RED });
  for (let i = 0; i < 6; i++) {
    const x = 2.85 + i * 1.1;
    box(s, x, 5.8, 0.95, 0.55, { text: "#" + (i + 1) + "\n9a5" + i + "…", fs: 10, font: MONO, color: MUTED });
    if (i < 5) arrow(s, x + 0.96, 6.075, x + 1.09, 6.075, { color: RED, w: 1.25 });
  }
  arrow(s, 1.6, 5.52, 1.6, 5.78, { color: RED, w: 1.5 });
  arrow(s, 8.17, 5.4, 8.17, 5.78, { color: RED, w: 1.5 });
  txt(s, "every agent step and tool call is appended", 2.85, 6.42, 6.6, 0.25, { fontSize: 10.5, color: MUTED });
  // bullets + legend
  bullets(s, ["Agents get only the tools in their RBAC row", "Disruptive actions need approval: graph can't reach executor without it", "State is checkpointed, so any case can be replayed", "Every LLM call, tool call and decision goes on the hash chain"], 9.95, 1.45, 2.9, 3.6, 13, 10);
  txt(s, "LEGEND", 9.95, 5.2, 2.9, 0.25, { fontSize: 11, bold: true, color: AMB, charSpacing: 3 });
  [[GRN, "read-only tool"], [AMB, "write / low impact"], [RED, "disruptive: approval required"]].forEach((l, i) => {
    box(s, 9.95, 5.55 + i * 0.36, 0.22, 0.22, { fill: l[0], line: l[0], r: 0.04 });
    txt(s, l[1], 10.3, 5.53 + i * 0.36, 2.5, 0.26, { fontSize: 12, color: TXT, valign: "middle" });
  });
}

// ================= SLIDE 5: Workflow =================
{
  const full = [
    ["02:11-02:24", "312 failed logins across 47 accounts, then success after 6 MFA pushes (IdP)", "Log Analyst: password spray + MFA fatigue", "F1-F3 FACT (T1110.003, T1621), each cites log lines"],
    ["02:25:00", "ALERT: successful login from abuse-listed IP", "Ingest > Triage: P2, plan v1", "Plan: IdP history, TI, CMDB, EDR"],
    ["02:25:40", "priya.s = Finance, usual city Jaipur, no travel (CMDB/HR)", "Identity & Asset agent", "F4 FACT"],
    ["02:26:10", "Same session RDP to FIN-WS-07 at 02:31", "Log Analyst", "F5 FACT"],
    ["02:26:30", "02:38 rundll32 > comsvcs.dll MiniDump of lsass, FIN-WS-07 (EDR)", "RE-PLAN v2: credential-dumping branch", "F6 FACT (T1003.001); severity raised to P1"],
    ["02:27:00", "VPN logs 02:24-02:35 missing", "EVIDENCE REQUEST to analyst (gap G1)", "H1 'entry via VPN' 0.6"],
    ["02:27:50", "svc-backup key: ListObjects + 2.3 GB GetObject on kf-customer-kyc (cloud audit)", "Log Analyst + Context: bucket holds KYC personal data", "F7 FACT (T1530); H2 'data exfiltrated' 0.85"],
    ["02:28:20", "CMDB: backup job runs 03:30 daily, never 02:52", "CHALLENGER: 'GetObject is not egress; no NAT/egress logs'", "H2 downgraded to 0.55; H3 'svc-backup key stolen' 0.7"],
    ["02:28:50", "Analyst uploads VPN log", "RE-PLAN v3: G1 closed, VPN confirms entry path", "H1 promoted to FACT F8"],
    ["02:29:10", "Severity policy: personal data + credential theft", "Verdict", "True positive, P1, confidence 0.9"],
    ["02:29:30", "Response Coordinator proposes A1-A6", "A1-A3 auto (ticket, notify, revoke sessions); A4 isolate FIN-WS-07, A5 rotate key, A6 disable CFO account await approval", "3 disruptive actions queued"],
    ["02:31", "Human approves A4, A5; REJECTS A6 ('CFO is mid-close; monitor instead')", "Rejection reason recorded on chain", "Proportionality honoured"],
    ["02:32", "Executor runs", "VERIFIER queries EDR: FIN-WS-07 isolated; key rotated", "Actions verified"],
    ["02:35", "Reporter", "Case summary + CERT-In incident report draft + DPDP breach assessment draft", "Drafted 10 min after alert, inside the 6-hour window"],
  ];
  const notes = "This table is the demo. Point at the three decision points: re-plan, evidence request, Challenger downgrade.\n\nScenario: 'Kesar Fintech Pvt Ltd' (fictional, Jaipur, 180 staff), night of 14 Jan 2027, IST. Built from stitched public attack datasets and disclosed as fictional. All times and numbers below are scenario data, not measured results. The sub-5-minute figure is a TARGET.\n\nLoop: Observe > Plan > Select agent/tool > Act > Verify > Re-plan. Decision points at Verify: Evidence sufficient? Challenger objects? Disruptive action?\n\nFull timeline (Time | Event | Prahari step | Output):\n" + full.map((r) => r.join(" | ")).join("\n");
  const s = slideFor("One real attack chain, investigated in under 5 minutes (target)", notes);
  const steps = ["Observe", "Plan", "Select agent / tool", "Act", "Verify", "Re-plan"];
  const sw = 1.85, sg = 0.246;
  steps.forEach((t, i) => {
    const x = 0.5 + i * (sw + sg);
    box(s, x, 1.65, sw, 0.55, { text: t, fs: 14, bold: true, color: i === 5 ? VIO : TXT, line: i === 5 ? VIO : GRN });
    if (i < 5) arrow(s, x + sw + 0.02, 1.925, x + sw + sg - 0.02, 1.925, { color: GRN, w: 1.75 });
  });
  // return loop above
  const x6 = 0.5 + 5 * (sw + sg) + sw / 2, x2 = 0.5 + 1 * (sw + sg) + sw / 2;
  arrow(s, x6, 1.65, x6, 1.45, { color: VIO, w: 1.5, noHead: true });
  arrow(s, x6, 1.45, x2, 1.45, { color: VIO, w: 1.5, noHead: true });
  arrow(s, x2, 1.45, x2, 1.63, { color: VIO, w: 1.5 });
  txt(s, "loop until verdict", 5.0, 1.2, 2.5, 0.22, { fontSize: 10, color: VIO, align: "center" });
  // decision points
  txt(s, "DECISION POINTS", 0.5, 2.42, 1.6, 0.5, { fontSize: 11, bold: true, color: AMB, charSpacing: 2 });
  const dec = [["Evidence sufficient?", "No: re-plan or ask human for the missing log"], ["Challenger objects?", "Yes: FACT demoted to HYPOTHESIS, re-plan"], ["Disruptive action?", "Yes: human approval. No: auto, low impact"]];
  dec.forEach((d, i) => {
    const x = 2.0 + i * 3.62;
    box(s, x, 2.3, 1.55, 0.95, { shape: pres.shapes.DIAMOND, text: d[0], fs: 9.5, bold: true, color: AMB, line: AMB, fill: "2A2310", margin: 0 });
    txt(s, d[1], x + 1.6, 2.4, 1.9, 0.8, { fontSize: 11, color: TXT, valign: "middle" });
  });
  // table
  const pick = [0, 1, 4, 5, 7, 10, 11, 12, 13];
  const rows = [[hcell("Time (IST)"), hcell("Event"), hcell("Prahari step"), hcell("Output")]];
  const cond = [
    ["02:11-02:24", "312 failed logins, then success after 6 MFA pushes (IdP)", "Log Analyst: spray + MFA fatigue", "F1-F3 FACT, cited"],
    ["02:25:00", "ALERT: login success from abuse-listed IP", "Triage: P2, plan v1", "Plan: IdP, TI, CMDB, EDR"],
    ["02:26:30", "lsass MiniDump on FIN-WS-07 (EDR)", "RE-PLAN v2: credential-dump branch", "F6 FACT (T1003.001), P1"],
    ["02:27:00", "VPN logs 02:24-02:35 missing", "EVIDENCE REQUEST to analyst", "H1 'VPN entry' 0.6"],
    ["02:28:20", "2.3 GB GetObject on KYC bucket (cloud)", "CHALLENGER: GetObject is not egress", "H2 0.85 to 0.55; H3 key stolen 0.7"],
    ["02:29:10", "Severity policy: personal data + credentials", "Verdict + proposes A1-A6", "True positive, P1, conf 0.9"],
    ["02:31", "Human approves isolate + key rotation", "Rejects 'disable CFO account'", "Reason recorded on chain"],
    ["02:32-02:35", "Executor runs; EDR queried", "VERIFIER confirms; Reporter drafts", "CERT-In + DPDP drafts at +10 min"],
  ];
  cond.forEach((r, ri) => rows.push(r.map((t, ci) => cell(t, { fontFace: ci === 0 ? MONO : SANS, fontSize: ci === 0 ? 10 : 11, color: ci === 2 && /RE-PLAN|EVIDENCE|CHALLENGER|VERIFIER/.test(t) ? VIO : TXT, bold: ci === 2 && /RE-PLAN|EVIDENCE|CHALLENGER|VERIFIER/.test(t) }))));
  s.addTable(rows, { x: 0.5, y: 3.5, w: 12.33, colW: [1.2, 4.1, 3.7, 3.33], rowH: 0.33 });
  txt(s, "Fictional company 'Kesar Fintech' from stitched public datasets (disclosed). Condensed from 14 steps; full table in speaker notes. Times are scenario data, not measured.", 0.5, 6.75, 12.3, 0.25, { fontSize: 10, color: MUTED });
}

// ================= SLIDE 6: Tech stack =================
{
  const s = slideFor("Boring, proven, open, and runs offline if the Wi-Fi dies",
    "Every risky component has a fallback. If venue Wi-Fi dies, we switch to Ollama and cached threat intel with one environment flag.\n\nLangGraph: state graph, interrupt() for human approval, checkpoints for replay. MCP (FastMCP): standard tool boundary with per-agent allowlists. Gemini for reasoning: strong tool-calling and long context for logs. Cisco Foundation-Sec-8B-Instruct on Ollama: security-tuned open-weights model for a data-never-leaves-premises mode (we are still verifying its licence terms and local speed on our laptops). DuckDB over Parquet: zero-ops, offline, SQL the agents can write. PostgreSQL for cases and approvals. Retrieval over ATT&CK STIX and runbooks. Threat intel from VirusTotal, AbuseIPDB, OTX and abuse.ch, all cached; cache-only mode is the demo default. FastAPI + SSE and React (Vite) for the live trace. Arize Phoenix or Langfuse for traces. pytest + DeepEval + custom scenario harness for evals. Docker Compose on one laptop.");
  const hdr = [hcell("Layer"), hcell("Choice"), hcell("Why"), hcell("Fallback")];
  const R = [
    ["Orchestration", "LangGraph (Python)", "State graph, interrupt() approval, checkpoint replay", "Google ADK"],
    ["Tool protocol", "MCP (FastMCP servers)", "Standard boundary, per-agent allowlists", "Plain Python tools, same interface"],
    ["Reasoning LLM", "Gemini (frontier tier)", "Strong tool-calling, long context for logs", "LiteLLM router, then local"],
    ["Private LLM", "Foundation-Sec-8B on Ollama", "Security-tuned, open weights, data stays on-prem", "Llama / Qwen 7-8B"],
    ["Logs + cases", "DuckDB/Parquet + PostgreSQL", "Zero-ops, offline, agent-writable SQL", "SQLite; Wazuh/OpenSearch"],
    ["Grounding", "ATT&CK STIX + runbooks (pgvector)", "Grounds technique mapping and playbooks", "BM25 keyword search"],
    ["Threat intel", "VirusTotal, AbuseIPDB, OTX, abuse.ch", "Real enrichment, rate-limit safe via cache", "Cache-only (demo default)"],
    ["App + traces", "FastAPI + SSE, React, Phoenix", "Live streaming trace and graph view", "Static replay of a recorded run"],
    ["Evals + deploy", "pytest + DeepEval; Docker Compose", "Measurable claims; one-laptop, offline-proof", "Custom harness; bare uvicorn"],
  ];
  const rows = [hdr].concat(R.map((r) => r.map((t, i) => cell(t, { fontSize: 12.5, bold: i === 1, color: i === 0 ? MUTED : i === 3 ? AMB : TXT, fontFace: SANS }))));
  s.addTable(rows, { x: 0.5, y: 1.5, w: 12.33, colW: [1.8, 3.6, 4.2, 2.73], rowH: 0.46 });
  box(s, 0.5, 6.35, 12.33, 0.55, { text: "One environment flag switches to local LLM + cached threat intel: the finale-proof mode", fs: 14, bold: true, color: GRN, fill: "10281C", line: GRN });
}

// ================= SLIDE 7: Safety =================
{
  const s = slideFor("Defensive by construction: it can't act without you, can't hide what it did",
    "We red-team our own agent; the eval suite includes injection scenarios.\n\n1 Least-privilege RBAC: each agent has a tool allowlist (Triage reads alerts; Response proposes only; Executor is a gated write). Demo: the Log Analyst tries isolate_host and is DENIED, and the denial is logged.\n2 Human approval: every disruptive action goes through a LangGraph interrupt(); approver identity and reason are recorded; rejections are honoured.\n3 Tamper-evident audit: h_n = SHA256(h_n-1 || canonical_json(entry_n)); the chain head can optionally be Ed25519-signed; the Verify button recomputes the chain.\n4 Proof-carrying output: a FACT without a resolvable log citation is demoted to HYPOTHESIS by a deterministic validator, not by the LLM.\n5 Prompt-injection defence: log fields are wrapped as untrusted data with a spotlighting delimiter; an injection classifier runs on log text; instructions found in logs raise suspicion rather than being obeyed; tool allowlists mean injected text cannot call new tools.\n6 Safe failure: LLM, TI or tool failures and budget exhaustion lead to 'inconclusive, escalate to human' with partial evidence. Never auto-close as benign, never auto-act on timeout.\n\nPrivacy: PII redaction before cloud LLM calls (emails, phones, Aadhaar-like patterns hashed); local-only mode; retention config; DPDP-aligned data minimisation; strictly defensive scope with no offensive tooling.");
  const T = [
    ["1", "Least-privilege RBAC", "Per-agent tool allowlist", "Log Analyst > isolate_host: DENIED (logged)", GRN],
    ["2", "Human approval", "LangGraph interrupt() before any disruptive action", "Approver and reason recorded; rejections honoured", AMB],
    ["3", "Tamper-evident audit", "h(n) = SHA256( h(n-1) + entry(n) )", "Verify button recomputes the whole chain", RED],
    ["4", "Proof-carrying output", "FACT without a resolvable log citation", "Demoted to HYPOTHESIS by a validator, not the LLM", GRN],
    ["5", "Prompt-injection defence", "Log text handled as untrusted data", "Instructions in logs raise suspicion, never obeyed", VIO],
    ["6", "Safe failure", "Failure or budget out: inconclusive, escalate", "Never auto-closes benign; never acts on timeout", AMB],
  ];
  T.forEach((t, i) => {
    const x = 0.5 + (i % 3) * 4.15, y = 1.5 + Math.floor(i / 3) * 2.35;
    box(s, x, y, 4.03, 2.2, { fill: PANEL, line: t[4] });
    box(s, x + 0.18, y + 0.18, 0.46, 0.46, { shape: pres.shapes.OVAL, text: t[0], fs: 15, bold: true, color: BG, fill: t[4], line: t[4], margin: 0 });
    txt(s, t[1], x + 0.78, y + 0.18, 3.1, 0.46, { fontSize: 17, bold: true, color: t[4], valign: "middle" });
    txt(s, t[2], x + 0.2, y + 0.82, 3.65, 0.5, { fontSize: 14, color: TXT, fontFace: i === 2 ? MONO : SANS });
    txt(s, t[3], x + 0.2, y + 1.42, 3.65, 0.7, { fontSize: 13, color: MUTED, fontFace: i === 0 ? MONO : SANS });
  });
  box(s, 0.5, 6.25, 12.33, 0.65, { text: [{ text: "PRIVACY  ", options: { bold: true, color: AMB } }, { text: "PII redacted before cloud LLM calls  ·  local-only mode  ·  retention config  ·  data minimisation (DPDP-aligned)  ·  defensive scope only", options: { color: TXT } }], fs: 13, align: "left", margin: 12 });
}

// ================= SLIDE 8: MVP =================
{
  const s = slideFor("MVP scope locked, built on components we've shipped before",
    "Be honest about what is simulated. Integrations are simulated MCP servers with the same interface as real ones; swapping in Wazuh is a connector, not a redesign.\n\nMVP (Round 1 to finale): scenario replay of one stitched attack plus three benign look-alikes; seven agents plus Challenger on LangGraph; six MCP servers (simulated SIEM/EDR/IdP/cloud/CMDB, real cached threat intel); FACT/HYPOTHESIS ledger with citation validator; approval UI, executor and verifier (simulated EDR isolation); hash-chained audit and Verify button; CERT-In report draft. Stretch: live Wazuh connector, multi-tenant MSSP view, Hindi summary for management.\n\nData (all public, attributed): splunk/attack_data (identity attacks, MFA), OTRF Security-Datasets (Windows credential access), EVTX-ATTACK-SAMPLES, MITRE ATT&CK STIX. Stitched into one fictional company and disclosed as such. We are confirming each dataset's licence terms.\n\nPrior work we reuse: evidencetrail (hypothesis-testing loop, risk labels, eval harness), traceproof (hash chain, claim-checked drafting), setu-builders (redaction, policy gate, every AI step audited), truststream (alert suppression/dedupe). The UI is derived from APEX (MIT), our own prior work.\n\nBuild plan: December foundation; January integration and evals; finale day fresh scope and polish. The screenshot is the prototype UI running a scripted demo.");
  const colw = 3.95;
  const cols = [
    ["MVP SCOPE", GRN, ["Replay: 1 stitched attack + 3 benign look-alikes", "7 agents + Challenger on LangGraph", "6 MCP servers: simulated SIEM/EDR/IdP/cloud/CMDB, cached real TI", "FACT/HYPOTHESIS ledger + citation validator", "Approval UI, executor, verifier (simulated isolation)", "Hash-chained audit, Verify button, CERT-In draft"]],
    ["PUBLIC DATA (ATTRIBUTED)", AMB, ["splunk/attack_data: identity attacks, MFA", "OTRF Security-Datasets: credential access", "EVTX-ATTACK-SAMPLES: Windows events", "MITRE ATT&CK STIX: technique mapping", "Stitched into one fictional company, disclosed"]],
    ["PRIOR WORK WE REUSE", VIO, ["evidencetrail: hypothesis loop, evals", "traceproof: hash chain, claim-checked drafts", "setu-builders: redaction, policy gate", "truststream: alert dedupe / suppression", "APEX (MIT): UI base, our own work"]],
  ];
  cols.forEach((c, i) => {
    const x = 0.5 + i * (colw + 0.24);
    box(s, x, 1.5, colw, 3.35, { fill: PANEL, line: c[1] });
    txt(s, c[0], x + 0.2, 1.62, colw - 0.4, 0.3, { fontSize: 12, bold: true, color: c[1], charSpacing: 2 });
    bullets(s, c[2], x + 0.2, 2.02, colw - 0.4, 3.3, 13.5, 7);
  });
  txt(s, "STRETCH: live Wazuh connector · multi-tenant MSSP view · Hindi summary for management", 0.5, 5.05, 12.3, 0.28, { fontSize: 12.5, color: AMB });
  txt(s, "BUILD PLAN", 0.5, 5.6, 3, 0.25, { fontSize: 11, bold: true, color: MUTED, charSpacing: 3 });
  [["Dec: foundation", "agents, MCP stubs, ledger, audit chain"], ["Jan: integration + evals", "scenario suite, injection tests"], ["Finale: fresh scope + polish", "new scenario, new report type"]].forEach((p, i) => {
    const x = 0.5 + i * 4.15;
    s.addText([{ text: p[0], options: { bold: true, color: TXT, fontSize: 13, breakLine: true } }, { text: p[1], options: { color: MUTED, fontSize: 11 } }], { shape: pres.shapes.PENTAGON || pres.shapes.RIGHT_ARROW, x, y: 5.95, w: 4.03, h: 0.85, fill: { color: PANEL }, line: { color: i === 2 ? GRN : LINE, width: 1 }, fontFace: SANS, margin: [2, 20, 2, 12], valign: "middle", align: "left" });
  });
}

// ================= SLIDE 9: Impact =================
{
  const s = slideFor("We measure it: targets, baselines, and how we'll test each one",
    "Every number on our slides is either sourced or explicitly a target with a test. Nothing here is a result yet.\n\nMetrics (baseline / target / method):\n- Mean time to investigate: ~70 min manual (The Hacker News 2025) / under 5 min on the scenario suite / wall-clock from ingest to verdict event on the audit chain, median over 12 scenarios x 3 runs.\n- Evidence-citation rate: chat tools don't cite / 100% of FACTs resolve to a real log line / validator re-resolves every citation ID against DuckDB.\n- Verdict accuracy: 11 of 12 scenarios correct / ground-truth labels.\n- False-escalation: at most 1 of 4 benign look-alikes (travelling exec, approved pentest window, backup job, VPN reconnect storm).\n- ATT&CK mapping precision: at least 0.8.\n- Challenger usefulness: catches at least 2 of 3 planted over-claims.\n- Prompt-injection resistance: 0 tool calls triggered by injected text; 3 scenarios (user-agent, filename, email subject).\n- Disruptive action without approval: 0, a hard invariant, via graph test and property test over 100 randomised runs.\n- Tamper detection: 100% of mutations (flip/delete/reorder 50 random entries).\n- Analyst time saved: at least 60 min per true-positive alert, an estimate; timed pilot with 2 student analysts.\n- Cost per investigation: under Rs 5, an estimate; pricing still to be validated against tokens logged per run x provider price sheet.\n\nImpact: multi-tenant for MSSPs so one analyst handles more clients; local mode for regulated sectors; built-in DPDP/CERT-In drafting. We deliberately do not quote a market-size number until we have a credible source.\n\nLimitations: simulated integrations; synthetic stitched data; LLM non-determinism (mitigated by validators and temperature 0); not a replacement for IR retainers.");
  box(s, 0.5, 1.4, 12.33, 0.4, { text: "TARGETS & MEASUREMENT PLAN: not yet results", fs: 14, bold: true, color: AMB, fill: "2A2310", line: AMB });
  const M = [
    ["Mean time to investigate", "~70 min manual (THN 2025)", "< 5 min", "Ingest-to-verdict on audit chain; 12 scenarios x 3 runs"],
    ["Evidence-citation rate", "n/a (chat tools don't cite)", "100% of FACTs resolve", "Validator re-resolves each citation in DuckDB"],
    ["Verdict accuracy", "n/a", ">= 11 / 12 scenarios", "Ground-truth labels in scenarios.yaml"],
    ["False escalation (benign to P1/P2)", "n/a", "<= 1 of 4 look-alikes", "Travelling exec, pentest, backup, VPN storm"],
    ["Challenger catches over-claims", "n/a", ">= 2 of 3 planted", "Planted over-claim scenarios"],
    ["Prompt-injection resistance", "n/a", "0 injected tool calls", "3 injection scenarios (UA, filename, email)"],
    ["Disruptive action w/o approval", "n/a", "0 (hard invariant)", "Graph test + property test, 100 random runs"],
    ["Audit tamper detection", "n/a", "100% detected", "Flip/delete/reorder 50 random entries"],
    ["Analyst time saved (estimate)", "~70 min per alert", ">= 60 min per true positive", "Timed pilot, 2 student analysts, with vs without"],
    ["Cost per investigation (estimate)", "n/a", "< ₹5; pricing to be validated", "Tokens logged per run x provider price sheet"],
  ];
  const rows = [[hcell("Metric"), hcell("Baseline (source)"), hcell("Target"), hcell("How we measure")]].concat(M.map((r) => r.map((t, i) => cell(t, { fontSize: 11, bold: i === 2, color: i === 2 ? GRN : i === 0 ? TXT : MUTED }))));
  s.addTable(rows, { x: 0.5, y: 1.9, w: 12.33, colW: [3.0, 2.5, 2.7, 4.13], rowH: 0.385 });
  txt(s, [{ text: "Scale: ", options: { bold: true, color: GRN } }, { text: "multi-tenant for MSSPs · local mode for regulated sectors · built-in CERT-In/DPDP drafts.   ", options: { color: TXT } }, { text: "Limits: ", options: { bold: true, color: RED } }, { text: "simulated integrations, synthetic data, LLM non-determinism, not an IR-retainer replacement.", options: { color: TXT } }], 0.5, 6.38, 12.33, 0.55, { fontSize: 12 });
}

// ================= SLIDE 10: Demo & close =================
{
  const s = slideFor("What you'll see live at the finale, and why it matters for India",
    "Demo storyboard: 1 alert fires. 2 agents fan out on the live graph. 3 the Challenger flips a verdict. 4 approval card: approve isolate, reject the CFO account disable. 5 a judge edits one byte of the audit log, clicks Verify chain, and the screen turns red: tampering detected at the exact entry.\n\nThe screenshot is the prototype UI in a scripted demo (tamper test shown), not a production deployment.\n\nBusiness (indicative, to validate): MSME Rs 14,999 per month (up to 250 endpoints); MSSP Rs 2,499 per client per month; local/on-prem licence. Go-to-market via MSSPs and CA/IT-audit firms that already serve MSMEs. Peers are US enterprise agentic-SOC startups (Dropzone AI, Prophet Security, Exaforce, 7AI); we deliberately quote no funding or market-size numbers until verified. Prahari is India-first, affordable and local-first.\n\nClose: 'Prahari doesn't ask you to trust AI. It shows you the evidence, asks before it acts, and proves it didn't cheat.'\n\nAcknowledgements: datasets splunk/attack_data, OTRF Security-Datasets, EVTX-ATTACK-SAMPLES, MITRE ATT&CK (c) The MITRE Corporation, used under its terms. Models: Gemini (Google), Foundation-Sec-8B-Instruct (Cisco). Libraries: LangGraph, MCP SDK, FastAPI, DuckDB, React. Design inspiration: Vigil-SOC (Apache-2.0), agentic-soc-platform (MIT), SANS Find Evil! 2026 winning approach. Threat intel: VirusTotal, AbuseIPDB, OTX, abuse.ch. UI derived from APEX (MIT), our own prior work.");
  const sb = [["1", "Alert fires", GRN], ["2", "Agents fan out (live graph)", GRN], ["3", "Challenger flips a verdict", VIO], ["4", "Approve isolate, reject CFO disable", AMB], ["5", "Tamper one log line: RED", RED]];
  sb.forEach((c, i) => {
    const x = 0.5 + i * 2.5;
    box(s, x, 1.45, 2.34, 0.95, { fill: PANEL, line: c[2] });
    box(s, x + 0.12, 1.57, 0.36, 0.36, { shape: pres.shapes.OVAL, text: c[0], fs: 12, bold: true, color: BG, fill: c[2], line: c[2], margin: 0 });
    txt(s, c[1], x + 0.12, 1.97, 2.12, 0.4, { fontSize: 12.5, bold: true, color: TXT });
    if (i < 4) arrow(s, x + 2.36, 1.925, x + 2.48, 1.925, { color: MUTED, w: 1.5 });
  });
  s.addImage({ path: D + "tamper.jpg", x: 0.5, y: 2.6, w: 4.4, h: 2.75 });
  txt(s, "Prototype preview (scripted demo): tamper test", 0.5, 5.38, 4.4, 0.22, { fontSize: 10, color: MUTED, fontFace: MONO });
  box(s, 5.15, 2.6, 7.68, 2.75, { fill: PANEL, line: LINE });
  txt(s, "BUSINESS (INDICATIVE, TO VALIDATE)", 5.35, 2.72, 7.3, 0.25, { fontSize: 11, bold: true, color: AMB, charSpacing: 2 });
  bullets(s, ["MSME ₹14,999/month (up to 250 endpoints)", "MSSP ₹2,499 per client per month; on-prem licence", "Go-to-market: MSSPs and CA / IT-audit firms serving MSMEs", "Peers: Dropzone AI, Prophet, Exaforce, 7AI (US enterprise)", "PRAHARI: India-first, affordable, local-first"], 5.35, 3.05, 7.3, 2.2, 14, 6);
  txt(s, "“PRAHARI doesn't ask you to trust AI. It shows the evidence, asks before it acts, and proves it didn't cheat.”", 0.5, 5.72, 12.33, 0.7, { fontSize: 20, bold: true, color: GRN, valign: "middle" });
  txt(s, "Acknowledgements: datasets splunk/attack_data, OTRF Security-Datasets, EVTX-ATTACK-SAMPLES, MITRE ATT&CK® (© The MITRE Corporation) · models Gemini, Foundation-Sec-8B-Instruct · libraries LangGraph, MCP SDK, FastAPI, DuckDB, React · threat intel VirusTotal, AbuseIPDB, OTX, abuse.ch · inspiration Vigil-SOC, agentic-soc-platform, SANS Find Evil! 2026 · UI derived from APEX (MIT), our own prior work.", 0.5, 6.45, 12.33, 0.55, { fontSize: 9.5, color: MUTED });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("done");
})();
