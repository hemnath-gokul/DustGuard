import hashlib
import os
import secrets
import time
from collections import deque
from threading import Lock
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from backend.db import Login, User, now, transaction
from backend.views import Account

router = APIRouter(prefix="/auth")
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe())
window: dict[str, deque] = {}
lock = Lock()
secure = os.getenv("DG_SECURE_COOKIE", "0") == "1"


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Credentials(Body):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


def throttle(key, limit=20):
    with lock:
        ts = time.monotonic()
        if len(window) > 5000:
            for addr in list(window):
                if window[addr][-1] < ts - 60:
                    del window[addr]
            if len(window) > 5000:
                raise HTTPException(429, "Server busy")
        hits = window.setdefault(key, deque())
        while hits and hits[0] < ts - 60:
            hits.popleft()
        if len(hits) >= limit:
            raise HTTPException(429, "Please retry in one minute")
        hits.append(ts)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def public(user):
    return {"id": user.id, "email": user.email, "role": user.role}


def issue(db, user, response, family=None, until=None):
    access, refresh, csrf = [secrets.token_urlsafe(32) for _ in range(3)]
    end = until or now() + 604800
    db.add(
        Login(
            user=user.id,
            access=digest(access),
            refresh=digest(refresh),
            csrf=digest(csrf),
            expires=min(now() + 900, end),
            until=end,
            family=family or secrets.token_hex(24),
        )
    )
    for key, value, life in [
        ("access", access, 900),
        ("refresh", refresh, end - now()),
        ("csrf", csrf, end - now()),
    ]:
        response.set_cookie(
            "dg_" + key,
            value,
            max_age=life,
            httponly=key != "csrf",
            secure=secure,
            samesite="strict",
            path="/",
        )
    return public(user)


def csrf_check(req, session):
    if not secrets.compare_digest(digest(req.headers.get("x-csrf-token", "")), session.csrf):
        raise HTTPException(403, "Invalid request token")


def identity(db, token):
    return db.scalar(
        select(Login).where(Login.access == digest(token), Login.expires > now(), ~Login.revoked)
    )


def current(req: Request):
    with transaction(write=False) as db:
        result = db.execute(
            select(Login, User)
            .join(User, User.id == Login.user)
            .where(
                Login.access == digest(req.cookies.get("dg_access", "")),
                Login.expires > now(),
                ~Login.revoked,
            )
        ).one_or_none()
        if not result:
            raise HTTPException(401, "Sign in required")
        login, user = result
        if req.method != "GET":
            csrf_check(req, login)
        return user


def guard(req: Request):
    throttle("auth-" + (req.client.host if req.client else "local"))
    if req.headers.get("content-type", "").split(";")[0] != "application/json":
        raise HTTPException(415, "Use JSON")


@router.post("/register", status_code=201, dependencies=[Depends(guard)], response_model=Account)
def register(data: Credentials, response: Response):
    try:
        with transaction() as db:
            user = User(email=data.email.lower(), password=hasher.hash(data.password))
            db.add(user)
            db.flush()
            return issue(db, user, response)
    except IntegrityError:
        raise HTTPException(409, "Unable to register with these details") from None


@router.post("/login", dependencies=[Depends(guard)], response_model=Account)
def login(data: Credentials, response: Response):
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == data.email.lower()))
        try:
            hasher.verify(user.password if user else dummy, data.password)
        except VerificationError:
            raise HTTPException(401, "Invalid credentials") from None
        if not user:
            raise HTTPException(401, "Invalid credentials")
        return issue(db, user, response)


@router.post("/refresh", response_model=Account)
def refresh(req: Request, response: Response):
    with transaction() as db:
        old = db.scalar(
            select(Login)
            .where(Login.refresh == digest(req.cookies.get("dg_refresh", "")))
            .with_for_update()
        )
        if not old or old.until <= now():
            raise HTTPException(401, "Session expired")
        csrf_check(req, old)
        if not old.revoked:
            old.revoked = True
            return issue(db, db.get(User, old.user), response, old.family, old.until)
        db.execute(update(Login).where(Login.family == old.family).values(revoked=True))
    raise HTTPException(401, "Session reused. Sign in again")


@router.post("/logout", response_model=dict[str, bool])
def logout(req: Request, response: Response):
    with transaction() as db:
        session = db.scalar(
            select(Login)
            .where(Login.refresh == digest(req.cookies.get("dg_refresh", "")))
            .with_for_update()
        )
        if session:
            csrf_check(req, session)
            db.execute(update(Login).where(Login.family == session.family).values(revoked=True))
        for name in ("access", "refresh", "csrf"):
            response.delete_cookie("dg_" + name, path="/", secure=secure, samesite="strict")
    return {"ok": True}


@router.get("/me", response_model=Account)
def me(user: Annotated[User, Depends(current)]):
    return public(user)
