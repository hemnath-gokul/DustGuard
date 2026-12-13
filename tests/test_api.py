import pytest
from embit.psbt import PSBT
from sqlalchemy import select

from backend import db, worker
from backend.api import stream_batch
from backend.bitcoin import Demo, address_for


def plan(wallet):
    return {"wallet": wallet, "amount": 2500, "destination": address_for(2), "fee": 300}


def test_cookie_rotation_reuse(account):
    c = account()
    assert "password" not in c.get("auth/me").text
    old = dict(c.cookies)
    assert c.post("auth/refresh").status_code == 200
    current = dict(c.cookies)
    assert old["dg_refresh"] != current["dg_refresh"]
    c.cookies.clear()
    c.cookies.update(old)
    assert c.post("auth/refresh").status_code == 401
    c.cookies.clear()
    c.cookies.update(current)
    assert c.get("auth/me").status_code == 401


def test_denial(account, watch):
    c = account()
    w = watch(c)
    assert worker.sync()
    other = account(2)
    tx = c.get(f"wallets/{w}/transactions").json()[0]
    assert c.get(f"wallets/{w}").json()["id"] == w
    assert other.get(f"wallets/{w}").status_code == 404
    assert other.get(f"wallets/{w}/transactions").status_code == 404
    assert other.get(f"wallets/{w}/utxos").status_code == 404
    assert other.get("transactions/" + tx["txid"] + "/detection").status_code == 404
    assert other.post("quarantine", json={"wallet": w, "output": tx["key"]}).status_code == 404
    assert other.post("transactions/unsigned", json=plan(w)).status_code == 404
    assert other.delete(f"wallets/{w}").status_code == 404
    assert other.get("notifications").json() == []
    assert other.get("analytics/overview").json()["count"] == 0
    assert other.get("admin/audit").status_code == 403
    assert other.patch("admin/policy", json={"threshold": 42}).status_code == 403
    assert other.post("wallets", headers={"origin": "https://other.invalid"}, json={}).status_code == 403
    other.headers.pop("X-CSRF-Token")
    assert other.post("wallets", json={"label": "test", "address": address_for(2)}).status_code == 403


def test_quarantine_is_local_and_builder_never_signs(account, watch):
    a, b = account(), account(2)
    w, v = watch(a), watch(b)
    assert worker.sync()
    out = max(a.get(f"wallets/{w}/utxos").json(), key=lambda x: x["sats"])
    body = {"wallet": w, "output": out["key"]}
    q = a.post("quarantine", json=body).json()["id"]
    assert a.post("quarantine", json=body).json()["id"] == q
    assert len(a.get("quarantine").json()) == 1
    assert b.get("quarantine").json() == []
    assert b.post(f"quarantine/{q}/release").status_code == 404
    assert worker.sync()
    draft = a.post("transactions/unsigned", json=plan(w)).json()
    assert out["key"] not in draft["inputs"]
    decoded = PSBT.from_base64(draft["psbt"])
    assert decoded.fee() == 300
    assert not any(i.partial_sigs for i in decoded.inputs)
    assert all(i.witness_utxo for i in decoded.inputs)
    assert out["key"] in b.post("transactions/unsigned", json=plan(v)).json()["inputs"]
    assert a.post(f"quarantine/{q}/release").status_code == 200
    assert a.get("quarantine").json() == []
    assert out["key"] in a.post("transactions/unsigned", json=plan(w)).json()["inputs"]
    assert a.delete(f"wallets/{w}").status_code == 200
    assert a.get("notifications").json() == []
    assert len(b.get("notifications").json()) == 8


def test_idempotent_alerts_recovery_logout(account, watch):
    c = account()
    w = watch(c)
    assert worker.sync() and worker.sync()
    token = c.cookies["dg_access"]
    uid = c.get("auth/me").json()["id"]
    batch = stream_batch(token, uid, 0)
    assert len(batch) == 8
    assert len(stream_batch(token, uid, batch[-2]["id"])) == 1

    class Offline(Demo):
        def head(self):
            raise TimeoutError()

    assert not worker.sync(node=Offline())
    assert c.get("ready").status_code == 503
    assert c.post("transactions/unsigned", json=plan(w)).status_code == 409
    assert worker.sync()
    assert c.get("ready").status_code == 200
    assert c.post("auth/logout").status_code == 200
    assert stream_batch(token, uid, 0) is None
    assert c.get("wallets").status_code == 401
    assert c.get("events").status_code == 401


def test_role_and_moderation(account):
    a, b = account(), account(2)
    body = {"txid": "a" * 64, "evidence": "An isolated example for review."}
    rid = a.post("threat-reports", json=body).json()["id"]
    path = f"admin/threat-reports/{rid}"
    assert b.get("threat-reports").json() == []
    assert b.get("threats").json() == []
    assert a.patch(path, json={"status": "published"}).status_code == 403
    with db.transaction() as session:
        for user in session.scalars(select(db.User)):
            user.role = "analyst"
    assert a.patch(path, json={"status": "published"}).status_code == 403
    assert b.patch(path, json={"status": "published"}).status_code == 200
    assert set(a.get("threats").json()[0]) == {"txid", "reviewed"}
    assert b.patch(path, json={"status": "withdrawn"}).status_code == 200
    assert b.get("threats").json() == []


@pytest.mark.parametrize(
    "field,value",
    [
        ("fee", -1),
        ("amount", 1000.1),
        ("amount", True),
        ("destination", "bad"),
        ("privateKey", "denied"),
    ],
)
def test_reject_malformed(account, field, value):
    body = plan(1)
    body[field] = value
    r = account().post("transactions/unsigned", json=body)
    assert r.status_code == 422
    assert "privateKey" not in r.text
