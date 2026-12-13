import asyncio
import json
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import AfterValidator, Field
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from backend import bitcoin, views
from backend.auth import Body, current, identity
from backend.db import (
    Alert,
    Audit,
    Checkpoint,
    Output,
    Quarantine,
    Report,
    User,
    Wallet,
    checkpoint,
    fresh,
    now,
    provider,
    transaction,
)
from backend.privacy import build, coins, owned

router = APIRouter()
Member = Annotated[User, Depends(current)]
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0)]
Address = Annotated[str, Field(max_length=90), AfterValidator(bitcoin.validate_address)]
Txid = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]


class Watch(Body):
    label: str = Field(min_length=1, max_length=60, pattern=r"^[\w .-]+$")
    address: Address


class Hold(Body):
    wallet: int = Field(gt=0)
    output: str = Field(pattern=r"^(demo|regtest):[0-9a-f]{64}:\d{1,10}$")


class Plan(Body):
    wallet: int = Field(gt=0)
    destination: Address
    amount: int = Field(ge=294, le=bitcoin.MAX_SATS)
    fee: int = Field(ge=1, le=100000)


class Evidence(Body):
    txid: Txid
    evidence: str = Field(min_length=12, max_length=1500)


class Decision(Body):
    status: Literal["published", "rejected", "withdrawn"]


class Policy(Body):
    threshold: int = Field(ge=30, le=100)


def require(user, *roles):
    if user.role not in roles:
        raise HTTPException(403, "Insufficient privileges")


def audit(db, user, action, resource):
    db.add(Audit(actor=user.id, action=action, resource=resource))


@router.get("/health", response_model=views.Health)
def health():
    demo = provider() == "demo"
    return {
        "status": "ok",
        "mode": provider(),
        "fixture": bitcoin.address_for(1) if demo else None,
        "target": bitcoin.address_for(2) if demo else None,
    }


@router.get("/ready", response_model=dict[str, bool])
def ready():
    with transaction(write=False) as db:
        cp = checkpoint(db)
        if not fresh(cp):
            raise HTTPException(503, "Waiting for provider")
        return {"ready": True}


@router.get("/wallets", response_model=list[views.Watch])
def wallets(user: Member):
    with transaction(write=False) as db:
        return list(db.scalars(select(Wallet).where(Wallet.user == user.id).order_by(Wallet.id)))


@router.post("/wallets", status_code=201, response_model=views.Watch)
def add_watch(user: Member, data: Watch):
    if not data.label.strip():
        raise HTTPException(422, "Enter a watch name")
    try:
        with transaction() as db:
            db.scalar(select(User).where(User.id == user.id).with_for_update())
            if db.scalar(select(func.count()).select_from(Wallet).where(Wallet.user == user.id)) >= 50:
                raise HTTPException(409, "Watch limit reached")
            wallet = Wallet(user=user.id, label=data.label.strip(), address=data.address)
            db.add(wallet)
            db.flush()
            audit(db, user, "watch-added", wallet.id)
            return wallet
    except IntegrityError:
        raise HTTPException(409, "Already in your watchlist") from None


@router.get("/wallets/{wallet}", response_model=views.Watch)
def watch_detail(wallet: int, user: Member):
    with transaction(write=False) as db:
        return owned(db, user, wallet)


@router.delete("/wallets/{wallet}", response_model=dict[str, bool])
def remove_watch(wallet: int, user: Member):
    with transaction() as db:
        record = owned(db, user, wallet, True)
        db.delete(record)
        audit(db, user, "watch-removed", wallet)
        return {"ok": True}


def describe(out, q):
    return {
        "key": out.key,
        "sats": out.sats,
        "txid": out.txid,
        "vout": out.vout,
        "height": out.height,
        "state": out.state,
        "coinbase": out.coinbase,
        "seen": out.seen,
        "risk": out.risk,
        "quarantine": q.id if q else None,
    }


def history(user, wallet, unspent, limit, offset):
    with transaction(write=False) as db:
        record = owned(db, user, wallet)
        if not record.synced:
            return []
        query = coins(db, record)
        if unspent:
            query = query.where(Output.state.in_(["confirmed", "unconfirmed"]))
        return [
            describe(o, q)
            for o, q in db.execute(
                query.order_by(Output.seen.desc(), Output.key).offset(offset).limit(limit)
            )
        ]


