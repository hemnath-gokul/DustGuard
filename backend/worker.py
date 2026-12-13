import hashlib
import json
import time
from collections import Counter

from sqlalchemy import delete, select

from backend import bitcoin
from backend.db import (
    Alert,
    Audit,
    Checkpoint,
    Login,
    Output,
    Report,
    Session,
    Wallet,
    checkpoint,
    now,
    provider,
    transaction,
)
from backend.detection import VERSION, assess


def adapter():
    return bitcoin.Demo() if provider() == "demo" else bitcoin.Core()


def reconcile(db, cp, watches, rows, reviewed):
    grouped: dict[str, list] = {}
    for wallet in watches:
        grouped.setdefault(wallet.address, []).append(wallet)
    old = {o.key: o for o in db.scalars(select(Output))}
    prior: Counter[str] = Counter()
    for row in sorted(rows, key=lambda x: (x["height"] or 10**9, x["txid"], x["vout"])):
        address = row["address"]
        if address not in grouped:
            continue
        item = old.pop(row["key"], None)
        previous = item.state if item else None
        prev_risk = item.risk if item else None
        risk = assess(row["sats"], row["fanout"], prior[address], row["txid"] in reviewed)
        if row["sats"] < 1000:
            prior[address] += 1
        values = {k: v for k, v in row.items() if k != "fanout"}
        if not item:
            item = Output(**values, risk=risk)
            item.seen = row["seen"] or now()
            db.add(item)
            db.flush()
        else:
            item.state, item.height, item.block, item.risk = (
                row["state"],
                row["height"],
                row["block"],
                risk,
            )
            if row["seen"] and cp.mode != "demo":
                item.seen = row["seen"]
        for wallet in grouped[address]:
            if previous != item.state or prev_risk != risk or not wallet.synced:
                label = "Review suggested" if risk["score"] >= cp.threshold else "Output update"
                db.add(Alert(wallet=wallet.id, output=item.key, message=f"{label} · {item.state}"))
    for item in old.values():
        if item.address not in grouped:
            db.delete(item)
        elif item.state != "orphaned":
            item.state, item.height, item.block = "orphaned", None, None
            for watch in grouped[item.address]:
                db.add(
                    Alert(
                        wallet=watch.id,
                        output=item.key,
                        message="Output removed from active chain or mempool",
                    )
                )
    for wallet in watches:
        wallet.synced = True


def sync(factory=Session, node=None):
    owned = node is None
    try:
        node = node or adapter()
        head = node.head()
        with transaction(factory, write=False) as db:
            cp = checkpoint(db)
            addresses = set(db.scalars(select(Wallet.address)))
            reviewed = set(db.scalars(select(Report.txid).where(Report.status == "published")))
            fingerprint = hashlib.sha256(
                json.dumps([head, sorted(addresses), sorted(reviewed), cp.threshold, VERSION]).encode()
            ).hexdigest()
            changed = fingerprint != cp.fingerprint or db.scalar(
                select(Wallet.id).where(~Wallet.synced).limit(1)
            )
        rows = node.scan(head, addresses) if changed and addresses else []
        with transaction(factory) as db:
            cp = db.scalar(select(Checkpoint).where(Checkpoint.id == 1).with_for_update())
            watches = list(db.scalars(select(Wallet).order_by(Wallet.id).with_for_update()))
            if {w.address for w in watches} != addresses or (
                not changed and any(not w.synced for w in watches)
            ):
                return False
            if changed:
                reconcile(db, cp, watches, rows, reviewed)
            cp.height, cp.tip, cp.fingerprint, cp.updated, cp.failed = (
                head[0],
                head[1],
                fingerprint,
                now(),
                False,
            )
            db.execute(delete(Login).where(Login.until < now()))
            db.execute(delete(Audit).where(Audit.created < now() - 90 * 86400))
            db.execute(delete(Alert).where(Alert.created < now() - 30 * 86400))
            db.execute(
                delete(Report).where(
                    Report.status.in_(["rejected", "withdrawn"]), Report.modified < now() - 30 * 86400
                )
            )
        return True
    except Exception as error:
        with transaction(factory) as db:
            checkpoint(db).failed = True
        print(f"Sync deferred ({type(error).__name__})", flush=True)
        return False
    finally:
        if owned and node:
            node.close()


if __name__ == "__main__":
    while True:
        time.sleep(5 if sync() else 10)
