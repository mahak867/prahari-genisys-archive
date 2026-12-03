"""Agent-side client for the signer process. Only ever talks to the Unix
socket; it never opens, reads or knows the path of the private key."""
from __future__ import annotations

import base64
import json
import os
import socket
import subprocess
import sys
import time

DEFAULT_SOCK = os.environ.get(
    "PRAHARI_SIGNER_SOCK",
    os.path.join(os.path.dirname(__file__), "..", "..", "signer", "signer.sock"))


class SignerError(RuntimeError):
    pass


class SignerClient:
    def __init__(self, sock_path: str = DEFAULT_SOCK, timeout: float = 5.0):
        self.sock_path = os.path.abspath(sock_path)
        self.timeout = timeout

    def sign(self, seq: int, hash_hex: str) -> bytes:
        req = json.dumps({"seq": seq, "hash": hash_hex}) + "\n"
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(self.timeout)
                s.connect(self.sock_path)
                s.sendall(req.encode())
                buf = b""
                while not buf.endswith(b"\n"):
                    c = s.recv(4096)
                    if not c:
                        break
                    buf += c
            resp = json.loads(buf.decode())
        except (OSError, ValueError) as e:
            raise SignerError(f"signer unavailable: {e}") from e
        if "signature" not in resp:
            raise SignerError(resp.get("error", "signer error"))
        return base64.b64decode(resp["signature"])

    @staticmethod
    def spawn(sock_path: str = DEFAULT_SOCK, wait: float = 5.0) -> subprocess.Popen:
        """Start the signer as a separate process (it, not us, opens the key)."""
        script = os.path.join(os.path.dirname(__file__), "..", "..", "signer", "signer.py")
        p = subprocess.Popen([sys.executable, os.path.abspath(script), "--sock", os.path.abspath(sock_path)])
        end = time.time() + wait
        while time.time() < end:
            if os.path.exists(sock_path):
                return p
            time.sleep(0.05)
        raise SignerError("signer did not start")
