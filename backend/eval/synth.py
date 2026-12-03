"""Deterministic synthetic log primitives shared by data/build_kesar.py and eval/gen.py.

Everything is synthetic. IPs are RFC 5737 documentation ranges (public-looking) or RFC 1918 (internal).
Never use `random` module-level state: every function takes an explicit random.Random.
"""
from __future__ import annotations

import json
import random
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml

BACKEND = Path(__file__).resolve().parents[1]
IST = timezone(timedelta(hours=5, minutes=30))
CANON = yaml.safe_load((BACKEND / "data" / "canon.yaml").read_text("utf-8"))

NAT_IP = CANON["network"]["corp_nat_ip"]
VPN_GW = CANON["network"]["vpn_gateway"]
BUCKET = CANON["bucket"]["name"]
CANON_ATTACKER_IPS = {CANON["network"]["attacker"]["login_ip"], *CANON["network"]["attacker"]["spray_ips"]}

UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Edg/119.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/605.1.15 Safari/605.1.15",
]
ATTACKER_UAS = ["python-requests/2.31", "Go-http-client/1.1", "curl/8.4", "Mozilla/4.0 (compatible; MSIE 7.0)"]
BENIGN_DOMAINS = ["mail.kesarfintech.example", "intranet.kesarfintech.example", "docs.example.com", "cdn.example.net",
                  "updates.example.org", "crm.kesarfintech.example", "jira.kesarfintech.example", "wiki.example.com",
                  "payments-gw.example.net", "news.example.org", "video.example.com", "git.kesarfintech.example"]
PROCS = [
    ("chrome.exe", "chrome.exe --type=renderer --lang=en-IN", "explorer.exe"),
    ("outlook.exe", "OUTLOOK.EXE /recycle", "explorer.exe"),
    ("excel.exe", "EXCEL.EXE /dde", "explorer.exe"),
    ("teams.exe", "Teams.exe --processStart", "explorer.exe"),
    ("msedge.exe", "msedge.exe --profile-directory=Default", "explorer.exe"),
    ("svchost.exe", "svchost.exe -k netsvcs -p", "services.exe"),
    ("onedrive.exe", "OneDrive.exe /background", "explorer.exe"),
    ("code.exe", "Code.exe --type=gpu-process", "explorer.exe"),
    ("powershell.exe", "powershell.exe -NoProfile -File C:\\Scripts\\inventory.ps1", "taskeng.exe"),
    ("wuauclt.exe", "wuauclt.exe /detectnow", "svchost.exe"),
]


# ───────────────────────── people / hosts ─────────────────────────
def _crc(s: str) -> int:
    return zlib.crc32(s.encode())


def benign_ip(user: str) -> str:
    """Stable per-user home ISP address inside the benign documentation ranges."""
    if user == CANON["victim"]["user"]:
        return CANON["victim"]["home_ip"]
    n = _crc(user)
    base = "198.51.100" if n % 2 else "203.0.113"
    ip = f"{base}.{128 + (n >> 3) % 127}"
    return ip


def people() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for u, (name, role, dept, city, host) in CANON["users"].items():
        if u.startswith("svc-") or u in ("it-admin", "dba"):
            continue
        hip = CANON["hosts"][host]["ip"]
        out[u] = dict(user=u, name=name, role=role, dept=dept, city=city, host=host, host_ip=hip,
                      home_ip=benign_ip(u), remote=(_crc(u) % 4 == 0))
    for u, (name, role, dept) in CANON["extra_users"].items():
        n = _crc(u)
        host = f"{dept[:3].upper()}-WS-{n % 40 + 20:02d}"
        hip = f"10.20.{10 + n % 20}.{30 + (n >> 5) % 200}"
        out[u] = dict(user=u, name=name, role=role, dept=dept, city="Jaipur", host=host, host_ip=hip,
                      home_ip=benign_ip(u), remote=(n % 4 == 0))
    return out


PEOPLE = people()


def fmt(t: datetime) -> str:
    return t.astimezone(IST).isoformat(timespec="seconds")


def parse_t(s: str) -> datetime:
    return datetime.fromisoformat(s)


