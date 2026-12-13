import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from backend import auth, db
from backend.bitcoin import address_for
from backend.main import app


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    auth.window.clear()
    monkeypatch.setenv("DG_MODE", "demo")
    url = os.getenv("DG_TEST_DATABASE")
    if url:
        root = create_engine(url)
        assert root.url.database == "dustguard_test" and root.url.host in ("127.0.0.1", "localhost")
        schema = "test_" + uuid4().hex
        with root.begin() as c:
            c.execute(text("CREATE SCHEMA " + schema))
        engine = create_engine(url, connect_args={"options": "-csearch_path=" + schema})
    else:
        engine = db.database("sqlite:///" + str(tmp_path / "test.sqlite")).kw["bind"]
    prev = db.Session.kw["bind"]
    db.Session.configure(bind=engine)
    db.Base.metadata.create_all(engine)
    with db.transaction() as session:
        session.add(db.Checkpoint(id=1, mode="demo"))
    yield
    db.Session.configure(bind=prev)
    engine.dispose()
    if url:
        with root.begin() as c:
            c.execute(text("DROP SCHEMA " + schema + " CASCADE"))
        root.dispose()


@pytest.fixture
def account():
    def create(index=1):
        client = TestClient(app, base_url="http://testserver/api/v1/")
        r = client.post(
            "auth/register",
            json={"email": f"watch{index}@example.org", "password": "isolated fixture only!"},
        )
        assert r.status_code == 201, r.text
        client.headers["X-CSRF-Token"] = client.cookies["dg_csrf"]
        return client

    return create


@pytest.fixture
def watch():
    def create(client, index=1):
        r = client.post("wallets", json={"label": "My watch", "address": address_for(index)})
        assert r.status_code == 201, r.text
        return r.json()["id"]

    return create
