import os
import shutil
import socket
import subprocess
import threading
import time
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
import uvicorn

from backend import db, worker
from backend.bitcoin import Core, address_for, collect, to_sats
from backend.detection import assess
from backend.main import app


def test_values_and_spend():
    assert to_sats(Decimal("0.00000001")) == 1
    with pytest.raises(ValueError):
        to_sats(Decimal("0.000000009"))
    assert assess(120, 2, 0, False)["score"] < 30
    assert assess(120, 31, 2, False)["score"] >= 50
    address = address_for(1)
    tx = {
        "txid": "a" * 64,
        "vin": [{}],
        "vout": [{"value": Decimal("0.00003000"), "scriptPubKey": {"address": address}, "n": 0}],
    }
    spend = {"txid": "b" * 64, "vin": [{"txid": tx["txid"], "vout": 0}], "vout": []}
    rows = collect([(spend, None, None, 0), (tx, 2, "cc", 1)], {address})
    assert len(rows) == 1 and rows[0]["state"] == "spent" and rows[0]["sats"] == 3000


def test_read_only_network_guard():
    core = Core.__new__(Core)
    with pytest.raises(ValueError):
        core.call("unsupported")
    core.call = lambda *args: {"chain": "main"}
    with pytest.raises(ValueError):
        core.head()


@contextmanager
def stream_server():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        config = uvicorn.Config(app, access_log=False, log_level="warning")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            yield f"http://127.0.0.1:{sock.getsockname()[1]}/api/v1/events"
        finally:
            server.should_exit = True
            thread.join(10)
            assert not thread.is_alive()


def test_bitcoin_core(tmp_path, account, watch, monkeypatch):
    exe = os.getenv("DG_BITCOIND") or shutil.which("bitcoind")
    if not exe:
        pytest.skip("Set DG_BITCOIND for isolated live provider verification")
    monkeypatch.setenv("DG_MODE", "regtest")
    with db.transaction() as session:
        session.get(db.Checkpoint, 1).mode = "regtest"
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    data = tmp_path / "node"
    data.mkdir()
    monkeypatch.setenv("DG_RPC_URL", f"http://127.0.0.1:{port}")
    cookie = data / "regtest" / ".cookie"
    monkeypatch.setenv("DG_RPC_COOKIE", str(cookie))
    # No peers, no wallet, only coinbase fixtures to locally constructed scripts.
    proc = subprocess.Popen(
        [
            str(Path(exe).resolve()),
            "-regtest",
            f"-datadir={data}",
            "-connect=0",
            "-listen=0",
            "-disablewallet",
            f"-rpcport={port}",
            "-rpcbind=127.0.0.1",
            "-printtoconsole=0",
        ],
        stdout=subprocess.DEVNULL,
    )

    def rpc(method, *params):
        assert method in {
            "getblockcount",
            "generatetoaddress",
            "invalidateblock",
            "reconsiderblock",
            "stop",
        }
        response = httpx.post(
            os.environ["DG_RPC_URL"],
            auth=tuple(cookie.read_text().strip().split(":", 1)),
            json={"method": method, "params": params, "id": 1, "jsonrpc": "2.0"},
            trust_env=False,
            timeout=20,
        )
        result = response.json()
        assert not result.get("error"), result.get("error")
        return result["result"]

    try:
        for _ in range(120):
            assert proc.poll() is None
            if cookie.exists():
                try:
                    if rpc("getblockcount") == 0:
                        break
                except (httpx.HTTPError, AssertionError):
                    pass
            time.sleep(0.15)
        else:
            pytest.fail("Isolated node did not start")
        client = account()
        w = watch(client)
        block = rpc("generatetoaddress", 1, address_for(1))[0]
        assert worker.sync() and worker.sync()
        path = f"wallets/{w}/transactions"
        out = client.get(path).json()
        assert len(out) == 1 and out[0]["sats"] == 5_000_000_000
        alerts = client.get("notifications").json()
        assert len(alerts) == 1
        with stream_server() as url:
            with httpx.Client(trust_env=False, timeout=10, cookies=dict(client.cookies)) as http:
                with http.stream("GET", url, headers={"Last-Event-ID": str(alerts[0]["id"])}) as stream:
                    assert stream.status_code == 200
                    lines = stream.iter_lines()
                    assert next(lines) == ": heartbeat"
                    rpc("invalidateblock", block)
                    assert worker.sync()
                    event = next(line for line in lines if line.startswith("data:"))
                    assert "removed from active chain" in event and out[0]["key"] in event
        assert client.get(path).json()[0]["state"] == "orphaned"
        rpc("reconsiderblock", block)
        rpc("generatetoaddress", 100, address_for(2))
        assert worker.sync()
        assert client.get(path).json()[0]["state"] == "confirmed"
        body = {"wallet": w, "destination": address_for(2), "amount": 5000, "fee": 200}
        assert client.post("transactions/unsigned", json=body).status_code == 200
        assert client.post("quarantine", json={"wallet": w, "output": out[0]["key"]}).status_code == 200
        assert client.post("transactions/unsigned", json=body).status_code == 409
    finally:
        if proc.poll() is None:
            try:
                rpc("stop")
                proc.wait(timeout=15)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=10)