def at(date: str, hms: str) -> datetime:
    return datetime.fromisoformat(f"{date}T{hms}+05:30")


def attacker_ip(rng: random.Random, exclude: set[str] | None = None) -> str:
    exclude = (exclude or set()) | CANON_ATTACKER_IPS
    while True:
        ip = f"{rng.choice(['198.51.100', '203.0.113'])}.{rng.randint(1, 127)}"
        if ip not in exclude:
            return ip


def benign_external_ip(rng: random.Random) -> str:
    return f"{rng.choice(['198.51.100', '203.0.113'])}.{rng.randint(128, 254)}"


# ───────────────────────── event construction ─────────────────────────
def E(t: datetime, source: str, action: str, outcome: str = "success", actor: str = "", src_ip: str = "",
      host: str = "", gold: bool = False, tag: str | None = None, **attrs: Any) -> dict[str, Any]:
    return {"_t": t, "source": source, "action": action, "outcome": outcome, "actor": actor, "src_ip": src_ip,
            "host": host, "_gold": gold, "_tag": tag, "attrs": attrs}


def _kv(d: dict[str, Any]) -> str:
    return " ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in d.items() if v not in ("", None))


def render_raw(e: dict[str, Any]) -> str:
    t, s, a = e["time"], e["source"], e["attrs"]
    base = {"actor": e["actor"], "src": e["src_ip"], "host": e["host"], "result": e["outcome"]}
    if s == "idp":
        return json.dumps({"published": t, "eventType": e["action"], "actor": e["actor"],
                           "client": {"ip": e["src_ip"], "userAgent": a.get("user_agent", "")},
                           "outcome": {"result": e["outcome"].upper(), "reason": a.get("reason", "")},
                           "debug": {k: v for k, v in a.items() if k not in ("user_agent", "reason")}},
                          ensure_ascii=False, separators=(",", ":"))
    if s == "cloud":
        return json.dumps({"eventTime": t, "eventName": e["action"], "userIdentity": e["actor"],
                           "sourceIPAddress": e["src_ip"], "result": e["outcome"], "requestParameters": a},
                          ensure_ascii=False, separators=(",", ":"))
    if s == "vpn":
        return f"{t} {VPN_GW} sslvpn: action={e['action']} " + _kv({**base, **a})
    if s == "edr":
        return f"{t} edr event={e['action']} " + _kv({**base, **a})
    if s == "dns":
        return f"{t} dns-resolver event={e['action']} " + _kv({**base, **a})
    return f"{t} proxy event={e['action']} " + _kv({**base, **a})


def finalize(events: list[dict[str, Any]], prefix: str = "ev", width: int = 5):
    """Sort by time (stable), assign ids, render raw. Returns (events, tags{tag: [ids]}, gold_ids)."""
    order = sorted(range(len(events)), key=lambda i: (events[i]["_t"], i))
    out, tags, gold = [], {}, []
    for n, i in enumerate(order, 1):
        e = events[i]
        d = {"event_id": f"{prefix}-{n:0{width}d}", "time": fmt(e["_t"]), "source": e["source"], "actor": e["actor"],
             "src_ip": e["src_ip"], "host": e["host"], "action": e["action"], "outcome": e["outcome"],
             "raw": "", "attrs": e["attrs"]}
        d["raw"] = render_raw(d)
        out.append(d)
        if e["_tag"]:
            tags.setdefault(e["_tag"], []).append(d["event_id"])
        if e["_gold"]:
            gold.append(d["event_id"])
    return out, tags, gold


