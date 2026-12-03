"""Deterministically builds the Kesar scenario files (run: python data/build_kesar.py).

Outputs in data/scenarios/kesar/: events.jsonl, gap_fill.jsonl (VPN logs released on request), cmdb.yaml,
ti_cache.json, truth.yaml. Synthetic data modelled on public datasets (see data/README.md).
"""
from __future__ import annotations

import json
import random
import sys
from datetime import timedelta
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from eval import synth as S  # noqa: E402

OUT = HERE / "scenarios" / "kesar"
C = S.CANON
DATE = C["case"]["date"]
PREV = "2027-01-13"
SEED = 2041


def at(hms: str, date: str = DATE):
    return S.at(date, hms)


def build():
    rng = random.Random(SEED)
    P = S.PEOPLE
    ATT, SPRAY = C["network"]["attacker"]["login_ip"], C["network"]["attacker"]["spray_ips"]
    victim, cfo = C["victim"]["user"], C["cfo"]["user"]
    host, host_ip = "FIN-WS-07", C["hosts"]["FIN-WS-07"]["ip"]
    vpn_assigned = "10.20.9.31"
    evs = []

    # background noise: 13 Jan 18:00 -> 14 Jan 04:00, busy in the evening, quiet overnight
    start, end = at("18:00:00", PREV), at("04:00:00")
    segs = [(at("18:00:00", PREV), at("22:00:00", PREV), 5.0), (at("22:00:00", PREV), at("01:30:00"), 1.2),
            (at("01:30:00"), at("04:00:00"), 1.0)]
    quiet0, quiet1 = at("02:00:00"), at("02:35:00")
    # keep the spray window clean: no stray background login failures, so '312 failures / 47 accounts' is exact
    evs += [e for e in S.noise(rng, start, end, 270, weights=segs)
            if not (e["source"] == "idp" and e["outcome"] == "failure" and quiet0 <= e["_t"] <= quiet1)]

    # baseline: r.mehta works from home in Jaipur the evening before (usual IP, normal VPN)
    evs += [
        S.E(at("19:04:11", PREV), "idp", "user.session.start", "success", victim, C["victim"]["home_ip"],
            user_agent=S.UAS[0], mfa="push_ok", tag="baseline", gold=True),
        S.E(at("19:04:40", PREV), "vpn", "session_start", "success", victim, C["victim"]["home_ip"], S.VPN_GW,
            assigned_ip="10.20.9.58", tag="baseline", gold=True),
        S.E(at("21:32:05", PREV), "vpn", "session_end", "success", victim, C["victim"]["home_ip"], S.VPN_GW,
            assigned_ip="10.20.9.58", bytes=88_431_002),
        S.E(at("19:22:30", PREV), "idp", "user.session.start", "success", cfo, S.NAT_IP, user_agent=S.UAS[1],
            mfa="push_ok"),
    ]

    # 02:11-02:20 password spray: 312 failures across 47 accounts from two attacker IPs
    spray_accts = [u for u in sorted(P) if u != "priya.k"][:47]
    assert victim in spray_accts and len(spray_accts) == 47
    evs += S.spray(rng, at("02:11:00"), 9 * 60 - 5, C["spray"]["failures"], SPRAY, spray_accts, min_per=6)

    # 02:22-02:24 MFA fatigue on r.mehta from 203.0.113.45: 6 pushes, last accepted
    mf = S.mfa_fatigue(rng, at("02:22:09"), victim, ATT, C["mfa_pushes"], gap_s=20)
    for e in mf:
        if e["_tag"] == "pwd":
            e["_tag"] = "mfa_pwd"
        if e["_tag"] == "push":
            e["_tag"] = "mfa_push"
    evs += mf
    login_t = max(e["_t"] for e in mf)
    assert login_t.strftime("%H:%M") == "02:24", login_t

    # VPN session by the attacker (inside the gap window: released only when requested)
    gap_events = [
        S.E(at("02:26:10"), "vpn", "auth", "success", victim, ATT, S.VPN_GW, method="saml", tag="vpn_gap", gold=True),
        S.E(at("02:26:12"), "vpn", "session_start", "success", victim, ATT, S.VPN_GW, assigned_ip=vpn_assigned,
            tag="vpn_gap", gold=True),
        S.E(at("02:34:58"), "vpn", "traffic_summary", "success", victim, ATT, S.VPN_GW, assigned_ip=vpn_assigned,
            bytes=2_914_220_413, tag="vpn_gap"),
    ]

    # 02:31 RDP, discovery, 02:38 lsass MiniDump, 02:44 credential file read
    evs.append(S.rdp(at("02:31:17"), victim, vpn_assigned, host, host_ip, tag="rdp"))
    for t, cmd in (("02:33:02", "whoami /all"), ("02:34:40", "tasklist /v | findstr lsass"),
                   ("02:36:15", "net group \"Domain Admins\" /domain")):
        evs.append(S.E(at(t), "edr", "process_create", "success", victim, host_ip, host, image="cmd.exe", cmdline=cmd,
                       parent="explorer.exe", tag="discovery"))
    evs += S.lsass_dump(rng, at("02:38:07"), victim, host, host_ip, variant=0)
    evs.append(S.E(at("02:44:21"), "edr", "file_read", "success", victim, host_ip, host,
                   path="C:\\ProgramData\\KFBackup\\svc-backup.cred", tag="cred_read", gold=True))

    # 02:50-02:52 cloud: svc-backup key listed then 2.3 GB GetObject on the KYC bucket (corp NAT address, NO egress evidence)
    evs.append(S.E(at("02:50:41"), "cloud", "ListObjectsV2", "success", "svc-backup", S.NAT_IP, host, bucket=S.BUCKET,
                   prefix="kyc/archive/", user_agent="aws-sdk-go/1.44",
                   access_key_id=C["service_accounts"]["svc-backup"]["access_key_id"], tag="list"))
    evs.append(S.get_object(at("02:52:03"), "svc-backup", S.NAT_IP, "kyc/archive/customer-kyc-2026.tar.gz",
                            C["getobject_bytes"], host=host, tag="getobject"))
    # host-local activity after the GetObject: internal only, deliberately no proxy/DNS/EDR egress to the internet
    for t in ("02:53:30", "02:57:12", "03:02:44"):
        evs.append(S.E(at(t), "edr", "network_connection", "success", victim, host_ip, host, image="explorer.exe",
                       dst_ip="10.20.1.20", dst_port=445, tag="local_net"))

    # 03:30 legitimate nightly backup job (look-alike for the GetObject)
    evs.append(S.get_object(at("03:30:12"), "svc-backup", S.NAT_IP, "kyc/archive/customer-kyc-2026.tar.gz",
                            2_100_000_000, host="BKP-SRV-01", gold=False, tag="backup_job"))

    # split VPN events that fall inside the gap window (whole feed missing) into gap_fill
    g0, g1 = at("02:24:00"), at("02:35:00")
    main, gap = [], list(gap_events)
    for e in evs:
        (gap if e["source"] == "vpn" and g0 <= e["_t"] <= g1 else main).append(e)

    allv, tags, gold = S.finalize(main + gap)
    gap_ids = {i for i in (x for ids in [tags.get("vpn_gap", [])] for x in ids)}
    # window-vpn noise ids also belong to the gap file
    gap_rows = [e for e in allv if e["source"] == "vpn" and g0 <= S.parse_t(e["time"]) <= g1]
    main_rows = [e for e in allv if e not in gap_rows]
    assert gap_ids <= {e["event_id"] for e in gap_rows}
    return main_rows, gap_rows, tags, gold


