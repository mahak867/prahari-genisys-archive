"""CERT-In incident report draft (Directions of 28 Apr 2022 under s.70B(6) IT Act; see SOURCES.md)."""
from __future__ import annotations

from .case import CaseContext, assets
from .clock import certin_clock, fmt, parse_ts
from .common import (Block, Draft, Dropped, Field_, Phraser, build_section, check_text, facts_mentioning, to_fill)

CERTIN_EMAIL = "incident@cert-in.org.in"

# Annexure I (20 types) - ids are ours, labels follow the Directions' wording.
ANNEXURE_I = [
    "Targeted scanning/probing of critical networks/systems",
    "Compromise of critical systems/information",
    "Unauthorised access of IT systems/data",
    "Defacement of website or intrusion into a website and unauthorised changes such as inserting malicious code, links to external websites etc.",
    "Malicious code attacks (e.g. virus/worm/trojan/Bots/Spyware/Ransomware/Crypto miners)",
    "Attack on servers such as Database, Mail and DNS and network devices such as Routers",
    "Identity Theft, spoofing and phishing attacks",
    "Denial of Service (DoS) and Distributed Denial of Service (DDoS) attacks",
    "Attacks on Critical infrastructure, SCADA and operational technology systems and Wireless networks",
    "Attacks on Application such as E-Governance, E-Commerce etc.",
    "Data Breach",
    "Data Leak",
    "Attacks on Internet of Things (IoT) devices and associated systems, networks, software, servers",
    "Attacks or incident affecting Digital Payment systems",
    "Attacks through Malicious mobile Apps",
    "Fake mobile Apps",
    "Unauthorised access to social media accounts",
    "Attacks or malicious/suspicious activities affecting Cloud computing systems/servers/software/applications",
    "Attacks or malicious/suspicious activities affecting systems/servers/networks/software/applications related to Big Data, Block chain, virtual assets, virtual asset exchanges, custodian wallets, Robotics, 3D and 4D Printing, additive manufacturing, Drones",
    "Attacks or malicious/suspicious activities affecting systems/servers/software/applications related to Artificial Intelligence and Machine Learning",
]

# MITRE technique prefix / claim keyword -> Annexure I index
_TECH = {"T1110": 2, "T1078": 2, "T1021": 2, "T1003": 1, "T1621": 2, "T1530": 10, "T1567": 10, "T1041": 10,
         "T1486": 4, "T1566": 6, "T1190": 9, "T1499": 7}
_KW = {2: ("unauthori", "login", "password spray", "brute", "mfa", "rdp", "lateral"), 10: ("exfil", "getobject", "kyc", "download"),
       4: ("ransom", "malware", "malicious code"), 1: ("lsass", "credential dump", "critical"), 17: ("s3", "bucket", "cloud", "iam")}


def annexure_matches(facts) -> list[tuple[int, list[str]]]:
    hits: dict[int, list[str]] = {}
    for f in facts:
        idx = {i for p, i in _TECH.items() if f.technique.startswith(p)}
        low = f.claim.lower()
        idx |= {i for i, kws in _KW.items() if any(k in low for k in kws)}
        for i in idx:
            hits.setdefault(i, []).append(f.id)
    return sorted((i, list(dict.fromkeys(r))) for i, r in hits.items())


def _fv(v) -> str:
    return str(v) if v not in (None, "", []) else ""


