// PRAHARI, Goa Buildathon '27 Round 1 deck. Concept mocks are drawn as shapes; no screenshots.
// Every number on a slide is either sourced (footnote) or labelled a target.
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/b13c8d80-a58f-4ab9-8048-8a2214a0afce_f240f51a-d1dd-4eef-be04-8f32f33cd2b5/pptx/scripts/apply_theme.js");

const OUT = path.resolve(__dirname, "..", "ZeroTrustIssues_PRAHARI_GoaBuildathon27_R1.pptx");

// Palette: night-sea navy, sand text, sunset amber/coral, lagoon teal
const BG = "0B1626", PANEL = "13243A", PANEL2 = "1A3150", LINE = "2F4B72", TXT = "F6EFE0", MUTED = "B4C2D6";
const SUN = "FFB703", CORAL = "FF6B57", TEAL = "2EC4B6", GRN = "5EEAA0";
const SANS = "Calibri", MONO = "Courier New";
const THEME = { name: "Prahari Goa", headFontFace: SANS, bodyFontFace: SANS,
  colors: { dk1: BG, lt1: TXT, dk2: PANEL, lt2: LINE, accent1: SUN, accent2: CORAL, accent3: TEAL, accent4: GRN, accent5: MUTED, accent6: LINE, hlink: TEAL, folHlink: MUTED } };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: SANS, bodyFontFace: SANS };
pres.title = "PRAHARI - Goa Buildathon '27 Round 1 - Zero Trust Issues";
pres.author = "Zero Trust Issues";

const footer = [{ text: { text: "Zero Trust Issues  ·  PRAHARI  ·  Goa Buildathon '27  ·  Round 1", options: { x: 0.5, y: 7.08, w: 9, h: 0.3, fontFace: SANS, fontSize: 10, color: MUTED, margin: 0 } } }];
pres.defineSlideMaster({ title: "BODY", background: { color: BG }, objects: footer, slideNumber: { x: 12.0, y: 7.08, w: 0.83, h: 0.3, fontFace: MONO, fontSize: 10, color: MUTED, align: "right", margin: 0 } });

// ---------- helpers ----------
function box(s, x, y, w, h, o = {}) {
  const shape = o.shape || pres.shapes.ROUNDED_RECTANGLE;
  const opt = { x, y, w, h, fill: { color: o.fill || PANEL }, line: { color: o.line || LINE, width: o.lw || 1, dashType: o.dash } };
  if (shape === pres.shapes.ROUNDED_RECTANGLE) opt.rectRadius = o.r === undefined ? 0.08 : o.r;
  if (o.text !== undefined) {
    Object.assign(opt, { fontFace: o.font || SANS, fontSize: o.fs || 12, color: o.color || TXT, bold: !!o.bold, align: o.align || "center", valign: o.valign || "middle", margin: o.margin === undefined ? 4 : o.margin, shape });
    s.addText(o.text, opt);
  } else s.addShape(shape, opt);
}
function txt(s, text, x, y, w, h, o = {}) {
  s.addText(text, Object.assign({ x, y, w, h, fontFace: SANS, fontSize: 14, color: TXT, margin: 0, valign: "top", isTextBox: true }, o));
}
function arrow(s, x1, y1, x2, y2, o = {}) {
  const opt = { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), line: { color: o.color || MUTED, width: o.w || 2, endArrowType: "triangle", dashType: o.dash } };
  if (x2 < x1) opt.flipH = true;
  if (y2 < y1) opt.flipV = true;
  s.addShape(pres.shapes.LINE, opt);
}
function pixels(s, x, y, size = 0.14) { // small retro-pixel accent: sun, coral, lagoon
  [SUN, CORAL, TEAL].forEach((c, i) => s.addShape(pres.shapes.RECTANGLE, { x: x + i * (size + 0.05), y, w: size, h: size, fill: { color: c }, line: { color: c, width: 0 } }));
}
function slideFor(title, notes, kicker) {
  const s = pres.addSlide({ masterName: "BODY" });
  pixels(s, 0.5, 0.3);
  if (kicker) txt(s, kicker, 1.2, 0.26, 8, 0.25, { fontSize: 12, bold: true, color: SUN, fontFace: MONO, charSpacing: 2 });
  s.addText(title, { x: 0.5, y: 0.55, w: 12.33, h: 0.85, fontFace: SANS, fontSize: 32, bold: true, color: TXT, valign: "middle", margin: 0, isTextBox: true, objectName: "Title" });
  s.addNotes(notes);
  return s;
}
const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontFace: SANS, fontSize: 12, color: TXT, valign: "middle", fill: { color: PANEL }, border: { type: "solid", pt: 0.75, color: LINE }, margin: [3, 7, 3, 7] }, o) });
const hcell = (t, o = {}) => cell(t, Object.assign({ bold: true, color: SUN, fill: { color: PANEL2 }, fontSize: 13 }, o));

