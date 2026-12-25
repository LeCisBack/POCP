# POCP v1 · Bitcoin mainnet reader

This release candidate starts at **block 981,612 inclusive**. When Bitcoin reaches block 981,617, the confirmed view first includes block 981,612. The registry starts empty. It never imports assets from Signet or regtest. The reader does not load a wallet, conduct sales, sign transactions or broadcast them.

## Install on macOS

Use Python 3.11 and the standard library. From the extracted project root, install verified Bitcoin Core 30.2 binaries under `.local/core/30.2/bitcoin-30.2/bin/`. Keep wallets and keys outside the project.

The reader uses a dedicated private Bitcoin data directory at `.local/core-mainnet-982000/`. The numeric suffix is a historical directory name. The active starting height is **981,612**. Do not import an old registry into this directory.

### Verify the files and run the tests

```sh
shasum -a 256 -c SHA256SUMS
python3 -B -m unittest mainnet.checks tests.test_rarity_reference tests.test_initialization_reference
```

### Start Bitcoin Core

Run `start` only if the dedicated node is stopped. For a running node, use `status` alone.

```sh
./POCP\ Mainnet.command start
./POCP\ Mainnet.command status
```

The launcher starts Bitcoin Core on mainnet with wallet support and inbound peer connections disabled. The RPC interface listens locally on port 39832. Pruning targets 32,768 MiB of block files. The unspent output database, indexes and logs require additional space.

Initial synchronization downloads the chain history. The header count may remain zero during header presynchronization. Wait until `synced` is `true`.

## Read the registry

Use `--index` for a single pass or `--watch` to refresh every 30 seconds.

```sh
./POCP\ Mainnet.command --index
./POCP\ Mainnet.command --watch
```

An error stops the command. Treat the last result as potentially stale. Check the height and block hash before comparing results.

- `current` is null before the starting height H.
- `confirmed` is null until H + 5.
- If `still_current` is false, the confirmed output no longer carries that asset at the current tip.

The reader does not track pending mempool spends. Never rely on this reader alone to authorize a spend.

## Reorganizations and recovery

SQLite stores the local branch and changed states. After a reorganization the reader rolls back to the common ancestor. If Core has pruned required blocks, use a full node or synchronize a separate data directory with sufficient retention. Keep the original starting height.

For canonical comparisons, use the scope label `main`, the Bitcoin genesis hash and the v3 rarity rule.

## Stop the node

After stopping the reader, run this command from the project root.

```sh
.local/core/30.2/bitcoin-30.2/bin/bitcoin-cli -datadir="$PWD/.local/core-mainnet-982000" -conf=pocp.conf stop
```

## Scope and licensing

Boundary tests use simulated blocks with the actual scoring rules. They cannot predict future block contents. The original code uses the [Apache 2.0 license](LICENSE-2.0.txt). Bitcoin Core is distributed separately. The scoring table contains patterns derived from the English BIP39 list. The package excludes keys, test address inventories, local Bitcoin data and Bitcoin Core binaries.
