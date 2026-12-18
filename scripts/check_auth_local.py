"""Local end-to-end authorization checks. No ticket is approved."""

import uuid
from pathlib import Path

import httpx

client = httpx.Client(base_url="http://127.0.0.1:8080", timeout=30, trust_env=False)
accounts = Path("../support-mysql/登录账号.txt").read_text(encoding="utf-8-sig")
headers = {}
for line in accounts.splitlines():
    username, password = line.split()
    r = client.post("/auth/login", json=dict(username=username, password=password))
    assert r.status_code == 200, r.status_code
    headers[username] = {"Authorization": "Bearer " + r.json()["access_token"]}
a, b, admin = (headers[k] for k in ("alice", "bob", "admin"))
assert client.get("/info").status_code == 401
assert client.get("/info", headers={"Authorization": "Bearer invalid"}).status_code == 401
assert client.post("/auth/login", json=dict(username="alice", password="wrong")).status_code == 401
assert client.get("/database/tables", headers=a).status_code == 403
assert client.get("/database/tables/olist_orders", headers=b).status_code == 403
assert client.get("/database/tables", headers=admin).status_code == 200
print("login + admin isolation OK")
thread = str(uuid.uuid4())


def send(h, msg, path="/invoke", **extra):
    return client.post(path, headers=h, json=dict(message=msg, thread_id=thread, **extra))


query = "查询订单 OL099422，手机号后四位 3623"
assert send(b, query, user_id="alice").status_code == 403
assert send(b, query, "/stream", agent_config={"checkpoint_id": "x"}).status_code == 403
assert send(b, query, "/other/invoke").status_code == 403
assert "运输中" in send(a, query).json()["content"]
assert client.post("/history", json=dict(thread_id=thread), headers=b).json()["messages"] == []
assert client.post("/history", json=dict(thread_id=thread), headers=a).json()["messages"]
assert "不匹配" in send(b, query).json()["content"]
assert "已签收" in send(b, "查询订单 OL099415，手机号后四位 4882").json()["content"]
assert "不匹配" in send(b, "订单 ORD1002 能退款吗？手机号后四位 8821").json()["content"]
ticket = "为 ORD1001 创建人工客服工单，手机号后四位 8821"
assert "不匹配" in send(b, ticket).json()["content"]
assert "确认" in send(a, ticket).json()["content"]
assert "已取消" in send(a, "取消").json()["content"]
print("orders + refund + tickets + history OK")
for h, expected in [(a, "运输中"), (b, "不匹配")]:
    import json

    stream = send(h, query, "/stream")
    assert stream.status_code == 200
    events = [
        json.loads(line[6:])
        for line in stream.text.splitlines()
        if line.startswith("data: ") and "[DONE]" not in line
    ]
    assert expected in str(events), [evt.get("type") for evt in events]
print("SSE isolation OK")