def generate_certin(ctx: CaseContext, phraser: Phraser | None = None) -> Draft:
    facts = ctx.nfacts()
    valid = {f.id for f in facts}
    dropped: list[Dropped] = []
    clk = certin_clock(ctx.detected_at)
    v = ctx.verdict
    sev, vlabel, conf = _val(v, "severity"), _val(v, "verdict"), _val(v, "confidence")
    reg = assets(ctx.cmdb)
    org, rep = ctx.org, ctx.reporter

    def F(label, val, src, fill):
        return Field_(label, _fv(val) or to_fill(fill), src if _fv(val) else "TO FILL")

    # 1 reporter
    b1 = Block("reporter", "1. Reporter and organisation details", [
        F("Name of reporter", rep.get("name"), "case metadata", "name of reporting person"),
        F("Designation", rep.get("designation"), "case metadata", "designation"),
        F("Organisation", org.get("name"), "case metadata", "organisation name"),
        F("Sector", org.get("sector"), "case metadata", "sector"),
        F("Address", org.get("address") or org.get("city"), "case metadata", "postal address"),
        F("Email", rep.get("email"), "case metadata", "reporter email"),
        F("Phone", rep.get("phone"), "case metadata", "reporter phone"),
        F("Reporting channel", f"Email to {CERTIN_EMAIL} (also phone/fax per CERT-In Directions)", "CERT-In Directions", ""),
    ])

    # 2 incident type (Annexure I)
    b2 = Block("incident_type", "2. Type of incident (Annexure I)")
    ms = annexure_matches(facts)
    if ms:
        for i, refs in ms:
            b2.sentences += check_text(f"Candidate Annexure I category {i + 1}: {ANNEXURE_I[i]} " + "".join(f"[{r}]" for r in refs) + ".",
                                       valid, "incident_type", dropped)
        b2.note = "Analyst to confirm the category/categories before filing."
    else:
        b2.note = to_fill("Annexure I incident type")

    # 3 timing
    occ = ctx.occurred_at
    b3 = Block("timing", "3. Timing", [
        F("Time of occurrence", fmt(parse_ts(occ)) if occ else "", "case metadata", "time of occurrence (earliest malicious event)"),
        Field_("Time of detection (clock start)", f"{fmt(clk.start)} / {fmt(clk.start, __import__('datetime').timezone.utc)}", "case metadata"),
        Field_("Reporting deadline (detection + 6 h)", f"{fmt(clk.deadline)} / {clk.as_dict()['deadline_utc']}", "computed"),
    ])

    # 4 summary
    b4 = Block("summary", "4. Incident summary")
    sref = [r for r in (_val(v, "fact_refs") or []) if r in valid]
    if sref:
        b4.sentences = check_text(
            f"PRAHARI assessed this case as {vlabel} with severity {sev} (confidence {conf}) " + "".join(f"[{r}]" for r in sref) + ".",
            valid, "summary", dropped)
    else:
        b4.note = to_fill("incident summary (no verdict fact refs)")

    # 5 affected systems
    b5 = Block("affected", "5. Affected systems")
    names = [n for n in reg if facts_mentioning(facts, n)]
    for n in names:
        a = reg[n]
        refs = [f.id for f in facts_mentioning(facts, n)]
        b5.fields += [Field_(f"{n}: IP / OS / criticality / owner",
                             " / ".join(_fv(a.get(k)) or to_fill(k) for k in ("ip", "os", "criticality", "owner")), "CMDB")]
        b5.sentences += check_text(f"Asset {n} is referenced in the evidence " + "".join(f"[{r}]" for r in refs) + ".", valid, "affected", dropped)
    if not names:
        b5.note = to_fill("affected systems: IP address, OS, hostname (no CMDB asset matched the evidence)")

    # 6 symptoms / evidence
    b6 = build_section("evidence", "6. Observed activity (evidence)", facts, valid, dropped, phraser,
                       "Describe the observed attacker activity chronologically.", "observed activity")

    # 7 actions
    b7 = Block("actions", "7. Actions taken / proposed")
    for a in ctx.actions:
        refs = [r for r in (_val(a, "fact_refs") or [])]
        state = "executed automatically" if _val(a, "auto") else "proposed, pending human approval"
        b7.sentences += check_text(f"Action {_val(a, 'label')} on {_val(a, 'target')} was {state} " + "".join(f"[{r}]" for r in refs) + ".",
                                   valid, "actions", dropped)
    if not b7.sentences:
        b7.note = to_fill("response actions taken")

    # 8 remaining fields
    b8 = Block("other", "8. Other mandatory/requested particulars", [
        Field_("Logs preserved (rolling 180 days, ICT systems)", to_fill("confirm log retention and attach relevant logs"), "TO FILL"),
        Field_("Impact (data/systems/business)", to_fill("impact assessment"), "TO FILL"),
        Field_("Remedial measures taken", to_fill("measures implemented so far"), "TO FILL"),
        Field_("Information on the attacker/IOCs", to_fill("IOCs shared (IPs, hashes) after analyst review"), "TO FILL"),
        Field_("Point of contact designated with CERT-In", to_fill("designated PoC name, email, phone"), "TO FILL"),
    ])
    return Draft("certin", "CERT-In Cyber Security Incident Report (DRAFT)", ctx.case_id, ctx.detected_at,
                 [clk.as_dict(ctx.now)], [], [b1, b2, b3, b4, b5, b6, b7, b8], dropped, sorted(valid))


def _val(o, k, d=""):
    return o.get(k, d) if isinstance(o, dict) else getattr(o, k, d)
