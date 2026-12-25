"""Canonical v1 encoding for the validated local cross-implementation vectors."""
from hashlib import sha256


def raw(value, size):
    data = bytes.fromhex(value)
    if len(data) != size or data.hex() != value:
        raise ValueError("Invalid canonical hex")
    return data


def encode(state, genesis, lab, height, block_hash):
    scope = lab.encode("ascii")
    out = bytearray(b"POCP\x01\x03" + raw(genesis, 32))
    out += len(scope).to_bytes(2, "big") + scope
    out += height.to_bytes(8, "big") + raw(block_hash, 32)
    out += len(state.origins).to_bytes(8, "big")
    positions = {a.origin: pt for pt, a in state.carriers.items()}
    if (len(positions) != len(state.carriers) or positions.keys() & state.destroyed.keys()
            or positions.keys() | state.destroyed.keys() != state.origins
            or state.scores.keys() != state.origins):
        raise ValueError("Inconsistent registry")
    for origin in sorted(state.origins):
        if not origin.startswith("0014"):
            raise ValueError("Invalid origin")
        out += raw(origin[4:], 20) + state.scores[origin].to_bytes(4, "big")
        if origin in positions:
            txid, n = positions[origin]
            if state.carriers[txid, n].score != state.scores[origin]:
                raise ValueError("Score mismatch")
            out += b"\x00" + raw(txid, 32) + n.to_bytes(4, "big")
        else:
            txid, reason = state.destroyed[origin]
            out += {"burn": b"\x01", "excess": b"\x02"}[reason] + raw(txid, 32)
    return bytes(out)


def digest(*args):
    return sha256(encode(*args)).hexdigest()
