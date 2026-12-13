"""Local operator commands. Run from the repository root."""

import argparse

from alembic import command
from alembic.config import Config
from sqlalchemy import delete, select

from backend.bitcoin import address_for
from backend.db import Audit, Checkpoint, Login, Session, User, checkpoint, provider, transaction


def init():
    command.upgrade(Config("alembic.ini"), "head")
    with transaction(Session) as db:
        if not db.get(Checkpoint, 1):
            db.add(Checkpoint(id=1, mode=provider()))
        else:
            checkpoint(db)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("fixtures")
    sub.add_parser("sync")
    role = sub.add_parser("role")
    role.add_argument("account", type=int)
    role.add_argument("role", choices=["admin", "analyst", "user"])
    args = parser.parse_args()
    if args.command == "init":
        init()
    elif args.command == "fixtures":
        print("Synthetic regtest scripts only", address_for(1), address_for(2), sep="\n")
    elif args.command == "sync":
        from backend.worker import sync

        if not sync():
            raise SystemExit(1)
    else:
        with transaction() as db:
            user = db.scalar(select(User).where(User.id == args.account).with_for_update())
            if not user:
                raise SystemExit("Account missing")
            user.role = args.role
            db.execute(delete(Login).where(Login.user == user.id))
            db.add(Audit(actor=None, action=f"operator-role-{user.role}", resource=user.id))


if __name__ == "__main__":
    main()
