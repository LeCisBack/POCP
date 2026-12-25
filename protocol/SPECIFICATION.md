# POCP v1 · Registry and transfers

These rules were approved on December 20, 2026, in set A, items 1–7 and 17. Test environments use a local starting height H. Bitcoin mainnet uses **H = 981,612 inclusive**.

## Origins and initialization

An origin is a 20-byte P2WPKH witness program identified within its network. Test environments sharing the same genesis block use a separate scope identifier. The registry remembers each initialized origin, even after its asset is destroyed, as long as the initialization remains on the active chain. The pair `TXID:VOUT` identifies the output that carries a live asset.

Starting at H, a valid spend may initialize an origin absent from the registry, even if the origin received funds before H. The transaction must spend exactly one P2WPKH input carrying no asset. It must have exactly two outputs, an eligible destination at VOUT 0 followed by the exact script `6a06504f43502a01`. The origin program must score at least 4,000 hundredths of a bit under the [v3 rarity rule](RARITY.md). That score is immutable.

## Transfers and destruction

An explicit burn requires a single input carrying an asset, an optional eligible return output and the exact final script `6a06504f43502101`. For both initialization and explicit burns, the marker must be the only OP_RETURN output and must come last.

In every other case, including repeated, misplaced or unknown markers, apply the ordinary transfer rule. Match asset-bearing inputs in input order to outputs in ascending VOUT order. Skip only scripts beginning with OP_RETURN or exceeding 10,000 bytes. Change outputs and unknown witness versions count. Each output receives at most one asset. Any excess assets are destroyed.

## Confirmations and reorganizations

Process transactions in block order, including descendants in the same block. Track the current state separately from the chain prefix with six confirmations. A wallet must exclude confirmed outputs already spent in the current view. On a branch change, resume from the common ancestor, even if the chain falls below H.

## Comparing indexers

Compare states only when the network, scope, height and block hash agree. Canonical v1 encoding sorts witness programs by byte value and uses RPC hexadecimal order for hashes. Each origin is paired with its score and either its current location or its destruction record. Compare the SHA-256 digests of the encoded streams.

The development suite includes `tests/canonical_vectors.py` and `tests/rust_rarity.py`. The public reader package includes its own [registry tests](../mainnet/checks.py).
