"""Read Bitcoin Core regtest blocks through bitcoin-cli, using local wire markers."""

import json
import subprocess

from indexer.prototype import Block, Input, Transaction
from protocol.local_markers import operation_for_scripts
from protocol.rarity_reference import score_centi_bits

DESTINATION_TYPES = {
    "pubkeyhash", "scripthash", "witness_v0_keyhash",
    "witness_v0_scripthash", "witness_v1_taproot",
}


def rpc_client(bitcoin_cli, datadir, port, wallet=None, *, wait=False):
    command = [str(bitcoin_cli), "-regtest", f"-datadir={datadir}",
               "-rpcconnect=127.0.0.1", f"-rpcport={port}", "-rpcclienttimeout=30"]
    if wait:
        command.extend(["-rpcwait", "-rpcwaittimeout=15"])
    if wallet:
        command.append(f"-rpcwallet={wallet}")

    def rpc(method, *args):
        encoded = [value if isinstance(value, str) else json.dumps(value) for value in args]
        raw = subprocess.check_output([*command, method, *encoded], text=True, timeout=35).strip()
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw

    return rpc


def render_origin(script, hrp="bc"):
    """Render the same witness program under the selected local display HRP."""
    if hrp not in {"bc", "bcrt"} or len(script) != 44 or not script.startswith("0014"):
        raise ValueError("Expected a P2WPKH script and bc or bcrt")
    alphabet = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
    program = int.from_bytes(bytes.fromhex(script[4:]), "big")
    symbols = [(program >> shift) & 31 for shift in range(155, -1, -5)]
    generators = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]
    checksum = 1
    expanded = [ord(char) >> 5 for char in hrp] + [0] + [ord(char) & 31 for char in hrp]
    for symbol in [*expanded, 0, *symbols, *([0] * 6)]:
        top = checksum >> 25
        checksum = ((checksum & 0x1ffffff) << 5) ^ symbol
        for bit, generator in enumerate(generators):
            if top >> bit & 1:
                checksum ^= generator
    checksum ^= 1
    suffix = [(checksum >> shift) & 31 for shift in range(25, -1, -5)]
    return hrp + "1q" + "".join(alphabet[value] for value in symbols + suffix)


def mainnet_rarity(script):
    return score_centi_bits(render_origin(script))


def _output_kind(script):
    raw = bytes.fromhex(script)
    if raw.startswith(b"\x6a"):
        return "data"
    return "oversize" if len(raw) > 10000 else "destination"


def _decode_block(raw):
    transactions = []
    for tx in raw["tx"]:
        inputs = tuple(
            Input((entry["txid"], entry["vout"]), entry["prevout"]["scriptPubKey"]["hex"])
            for entry in tx["vin"] if "coinbase" not in entry
        )
        scripts = [output["scriptPubKey"]["hex"] for output in tx["vout"]]
        outputs = tuple(map(_output_kind, scripts))
        operation = operation_for_scripts(scripts) if inputs else None
        transactions.append(Transaction(tx["txid"], inputs, outputs, operation))
    return Block(raw["hash"], raw.get("previousblockhash"), raw["height"], tuple(transactions))


def sync(index, rpc):
    """Reconcile against one stable regtest tip, leaving old state on failure."""
    if rpc("getblockchaininfo")["chain"] != "regtest":
        raise ValueError("The prototype adapter requires regtest")
    tip = rpc("getbestblockhash")
    cursor = tip
    known = index.hashes()
    pending = []
    while cursor is not None and cursor not in known:
        header = rpc("getblockheader", cursor)
        pending.append(cursor)
        cursor = header.get("previousblockhash")
    blocks = [_decode_block(rpc("getblock", block_hash, 3))
              for block_hash in reversed(pending)]
    if rpc("getbestblockhash") != tip:
        raise RuntimeError("Regtest tip changed during sync; retry")
    index.rebase(cursor, blocks)


def main():
    import argparse
    from pathlib import Path
    from indexer.store import PersistentIndex

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bitcoin-cli", type=Path, required=True)
    parser.add_argument("--datadir", type=Path, required=True)
    parser.add_argument("--rpcport", type=int, default=18443)
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    with PersistentIndex(args.db, mainnet_rarity) as index:
        sync(index, rpc_client(args.bitcoin_cli.resolve(), args.datadir.resolve(), args.rpcport))
        print(json.dumps(snapshot(index), indent=2, sort_keys=True))


def snapshot(index):
    result = {"height": index.tip.height if index.tip else None,
              "tip": index.tip.block_hash if index.tip else None}
    for name, confirmed in (("confirmed", True), ("provisional", False)):
        state = index.view(confirmed=confirmed)
        result[name] = {
            "origins": sorted(state.origins),
            "carriers": {f"{txid}:{vout}": {"origin": asset.origin, "score": asset.score}
                         for (txid, vout), asset in sorted(state.carriers.items())},
            "destroyed": state.destroyed,
        }
    return result


if __name__ == "__main__":
    main()
