"""Local POCP prototype over decoded blocks and local operations."""

from dataclasses import dataclass, field

from protocol.initialization_reference import meets_initialization_rarity

CONFIRMATIONS = 6
Outpoint = tuple[str, int]


class UnsupportedTransaction(ValueError):
    """A transaction depends on a consensus rule outside the prototype."""


@dataclass(frozen=True)
class Input:
    outpoint: Outpoint
    prev_script: str = ""


@dataclass(frozen=True)
class Transaction:
    txid: str
    inputs: tuple[Input, ...] = ()
    outputs: tuple[str, ...] = ()
    operation: str | None = None


@dataclass(frozen=True)
class Block:
    block_hash: str
    parent: str | None
    height: int
    transactions: tuple[Transaction, ...] = ()


@dataclass(frozen=True)
class Asset:
    origin: str
    score: int


@dataclass
class State:
    origins: set[str] = field(default_factory=set)
    carriers: dict[Outpoint, Asset] = field(default_factory=dict)
    destroyed: dict[str, tuple[str, str]] = field(default_factory=dict)

    scores: dict[str, int] = field(default_factory=dict)

    def copy(self):
        return State(self.origins.copy(), self.carriers.copy(), self.destroyed.copy(), self.scores.copy())


def transition(state: State, tx: Transaction, score_origin):
    """Apply one transaction to a block-local state."""
    carriers = [(entry.outpoint, state.carriers[entry.outpoint])
                for entry in tx.inputs if entry.outpoint in state.carriers]
    if (carriers or tx.operation == "create") and any(
            kind not in {"destination", "data", "oversize"} for kind in tx.outputs):
        raise UnsupportedTransaction("Missing script classification, rebuild index from Core")
    if (tx.operation == "create" and not carriers and len(tx.inputs) == 1
            and tx.outputs == ("destination", "data")):
        origin = tx.inputs[0].prev_script
        if len(origin) != 44 or not origin.startswith("0014"):
            return
        try:
            bytes.fromhex(origin)
        except ValueError:
            return
        if origin not in state.origins:
            score = score_origin(origin)
            if meets_initialization_rarity(score):
                state.origins.add(origin)
                state.scores[origin] = score
                state.carriers[tx.txid, 0] = Asset(origin, score)
        return

    burn = (tx.operation == "burn" and len(tx.inputs) == 1
            and tx.outputs in (("data",), ("destination", "data")))
    destinations = iter(i for i, kind in enumerate(tx.outputs) if kind == "destination")
    for outpoint, asset in carriers:
        del state.carriers[outpoint]
        vout = None if burn else next(destinations, None)
        if vout is None:
            state.destroyed[asset.origin] = (tx.txid, "burn" if burn else "excess")
        else:
            state.carriers[tx.txid, vout] = asset


class Index:
    def __init__(self, score_origin):
        self._score_origin = score_origin
        self._history: list[tuple[Block, State]] = []

    @property
    def tip(self):
        return self._history[-1][0] if self._history else None

    def view(self, *, confirmed=True):
        depth = CONFIRMATIONS if confirmed else 1
        return self._history[-depth][1].copy() if len(self._history) >= depth else State()

    def rebase(self, ancestor: str | None, blocks):
        """Replace a branch atomically, preserving prior state if decoding fails."""
        history = []
        if ancestor is not None:
            for index, (block, _) in enumerate(self._history):
                if block.block_hash == ancestor:
                    history = self._history[:index + 1]
                    break
            else:
                raise ValueError("Unknown common ancestor")
        replacement_start = len(history)
        last, state = history[-1] if history else (None, State())
        for block in blocks:
            if (block.parent != (last.block_hash if last else None)
                    or block.height != (last.height + 1 if last else 0)):
                raise ValueError("Discontinuous block history")
            state = state.copy()
            for tx in block.transactions:
                transition(state, tx, self._score_origin)
            history.append((block, state))
            last = block
        self._commit(history, ancestor, replacement_start)
        self._history = history

    def _commit(self, history, ancestor, replacement_start):
        pass

    def provisional_destruction_scores(self):
        """Look up scores missing from the confirmed history for the explorer."""
        provisional = self.view(confirmed=False)
        confirmed = self.view()
        return {origin: self._score_origin(origin)
                for origin in provisional.destroyed.keys() - confirmed.origins}

    def confirmed_history(self):
        """Replay per-transaction lifecycle events for the confirmed prefix."""
        state = State()
        events = []
        stop = max(0, len(self._history) - CONFIRMATIONS + 1)
        for block, _ in self._history[:stop]:
            for tx in block.transactions:
                consumed = {state.carriers[entry.outpoint].origin: entry.outpoint
                            for entry in tx.inputs if entry.outpoint in state.carriers}
                if not consumed and tx.operation != "create":
                    continue
                transition(state, tx, self._score_origin)
                for vout in range(len(tx.outputs)):
                    asset = state.carriers.get((tx.txid, vout))
                    if asset:
                        events.append({
                            "kind": "transfer" if asset.origin in consumed else "create",
                            "origin": asset.origin, "txid": tx.txid, "vout": vout,
                            "height": block.height, "score": asset.score,
                        })
                for origin in consumed:
                    destruction = state.destroyed.get(origin)
                    if destruction and destruction[0] == tx.txid:
                        events.append({"kind": destruction[1], "origin": origin,
                                       "txid": tx.txid, "height": block.height})
        return events

    def at_height(self, height):
        """Read a canonical prefix without changing the persistent index."""
        if not 0 <= height < len(self._history):
            raise ValueError("Height outside the active branch")
        prefix = Index(self._score_origin)
        prefix._history = self._history[:height+1]
        return prefix

    def transaction_inputs(self, txids):
        return {tx.txid:[list(entry.outpoint) for entry in tx.inputs]
                for block,_ in self._history for tx in block.transactions if tx.txid in txids}

    def spending_transactions(self, points):
        """Only actual inputs on the active branch establish a competing spend."""
        return {entry.outpoint:(tx.txid,block.height)
                for block,_ in self._history for tx in block.transactions
                for entry in tx.inputs if entry.outpoint in points}

    def transaction_heights(self, txids):
        """Look up transactions in the active branch, including provisional blocks."""
        return {tx.txid:block.height for block,_ in self._history
                for tx in block.transactions if tx.txid in txids}

    def hashes(self):
        return {block.block_hash for block, _ in self._history}
