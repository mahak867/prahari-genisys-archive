#!/usr/bin/env python3
"""PRAHARI signer: separate process that owns the Ed25519 private key.

Listens on a Unix socket; request  {"seq": int, "hash": hex64}\n
response {"signature": b64}\n. Signs canonical_json({"hash","seq"}).
The key never leaves this process.
"""
import argparse
import base64
import json
import os
import socketserver
import stat
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

HERE = os.path.dirname(os.path.abspath(__file__))
KEY_DIR = os.path.join(HERE, ".keys")
KEY_PATH = os.path.join(KEY_DIR, "ed25519")
PUB_PATH = os.path.join(HERE, "pubkey.pem")


def load_or_create_key() -> Ed25519PrivateKey:
    os.makedirs(KEY_DIR, mode=0o700, exist_ok=True)
    os.chmod(KEY_DIR, 0o700)
    if not os.path.exists(KEY_PATH):
        key = Ed25519PrivateKey.generate()
        pem = key.private_bytes(serialization.Encoding.PEM,
                                serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
        fd = os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(pem)
    os.chmod(KEY_PATH, 0o600)
    with open(KEY_PATH, "rb") as f:
        key = serialization.load_pem_private_key(f.read(), None)
    pub = key.public_key().public_bytes(serialization.Encoding.PEM,
                                        serialization.PublicFormat.SubjectPublicKeyInfo)
    with open(PUB_PATH, "wb") as f:
        f.write(pub)
    return key


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def make_handler(key):
    class H(socketserver.StreamRequestHandler):
        def handle(self):
            try:
                req = json.loads(self.rfile.readline(4096).decode())
                seq, h = req["seq"], req["hash"]
                if (not isinstance(seq, int) or isinstance(seq, bool) or seq < 0
                        or not isinstance(h, str) or len(h) != 64
                        or any(c not in "0123456789abcdef" for c in h)):
                    raise ValueError("bad request")
                sig = key.sign(canonical({"seq": seq, "hash": h}))
                out = {"signature": base64.b64encode(sig).decode()}
            except Exception as e:
                out = {"error": str(e)}
            self.wfile.write((json.dumps(out) + "\n").encode())
    return H


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sock", default=os.path.join(HERE, "signer.sock"))
    a = ap.parse_args()
    key = load_or_create_key()
    if os.path.exists(a.sock):
        os.unlink(a.sock)
    srv = Server(a.sock, make_handler(key))
    os.chmod(a.sock, 0o600)
    print(f"signer listening on {a.sock}; pubkey {PUB_PATH}", flush=True)
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
        if os.path.exists(a.sock):
            os.unlink(a.sock)


if __name__ == "__main__":
    main()
