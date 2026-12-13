from fastapi import HTTPException
from sqlalchemy import select

from backend.bitcoin import unsigned
from backend.db import Output, Quarantine, Wallet, checkpoint, fresh
from backend.worker import adapter


def owned(db, user, wallet, lock=False):
    query = select(Wallet).where(Wallet.id == wallet, Wallet.user == user.id)
    record = db.scalar(query.with_for_update() if lock else query)
    if not record:
        raise HTTPException(404, "Watch unavailable")
    return record


def coins(db, wallet):
    return (
        select(Output, Quarantine)
        .outerjoin(
            Quarantine,
            (Quarantine.output == Output.key) & (Quarantine.wallet == wallet.id) & Quarantine.active,
        )
        .where(Output.address == wallet.address)
    )


def build(db, user, data):
    wallet = owned(db, user, data.wallet, True)
    cp = checkpoint(db)
    if not fresh(cp) or not wallet.synced:
        raise HTTPException(409, "Wait for a fresh provider snapshot")
    if data.destination == wallet.address:
        raise HTTPException(422, "Choose a distinct destination")
    selected = []
    total = 0
    query = (
        coins(db, wallet)
        .where(
            Output.state == "confirmed",
            Quarantine.id.is_(None),
            (~Output.coinbase) | (Output.height <= cp.height - 100),
        )
        .order_by(Output.sats.desc(), Output.key)
        .limit(100)
    )
    for output, _ in db.execute(query):
        selected.append(output)
        total += output.sats
        change = total - data.amount - data.fee
        if change == 0 or change >= 294:
            break
    else:
        raise HTTPException(409, "Insufficient eligible funds or uneconomic change")
    try:
        node = adapter()
        try:
            if node.head()[1] != cp.tip or not all(node.available(o) for o in selected) or not fresh(cp):
                raise HTTPException(409, "Outpoints changed. Refresh the watch")
        finally:
            node.close()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Provider verification unavailable") from None
    return unsigned(selected, data.destination, data.amount, data.fee, wallet.address)
