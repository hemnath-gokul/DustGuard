from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from backend import db, worker
from backend.bitcoin import address_for


def test_parallel_exclusions(account, watch):
    c = account()
    w = watch(c)
    assert worker.sync()
    out = c.get(f"wallets/{w}/utxos").json()[0]
    start = Barrier(2)

    def exclude():
        start.wait(timeout=5)
        r = c.post("quarantine", json={"wallet": w, "output": out["key"]})
        assert r.status_code == 200
        return r.json()["id"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [pool.submit(exclude) for _ in range(2)]
        assert len({f.result(timeout=15) for f in results}) == 1
    assert len(c.get("quarantine").json()) == 1


def test_login_limits_and_redaction(account):
    c = account()
    payload = {"email": "sensitive-fixture@example.org", "password": "short"}
    for _ in range(19):
        rejected = c.post("auth/login", json=payload)
        assert rejected.status_code == 422 and "sensitive-fixture" not in rejected.text
    assert c.post("auth/login", json=payload).status_code == 429
    assert c.post("wallets", json={"label": "z" * 17000, "address": address_for(1)}).status_code == 413


def test_expiration_and_retention(account, watch):
    c = account()
    watch(c)
    assert worker.sync()
    with db.transaction() as s:
        for event in s.query(db.Alert):
            event.created -= 31 * 86400
        for login in s.query(db.Login):
            login.expires -= 901
    assert c.get("wallets").status_code == 401
    assert c.post("auth/refresh").status_code == 200
    assert worker.sync()
    assert c.get("notifications").json() == []
    assert len(c.get("wallets").json()) == 1
