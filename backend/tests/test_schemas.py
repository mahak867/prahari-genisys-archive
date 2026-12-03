import pytest
from pydantic import ValidationError

from prahari import schemas as S

EV = dict(event_id="ev-00001", time="2027-01-14T02:24:21+05:30", source="idp", actor="r.mehta", src_ip="203.0.113.45",
          host="", action="user.session.start", outcome="success", raw="{}", attrs={"mfa": "push_ok"})

SAMPLES = [
    S.Event(**EV),
    S.Alert(alert_id="INC-2041", time="2027-01-14T02:25:00+05:30", title="t", entities={"user": ["r.mehta"]}),
    S.Fact(id="F1", claim="c", cite=["ev-00001"], conf=0.9, technique="T1078"),
    S.Hypothesis(id="H2", claim="data exfiltrated", conf=0.55, reason="no egress evidence"),
    S.Challenge(target_id="H2", objection="GetObject is not egress", action="demote", new_conf=0.55),
    S.Gap(id="G1", source="vpn", window_start="2027-01-14T02:24:00+05:30", window_end="2027-01-14T02:35:00+05:30", description="x"),
    S.Action(id="A4", label="Isolate FIN-WS-07", tool="edr.isolate", target="FIN-WS-07", criticality="HIGH", reversible=True),
    S.Verdict(verdict="TRUE_POSITIVE", severity="P1", confidence=0.9, summary="s", fact_refs=["F1"]),
    S.Report(kind="certin", case_id="INC-2041", detected_at="2027-01-14T02:25:00+05:30",
             sections=[S.ReportSection(text="t [F1]", fact_refs=["F1"])]),
    S.AgentEvent(agent="Triage", state="running", msg="m"),
    S.Handoff(agent="Planner", to="LogAnalyst", dtype="evidence", msg="m", evidence_id="E-01"),
    S.FindingEvent(id="F1", claim="c", kind="FACT", conf=1, cite="ev-00001", cite_text="raw", technique="T1078"),
    S.FindingUpdate(id="F5", kind="HYPOTHESIS", conf=0.55, cite="no egress evidence"),
    S.ThreatEvent(level="HIGH"),
    S.ApprovalEvent(actions=[S.ApprovalAction(id="A4", label="Isolate", blast_radius="HIGH", criticality="HIGH", fact_refs=["F6"])]),
    S.AuditEvent(seq=47, ts="2027-01-14T02:25:01+05:30", actor="Triage", event="classified", payload_digest="a" * 64, prev="b" * 64, hash="c" * 64),
    S.ReportEvent(kind="dpdp", sections=[S.ReportSection(text="t", fact_refs=["F7"])]),
]


@pytest.mark.parametrize("obj", SAMPLES, ids=lambda o: type(o).__name__)
def test_round_trip(obj):
    again = type(obj).model_validate_json(obj.model_dump_json())
    assert again == obj
    assert type(obj).model_validate(obj.model_dump()) == obj


def test_ui_event_dispatch():
    for obj in SAMPLES[9:]:
        parsed = S.parse_ui_event(obj.model_dump(exclude_none=True))
        assert type(parsed) is type(obj)


def test_replay_line():
    line = S.ReplayLine(t_ms=1500, event=S.ThreatEvent(level="HIGH").model_dump())
    assert S.ReplayLine.model_validate_json(line.model_dump_json()) == line


def test_fact_needs_citation_and_extra_forbidden():
    with pytest.raises(ValidationError):
        S.Fact(id="F1", claim="c", cite=[])
    with pytest.raises(ValidationError):
        S.Event(**EV, bogus=1)
    with pytest.raises(ValueError):
        S.parse_ui_event({"type": "nope"})
