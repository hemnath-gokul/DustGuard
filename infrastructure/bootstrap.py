"""Generate local Compose secrets once without printing or replacing them."""

import secrets
from pathlib import Path

folder = Path(__file__).resolve().parents[1] / ".local"
folder.mkdir(exist_ok=True, mode=0o700)
for name in ("db_admin", "db_pass"):
    path = folder / name
    if not path.exists():
        with path.open("x", encoding="ascii") as target:
            target.write(secrets.token_hex(32))
