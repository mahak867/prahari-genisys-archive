"""DPDP breach intimation draft (DPDP Act 2023 s.8(6); DPDP Rules 2025 r.7; see SOURCES.md).

Rule 7(2): Board gets (a) a description "without delay" (nature, extent, timing, location, likely impact) and
(b) updated/detailed information within 72 h of becoming aware (extendable by the Board on written request).
Rule 7(1): each affected Data Principal is told "without delay" (nature, consequences, mitigation, safety steps, contact).
Obligations commence 18 months after the Rules' publication (G.S.R. 846(E), Gazette of India No. 760 dated 13 Nov 2025; Rule 1(4) -> 13 May 2027): the draft says so when the case
date is earlier (readiness exercise, not yet a legal obligation).
"""
from __future__ import annotations

from datetime import datetime

from .case import CaseContext, assets
from .clock import IST, UTC, dpdp_clock, fmt, parse_ts
from .common import Block, Draft, Dropped, Field_, Phraser, build_section, check_text, facts_mentioning, to_fill

RULE7_COMMENCEMENT = datetime(2027, 5, 13, tzinfo=IST)   # Rule 1(4): 18 months after Gazette publication on 13 Nov 2025 (G.S.R. 846(E))
PERSONAL_DATA_KW = ("kyc", "personal", "customer", "pii", "aadhaar", "pan ", "account holder")
PENALTY_NOTE = ("Maximum penalties under the Schedule: up to Rs 250 crore for failure to take reasonable security safeguards "
                "(s.8(5)); up to Rs 200 crore for failure to give the Board/Data Principals notice of a breach (s.8(6)). Ceilings, "
                "imposed by the Board after inquiry.")


def _val(o, k, d=""):
    return o.get(k, d) if isinstance(o, dict) else getattr(o, k, d)


def generate_dpdp(ctx: CaseContext, phraser: Phraser | None = None) -> Draft:
    facts = ctx.nfacts()
    valid = {f.id for f in facts}
    dropped: list[Dropped] = []
    aware = parse_ts(ctx.detected_at)
    clk = dpdp_clock(ctx.detected_at)
    v = ctx.verdict
    banners = []
    if aware < RULE7_COMMENCEMENT:
        banners.append(f"Rule 7 breach-intimation duties apply from 13 May 2027 (Rule 1(4): eighteen months after Gazette publication on 13 Nov 2025, G.S.R. 846(E); "
                       f"first operative day 13 or 14 May - confirm with counsel). This incident ({fmt(aware)}) pre-dates that: "
                       f"this draft is a readiness exercise, not a statutory filing.")
    pd_facts = [f for f in facts if any(k in f.claim.lower() for k in PERSONAL_DATA_KW)]

    b1 = Block("fiduciary", "1. Data Fiduciary", [
        Field_("Name", ctx.org.get("name") or to_fill("Data Fiduciary name"), "case metadata" if ctx.org.get("name") else "TO FILL"),
        Field_("Registered address", ctx.org.get("address") or ctx.org.get("city") or to_fill("registered address"), "case metadata" if (ctx.org.get("address") or ctx.org.get("city")) else "TO FILL"),
        Field_("Business contact (DPO / designated person)", to_fill("DPO or person able to answer Data Principals' questions"), "TO FILL"),
        Field_("Moment of becoming aware (72 h clock start)", f"{fmt(aware)} / {fmt(aware, UTC)}", "case metadata"),
        Field_("Board detailed-report deadline (+72 h)", f"{clk.as_dict()['deadline_ist']} / {clk.as_dict()['deadline_utc']}", "computed"),
    ])

    # r.7(2)(a): nature, extent, timing, location, likely impact
    b2 = build_section("nature", "2. Nature of the breach", facts, valid, dropped, phraser,
                       "Describe what happened (nature, timing, location of the breach).", "nature of breach")
    b3 = Block("extent", "3. Extent - personal data involved")
    if pd_facts:
        for f in pd_facts:
            b3.sentences += check_text(f"{f.claim.rstrip('.')} [{f.id}].", valid, "extent", dropped)
    b3.fields = [Field_("Number of Data Principals affected", to_fill("count of affected Data Principals"), "TO FILL"),
                 Field_("Categories of personal data", to_fill("categories (e.g. KYC identifiers, contact details)"), "TO FILL")]
    if not pd_facts:
        b3.note = to_fill("whether personal data was involved: no evidence fact mentions personal data")
    b4 = Block("impact", "4. Likely impact")
    sref = [r for r in (_val(v, "fact_refs") or []) if r in valid]
    if sref:
        b4.sentences = check_text(f"PRAHARI rated the incident {_val(v, 'severity')} / {_val(v, 'verdict')} " + "".join(f"[{r}]" for r in sref) + ".",
                                  valid, "impact", dropped)
    b4.fields = [Field_("Likely impact on Data Principals", to_fill("assessed consequences (fraud, identity misuse...)"), "TO FILL")]
    # r.7(2)(b) detailed
    b5 = Block("mitigation", "5. Mitigation and remedial measures")
    for a in ctx.actions:
        state = "executed automatically" if _val(a, "auto") else "proposed, pending human approval"
        b5.sentences += check_text(f"Measure {_val(a, 'label')} on {_val(a, 'target')} was {state} " +
                                   "".join(f"[{r}]" for r in (_val(a, 'fact_refs') or [])) + ".", valid, "mitigation", dropped)
    b5.fields = [Field_("Measures to prevent recurrence", to_fill("remedial measures"), "TO FILL")]
    b6 = Block("cause", "6. Findings on the person who caused the breach", [
        Field_("Identity / attribution findings", to_fill("findings regarding the person responsible, if any"), "TO FILL")])
    for f in facts_mentioning(facts, "attacker", "external ip", "threat-intel", "listed"):
        b6.sentences += check_text(f"{f.claim.rstrip('.')} [{f.id}].", valid, "cause", dropped)
    b7 = Block("principals", "7. Notice to affected Data Principals (r.7(1))", [
        Field_("Date/time and channel of intimation", to_fill("when and via which registered channel Data Principals were told"), "TO FILL"),
        Field_("Safety steps advised to Data Principals", to_fill("steps they can take to protect their interests"), "TO FILL"),
    ], note="Notice must be concise, plain and sent without delay via the Data Principal's registered account/contact channel.")
    b8 = Block("penalty", "8. Exposure", note=PENALTY_NOTE)
    return Draft("dpdp", "DPDP Personal Data Breach Intimation (DRAFT)", ctx.case_id, ctx.detected_at,
                 [clk.as_dict(ctx.now)], banners, [b1, b2, b3, b4, b5, b6, b7, b8], dropped, sorted(valid))
