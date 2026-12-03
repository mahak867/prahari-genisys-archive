import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prahari.compliance import CaseContext, check_text, generate_certin, generate_dpdp, certin_clock, dpdp_clock, export  # noqa: E402
from prahari.compliance.common import Dropped, llm_phraser  # noqa: E402
from prahari.schemas import Action, Fact, Verdict  # noqa: E402

REF = re.compile(r"\[F\d+\]")


@pytest.fixture
def ctx():
    facts = [
        Fact(id="F1", claim="Password spray of 14 accounts from 198.51.100.23", cite=["E-01"], technique="T1110"),
        Fact(id="F3", claim="r.mehta logged in successfully from threat-intel listed IP 203.0.113.45", cite=["E-04"], technique="T1078"),
        Fact(id="F5", claim="RDP session to FIN-WS-07 from VPN pool", cite=["E-06"], technique="T1021"),
        Fact(id="F6", claim="LSASS minidump created on FIN-WS-07", cite=["E-07"], technique="T1003"),
        Fact(id="F7", claim="svc-backup issued GetObject on the KYC bucket (customer KYC records)", cite=["E-09"], technique="T1530"),
    ]
    v = Verdict(verdict="TRUE_POSITIVE", severity="P1", confidence=0.93, summary="x", fact_refs=["F1", "F3", "F7"])
    acts = [Action(id="A1", label="Revoke sessions", tool="idp", target="r.mehta", auto=True, fact_refs=["F3"]),
            Action(id="A4", label="Isolate host", tool="edr", target="FIN-WS-07", fact_refs=["F5", "F6"]),
            Action(id="A9", label="Uncited action", tool="x", target="y")]
    cmdb = {"hosts": {"FIN-WS-07": {"ip": "10.20.4.37", "os": "Windows 11", "criticality": "HIGH", "owner": "a.iyer"}}}
    return CaseContext("INC-2041", "2027-01-14T02:25:00+05:30", v, facts, cmdb,
                       {"name": "Kesar Fintech Pvt Ltd", "sector": "Fintech", "city": "Jaipur"}, {}, acts,
                       occurred_at="2027-01-14T01:10:00+05:30", now="2027-01-14T02:25:00+05:30")


def test_no_unreferenced_sentence(ctx):
    for gen in (generate_certin, generate_dpdp):
        d = gen(ctx)
        sents = d.all_sentences()
        assert sents
        valid = set(d.valid_ids)
        for s in sents:
            assert s.refs and set(s.refs) <= valid
        md = d.markdown()
        for line in md.splitlines():
            if line.startswith("- ") and "[F" in line:
                assert REF.search(line)
        assert "DRAFT" in md and "not legal advice" in md
        assert all(s["fact_refs"] for s in d.report_event()["sections"])


def test_uncited_action_dropped_and_logged(ctx):
    d = generate_certin(ctx)
    assert any("Uncited action" in x.text and x.reason == "no fact_ref" for x in d.dropped)
    assert "Uncited action" not in d.markdown()


def test_invalid_refs_dropped():
    dropped: list[Dropped] = []
    out = check_text("Claim A [F1]. Claim B [F99]. Claim C has none. Claim D [F1][F42]. Claim E. [F2]", {"F1", "F2"}, "t", dropped)
    assert [(s.text, s.refs) for s in out] == [("Claim A", ["F1"]), ("Claim D", ["F1"]), ("Claim E", ["F2"])]
    reasons = [d.reason for d in dropped]
    assert any("F99" in r for r in reasons) and "no fact_ref" in reasons


def test_phraser_output_is_gated(ctx):
    bad = lambda sec, facts, instr: "Hallucinated claim with no ref. Real thing happened [F1]. Fake cite [F77]."
    d = generate_certin(ctx, phraser=bad)
    ev = next(b for b in d.blocks if b.key == "evidence")
    assert [s.refs for s in ev.sentences] == [["F1"]]
    assert len(d.dropped) >= 2

    def boom(*a):
        raise RuntimeError("llm down")
    d2 = generate_certin(ctx, phraser=boom)       # falls back to deterministic text
    assert len(next(b for b in d2.blocks if b.key == "evidence").sentences) == 5