@router.get("/wallets/{wallet}/transactions", response_model=list[views.Receipt])
def transactions(wallet: int, user: Member, limit: Limit = 100, offset: Offset = 0):
    return history(user, wallet, False, limit, offset)


@router.get("/wallets/{wallet}/utxos", response_model=list[views.Receipt])
def utxos(wallet: int, user: Member, limit: Limit = 100, offset: Offset = 0):
    return history(user, wallet, True, limit, offset)


@router.get("/transactions/{txid}/detection", response_model=list[views.Detection])
def detection(txid: Txid, user: Member):
    with transaction(write=False) as db:
        rows = db.scalars(
            select(Output)
            .join(Wallet, Wallet.address == Output.address)
            .where(Wallet.user == user.id, Wallet.synced, Output.txid == txid)
        ).all()
        if not rows:
            raise HTTPException(404, "Transaction unavailable")
        return [{"key": o.key, "risk": o.risk} for o in rows]


@router.get("/quarantine", response_model=list[views.Exclusion])
def quarantine(user: Member, limit: Limit = 100, offset: Offset = 0):
    with transaction(write=False) as db:
        return list(
            db.scalars(
                select(Quarantine)
                .join(Wallet)
                .where(Wallet.user == user.id, Quarantine.active)
                .order_by(Quarantine.id.desc())
                .offset(offset)
                .limit(limit)
            )
        )


@router.post("/quarantine", response_model=views.Exclusion)
def hold(data: Hold, user: Member):
    with transaction() as db:
        wallet = owned(db, user, data.wallet, True)
        output = db.get(Output, data.output)
        if not output or not wallet.synced or wallet.address != output.address:
            raise HTTPException(404, "Output unavailable")
        if output.state not in ("confirmed", "unconfirmed"):
            raise HTTPException(409, "Output is inactive")
        q = db.scalar(
            select(Quarantine).where(Quarantine.wallet == wallet.id, Quarantine.output == output.key)
        )
        if not q:
            q = Quarantine(wallet=wallet.id, output=output.key)
            db.add(q)
        if not q.active:
            q.active = True
            q.created = now()
            db.flush()
            audit(db, user, "quarantine", q.id)
        return q


@router.post("/quarantine/{qid}/release", response_model=views.Exclusion)
def release(qid: int, user: Member):
    with transaction() as db:
        wallet = db.scalar(
            select(Wallet)
            .join(Quarantine)
            .where(Wallet.user == user.id, Quarantine.id == qid)
            .with_for_update()
        )
        if not wallet:
            raise HTTPException(404, "Exclusion unavailable")
        q = db.get(Quarantine, qid)
        if q.active:
            q.active = False
            audit(db, user, "release", qid)
        return q


@router.post("/transactions/unsigned", response_model=views.Draft)
def plan(data: Plan, user: Member):
    with transaction() as db:
        return build(db, user, data)


@router.get("/analytics/overview", response_model=views.Overview)
def overview(user: Member):
    with transaction(write=False) as db:
        cp = checkpoint(db)
        summary = db.execute(
            select(
                func.count(),
                func.sum(Output.sats),
                func.sum(case((Quarantine.id.is_not(None), Output.sats), else_=0)),
                func.count(Quarantine.id),
                func.sum(case((Output.risk["score"].as_integer() >= cp.threshold, 1), else_=0)),
            )
            .join(Wallet, Wallet.address == Output.address)
            .outerjoin(
                Quarantine,
                (Quarantine.output == Output.key) & (Quarantine.wallet == Wallet.id) & Quarantine.active,
            )
            .where(Wallet.user == user.id, Wallet.synced, Output.state.in_(["confirmed", "unconfirmed"]))
        ).one()
        return {
            "height": cp.height,
            "updated": cp.updated,
            "fresh": fresh(cp),
            "threshold": cp.threshold,
            "count": summary[0],
            "balance": int(summary[1] or 0),
            "held": int(summary[2] or 0),
            "quarantined": summary[3],
            "flagged": summary[4] or 0,
        }


def events_for(user_id, after, limit=100, newest=False):
    with transaction(write=False) as db:
        return [
            {
                "id": a.id,
                "wallet": a.wallet,
                "message": a.message,
                "output": a.output,
                "created": a.created,
            }
            for a in db.scalars(
                select(Alert)
                .join(Wallet)
                .where(Wallet.user == user_id, Alert.id > after)
                .order_by(Alert.id.desc() if newest else Alert.id)
                .limit(limit)
            )
        ]


