"""Read-only adapter for a bounded, isolated Bitcoin Core regtest node."""

import hashlib
import json
import os
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

import httpx
from embit import networks, psbt, script, transaction

NETWORK = networks.NETWORKS["regtest"]
MAX_SATS = 2_100_000_000_000_000


def address_for(index: int):
    data = hashlib.sha256(f"dustguard-public-fixture-{index}".encode()).digest()[:20]
    return script.Script(b"\x00\x14" + data).address(NETWORK)


def validate_address(value: str):
    try:
        pub = script.Script.from_address(value)
        if pub.script_type() == "p2wpkh" and pub.address(NETWORK) == value:
            return value
    except Exception:
        raise ValueError("Address decoding failed") from None
    raise ValueError("Use a lowercase regtest P2WPKH public address")


def to_sats(value):
    if isinstance(value, (bool, float)):
        raise ValueError("Expected exact amount")
    sats = Decimal(value) * 100_000_000
    if not (0 <= sats <= MAX_SATS) or sats != int(sats):
        raise ValueError("Invalid BTC precision or range")
    return int(sats)


def unsigned(inputs, destination, amount, fee, change):
    remainder = sum(x.sats for x in inputs) - amount - fee
    if remainder < 0 or 0 < remainder < 294:
        raise ValueError("Insufficient funds or uneconomic change")
    txins = [transaction.TransactionInput(bytes.fromhex(x.txid), x.vout) for x in inputs]
    txouts = [transaction.TransactionOutput(amount, script.Script.from_address(destination))]
    if remainder:
        txouts.append(transaction.TransactionOutput(remainder, script.Script.from_address(change)))
    draft = psbt.PSBT(transaction.Transaction(vin=txins, vout=txouts))
    for slot, item in zip(draft.inputs, inputs, strict=True):
        slot.witness_utxo = transaction.TransactionOutput(
            item.sats, script.Script.from_address(item.address)
        )
    return {
        "psbt": draft.to_base64(),
        "inputs": [x.key for x in inputs],
        "change": remainder,
        "fee": fee,
        "amount": amount,
        "network": "regtest",
    }


class Core:
    allowed = frozenset(
        {
            "getblockchaininfo",
            "getblockhash",
            "getblock",
            "getrawmempool",
            "getrawtransaction",
            "gettxout",
        }
    )

    def __init__(self):
        url = os.environ.get("DG_RPC_URL", "http://127.0.0.1:18443")
        parts = urlparse(url)
        if (
            parts.scheme != "http"
            or parts.hostname not in {"127.0.0.1", "localhost", "core"}
            or parts.username
        ):
            raise ValueError("Use an isolated local node")
        cookie = os.environ.get("DG_RPC_COOKIE")
        if cookie:
            user, password = Path(cookie).read_text().strip().split(":", 1)
        else:
            user, password = os.environ["DG_RPC_USER"], os.environ["DG_RPC_PASSWORD"]
        self.client = httpx.Client(base_url=url, auth=(user, password), trust_env=False, timeout=6)

    def close(self):
        self.client.close()

    def call(self, method, *params):
        if method not in self.allowed:
            raise ValueError("Read-only RPC")
        response = self.client.post(
            "/", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        )
        response.raise_for_status()
        data = json.loads(response.content, parse_float=Decimal)
        if data.get("error"):
            raise RuntimeError("Node request failed")
        return data["result"]

    def head(self):
        info = self.call("getblockchaininfo")
        if info["chain"] != "regtest" or info["pruned"] or info["blocks"] > 2000:
            raise ValueError("Expected unpruned, bounded regtest chain")
        pool = sorted(self.call("getrawmempool"))
        if len(pool) > 500:
            raise ValueError("Mempool limit")
        return info["blocks"], info["bestblockhash"], pool

    def scan(self, head, addresses):
        height, _tip, pool = head

        def transactions():
            for h in range(1, height + 1):
                block = self.call("getblock", self.call("getblockhash", h), 2)
                for tx in block["tx"]:
                    yield tx, h, block["hash"], block["time"]
            for txid in pool:
                yield self.call("getrawtransaction", txid, True), None, None, 0

        result = collect(transactions(), addresses)
        if self.head() != head:
            raise RuntimeError("Inconsistent snapshot")
        return result

    def available(self, item):
        txout = self.call("gettxout", item.txid, item.vout, True)
        return (
            txout
            and txout["confirmations"] >= (101 if item.coinbase else 1)
            and txout["scriptPubKey"].get("address") == item.address
            and to_sats(txout["value"]) == item.sats
        )


def collect(transactions, addresses):
    seen = {}
    spent = set()
    for tx, h, block, ts in transactions:
        for i in tx["vin"]:
            if "txid" in i:
                spent.add((i["txid"], i["vout"]))
        for out in tx["vout"]:
            address = out["scriptPubKey"].get("address")
            if address not in addresses:
                continue
            txid, vout = tx["txid"], out["n"]
            key = f"regtest:{txid}:{vout}"
            seen[key] = dict(
                key=key,
                address=address,
                txid=txid,
                vout=vout,
                sats=to_sats(out["value"]),
                height=h,
                block=block,
                seen=ts,
                network="regtest",
                coinbase="coinbase" in tx["vin"][0],
                state="confirmed" if h else "unconfirmed",
                fanout=len(tx["vout"]),
            )
    for item in seen.values():
        if (item["txid"], item["vout"]) in spent:
            item["state"] = "spent"
    return list(seen.values())


class Demo:
    """Deterministic synthetic rows. No RPC, third-party addresses or keys."""

    def head(self):
        return (240, "d" * 64, [])

    def scan(self, head, addresses):
        from backend.db import now

        rows = []
        for address in sorted(addresses):
            for index, value in enumerate([84200, 180, 23000, 292, 9600, 11200, 134, 3100]):
                txid = hashlib.sha256(f"demo-{address}-{index}".encode()).hexdigest()
                rows.append(
                    dict(
                        key=f"demo:{txid}:0",
                        address=address,
                        txid=txid,
                        vout=0,
                        sats=value,
                        height=205 + index * 5,
                        block="d" * 64,
                        network="demo",
                        coinbase=False,
                        seen=now() - (7 - index) * 39600,
                        state="confirmed",
                        fanout=32 if value < 300 else 2,
                    )
                )
        return rows

    def available(self, item):
        return item.network == "demo"

    def close(self):
        pass