# ───────────────────────── benign background noise ─────────────────────────
def noise(rng: random.Random, start: datetime, end: datetime, n: int, who: list[str] | None = None,
          weights: list[tuple[datetime, datetime, float]] | None = None) -> list[dict[str, Any]]:
    pool = [PEOPLE[u] for u in (who or sorted(PEOPLE))]
    span = (end - start).total_seconds()
    evs: list[dict[str, Any]] = []

    def pick_time() -> datetime:
        if weights:
            a, b, _ = rng.choices(weights, weights=[w for *_, w in weights])[0]
            return a + timedelta(seconds=rng.uniform(0, (b - a).total_seconds()))
        return start + timedelta(seconds=rng.uniform(0, span))

    for _ in range(n):
        t = pick_time()
        p = rng.choice(pool)
        ip = p["home_ip"] if p["remote"] else NAT_IP
        kind = rng.choices(["idp", "idp_fail", "vpn", "edr", "edr_net", "proxy", "dns", "cloud"],
                           weights=[16, 3, 4, 22, 6, 20, 17, 4])[0]
        ua = rng.choice(UAS)
        if kind == "idp":
            evs.append(E(t, "idp", rng.choice(["user.session.start", "user.session.start", "user.session.end",
                                               "app.sso.launch"]), "success", p["user"], ip, user_agent=ua,
                         mfa="push_ok", app=rng.choice(["mail", "crm", "jira", "payments-portal"])))
        elif kind == "idp_fail":
            evs.append(E(t, "idp", "user.session.start", "failure", p["user"], ip, user_agent=ua,
                         reason="invalid_credentials"))
            evs.append(E(t + timedelta(seconds=rng.randint(8, 40)), "idp", "user.session.start", "success",
                         p["user"], ip, user_agent=ua, mfa="push_ok"))
        elif kind == "vpn":
            if not p["remote"]:
                continue
            assigned = f"10.20.9.{20 + _crc(p['user']) % 200}"
            evs.append(E(t, "vpn", "session_start", "success", p["user"], p["home_ip"], VPN_GW, assigned_ip=assigned))
            evs.append(E(t + timedelta(minutes=rng.randint(20, 240)), "vpn", "session_end", "success", p["user"],
                         p["home_ip"], VPN_GW, assigned_ip=assigned, bytes=rng.randint(10**6, 4 * 10**8)))
        elif kind == "edr":
            img, cmd, parent = rng.choice(PROCS)
            evs.append(E(t, "edr", "process_create", "success", p["user"], p["host_ip"], p["host"], image=img,
                         cmdline=cmd, parent=parent))
        elif kind == "edr_net":
            evs.append(E(t, "edr", "network_connection", "success", p["user"], p["host_ip"], p["host"],
                         image=rng.choice(["chrome.exe", "outlook.exe", "teams.exe"]), dst_ip="10.20.1.20",
                         dst_port=rng.choice([443, 445, 8080])))
        elif kind == "proxy":
            evs.append(E(t, "proxy", "http_request", "success", p["user"], p["host_ip"], p["host"], method="GET",
                         url=f"https://{rng.choice(BENIGN_DOMAINS)}/{rng.choice(['index', 'api/v1/items', 'static/app.js', 'home'])}",
                         status=rng.choice([200, 200, 200, 304]), bytes=rng.randint(300, 600_000), user_agent=ua))
        elif kind == "dns":
            evs.append(E(t, "dns", "query", "success", p["user"], p["host_ip"], p["host"],
                         query=rng.choice(BENIGN_DOMAINS), qtype="A", rcode="NOERROR"))
        else:
            actor = rng.choice(["a.singh", "r.nair", "h.reddy", "n.kulkarni", "u.jain"])
            evs.append(E(t, "cloud", rng.choice(["ListObjectsV2", "GetObject", "PutObject", "GetObject"]), "success",
                         actor, NAT_IP, bucket=rng.choice(["kf-build-artifacts", "kf-app-logs", "kf-analytics"]),
                         key=f"{rng.choice(['builds', 'logs', 'exports'])}/{rng.randint(1000, 9999)}.dat",
                         bytes=rng.randint(10**3, 5 * 10**6), user_agent="Boto3/1.34 Python/3.11", region="ap-south-1"))
    return evs


