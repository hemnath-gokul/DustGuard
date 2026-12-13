"""Opt-in local PostgreSQL benchmark. Run with python -m tests.benchmark."""

import asyncio
import os
import secrets
import time
from statistics import quantiles
from uuid import uuid4

import httpx
from sqlalchemy import create_engine, text

from backend import auth, db
from backend.main import app


async def measure(tokens):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver/api/v1/"
    ) as client:

        async def batch(i):
            watch = i * 10 + 1
            paths = ["analytics/overview", f"wallets/{watch}/transactions?limit=25", "wallets"]
            measurements = []
            for k in range(12):
                t = time.perf_counter()
                response = await client.get(paths[k % 3], headers={"cookie": "dg_access=" + tokens[i]})
                response.raise_for_status()
                if k % 3 == 0 and response.json()["count"] != 1000:
                    raise RuntimeError("Incorrect aggregate")
                if k >= 3:
                    measurements.append((k % 3, 1000 * (time.perf_counter() - t)))
            return measurements

        samples = await asyncio.gather(*(batch(i) for i in range(25)))
        times = [t for row in samples for _, t in row]
        for i, kind in enumerate(["Overview", "Receipts", "Watches"]):
            ts = [t for row in samples for index, t in row if index == i]
            print(kind, "P95 (ms)", round(quantiles(ts, n=100, method="inclusive")[94], 2))
        print("Synthetic PostgreSQL via ASGI, 25 simultaneous sessions", len(times), "reads")
        print("P95 (ms)", round(quantiles(times, n=100, method="inclusive")[94], 2))


def main():
    root = create_engine(os.environ["DG_TEST_DATABASE"])
    if root.url.database != "dustguard_test" or root.url.host not in ("localhost", "127.0.0.1"):
        raise SystemExit("Use a disposable local dustguard_test database")
    schema = "bench_" + uuid4().hex
    with root.begin() as conn:
        conn.execute(text("CREATE SCHEMA " + schema))
    engine = db.database(root.url, connect_args={"options": "-csearch_path=" + schema}).kw["bind"]
    db.Session.configure(bind=engine)
    try:
        db.Base.metadata.create_all(engine)
        tokens = [secrets.token_urlsafe() for _ in range(25)]
        with db.transaction() as s:
            s.add(db.Checkpoint(id=1, mode=db.provider(), updated=db.now(), failed=False))
            s.execute(
                text("""INSERT INTO users (id,email,password,role)
                SELECT i,'bench'||i||'@example.org','disabled','user' FROM generate_series(1,100) i""")
            )
            s.execute(
                text("""INSERT INTO wallets (id,"user",label,address,created,synced)
                SELECT i,(i-1)/10+1,'Synthetic','fixture-'||i,0,true FROM generate_series(1,1000) i""")
            )
            s.execute(
                text("""INSERT INTO outputs (key,txid,vout,address,sats,network,height,state,coinbase,seen,risk)
                SELECT 'demo:'||lpad(to_hex(i),64,'0')||':'||'0',lpad(to_hex(i),64,'0'),0,'fixture-'||((i-1)/100+1),
                700,'demo',1,'confirmed',false,i,
                '{"score": 10, "version": "benchmark", "reasons": ["fixture"], "features": {}}'
                FROM generate_series(1,100000) i""")
            )
            for i, token in enumerate(tokens):
                s.add(
                    db.Login(
                        user=i + 1,
                        access=auth.digest(token),
                        family=secrets.token_hex(),
                        refresh=secrets.token_hex(),
                        csrf=secrets.token_hex(),
                        expires=db.now() + 600,
                        until=db.now() + 600,
                    )
                )
        with engine.begin() as conn:
            conn.execute(text("ANALYZE outputs"))
        asyncio.run(measure(tokens))
    finally:
        engine.dispose()
        with root.begin() as conn:
            conn.execute(text("DROP SCHEMA " + schema + " CASCADE"))


if __name__ == "__main__":
    main()
