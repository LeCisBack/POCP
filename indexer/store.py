"""SQLite canonical block journal with atomic branch replacement."""

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from indexer.prototype import Block, Index, Input, Transaction


def _unpack(text):
    raw = json.loads(text)
    transactions = []
    for tx in raw["transactions"]:
        inputs = tuple(Input(tuple(entry["outpoint"]), entry["prev_script"])
                       for entry in tx["inputs"])
        transactions.append(Transaction(tx["txid"], inputs, tuple(tx["outputs"]), tx["operation"]))
    return Block(raw["block_hash"], raw["parent"], raw["height"], tuple(transactions))


class PersistentIndex(Index):
    """Persist decoded blocks and reconstruct state using a fixed rule profile."""

    def __init__(self, path, score_origin, *, profile="local-wire-v1-real", readonly=False):
        super().__init__(score_origin)
        self._db = (sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
                    if readonly else sqlite3.connect(path))
        self._loading = True
        try:
            if not readonly:
                self._db.execute("PRAGMA journal_mode=WAL")
                with self._db:
                    self._db.execute("CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY CHECK(id=1), name TEXT)")
                    self._db.execute("INSERT OR IGNORE INTO profile VALUES (1, ?)", (profile,))
                    self._db.execute("CREATE TABLE IF NOT EXISTS blocks (height INTEGER PRIMARY KEY, hash TEXT UNIQUE, body TEXT)")
            saved_profile, = self._db.execute("SELECT name FROM profile").fetchone()
            if saved_profile != profile:
                raise ValueError("Index uses a different rule profile")
            rows = self._db.execute("SELECT body FROM blocks ORDER BY height").fetchall()
            self.rebase(None, (_unpack(row[0]) for row in rows))
        except BaseException:
            self._db.close()
            raise
        finally:
            self._loading = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._db.close()

    def _commit(self, history, ancestor, replacement_start):
        if self._loading:
            return
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            current = self._db.execute("SELECT hash FROM blocks ORDER BY height DESC LIMIT 1").fetchone()
            if (current[0] if current else None) != (self.tip.block_hash if self.tip else None):
                raise RuntimeError("Another writer changed the index; reopen and retry")
            self._db.execute("DELETE FROM blocks WHERE height >= ?", (replacement_start,))
            self._db.executemany(
                "INSERT INTO blocks VALUES (?, ?, ?)",
                ((block.height, block.block_hash, json.dumps(asdict(block), sort_keys=True))
                 for block, _ in history[replacement_start:]),
            )


def state_digest(view):
    """Hash the local API view using canonical JSON for prototype comparisons."""
    payload = json.dumps(view, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()
