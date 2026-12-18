import time

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from customer_support import auth, store


@pytest.mark.parametrize(
    "change", [{"exp": 1}, {"aud": "other"}, {"iss": "other"}, {"sub": "unknown"}]
)
def test_invalid_claims(monkeypatch, change):
    key = "a" * 64
    monkeypatch.setattr(
        auth, "config", lambda: {"key": key, "users": {"a": {"role": "customer", "orders": []}}}
    )
    app = FastAPI()

    @app.get("/me", dependencies=[Depends(auth.verify_bearer)])
    def read_identity():
        return auth.identity().name

    now = int(time.time())
    claims = dict(sub="a", aud=auth.AUDIENCE, iss=auth.ISSUER, iat=now, exp=now + 60, jti="id")
    with TestClient(app) as client:

        def request(payload, secret=key):
            token = jwt.encode(payload, secret, algorithm="HS256")
            return client.get("/me", headers={"Authorization": "Bearer " + token})

        assert request(claims).json() == "a"
        assert request(claims | change).status_code == 401
        assert request(claims, "b" * 64).status_code == 401


def test_unauthorized_ticket_never_opens_db(tmp_path, monkeypatch):
    path = tmp_path / "never.db"
    monkeypatch.setattr(auth, "api_running", True)
    for user in [None, auth.Principal("bob", "customer", frozenset({"OL099415"}))]:
        handle = auth.current.set(user)
        try:
            result = store.create_support_ticket("ORD1001", "售后", "check", "test", path)
            assert not result["ok"] and not path.exists()
        finally:
            auth.current.reset(handle)
