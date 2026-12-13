from backend import db, worker
from backend.api import stream_batch
from backend.bitcoin import Demo, address_for


def test_replacement_and_reorg_reappearance(account, watch):
    client = account()
    w = watch(client)

    class Replacement(Demo):
        version = 1

        def head(self):
            return self.version, str(self.version) * 64, []

        def scan(self, head, addresses):
            item = super().scan(head, addresses)[self.version - 1]
            item.update(height=None, state="unconfirmed", block=None)
            return [item]

    node = Replacement()
    assert worker.sync(node=node)
    path = f"wallets/{w}/utxos"
    first = client.get(path).json()[0]
    assert client.post("quarantine", json={"wallet": w, "output": first["key"]}).status_code == 200
    node.version = 2
    assert worker.sync(node=node)
    changed = client.get(path).json()
    assert len(changed) == 1 and changed[0]["key"] != first["key"]
    assert changed[0]["quarantine"] is None
    node.version = 1
    assert worker.sync(node=node)
    assert client.get(path).json()[0]["quarantine"]


def test_revoked_session_and_secure_projection(account, watch):
    a, b = account(), account(2)
    watch(a)
    assert worker.sync()
    assert "user" not in a.get("wallets").json()[0]
    uid = b.get("auth/me").json()["id"]
    assert stream_batch(a.cookies["dg_access"], uid, 0) is None
    assert stream_batch(b.cookies["dg_access"], uid, 0) == []
    assert a.get("wallets").headers["cache-control"] == "no-store"
    assert (
        a.post(
            "auth/login", json={"email": "watch1@example.org", "password": "incorrect-password"}
        ).status_code
        == 401
    )
    assert (
        a.post(
            "auth/register",
            json={"email": "e@example.org", "password": "fixture-only-testing", "role": "admin"},
        ).status_code
        == 422
    )
    assert a.post("auth/logout").status_code == 200
    assert (
        a.post(
            "auth/login", json={"email": "watch1@example.org", "password": "isolated fixture only!"}
        ).status_code
        == 200
    )


def test_admin_policy_tenant_separation(account, watch):
    a, b = account(), account(2)
    w = watch(a)
    uid = b.get("auth/me").json()["id"]
    with db.transaction() as s:
        s.get(db.User, uid).role = "admin"
    assert b.patch("admin/policy", json={"threshold": 10}).status_code == 422
    assert b.patch("admin/policy", json={"threshold": 65}).status_code == 200
    assert b.get(f"wallets/{w}/utxos").status_code == 404
    assert worker.sync()
    assert a.get("analytics/overview").json()["flagged"] == 2
    assert b.get("analytics/overview").json()["count"] == 0
    audit = b.get("admin/audit")
    assert "threshold" in audit.text and address_for(1) not in audit.text


def test_provider_final_recheck(account, watch, monkeypatch):
    a = account()
    w = watch(a)
    assert worker.sync()
    data = {"wallet": w, "destination": address_for(2), "fee": 100, "amount": 1000}
    monkeypatch.setattr(Demo, "available", lambda self, o: False)
    assert a.post("transactions/unsigned", json=data).status_code == 409
    with db.transaction() as s:
        s.get(db.Checkpoint, 1).updated -= 600
    assert a.get("ready").status_code == 503
    assert a.post("transactions/unsigned", json=data).status_code == 409
    assert worker.sync()
    assert a.get("ready").status_code == 200
    assert len(a.get("notifications").json()) == 8