@router.get("/notifications", response_model=list[views.Notice])
def notifications(user: Member, after: Offset = 0, limit: Limit = 100):
    return events_for(user.id, after, limit, True)


def stream_batch(token, user_id, cursor):
    with transaction(write=False) as db:
        login = identity(db, token)
        if not login or login.user != user_id:
            return None
    return events_for(user_id, cursor)


@router.get(
    "/events",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}}},
)
async def events(
    req: Request, user: Member, last_event_id: Annotated[int, Header(ge=0, le=2**63 - 1)] = 0
):
    token = req.cookies["dg_access"]

    async def stream():
        cursor = last_event_id
        while not await req.is_disconnected():
            batch = await run_in_threadpool(stream_batch, token, user.id, cursor)
            if batch is None:
                return
            for entry in batch:
                cursor = entry["id"]
                yield f"id: {cursor}\ndata: {json.dumps(entry)}\n\n"
            if len(batch) < 100:
                yield ": heartbeat\n\n"
                await asyncio.sleep(2)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )


@router.get("/threats", response_model=list[views.Indicator])
def threats(limit: Limit = 100, offset: Offset = 0):
    with transaction(write=False) as db:
        return [
            {"txid": txid, "reviewed": ts}
            for txid, ts in db.execute(
                select(Report.txid, func.max(Report.modified))
                .where(Report.status == "published")
                .group_by(Report.txid)
                .order_by(func.max(Report.modified).desc())
                .offset(offset)
                .limit(limit)
            )
        ]


@router.get("/threat-reports", response_model=list[views.Submission])
def reports(user: Member, limit: Limit = 100, offset: Offset = 0):
    with transaction(write=False) as db:
        stmt = select(Report)
        if user.role not in ("analyst", "admin"):
            stmt = stmt.where(Report.user == user.id)
        return [
            {
                "id": r.id,
                "txid": r.txid,
                "evidence": r.evidence,
                "status": r.status,
                "created": r.created,
                "own": r.user == user.id,
            }
            for r in db.scalars(stmt.order_by(Report.id.desc()).offset(offset).limit(limit))
        ]


@router.post("/threat-reports", status_code=201, response_model=views.Status)
def report(data: Evidence, user: Member):
    if len(data.evidence.strip()) < 12:
        raise HTTPException(422, "Add supporting evidence")
    try:
        with transaction() as db:
            entry = Report(user=user.id, **data.model_dump())
            db.add(entry)
            db.flush()
            audit(db, user, "report", entry.id)
            return {"id": entry.id, "status": entry.status}
    except IntegrityError:
        raise HTTPException(409, "Already submitted") from None


@router.patch("/admin/threat-reports/{rid}", response_model=views.Status)
def moderate(rid: int, data: Decision, user: Member):
    require(user, "analyst", "admin")
    with transaction() as db:
        record = db.scalar(select(Report).where(Report.id == rid).with_for_update())
        if not record:
            raise HTTPException(404, "Report unavailable")
        if record.user == user.id:
            raise HTTPException(403, "Independent review required")
        if (record.status, data.status) not in {
            ("pending", "published"),
            ("pending", "rejected"),
            ("published", "withdrawn"),
        }:
            raise HTTPException(409, "Invalid moderation transition")
        record.status, record.modified = data.status, now()
        audit(db, user, "report-" + data.status, rid)
        return {"id": rid, "status": record.status}


@router.get("/admin/audit", response_model=list[views.Log])
def logs(user: Member, limit: Limit = 100, offset: Offset = 0):
    require(user, "admin")
    with transaction(write=False) as db:
        return list(db.scalars(select(Audit).order_by(Audit.id.desc()).offset(offset).limit(limit)))


@router.patch("/admin/policy", response_model=Policy)
def change_policy(user: Member, data: Policy):
    require(user, "admin")
    with transaction() as db:
        cp = db.scalar(select(Checkpoint).where(Checkpoint.id == 1).with_for_update())
        cp.threshold = data.threshold
        audit(db, user, "threshold", cp.threshold)
        return {"threshold": cp.threshold}
