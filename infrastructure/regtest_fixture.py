"""One-time coinbase fixtures for the empty, peerless DustGuard Compose node."""

import json
import shutil
import subprocess

WATCH = "bcrt1qh36pxul4vkr0yp2nk9cwnyp0ye4fwrtcaq9aqp"
TARGET = "bcrt1qcyu3cgf4z7gyyk2mgwdq6lrzauz42fgsmm3uwn"


def cli(*args):
    result = subprocess.run(  # noqa: S603 - fixed local CLI arguments only, no user input
        [
            shutil.which("docker") or "docker",
            "compose",
            "-p",
            "dustguard",
            "exec",
            "-T",
            "core",
            "bitcoin-cli",
            "-regtest",
            "-rpccookiefile=/auth/cookie",
            *args,
        ],
        capture_output=True,
        check=True,
        text=True,
        timeout=60,
    )
    return json.loads(result.stdout)


def main():
    node = cli("getblockchaininfo")
    if (
        node["chain"] != "regtest"
        or node["blocks"] != 0
        or cli("getconnectioncount")
        or cli("getrawmempool")
    ):
        raise SystemExit("Fixture requires an empty, disconnected regtest chain")
    cli("generatetoaddress", "1", WATCH)
    cli("generatetoaddress", "100", TARGET)
    print("Regtest fixture height", cli("getblockcount"))


if __name__ == "__main__":
    main()
