import base64, json, os, random, shutil, stat, subprocess, sys, time
from pathlib import Path
import pytest

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from prahari.audit import AuditChain, SignerClient, canonical_json  # noqa: E402
from prahari.audit import chain as chain_mod  # noqa: E402

VERIFY = BACKEND / "tools" / "verify_chain.py"
SIGNER = BACKEND / "signer" / "signer.py"


def run_verify(chain, pub):
    r = subprocess.run([sys.executable, str(VERIFY), str(chain), str(pub)], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


@pytest.fixture(scope="module")
def signer(tmp_path_factory):
    d = tmp_path_factory.mktemp("sig")
    sock = str(d / "s.sock")
    p = SignerClient.spawn(sock)
    yield SignerClient(sock), BACKEND / "signer" / "pubkey.pem"
    p.terminate(); p.wait()


def build(tmp_path, signer_pair, n=40, every=7):
    client, pub = signer_pair
    path = tmp_path / "chain.jsonl"
    c = AuditChain(path, signer=client, checkpoint_every=every)
    for i in range(n):
        c.append(random.choice(["triage", "planner", "gate"]), "event", {"i": i, "msg": f"é{i}"})
    c.checkpoint()
    return path, pub


def test_fresh_chain_verifies(tmp_path, signer):
    path, pub = build(tmp_path, signer)
    ok, bad, why = AuditChain(path).verify()
    assert ok and bad is None
    code, out = run_verify(path, pub)
    assert code == 0 and out.startswith("OK: ") and "signed checkpoints verified" in out
    assert not out.startswith("WARNING")


def test_genesis_and_hash_rule(tmp_path):
    c = AuditChain(tmp_path / "c.jsonl")
    e = c.append("a", "k", {"x": 1})
    assert e["seq"] == 0 and e["prev_hash"] == "0" * 64
    assert e["hash"] == chain_mod.compute_hash(e)
    assert c.head()["hash"] == e["hash"]


def test_float_rejected(tmp_path):
    with pytest.raises(ValueError):
        AuditChain(tmp_path / "c.jsonl").append("a", "k", {"x": 1.5})


def mutate(lines, rng):
    """Returns (new_lines, expected_first_bad_index)."""
    n = len(lines)
    op = rng.choice(["flip", "delete", "reorder", "insert"])
    L = list(lines)
    if op == "flip":
        i = rng.randrange(n)
        b = bytearray(L[i]); j = rng.randrange(len(b))
        b[j] = b[j] ^ 0x01 if (b[j] ^ 0x01) != 0x0A else b[j] ^ 0x02
        L[i] = bytes(b)
        return L, i
    if op == "delete":
        i = rng.randrange(n - 1)  # deleting the tail is truncation (warning only)
        del L[i]
        return L, i
    if op == "reorder":
        i = rng.randrange(n - 1)
        L[i], L[i + 1] = L[i + 1], L[i]
        return L, i
    i = rng.randrange(n)
    fake = {"seq": i, "ts": "2026-01-01T00:00:00.000Z", "actor": "evil", "kind": "event",
            "payload": {}, "prev_hash": "0" * 64}
    fake["hash"] = chain_mod.compute_hash(fake)
    L.insert(i, (chain_mod.canonical_json(fake) + "\n").encode())
    return L, i


def test_50_random_mutations_detected(tmp_path, signer):
    path, pub = build(tmp_path, signer)
    orig = path.read_bytes().splitlines(keepends=True)
    rng = random.Random(1234)
    for k in range(50):
        new, idx = mutate(orig, rng)
        bad = tmp_path / f"m{k}.jsonl"
        bad.write_bytes(b"".join(new))
        code, out = run_verify(bad, pub)
        assert code == 1, (k, out)
        assert out.startswith(f"TAMPERED at seq {idx}:"), (k, idx, out)


def test_forged_checkpoint_rejected(tmp_path, signer):
    path, pub = build(tmp_path, signer)
    lines = [json.loads(l) for l in path.read_text().splitlines()]
    cp = max(i for i, e in enumerate(lines) if e["kind"] == "checkpoint")
    lines[cp]["payload"]["signature"] = base64.b64encode(os.urandom(64)).decode()
    lines[cp]["hash"] = chain_mod.compute_hash(lines[cp])  # attacker re-hashes
    out = tmp_path / "f.jsonl"
    out.write_text("".join(chain_mod.canonical_json(e) + "\n" for e in lines))
    code, msg = run_verify(out, pub)
    assert code == 1 and msg.startswith(f"TAMPERED at seq {cp}:") and "forged" in msg


def test_attacker_signing_with_own_key_rejected(tmp_path, signer):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    path, pub = build(tmp_path, signer, n=10, every=100)
    lines = [json.loads(l) for l in path.read_text().splitlines()]
    cp = [i for i, e in enumerate(lines) if e["kind"] == "checkpoint"][-1]
    k = Ed25519PrivateKey.generate()
    p = lines[cp]["payload"]
    p["signature"] = base64.b64encode(k.sign(canonical_json({"seq": p["covers_seq"], "hash": p["covers_hash"]}).encode())).decode()
    lines[cp]["hash"] = chain_mod.compute_hash(lines[cp])
    out = tmp_path / "f2.jsonl"
    out.write_text("".join(chain_mod.canonical_json(e) + "\n" for e in lines))
    assert run_verify(out, pub)[0] == 1


def test_truncation_after_last_checkpoint_warns(tmp_path, signer):
    client, pub = signer
    path = tmp_path / "c.jsonl"
    c = AuditChain(path, signer=client, checkpoint_every=1000)
    for i in range(5):
        c.append("a", "e", {"i": i})
    c.checkpoint()
    for i in range(3):
        c.append("a", "e", {"i": i})
    code, out = run_verify(path, pub)
    assert code == 0 and "WARNING" in out and "after the last checkpoint" in out
    # truncate: drop the last 2 entries -> still verifies, with warning
    lines = path.read_bytes().splitlines(keepends=True)
    path.write_bytes(b"".join(lines[:-2]))
    code, out = run_verify(path, pub)
    assert code == 0 and "WARNING" in out
    # truncate before the checkpoint's covered range removes nothing detectable but
    # cutting the checkpoint itself leaves an unanchored chain -> warning
    path.write_bytes(b"".join(lines[:3]))
    code, out = run_verify(path, pub)
    assert code == 0 and "WARNING" in out


def test_concurrent_appends(tmp_path):
    import threading
    c = AuditChain(tmp_path / "c.jsonl")
    ts = [threading.Thread(target=lambda: [c.append("t", "e", {"n": i}) for i in range(20)]) for _ in range(5)]
    [t.start() for t in ts]; [t.join() for t in ts]
    ok, bad, _ = c.verify()
    assert ok and len(list(c.entries())) == 100


def test_key_protected_and_agent_never_touches_it(signer):
    key = BACKEND / "signer" / ".keys" / "ed25519"
    assert key.exists()
    assert stat.S_IMODE(key.stat().st_mode) == 0o600
    assert stat.S_IMODE(key.parent.stat().st_mode) == 0o700
    # the private key isn't the exported pubkey and signatures work only via socket
    assert b"PRIVATE" not in (BACKEND / "signer" / "pubkey.pem").read_bytes()
    # agent-side code never references the key path or opens files for key material
    for f in (BACKEND / "prahari" / "audit").glob("*.py"):
        src = f.read_text()
        assert ".keys" not in src, f
        assert "PRIVATE KEY" not in src, f
        assert "load_pem_private_key" not in src, f
    cli = (BACKEND / "prahari" / "audit" / "signer_client.py").read_text()
    import re; assert not re.search(r"(?<![A-Za-z])open\(", cli)
    # Other users (e.g. a non-root agent user) are refused purely by file mode:
    # no group/other permission bits on the key or its directory. (We can't try
    # open() here: the test process owns the key, so the owner can always read it.)
    assert stat.S_IMODE(key.stat().st_mode) & 0o077 == 0
    assert stat.S_IMODE(key.parent.stat().st_mode) & 0o077 == 0


def test_client_cannot_read_key_at_runtime(tmp_path, signer, monkeypatch):
    """Trace every open() performed while the client signs: none may touch .keys."""
    import builtins
    opened = []
    real = builtins.open
    monkeypatch.setattr(builtins, "open", lambda f, *a, **k: (opened.append(str(f)), real(f, *a, **k))[1])
    client, _ = signer
    AuditChain(tmp_path / "c.jsonl", signer=client, checkpoint_every=2).append("a", "e", {})
    assert not any(".keys" in p for p in opened)
