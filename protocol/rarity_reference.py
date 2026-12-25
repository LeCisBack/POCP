"""Phase 1 reference for the published v3 rarity table."""

import json
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
from pathlib import Path

VERSION = "bip39-5plus-o0-v3"
RULE_SHA256 = "bc0e064abc7dc01a15e9d6718dde79574a5206fec42e8be176fc51c23ec912e0"
ALPHABET = frozenset("qpzry9x8gf2tvdw0s3jn54khce6mua7l")
PAYLOAD_LENGTH = 38


@lru_cache(maxsize=1)
def _load_rule():
    raw = Path(__file__).with_name(f"regle-{VERSION}.json").read_bytes()
    if sha256(raw).hexdigest() != RULE_SHA256:
        raise ValueError("Rarity rule fingerprint mismatch")
    rule = json.loads(raw)
    forms = {
        (start, end, tuple(middle), identity): (
            int(numerator) * 32 ** (PAYLOAD_LENGTH - letters), score
        )
        for start, end, middle, identity, numerator, letters, score in rule["formes"]
    }
    return frozenset(pattern for pattern, _ in rule["mots"]), forms


def _shape(reading):
    start_word = end_word = ""
    middle = defaultdict(Counter)
    for start, end, word in reading:
        if start == 0:
            start_word = word
        elif end == PAYLOAD_LENGTH:
            end_word = word
        else:
            middle[len(word)][word] += 1

    identities = []
    middle_lengths = sorted(length for length, counts in middle.items()
                            for _ in counts.elements())
    for length in sorted(set(middle) | {len(start_word), len(end_word)} - {0}):
        counts = middle[length]
        joined = start_word == end_word and len(start_word) == length
        start_count = counts.pop(start_word, 0)
        end_count = counts.pop(end_word, 0)
        groups = ".".join(map(str, sorted(counts.values(), reverse=True)))
        identities.append(f"{length}:{'J' if joined else ''}{start_count}.{end_count}:{groups}")

    return len(start_word), len(end_word), tuple(middle_lengths), "/".join(identities)


def _readings(matches, index=0, minimum_start=0):
    for next_index in range(index, len(matches)):
        match = matches[next_index]
        start, end, _ = match
        if start >= minimum_start:
            yield (match,)
            for rest in _readings(matches, next_index + 1, end):
                yield (match, *rest)


def best_readings(address: str):
    """Score a lowercase bc1q text, including illustrative invalid checksums."""
    if (not isinstance(address, str) or not address.startswith("bc1q")
            or len(address) != 4 + PAYLOAD_LENGTH or not set(address[4:]) <= ALPHABET):
        raise ValueError("Expected bc1q followed by 38 lowercase Bech32 symbols")

    payload = address[4:]
    patterns, forms = _load_rule()
    matches = []
    for start in range(PAYLOAD_LENGTH):
        for length in range(5, 9):
            end = start + length
            word = payload[start:end]
            if end <= PAYLOAD_LENGTH and word in patterns:
                matches.append((start, end, word))
    best = None
    tied = []
    for reading in _readings(matches):
        value = forms[_shape(reading)]
        if best is None or value < best:
            best, tied = value, []
        if value == best:
            tied.append(reading)
    tied.sort(key=lambda row: tuple((pos, word) for pos, _, word in row))
    return (best[1] if best else 0), tuple(tied)


def score_centi_bits(address: str) -> int:
    return best_readings(address)[0]


def verify_table_scores() -> int:
    """Recalculate every published score from its exact shape frequency."""
    _, forms = _load_rule()
    cumulative = 0
    for weight, tied in groupby(sorted(forms.values()), key=lambda entry: entry[0]):
        scores = [score for _, score in tied]
        cumulative += weight * len(scores)
        expected = 100 * 5 * PAYLOAD_LENGTH - (cumulative ** 100 - 1).bit_length()
        if any(score != expected for score in scores):
            raise ValueError(f"Inconsistent rarity score for weight {weight}")
    return len(forms)
