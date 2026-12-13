"""Explicit public projections. Internal columns never become response fields implicitly."""

from pydantic import BaseModel, ConfigDict


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Account(View):
    id: int
    email: str
    role: str


class Watch(View):
    id: int
    label: str
    address: str
    synced: bool
    created: int


class Risk(View):
    version: str
    score: int
    reasons: list[str]
    features: dict[str, int | bool]


class Detection(View):
    key: str
    risk: Risk


class Receipt(Detection):
    txid: str
    vout: int
    sats: int
    state: str
    seen: int
    coinbase: bool
    height: int | None
    quarantine: int | None


class Exclusion(View):
    id: int
    wallet: int
    output: str
    created: int
    active: bool


class Draft(View):
    psbt: str
    amount: int
    fee: int
    change: int
    inputs: list[str]
    network: str


class Overview(View):
    height: int
    updated: int
    fresh: bool
    threshold: int
    count: int
    balance: int
    held: int
    quarantined: int
    flagged: int


class Notice(View):
    id: int
    wallet: int
    message: str
    output: str
    created: int


class Status(View):
    id: int
    status: str


class Submission(Status):
    txid: str
    evidence: str
    created: int
    own: bool


class Indicator(View):
    txid: str
    reviewed: int


class Log(View):
    id: int
    actor: int | None
    action: str
    resource: int
    created: int


class Health(View):
    status: str
    mode: str
    fixture: str | None
    target: str | None
