"""Authentication and request-local order grants for the support API."""

import hashlib
import hmac
import json
import time
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from uuid import NAMESPACE_URL, uuid4, uuid5

import jwt
from fastapi import Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, SecretStr

CONFIG = Path(".env.accounts")
ISSUER = "local-support"
AUDIENCE = "support-api"
TTL = 1800
bearer = HTTPBearer(auto_error=False)
# Direct migration scripts and offline tests do not run an API lifespan.
api_running = False


@dataclass(frozen=True)
class Principal:
    name: str
    role: str
    orders: frozenset[str]


current: ContextVar[Principal | None] = ContextVar("support_identity", default=None)


def identity() -> Principal:
    user = current.get()
    if user is None:
        raise HTTPException(401, "请先登录")
    return user


def scoped_thread(thread: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"support/{identity().name}/{thread}"))


def order_denial(order_id: str) -> dict | None:
    user = current.get()
    if user is None and not api_running:
        return None
    if user and (user.role == "admin" or order_id.upper() in user.orders):
        return None
    return {
        "ok": False,
        "error": "未找到订单或验证信息不匹配。",
        "error_code": "ORDER_NOT_FOUND_OR_VERIFICATION_FAILED",
    }


def config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


class Login(BaseModel):
    username: str
    password: SecretStr


def login(body: Login, response: Response):
    cfg = config()
    account = cfg["users"].get(body.username)
    checked = account or next(iter(cfg["users"].values()))
    digest = hashlib.pbkdf2_hmac(
        "sha256", body.password.get_secret_value().encode(), bytes.fromhex(checked["salt"]), 600000
    )
    if not hmac.compare_digest(digest.hex(), checked["digest"]) or not account:
        raise HTTPException(401, "用户名或密码错误")
    now = int(time.time())
    token = jwt.encode(
        {
            "sub": body.username,
            "iss": ISSUER,
            "aud": AUDIENCE,
            "iat": now,
            "exp": now + TTL,
            "jti": str(uuid4()),
        },
        cfg["key"],
        algorithm="HS256",
    )
    response.headers["Cache-Control"] = "no-store"
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TTL,
        "username": body.username,
        "role": account["role"],
    }


async def verify_bearer(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    cfg = config()
    try:
        claims = jwt.decode(
            credentials.credentials if credentials else "",
            cfg["key"],
            algorithms=["HS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={"require": ["sub", "iat", "exp", "jti"]},
        )
        name = claims["sub"]
        account = cfg["users"][name]
    except (jwt.InvalidTokenError, KeyError, TypeError):
        raise HTTPException(401, "登录无效或已过期", headers={"WWW-Authenticate": "Bearer"})
    handle = current.set(Principal(name, account["role"], frozenset(account["orders"])))
    try:
        yield
    finally:
        current.reset(handle)


async def admin_only(_=Depends(verify_bearer)):
    if identity().role != "admin":
        raise HTTPException(403, "需要管理员权限")
