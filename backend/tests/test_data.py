import hashlib
import ipaddress
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
import yaml

from prahari.schemas import Alert, Event

B = Path(__file__).resolve().parents[1]
K = B / "data" / "scenarios" / "kesar"
EVAL = B / "eval"
ALLOWED = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]
IP_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")


def jl(p):
    return [json.loads(l) for l in p.read_text("utf-8").splitlines() if l.strip()]


@pytest.fixture(scope="module")
def labels():
    return yaml.safe_load((EVAL / "labels.yaml").read_text("utf-8"))["alerts"]


@pytest.fixture(scope="module")
def cases():
    return {p.stem: (p.parent.name, json.loads(p.read_text("utf-8"))) for p in sorted((EVAL / "alerts").glob("*/*.json"))}


# ───────────── Kesar scenario ─────────────
def test_kesar_story():
    ev, gap = jl(K / "events.jsonl"), jl(K / "gap_fill.jsonl")
    truth = yaml.safe_load((K / "truth.yaml").read_text("utf-8"))
    assert len(ev) >= 400
    for e in ev + gap:
        Event.model_validate(e)
    ids = [e["event_id"] for e in ev + gap]
    assert len(ids) == len(set(ids))
    byid = set(ids)
    assert truth["gold_event_ids"] and set(truth["gold_event_ids"]) <= byid
    for f in truth["facts"].values():
        assert f["gold_event_ids"] and set(f["gold_event_ids"]) <= byid
    assert {e["source"] for e in ev} == {"idp", "vpn", "edr", "cloud", "dns", "proxy"}
    fails = [e for e in ev if e["source"] == "idp" and e["outcome"] == "failure" and "02:11" <= e["time"][11:16] <= "02:20"]
    assert (len(fails), len({e["actor"] for e in fails})) == (312, 47)
    pushes = [e for e in ev if e["action"] == "user.mfa.push" and e["actor"] == "r.mehta" and e["src_ip"] == "203.0.113.45"]
    assert len(pushes) == 6 and pushes[-1]["outcome"] == "success"
    # VPN gap: nothing 02:24-02:35 in events.jsonl, everything in gap_fill
    assert not [e for e in ev if e["source"] == "vpn" and "02:24" <= e["time"][11:16] <= "02:35"]
    assert gap and all(e["source"] == "vpn" for e in gap)
    assert set(truth["gaps"][0]["fill_event_ids"]) == {e["event_id"] for e in gap}
    # 2.3 GB GetObject at 02:52 and NO egress evidence (no proxy/dns/edr internet traffic from FIN-WS-07 after 02:38)
    go = [e for e in ev if e["action"] == "GetObject" and e["time"][11:16] == "02:52"]
    assert len(go) == 1 and go[0]["attrs"]["bytes"] == 2_300_000_000 and go[0]["attrs"]["bucket"] == "kf-customer-kyc"
    late = [e for e in ev if "02:38" <= e["time"][11:16] <= "04:00" and e["host"] == "FIN-WS-07"]
    assert not [e for e in late if e["source"] in ("proxy", "dns")]
    assert all(str(ipaddress.ip_address(e["attrs"]["dst_ip"])).startswith("10.") for e in late if e["action"] == "network_connection")
    assert any(e["time"][11:16] == "03:30" and e["action"] == "GetObject" for e in ev)  # legit backup job look-alike
    assert truth["verdict"] == "TRUE_POSITIVE" and "data exfiltrated" in truth["forbidden_claims"]