# ───────────────────────── attack / scenario primitives ─────────────────────────
def spray(rng: random.Random, t0: datetime, seconds: float, n_fail: int, ips: list[str], accounts: list[str],
          min_per: int = 1) -> list[dict[str, Any]]:
    """n_fail failed logins spread over `seconds`, covering every account at least min_per times."""
    seq = [a for a in accounts for _ in range(min_per)]
    while len(seq) < n_fail:
        seq.append(rng.choice(accounts))
    rng.shuffle(seq)
    seq = seq[:n_fail] if len(seq) > n_fail else seq
    out = []
    step = seconds / max(1, len(seq))
    ua = rng.choice(ATTACKER_UAS)
    for i, acct in enumerate(seq):
        t = t0 + timedelta(seconds=i * step + rng.uniform(0, step * 0.6))
        out.append(E(t, "idp", "user.session.start", "failure", acct, ips[i % len(ips)], user_agent=ua,
                     reason="invalid_credentials", tag="spray", gold=(i < 3 or i >= len(seq) - 3)))
    return out


def mfa_fatigue(rng: random.Random, t0: datetime, user: str, ip: str, pushes: int, gap_s: float = 25) -> list[dict[str, Any]]:
    """Password accepted, `pushes` MFA pushes (last one accepted), session established. Returns events; last is the login."""
    ua = rng.choice(ATTACKER_UAS)
    out = [E(t0, "idp", "user.authentication.password", "success", user, ip, user_agent=ua, tag="pwd", gold=True)]
    t = t0
    for i in range(pushes):
        t = t + timedelta(seconds=gap_s * rng.uniform(0.7, 1.3))
        last = i == pushes - 1
        out.append(E(t, "idp", "user.mfa.push", "success" if last else rng.choice(["denied", "timeout"]), user, ip,
                     user_agent=ua, push_no=i + 1, tag="push", gold=True))
    out.append(E(t + timedelta(seconds=rng.randint(2, 5)), "idp", "user.session.start", "success", user, ip,
                 user_agent=ua, mfa="push_ok", tag="login", gold=True))
    return out


def rdp(t: datetime, user: str, src_ip: str, host: str, host_ip: str, gold: bool = True, tag: str = "rdp") -> dict[str, Any]:
    return E(t, "edr", "rdp_logon", "success", user, src_ip, host, logon_type=10, dst_ip=host_ip, tag=tag, gold=gold)


def lsass_dump(rng: random.Random, t: datetime, user: str, host: str, host_ip: str, variant: int = 0,
               suffix: str = "") -> list[dict[str, Any]]:
    pid = rng.randint(600, 900)
    if variant == 0:
        cmd = f"rundll32.exe C:\\Windows\\System32\\comsvcs.dll, MiniDump {pid} C:\\Users\\Public\\l.dmp full"
        img = "rundll32.exe"
    else:
        cmd = f"procdump64.exe -ma lsass.exe C:\\Windows\\Temp\\p{rng.randint(10, 99)}.dmp"
        img = "procdump64.exe"
    out = [E(t, "edr", "process_create", "success", user, host_ip, host, image=img, cmdline=cmd + suffix,
             parent="cmd.exe", tag="lsass_cmd", gold=True),
           E(t + timedelta(seconds=1), "edr", "process_access", "success", user, host_ip, host, image=img,
             target="lsass.exe", granted_access="0x1fffff", tag="lsass_access", gold=True),
           E(t + timedelta(seconds=3), "edr", "file_create", "success", user, host_ip, host,
             path="C:\\Users\\Public\\l.dmp" if variant == 0 else "C:\\Windows\\Temp\\p.dmp", size=rng.randint(40, 90) * 10**6,
             tag="dump_file")]
    return out


def get_object(t: datetime, actor: str, ip: str, key: str, nbytes: int, host: str = "", gold: bool = True,
               tag: str | None = "getobject", bucket: str = BUCKET, access_key: str = "", **extra: Any) -> dict[str, Any]:
    extra.setdefault("user_agent", "aws-sdk-go/1.44")
    return E(t, "cloud", "GetObject", "success", actor, ip, host, bucket=bucket, key=key, bytes=nbytes,
             access_key_id=access_key or CANON["service_accounts"]["svc-backup"]["access_key_id"],
             region="ap-south-1", gold=gold, tag=tag, **extra)


# ───────────────────────── IO helpers ─────────────────────────
def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for r in rows),
                    "utf-8")