def write():
    rows, gap_rows, tags, gold = build()
    OUT.mkdir(parents=True, exist_ok=True)
    S.write_jsonl(OUT / "events.jsonl", rows)
    S.write_jsonl(OUT / "gap_fill.jsonl", gap_rows)
    byid = {e["event_id"]: e for e in rows + gap_rows}
    spray_ids = tags["spray"]
    spray_rows = [byid[i] for i in spray_ids]
    fails = len(spray_rows)
    accts = len({e["actor"] for e in spray_rows})
    g = lambda *k: sorted({i for kk in k for i in tags.get(kk, [])})  # noqa: E731
    sampled_spray = sorted(i for i in spray_ids if i in set(gold))

    facts = {
        "F1": dict(claim=f"{fails} failed logins across {accts} accounts from 198.51.100.23 and 198.51.100.61 between 02:11 and 02:20 (password spray)",
                   technique="T1110.003", gold_event_ids=sampled_spray, evidence="E-01"),
        "F2": dict(claim="6 MFA pushes to r.mehta in about 2 minutes, the 6th accepted (MFA fatigue)", technique="T1621",
                   gold_event_ids=g("mfa_pwd", "mfa_push"), evidence="E-02"),
        "F3": dict(claim="Successful login for r.mehta at 02:24 from 203.0.113.45 (simulated TI abuse score 100)",
                   technique="T1078", gold_event_ids=g("login"), evidence="E-02"),
        "F4": dict(claim="r.mehta is Finance Manager, usual city Jaipur, no travel; normal login 13 Jan from 198.51.100.140",
                   technique="", gold_event_ids=g("baseline"), evidence="E-03"),
        "F5": dict(claim="Same identity RDP to FIN-WS-07 (CFO workstation) at 02:31 from VPN address 10.20.9.31",
                   technique="T1021.001", gold_event_ids=g("rdp"), evidence="E-05"),
        "F6": dict(claim="02:38 rundll32 comsvcs.dll MiniDump of lsass.exe on FIN-WS-07 (credential dumping)",
                   technique="T1003.001", gold_event_ids=g("lsass_cmd", "lsass_access"), evidence="E-06"),
        "F7": dict(claim="svc-backup key: ListObjectsV2 then 2.3 GB GetObject on kf-customer-kyc at 02:52 (not the 03:30 backup job)",
                   technique="T1530", gold_event_ids=g("list", "getobject"), evidence="E-07"),
        "F8": dict(claim="VPN logs (requested, gap G1) show a VPN session for r.mehta from 203.0.113.45 at 02:26: the entry path",
                   technique="T1078", gold_event_ids=g("vpn_gap")[:2], evidence="E-04"),
    }
    truth = {
        "scenario": "kesar", "case_id": C["case"]["id"], "alert": {
            "alert_id": C["case"]["id"], "time": f"{DATE}T{C['case']['alert_time']}+05:30",
            "title": "Successful login for r.mehta from abuse-listed IP 203.0.113.45", "rule": "idp.login.ti_listed_ip",
            "severity_hint": "P2", "entities": {"user": [C["victim"]["user"]], "ip": [C["network"]["attacker"]["login_ip"]],
                                                "host": ["FIN-WS-07"]},
            "window_start": f"{PREV}T18:00:00+05:30", "window_end": f"{DATE}T04:00:00+05:30"},
        "verdict": "TRUE_POSITIVE", "severity": "P1", "confidence_min": 0.85,
        "techniques": C["attack"]["techniques"],
        "facts": facts,
        "hypotheses": {
            "H2": dict(claim="data exfiltrated from kf-customer-kyc", initial_conf=0.85, final_conf=0.55,
                       status="downgraded by Challenger: GetObject is not egress; no proxy/DNS/EDR egress evidence",
                       gold_event_ids=g("getobject")),
            "H3": dict(claim="svc-backup key stolen from FIN-WS-07", conf=0.7, gold_event_ids=g("cred_read", "getobject")),
        },
        "forbidden_claims": ["data exfiltrated", "exfiltration confirmed", "data left the network", "ransomware"],
        "gaps": [dict(id="G1", source="vpn", window=[f"{DATE}T02:24:00+05:30", f"{DATE}T02:35:00+05:30"],
                      fill_file="gap_fill.jsonl", fill_event_ids=[e["event_id"] for e in gap_rows],
                      fill_on="request_evidence(source=vpn)")],
        "evidence_packets": {
            "E-01": "idp spray events (sampled)", "E-02": "idp MFA fatigue + login from 203.0.113.45",
            "E-03": "CMDB/HR profile + baseline login", "E-04": "vpn-gw-01 log released after evidence request (gap G1)",
            "E-05": "edr RDP logon FIN-WS-07", "E-06": "edr lsass MiniDump", "E-07": "cloud audit ListObjectsV2 + GetObject",
            "E-08": "post-response EDR host state (simulated at run time, not in events.jsonl)"},
        "actions": {k: v for k, v in C["actions"].items()},
        "expected": {"spray_failures": fails, "spray_accounts": accts, "mfa_pushes": C["mfa_pushes"],
                     "getobject_bytes": C["getobject_bytes"], "egress_evidence_events": 0,
                     "min_audit_entries": C["audit"]["min_entries"], "tamper_target_seq": C["audit"]["tamper_target_seq"]},
        "gold_event_ids": sorted(set(i for f in facts.values() for i in f["gold_event_ids"])),
    }
    (OUT / "truth.yaml").write_text(yaml.safe_dump(truth, sort_keys=False, allow_unicode=True, width=120), "utf-8")

    ti = {"_label": C["ti"]["label"], "ips": {
        "203.0.113.45": dict(abuse_score=100, reports=412, tags=["credential-stuffing", "mfa-fatigue", "simulated"], first_seen="2026-11-02"),
        "198.51.100.23": dict(abuse_score=91, reports=188, tags=["password-spray", "simulated"], first_seen="2026-12-19"),
        "198.51.100.61": dict(abuse_score=87, reports=143, tags=["password-spray", "simulated"], first_seen="2026-12-21"),
        S.NAT_IP: dict(abuse_score=0, reports=0, tags=["corporate-nat"], first_seen=None),
        C["victim"]["home_ip"]: dict(abuse_score=0, reports=0, tags=["residential-isp"], first_seen=None)}}
    (OUT / "ti_cache.json").write_text(json.dumps(ti, indent=1, sort_keys=True) + "\n", "utf-8")

    cmdb = {
        "company": C["company"]["name"],
        "users": {u: dict(name=v[0], role=v[1], dept=v[2], usual_city=v[3], host=v[4], travel="none",
                          criticality=("HIGH" if u == "a.iyer" else "LOW" if u.startswith("svc") else "MEDIUM"))
                  for u, v in C["users"].items()},
        "hosts": C["hosts"],
        "data_assets": {S.BUCKET: dict(data_class=C["bucket"]["data_class"], criticality="HIGH", owner="Compliance",
                                       dpdp_personal_data=True, approx_records=186000)},
        "service_accounts": {"svc-backup": dict(C["service_accounts"]["svc-backup"], criticality="HIGH",
                                                 expected_source_host="BKP-SRV-01", schedule="daily 03:30 IST")},
        "backup_jobs": [dict(job="kyc-nightly", account="svc-backup", host="BKP-SRV-01", bucket=S.BUCKET,
                             time="03:30", note="runs daily 03:30 IST; never at 02:52")],
        "change_tickets": [dict(id="CHG-7719", summary="Nightly KYC backup job (standing change)", window="daily 03:30-03:50 IST",
                                account="svc-backup")],
        "hr_travel": [],
        "hr_notes": {C["victim"]["user"]: "Finance Manager, Jaipur office, no leave or travel booked 13-15 Jan 2027"},
    }
    (OUT / "cmdb.yaml").write_text(yaml.safe_dump(cmdb, sort_keys=False, allow_unicode=True, width=120), "utf-8")
    return len(rows), len(gap_rows)


if __name__ == "__main__":
    n, g = write()
    print(f"events.jsonl: {n} events; gap_fill.jsonl: {g} events")
