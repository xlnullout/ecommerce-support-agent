"""Provision local demo identities once. Never log passwords or signing keys."""

import hashlib
import json
import secrets
from pathlib import Path

config = Path(".env.accounts")
credentials = Path("../support-mysql/登录账号.txt")
if config.exists() or credentials.exists():
    raise SystemExit("Accounts already provisioned")
accounts = {}
with credentials.open("x", encoding="utf-8-sig") as output:
    for name, orders in {
        "alice": ["ORD1001", "ORD1002", "ORD1003", "OL099422"],
        "bob": ["OL099415", "OL099414"],
        "admin": [],
    }.items():
        password = secrets.token_urlsafe(18)
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
        accounts[name] = dict(
            salt=salt.hex(),
            digest=digest.hex(),
            orders=orders,
            role="admin" if name == "admin" else "customer",
        )
        output.write(f"{name}    {password}\n")
with config.open("x", encoding="utf-8") as output:
    json.dump(dict(key=secrets.token_hex(48), users=accounts), output, indent=2)