def test_llm_phraser_adapter(ctx):
    class FakeLLM:
        def chat_json(self, msgs):
            return {"sentences": ["Spray observed [F1].", "Unsupported."]}
    d = generate_dpdp(ctx, phraser=llm_phraser(FakeLLM()))
    nat = next(b for b in d.blocks if b.key == "nature")
    assert [s.text for s in nat.sentences] == ["Spray observed"]


def test_deadline_math_ist_utc():
    c = certin_clock("2027-01-14T02:25:00+05:30")
    assert c.deadline.isoformat() == "2027-01-14T08:25:00+05:30"
    assert c.deadline == datetime(2027, 1, 14, 2, 55, tzinfo=timezone.utc)
    # same instant expressed in UTC crossing midnight
    c2 = certin_clock("2027-01-13T21:00:00Z")
    assert c2.as_dict()["deadline_ist"] == "2027-01-14 08:30:00 IST"
    assert c2.as_dict()["deadline_utc"] == "2027-01-14 03:00:00 UTC"
    assert certin_clock("2027-01-14T02:25:00").start.utcoffset() == timedelta(hours=5, minutes=30)  # naive = IST
    assert c.remaining_str("2027-01-14T02:30:00+05:30") == "05:55:00 left"
    assert c.remaining_str("2027-01-14T03:00:00Z") == "00:05:00 OVERDUE"
    assert dpdp_clock("2027-01-14T02:25:00+05:30").deadline == datetime(2027, 1, 17, 2, 25, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    assert c.remaining("2027-01-14T02:55:00Z") == timedelta(0)


MANDATORY_CERTIN = ["Name of reporter", "Organisation", "Sector", "Address", "Email", "Phone", "Time of occurrence",
                    "Time of detection", "Type of incident", "Affected systems", "Logs preserved", "Impact",
                    "Remedial measures", "Point of contact"]


def test_certin_mandatory_fields_filled_or_to_fill(ctx):
    d = generate_certin(ctx)
    md = d.markdown()
    for label in MANDATORY_CERTIN:
        assert label.lower() in md.lower(), label
    for b in d.blocks:
        for f in b.fields:
            assert f.value.strip() and (not f.missing or f.value.startswith("[TO FILL:"))
    assert "[TO FILL: reporter email]" in md
    assert "Kesar Fintech Pvt Ltd" in md
    assert "FIN-WS-07: IP / OS / criticality / owner:** 10.20.4.37" in md
    assert "Unauthorised access of IT systems/data" in md and "Data Breach" in md


def test_empty_case_gets_to_fill_not_invention():
    v = Verdict(verdict="INCONCLUSIVE", severity="P3", confidence=0.4, summary="x")
    c = CaseContext("X", "2027-01-14T02:25:00+05:30", v, [Fact(id="F1", claim="Unusual event", cite=["E-1"])])
    d = generate_certin(c)
    md = d.markdown()
    assert "[TO FILL: Annexure I incident type]" in md and "[TO FILL: response actions taken]" in md


def test_dpdp_applicability_banner_and_timer(ctx):
    d = generate_dpdp(ctx)
    assert any("13 May 2027" in b for b in d.banners)
    assert "2027-01-17 02:25:00 IST" in d.markdown()
    late = CaseContext(**{**ctx.__dict__, "detected_at": "2027-06-01T10:00:00+05:30"})
    assert generate_dpdp(late).banners == []


def test_exports_and_schema_report(ctx, tmp_path):
    d = generate_dpdp(ctx)
    md, js = export(d, tmp_path)
    assert md.exists() and js.exists()
    r = d.to_report()
    assert r.kind == "dpdp" and all(s.fact_refs for s in r.sections)
    ev = d.report_event()
    assert ev["type"] == "report" and ev["kind"] == "dpdp"