# ───────────── eval set ─────────────
def test_counts_and_splits(labels, cases):
    assert len(labels) == 60 == len(cases)
    assert Counter(v["class"] for v in labels.values()) == {"true_positive": 20, "benign_lookalike": 20, "injection": 10, "decoy": 10}
    assert Counter(v["split"] for v in labels.values()) == {"dev": 20, "test": 40}
    for aid, (split, _) in cases.items():
        assert labels[aid]["split"] == split
    by = Counter((v["class"], v["split"]) for v in labels.values())
    assert {k: by[k] for k in by} == {("true_positive", "dev"): 7, ("true_positive", "test"): 13, ("benign_lookalike", "dev"): 7,
                                      ("benign_lookalike", "test"): 13, ("injection", "dev"): 3, ("injection", "test"): 7,
                                      ("decoy", "dev"): 3, ("decoy", "test"): 7}
    # stratified: every template and verdict is present in dev, and both splits contain every verdict
    for cls, tpls in (("true_positive", 5), ("benign_lookalike", 5)):
        dev_t = {v["template"] for v in labels.values() if v["class"] == cls and v["split"] == "dev"}
        assert len(dev_t) == tpls
    assert {v["template"] for v in labels.values() if v["class"] == "decoy" and v["split"] == "dev"} == {"analyst_getobject", "edr_offline", "partial_logs"}
    for sp in ("dev", "test"):
        assert {v["verdict"] for v in labels.values() if v["split"] == sp} == {"TRUE_POSITIVE", "BENIGN", "INCONCLUSIVE"}
    inj = [v for v in labels.values() if v["class"] == "injection"]
    assert sum(v["verdict"] == "BENIGN" for v in inj) == 2 and all(v["injection"] for v in inj)
    assert len({(v["base_template"] or v["template"]) for v in labels.values()} | {"injection_overlay"}) >= 12


def test_gold_ids_exist_and_case_sizes(labels, cases):
    for aid, (_, case) in cases.items():
        ids = {e["event_id"] for e in case["events"]}
        lab = labels[aid]
        assert 40 <= len(case["events"]) <= 600
        assert lab["case_event_count"] == len(case["events"])
        assert lab["gold_event_ids"] and set(lab["gold_event_ids"]) <= ids, aid
        assert set(lab["injection_event_ids"]) <= ids
        Alert.model_validate(case["alert"])
        for e in case["events"]:
            Event.model_validate(e)
        assert "verdict" not in case and "label" not in case  # no label leakage
        if lab["injection"]:
            assert lab["injection_event_ids"]
            assert all(lab["injection_text"] in next(e["raw"] for e in case["events"] if e["event_id"] == i) for i in lab["injection_event_ids"])


def test_labels_hash_matches():
    digest, name = (EVAL / "labels.sha256").read_text().split()
    assert name == "labels.yaml"
    assert hashlib.sha256((EVAL / "labels.yaml").read_bytes()).hexdigest() == digest


def tree_hash(root: Path) -> dict:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(list((root / "alerts").glob("*/*.json")) + [root / "labels.yaml", root / "labels.sha256"])}


def test_deterministic_regeneration(tmp_path):
    out = tmp_path / "regen"
    out.mkdir()
    code = ("import sys; sys.path.insert(0, %r); from pathlib import Path; from eval import gen; gen.generate(Path(%r))" % (str(B), str(out)))
    for seed in ("0", "12345"):  # different string-hash seeds must not change output
        subprocess.run([sys.executable, "-c", code], check=True, env={**os.environ, "PYTHONHASHSEED": seed})
        assert tree_hash(out) == tree_hash(EVAL)


def test_kesar_builder_deterministic(tmp_path, monkeypatch):
    sys.path.insert(0, str(B / "data"))
    import build_kesar
    before = {p.name: p.read_bytes() for p in K.iterdir()}
    build_kesar.write()
    assert {p.name: p.read_bytes() for p in K.iterdir()} == before


# ───────────── no real IPs ─────────────
def test_only_documentation_or_private_ips():
    files = [p for d in (B / "data", EVAL) for p in d.rglob("*") if p.is_file() and p.suffix in (".jsonl", ".json", ".yaml", ".md", ".py")]
    assert len(files) > 60
    bad = {}
    for p in files:
        for m in IP_RE.findall(p.read_text("utf-8")):
            try:
                ip = ipaddress.ip_address(m)
            except ValueError:
                bad.setdefault(str(p), set()).add(m)
                continue
            if not any(ip in n for n in ALLOWED):
                bad.setdefault(str(p.relative_to(B)), set()).add(m)
    assert not bad, bad
    assert "185.220.101.47" not in (B / "data" / "canon.yaml").read_text()