async function main() {
  // ================= 1. TITLE =================
  {
    const s = pres.addSlide({ masterName: "BODY" });
    s.addNotes("Open on the line: PRAHARI is the security guard for the shop that can't afford one. We are Team Zero Trust Issues from Chennai Institute of Technology, in the Open Innovation track, aiming for Best AI & Agent Architecture. Every product screen is a concept mock, and all event code is written fresh during the 36 hours.");
    // pixel sun + sea, drawn from squares
    const sq = 0.3, cx = 10.75;
    const sunRows = [[-1, 1], [-2, 2], [-3, 3], [-3, 3], [-3, 3], [-2, 2], [-1, 1]];
    sunRows.forEach((r, ri) => { for (let c = r[0]; c <= r[1]; c++) s.addShape(pres.shapes.RECTANGLE, { x: cx + c * sq, y: 0.7 + ri * sq, w: sq - 0.03, h: sq - 0.03, fill: { color: ri < 3 ? SUN : CORAL }, line: { color: BG, width: 0 } }); });
    for (let row = 0; row < 3; row++) for (let c = 0; c < 9; c++) if ((c + row) % 2 === 0) s.addShape(pres.shapes.RECTANGLE, { x: 8.55 + c * 0.5, y: 3.0 + row * 0.3, w: 0.44, h: 0.22, fill: { color: row === 0 ? TEAL : "1B7F86" }, line: { color: BG, width: 0 } });
    txt(s, "GOA BUILDATHON '27  ·  ROUND 1", 0.6, 0.6, 7, 0.3, { fontSize: 14, bold: true, color: SUN, fontFace: MONO, charSpacing: 3 });
    s.addText("PRAHARI", { x: 0.6, y: 1.0, w: 7.6, h: 0.5, fontFace: SANS, fontSize: 28, bold: true, color: TEAL, margin: 0, valign: "middle", isTextBox: true, charSpacing: 8 });
    s.addText("The security guard for the shop that can't afford one", { x: 0.6, y: 1.6, w: 7.6, h: 2.1, fontFace: SANS, fontSize: 44, bold: true, color: TXT, margin: 0, valign: "top", isTextBox: true, objectName: "Title" });
    box(s, 0.6, 3.85, 5.9, 0.42, { text: "Track: Open Innovation", fs: 14, bold: true, color: BG, fill: TEAL, line: TEAL, r: 0.2 });
    box(s, 6.6, 3.85, 6.2, 0.42, { text: "Targeting: Best AI & Agent Architecture", fs: 14, bold: true, color: BG, fill: SUN, line: SUN, r: 0.2 });
    txt(s, "TEAM ZERO TRUST ISSUES", 0.6, 4.55, 6, 0.3, { fontSize: 14, bold: true, color: CORAL, charSpacing: 3 });
    const team = [["Mahak Fahad (Lead)", "Agents & orchestration"], ["Kanish Karthikeyan", "Data + audit chain"], ["Annika Meril Babu", "Frontend / UI"], ["Roshini R", "Pitch & product"]];
    team.forEach((m, i) => {
      const x = 0.6 + i * 3.1;
      box(s, x, 4.95, 2.98, 0.85, { fill: PANEL, line: LINE });
      s.addText([{ text: m[0], options: { bold: true, color: TXT, fontSize: 14, breakLine: true } }, { text: m[1], options: { color: MUTED, fontSize: 12 } }], { x: x + 0.12, y: 4.95, w: 2.8, h: 0.85, margin: 0, valign: "middle", fontFace: SANS, isTextBox: true });
    });
    txt(s, "Chennai Institute of Technology, Chennai", 0.6, 6.1, 9, 0.35, { fontSize: 16, bold: true, color: TXT });
    txt(s, "Concept deck. Product screens shown are concept mocks; all event code is written fresh during the 36 hours.", 0.6, 6.55, 12, 0.3, { fontSize: 12, color: MUTED });
  }

  // ================= 2. PROBLEM =================
  {
    const s = slideFor("One fake WhatsApp can take a whole small business",
      "Meet Maria, a fictional homestay owner in Benaulim who keeps guest ID copies; one fake WhatsApp payout link can hand over her email and then her booking account. This is not rare: I4C issued an advisory in June 2026, and LocalCircles found 1 in 5 UPI-using families hit by fraud. CERT-In's 6-hour rule has no small-business exemption, and AI SOC tools cost $36k-$50k+ a year, so Maria has no defence.",
      "THE PROBLEM");
    box(s, 0.5, 1.55, 5.3, 4.78, { fill: PANEL, line: SUN, lw: 1.5 });
    box(s, 0.7, 1.7, 2.7, 0.34, { text: "MARIA · FICTIONAL PERSONA", fs: 12, bold: true, color: BG, fill: SUN, line: SUN, r: 0.15, margin: 1 });
    txt(s, "Maria runs a 6-room homestay in Benaulim, Goa.", 0.7, 2.15, 4.9, 0.85, { fontSize: 20, bold: true });
    txt(s, "She keeps guest ID copies and messages guests through an open-source WhatsApp CRM (wacrm). Then a “Booking payout verification” link arrives.", 0.7, 2.85, 4.9, 0.9, { fontSize: 13, color: MUTED });
    const chain = [["WhatsApp “payout verification” link", SUN], ["Her email and accounts are taken over", CORAL], ["Attacker becomes admin in her guest CRM", CORAL], ["Guest contacts exported", CORAL], ["Scam payment link sent to every guest", CORAL]];
    chain.forEach((c, i) => {
      const y = 3.82 + i * 0.49;
      box(s, 0.7, y, 4.9, 0.4, { text: c[0], fs: 14, bold: true, color: c[1], fill: PANEL2, line: c[1], align: "left", margin: 8 });
    });
    const tiles = [
      ["Govt alert", "I4C advisory, 22 Jun 2026: a sharp rise in WhatsApp account takeovers of businesspersons", SUN, "¹"],
      ["1 in 5", "UPI-using families hit by fraud in 3 years, and 51% never filed a complaint", CORAL, "²"],
      ["6 hours", "CERT-In incident reporting deadline. No small-business exemption", TEAL, "³"],
      ["$36k–$50k+", "per year for AI SOC tools. Maria will never buy one", GRN, "⁴"],
    ];
    tiles.forEach((t, i) => {
      const x = 6.05 + (i % 2) * 3.45, y = 1.55 + Math.floor(i / 2) * 2.45;
      box(s, x, y, 3.3, 2.3, { fill: PANEL, line: LINE });
      txt(s, t[0] + t[3], x + 0.15, y + 0.12, 3.0, 0.85, { fontSize: i === 3 ? 34 : i === 0 ? 38 : 44, bold: true, color: t[2], valign: "middle" });
      txt(s, t[1], x + 0.15, y + 1.0, 3.0, 1.25, { fontSize: 14 });
    });
    txt(s, [
      { text: "Sources: ¹ PIB PRID 2295889 (I4C, 22 Jun 2026).  ² LocalCircles via Business Standard (26 Jun 2025) and NewsMeter.", options: { breakLine: true } },
      { text: "³ CERT-In Directions (28 Apr 2022; PIB PRID 1826388), Sansa Legal.  ⁴ Prophet $50k/yr (AWS Marketplace); Dropzone $36k/yr (UnderDefense)." } ],
      0.5, 6.4, 12.33, 0.5, { fontSize: 10, color: MUTED });
  }

  // ================= 3. SOLUTION =================
  {
    const s = slideFor("Catch it. Prove it. Ask before acting.",
      "PRAHARI is one closed loop: Maria forwards the message, agents rate it with cited reasons, investigate the logs, and a Challenger agent attacks their findings. Maria approves containment with one tap, every step goes into a hash-chained log, and a CERT-In draft is generated with each sentence tagged to evidence. Both screens are concept mocks drawn as shapes.",
      "THE PROPOSED SOLUTION");
    const steps = [["1  Catch", "cited reasons"], ["2  Investigate", "timeline + log links"], ["3  Challenge", "attacks own findings"], ["4  Approve", "owner taps once"], ["5  Prove", "hash-chained log"], ["6  Report", "CERT-In draft"]];
    const bw = 1.75, gap = 0.366;
    steps.forEach((st, i) => {
      const x = 0.5 + i * (bw + gap);
      const col = [SUN, TEAL, CORAL, GRN, SUN, TEAL][i];
      box(s, x, 1.55, bw, 0.95, { fill: PANEL, line: col, lw: 2 });
      s.addText([{ text: st[0], options: { bold: true, color: col, fontSize: 16, breakLine: true } }, { text: st[1], options: { color: TXT, fontSize: 12 } }], { x: x + 0.05, y: 1.55, w: bw - 0.1, h: 0.95, margin: 0, align: "center", valign: "middle", fontFace: SANS, isTextBox: true });
      if (i < 5) txt(s, "→", x + bw, 1.85, gap, 0.35, { fontSize: 14, color: MUTED, align: "center" });
    });
    const px = 0.9, py = 2.95;
    box(s, px, py, 3.2, 3.95, { fill: "081020", line: MUTED, lw: 3, r: 0.25 });
    box(s, px + 0.15, py + 0.2, 2.9, 0.4, { text: "PRAHARI · Maria", fs: 13, bold: true, color: BG, fill: SUN, line: SUN, r: 0.1 });
    txt(s, "Someone signed in to your booking email after the “payout verification” link.", px + 0.2, py + 0.7, 2.8, 0.8, { fontSize: 12 });
    box(s, px + 0.2, py + 1.5, 2.8, 0.34, { text: "Evidence: log line L-14", fs: 12, color: TEAL, fill: PANEL2, line: TEAL, r: 0.1 });
    txt(s, "Sign out all sessions + reset password?", px + 0.2, py + 1.95, 2.8, 0.6, { fontSize: 14, bold: true });
    box(s, px + 0.2, py + 2.6, 2.8, 0.5, { text: "Approve", fs: 15, bold: true, color: BG, fill: GRN, line: GRN, r: 0.12 });
    box(s, px + 0.2, py + 3.15, 2.8, 0.4, { text: "Not now", fs: 12, color: MUTED, fill: PANEL2, line: LINE, r: 0.12 });
    txt(s, "Nothing runs without your tap", px + 0.2, py + 3.6, 2.8, 0.25, { fontSize: 12, color: MUTED, align: "center" });
    box(s, px + 0.5, py - 0.35, 2.2, 0.3, { text: "CONCEPT MOCK", fs: 12, bold: true, color: CORAL, fill: BG, line: CORAL, r: 0.1, margin: 1 });
    const wx = 4.6, wy = 2.95;
    box(s, wx, wy, 8.23, 3.95, { fill: "081020", line: MUTED, lw: 3, r: 0.12 });
    box(s, wx + 3.0, wy - 0.35, 2.2, 0.3, { text: "CONCEPT MOCK", fs: 12, bold: true, color: CORAL, fill: BG, line: CORAL, r: 0.1, margin: 1 });
    txt(s, "WAR ROOM · analyst view · concept mock", wx + 0.2, wy + 0.12, 5, 0.3, { fontSize: 13, bold: true, color: SUN, fontFace: MONO });
    const rows = [["09:12", "New admin invite created", "L-07"], ["09:14", "API key created (contacts:read)", "L-14"], ["09:15", "Contacts export, 214 guests", "L-15"], ["09:21", "Broadcast to 214 guests", "L-22"]];
    rows.forEach((r, i) => {
      const y = wy + 0.5 + i * 0.47;
      box(s, wx + 0.2, y, 5.0, 0.4, { fill: PANEL, line: LINE });
      txt(s, r[0], wx + 0.3, y + 0.07, 0.7, 0.28, { fontSize: 12, color: MUTED, fontFace: MONO });
      txt(s, r[1], wx + 1.05, y + 0.07, 3.2, 0.28, { fontSize: 13 });
      box(s, wx + 4.3, y + 0.06, 0.8, 0.28, { text: r[2], fs: 12, bold: true, color: TEAL, fill: PANEL2, line: TEAL, r: 0.08, margin: 0 });
    });
    box(s, wx + 0.2, wy + 2.5, 5.0, 0.9, { fill: "2A1519", line: CORAL, lw: 1.5 });
    s.addText([{ text: "CHALLENGER", options: { bold: true, color: CORAL, fontSize: 12, breakLine: true } }, { text: "“data stolen” downgraded to “contacts accessed, misuse unproven”", options: { color: TXT, fontSize: 13 } }], { x: wx + 0.35, y: wy + 2.5, w: 4.75, h: 0.9, margin: 0, valign: "middle", fontFace: SANS, isTextBox: true });
    txt(s, "AUDIT CHAIN", wx + 5.5, wy + 0.55, 2.5, 0.3, { fontSize: 12, bold: true, color: GRN, fontFace: MONO });
    for (let i = 0; i < 4; i++) box(s, wx + 5.5, wy + 0.9 + i * 0.5, 1.2, 0.36, { text: "#" + (i + 1), fs: 12, color: i === 2 ? "FFFFFF" : GRN, fill: i === 2 ? "7A1F1F" : "10281C", line: i === 2 ? CORAL : GRN, r: 0.05, margin: 0 });
    txt(s, "edit one line and the chain turns red", wx + 6.8, wy + 1.0, 1.35, 1.2, { fontSize: 12, color: MUTED });
    box(s, wx + 5.5, wy + 2.95, 2.5, 0.5, { text: "CERT-In draft · 6 h", fs: 12, bold: true, color: SUN, fill: PANEL, line: SUN, r: 0.08 });
    txt(s, "Concept mock: fictional numbers, synthetic data.", wx + 0.2, wy + 3.5, 5.2, 0.4, { fontSize: 12, color: MUTED });
  }

  // ================= 4. INNOVATION =================
  {
    const s = slideFor("Every sentence provable. The record can't be edited afterwards.",
      "AI security tools either chat about security or act on it; none gives a small owner an investigation where every sentence is provable and the record cannot be silently edited. The comparison is from our public-source review in December 2026, and 'none public' means we found nothing, not proof of absence. The hash chain covers incident evidence, and every sentence links to a raw log line. A judge can tamper with one line live on stage and watch verification turn red. The concept demo behind the QR code is scripted with synthetic data. Also, the one number we will measure at the event is a target, not a result.",
      "THE INNOVATION");
    const Y = (t) => cell(t, { color: GRN, bold: true, align: "center" });
    const N = (t) => cell(t, { color: CORAL, align: "center" });
    const M = (t) => cell(t, { color: SUN, align: "center" });
    const rows = [
      [hcell("Capability"), hcell("ChatGPT-style assistant", { align: "center" }), hcell("Enterprise AI SOC", { align: "center" }), hcell("PRAHARI", { align: "center", color: BG, fill: { color: SUN } })],
      [cell("Cited evidence per claim"), N("Not by default"), M("Vendor-claimed audit trail"), Y("Every sentence links to a raw log line")],
      [cell("Adversarial self-check"), N("No"), M("None public"), Y("Challenger agent")],
      [cell("Human-gated action"), N("Chat only"), M("Varies"), Y("One-tap approval")],
      [cell("Tamper-evident record"), N("No"), M("None public"), Y("Hash chain over incident evidence; edits show red")],
      [cell("Regulator-ready draft"), N("Generic text"), M("None public for CERT-In"), Y("CERT-In 6 h draft")],
      [cell("SME price"), Y("Low"), N("$36k–$50k+/yr"), Y("Free tier for owners")],
      [cell("Indian languages"), Y("Yes"), M("None found in Indian languages"), Y("Hindi, English, Konkani")],
    ];
    s.addTable(rows, { x: 0.5, y: 1.55, w: 8.4, colW: [2.3, 1.85, 2.0, 2.25], rowH: [0.5, 0.52, 0.52, 0.52, 0.52, 0.52, 0.52, 0.52], fontFace: SANS });
    box(s, 9.2, 1.55, 3.63, 2.6, { fill: PANEL, line: SUN, lw: 2 });
    txt(s, "ONE NUMBER WE'LL MEASURE AT THE EVENT", 9.4, 1.65, 3.25, 0.45, { fontSize: 12, bold: true, color: SUN, fontFace: MONO });
    txt(s, "Unsupported claims", 9.4, 2.1, 3.25, 0.35, { fontSize: 18, bold: true });
    txt(s, "PRAHARI vs a single-LLM baseline, on 20 labelled cases. Target: 0 vs the baseline's rate.", 9.4, 2.5, 3.25, 0.9, { fontSize: 14 });
    box(s, 9.4, 3.5, 3.23, 0.45, { text: "A target to measure, not a result", fs: 12, bold: true, color: CORAL, fill: BG, line: CORAL, r: 0.1, margin: 2 });
    box(s, 9.2, 4.3, 3.63, 1.8, { fill: PANEL2, line: TEAL, lw: 2 });
    s.addImage({ path: path.resolve(__dirname, "qr-goa.png"), x: 9.35, y: 4.45, w: 1.5, h: 1.5, altText: "QR code linking to the PRAHARI concept demo" });
    txt(s, "Scan: 80-second concept walkthrough (scripted, synthetic data)", 11.0, 4.45, 1.75, 1.5, { fontSize: 12, bold: true, valign: "middle" });
    txt(s, [{ text: "The chain is over incident evidence. ", options: { color: SUN } }, { text: "Every sentence links to a raw log line. Tamper with one line live on stage and watch verification turn red.", options: { color: GRN } }], 0.5, 5.8, 8.4, 0.5, { fontSize: 14, bold: true });
    txt(s, "Comparison from our public-source review, Dec 2026. “None public” = nothing found publicly, not proof of absence. Prices: Prophet $50k/yr, Dropzone historic $36k/yr (AWS Marketplace; UnderDefense). PRAHARI column = design to be built at the event.", 0.5, 6.4, 12.33, 0.6, { fontSize: 10, color: MUTED });
  }

  // ================= 5. USERS & IMPACT =================
  {
    const s = slideFor("Built for the owner. Handed to the helper.",
      "Our primary user is the small business owner, such as a homestay, shop or clinic, and the secondary user is the IT person or MSSP who helps them. On Monday morning the owner forwards what looks wrong and gets a plain-language verdict with proof. Impact is a CERT-In-ready draft in minutes, a target we will measure, and we say DPDP-ready because Rule 7 breach duties start 13 May 2027.",
      "TARGET USERS & IMPACT");
    const cols = [
      ["PRIMARY USER", SUN, "Small business owners", "Homestays, shops, clinics. No security team, no SOC, just a WhatsApp and an email account that run the business."],
      ["SECONDARY USER", TEAL, "The IT person or MSSP", "The cousin who “does computers”, or a small MSSP with many tiny clients and a need for proof they can show."],
      ["MONDAY MORNING", CORAL, "“Something looks off.”", "Maria forwards the message to the bot, gets a verdict in plain words, taps once, and has a draft to hand over."],
    ];
    cols.forEach((c, i) => {
      const x = 0.5 + i * 4.18;
      box(s, x, 1.55, 3.97, 2.45, { fill: PANEL, line: c[1], lw: 2 });
      txt(s, c[0], x + 0.2, 1.67, 3.6, 0.3, { fontSize: 12, bold: true, color: c[1], fontFace: MONO, charSpacing: 2 });
      txt(s, c[2], x + 0.2, 2.0, 3.6, 0.45, { fontSize: 20, bold: true });
      txt(s, c[3], x + 0.2, 2.55, 3.6, 1.4, { fontSize: 14, color: MUTED });
    });
    box(s, 0.5, 4.2, 6.1, 1.5, { fill: PANEL, line: LINE });
    txt(s, "TIME TO A CERT-IN-READY DRAFT", 0.7, 4.3, 5.7, 0.3, { fontSize: 12, bold: true, color: SUN, fontFace: MONO });
    txt(s, [{ text: "Minutes", options: { bold: true, color: GRN, fontSize: 36 } }, { text: "   vs a 6-hour deadline", options: { color: TXT, fontSize: 18 } }], 0.7, 4.6, 5.7, 0.65, { valign: "middle" });
    txt(s, "Minutes is the target; we measure it at the event.", 0.7, 5.28, 5.7, 0.3, { fontSize: 12, color: MUTED });
    box(s, 6.73, 4.2, 6.1, 1.5, { fill: PANEL, line: LINE });
    txt(s, "DPDP-READY", 6.93, 4.3, 5.7, 0.3, { fontSize: 12, bold: true, color: SUN, fontFace: MONO });
    txt(s, "Rule 7 breach duties start 13 May 2027: notify the Board without delay, detailed report within 72 h.", 6.93, 4.62, 5.7, 1.0, { fontSize: 16 });
    txt(s, "DISTRIBUTION PATH", 0.5, 5.85, 3, 0.3, { fontSize: 12, bold: true, color: TEAL, fontFace: MONO });
    box(s, 0.5, 6.2, 3.9, 0.6, { text: "Free tier for owners", fs: 16, bold: true, color: BG, fill: GRN, line: GRN, r: 0.1 });
    txt(s, "→", 4.4, 6.3, 0.5, 0.4, { fontSize: 16, color: MUTED, align: "center" });
    box(s, 4.9, 6.2, 3.9, 0.6, { text: "Paid for MSSPs, per client", fs: 16, bold: true, color: BG, fill: SUN, line: SUN, r: 0.1 });
    txt(s, "MSSPs bring the owners they already serve.", 9.0, 6.3, 3.83, 0.5, { fontSize: 12, color: MUTED, valign: "middle" });
  }

  // ================= 6. TECH STACK =================
  {
    const s = slideFor("Agents reason. Code enforces.",
      "Maria forwards a message to a Telegram bot, and four agents reason: triage, investigator, challenger and verdict, on Gemini Flash-Lite. Nothing reaches the owner until deterministic code checks it: a citation validator, a policy gate needing the owner's tap, and a hash-chain audit. The stack is FastAPI and Next.js, deployed on Vercel and Render.",
      "TECH STACK & ARCHITECTURE");
    box(s, 0.5, 1.75, 12.33, 1.6, { fill: "0F2236", line: TEAL, lw: 2 });
    box(s, 0.7, 1.55, 4.4, 0.3, { text: "AGENTS REASON (LLM, can be wrong)", fs: 12, bold: true, color: BG, fill: TEAL, line: TEAL, r: 0.1, margin: 1 });
    box(s, 0.7, 2.05, 1.9, 1.0, { text: "Telegram bot: message in", fs: 14, bold: true, fill: PANEL2, line: LINE });
    ["Triage", "Investigator", "Challenger", "Verdict"].forEach((a, i) => {
      const x = 3.0 + i * 2.35;
      arrow(s, x - 0.4, 2.55, x - 0.02, 2.55, { color: TEAL });
      box(s, x, 2.05, 1.95, 1.0, { text: a, fs: 18, bold: true, color: i === 2 ? CORAL : TXT, fill: PANEL, line: i === 2 ? CORAL : TEAL, lw: 2 });
    });
    txt(s, "Gemini Flash-Lite via the OpenAI-compatible API", 3.0, 3.07, 9.8, 0.25, { fontSize: 12, color: MUTED });
    arrow(s, 6.67, 3.4, 6.67, 3.85, { color: CORAL, w: 3 });
    txt(s, "every claim passes through code", 6.85, 3.4, 5.5, 0.4, { fontSize: 14, bold: true, color: CORAL, valign: "middle" });
    box(s, 0.5, 4.1, 12.33, 1.5, { fill: "2A1519", line: CORAL, lw: 2 });
    box(s, 0.7, 3.95, 5.3, 0.3, { text: "CODE ENFORCES (deterministic, can't be talked out of it)", fs: 12, bold: true, color: BG, fill: CORAL, line: CORAL, r: 0.1, margin: 1 });
    const en = [["Citation validator", "no log line, no claim"], ["Policy gate", "no owner tap, no action"], ["Hash-chain audit", "edit a line, chain turns red"], ["CERT-In draft", "every sentence tagged"]];
    en.forEach((e, i) => {
      const x = 0.7 + i * 3.02;
      box(s, x, 4.4, 2.85, 1.0, { fill: PANEL, line: CORAL, lw: 2 });
      s.addText([{ text: e[0], options: { bold: true, color: TXT, fontSize: 16, breakLine: true } }, { text: e[1], options: { color: MUTED, fontSize: 12 } }], { x: x + 0.05, y: 4.4, w: 2.75, h: 1.0, margin: 0, align: "center", valign: "middle", fontFace: SANS, isTextBox: true });
    });
    txt(s, "STACK", 0.5, 5.68, 1, 0.3, { fontSize: 12, bold: true, color: SUN, fontFace: MONO });
    ["FastAPI", "Next.js / React", "Telegram bot", "Gemini Flash-Lite", "Vercel / Render"].forEach((t, i) => box(s, 0.5 + i * 2.5, 5.95, 2.35, 0.45, { text: t, fs: 14, bold: true, color: TXT, fill: PANEL2, line: SUN, r: 0.1 }));
    txt(s, [{ text: "Integrates with: ", options: { bold: true, color: SUN } }, { text: "wacrm (open-source WhatsApp CRM, MIT), via its read-only API, webhooks and a read-only DB role", options: { color: TXT } }], 0.5, 6.47, 12.33, 0.28, { fontSize: 13 });
    txt(s, "wacrm (ArnasDon/wacrm, MIT) is an unmodified third-party system, credited here; none of its code is in our project. Open-source libraries and public models are credited in the README. Demo data is synthetic.", 0.5, 6.77, 12.33, 0.3, { fontSize: 10, color: MUTED });
  }

  // ================= 7. IMPLEMENTATION =================
  {
    const s = slideFor("36 hours, four builders, one loop",
      "The plan is split per member and time block, with milestones at hour 4 (deployed skeleton), hour 20 (core loop) and hour 28 (code freeze and submit). Everything is built during the event in a new public repo with timestamped commits. A replay mode and backup video mean a live LLM failure cannot sink the demo.",
      "IMPLEMENTATION PLAN");
    [["HOUR 4", "Deployed skeleton", TEAL], ["HOUR 20", "Core loop works", SUN], ["HOUR 28", "Code freeze, submit", CORAL]].forEach((m, i) => {
      const x = 0.5 + i * 4.18;
      box(s, x, 1.5, 3.97, 0.7, { fill: PANEL, line: m[2], lw: 2 });
      s.addText([{ text: m[0] + "  ", options: { bold: true, color: m[2], fontSize: 16, fontFace: MONO } }, { text: m[1], options: { bold: true, color: TXT, fontSize: 16 } }], { x: x + 0.1, y: 1.5, w: 3.77, h: 0.7, margin: 0, align: "center", valign: "middle", isTextBox: true });
    });
    const hr = (t) => cell(t, { bold: true, color: SUN, align: "center", fill: { color: PANEL2 } });
    const rows = [
      [hcell("Hours"), hcell("Mahak: agents"), hcell("Kanish: data + chain"), hcell("Annika: UI"), hcell("Roshini: pitch")],
      [hr("0–4"), cell("Repo, deploy skeleton, LLM client"), cell("Synthetic homestay logs generator; spin up wacrm (unmodified) + seed demo data"), cell("Phone card + War Room shells"), cell("Demo script, judge Q&A list")],
      [hr("4–12"), cell("Triage + investigator agents with citations"), cell("Hash chain + verifier"), cell("Live timeline, evidence drawer"), cell("Slides v1, the 20-case labelled set")],
      [hr("12–20"), cell("Challenger + policy gate + approval"), cell("Message analyser (lookalike, urgency)"), cell("Approve-tap flow, red chain state"), cell("Mentor sync, prune scope")],
      [hr("20–28"), cell("CERT-In draft, eval harness (20 cases)"), cell("Replay mode (stage fallback)"), cell("Polish, mobile, languages"), cell("Rehearse 3:00 ×5, record backup video")],
    ];
    s.addTable(rows, { x: 0.5, y: 2.4, w: 12.33, colW: [1.1, 2.9, 2.9, 2.7, 2.73], rowH: [0.45, 0.8, 0.6, 0.6, 0.6], fontFace: SANS });
    box(s, 0.5, 5.6, 6.1, 1.3, { fill: "10281C", line: GRN, lw: 2 });
    txt(s, "BUILT 100% DURING THE 36 HOURS", 0.7, 5.7, 5.7, 0.3, { fontSize: 14, bold: true, color: GRN });
    txt(s, "Public repo, timestamped commits. We bring only the design, demo script, scenario spec and slides.", 0.7, 6.05, 5.7, 0.75, { fontSize: 14 });
    box(s, 6.73, 5.6, 6.1, 1.3, { fill: PANEL, line: SUN, lw: 2 });
    txt(s, "STAGE FALLBACK", 6.93, 5.7, 5.7, 0.3, { fontSize: 14, bold: true, color: SUN });
    txt(s, "Replay mode plus a backup video, so a live LLM failure can't sink the demo.", 6.93, 6.05, 5.7, 0.75, { fontSize: 14 });
  }

  // ================= 8. WHY US =================
  {
    const s = slideFor("Why us, and why we can ship it in 36 hours",
      "We studied this problem before the event: CERT-In and DPDP research, a threat-modelled design and designed synthetic datasets. That is thinking, not code, and all event code is written fresh in a new public repo during the 36 hours. The track record shows what the team has shipped before; close on: every sentence provable.",
      "WHY US");
    box(s, 0.5, 1.5, 6.1, 2.4, { fill: PANEL, line: TEAL, lw: 2 });
    txt(s, "WHAT WE BRING (thinking, no code)", 0.7, 1.6, 5.7, 0.3, { fontSize: 12, bold: true, color: TEAL, fontFace: MONO });
    txt(s, [
      { text: "CERT-In and DPDP research, checked against primary texts", options: { bullet: { indent: 14 }, breakLine: true, paraSpaceAfter: 6 } },
      { text: "A threat-modelled design for the loop", options: { bullet: { indent: 14 }, breakLine: true, paraSpaceAfter: 6 } },
      { text: "Synthetic attack datasets, designed", options: { bullet: { indent: 14 }, breakLine: true, paraSpaceAfter: 6 } },
      { text: "A demo script and a 20-case evaluation plan", options: { bullet: { indent: 14 } } },
    ], 0.7, 1.95, 5.7, 1.9, { fontSize: 16 });
    box(s, 6.73, 1.5, 6.1, 2.4, { fill: PANEL, line: GRN, lw: 2 });
    txt(s, "WHAT WE BUILD AT THE EVENT", 6.93, 1.6, 5.7, 0.3, { fontSize: 12, bold: true, color: GRN, fontFace: MONO });
    txt(s, "All event code written fresh.", 6.93, 1.95, 5.7, 0.45, { fontSize: 22, bold: true, color: GRN });
    txt(s, "A new public repo, started at hour 0, with timestamped commits. Open-source libraries and public models are used and credited. Earlier work is research and design, not submitted code.", 6.93, 2.5, 5.7, 1.35, { fontSize: 14 });
    txt(s, "TRACK RECORD", 0.5, 4.02, 4, 0.28, { fontSize: 12, bold: true, color: SUN, fontFace: MONO, charSpacing: 2 });
    box(s, 0.5, 4.35, 4.6, 1.45, { fill: PANEL, line: SUN, lw: 2 });
    s.addText([
      { text: "Mahak Fahad (Lead)", options: { bold: true, color: TXT, fontSize: 14, breakLine: true } },
      { text: "Founder of Hotscan (hotscan.in). Built APEX (a multi-agent dev engine), evidencetrail and traceproof.", options: { color: TXT, fontSize: 12 } },
    ], { x: 0.65, y: 4.35, w: 4.3, h: 1.45, margin: 0, valign: "middle", fontFace: SANS, isTextBox: true });
    [["Roshini R", "Pitch lead, product and business", "CSE, Chennai Institute of Technology"], ["Annika Meril Babu", "Frontend / UI", "Chennai Institute of Technology"], ["Kanish Karthikeyan", "Security and data engineer", "Chennai Institute of Technology"]].forEach((m, i) => {
      const x = 5.25 + i * 2.55;
      box(s, x, 4.35, 2.45, 1.45, { fill: PANEL, line: LINE });
      s.addText([
        { text: m[0], options: { bold: true, color: TXT, fontSize: 14, breakLine: true } },
        { text: m[1], options: { color: SUN, fontSize: 12, breakLine: true } },
        { text: m[2], options: { color: MUTED, fontSize: 12 } },
      ], { x: x + 0.12, y: 4.35, w: 2.25, h: 1.45, margin: 0, valign: "middle", fontFace: SANS, isTextBox: true });
    });
    box(s, 0.5, 5.95, 12.33, 0.95, { fill: PANEL2, line: SUN, lw: 2 });
    txt(s, "Zero trust in the AI. Every sentence provable.", 0.7, 6.0, 11.9, 0.5, { fontSize: 28, bold: true, color: SUN, valign: "middle" });
    txt(s, "Team Zero Trust Issues  ·  PRAHARI  ·  Chennai Institute of Technology", 0.7, 6.5, 11.9, 0.32, { fontSize: 14, bold: true });
  }

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("done");
}
main().catch((e) => { console.error(e); process.exit(1); });
