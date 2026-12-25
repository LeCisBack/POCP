# POCP · Proof of Computing Power

POCP is an experimental registry built on Bitcoin. Its public reader reconstructs the registry from **Bitcoin mainnet block 981,612**, including that block. The starting height was selected after the block was mined.

The reader follows each asset from its origin to the Bitcoin output that currently carries it. It reports both the latest state and the state at six confirmations.

- [Launch announcement](mainnet/ANNONCE.md)
- [Install and run the reader on macOS](mainnet/README.md)
- [Registry rules and transaction formats](protocol/SPECIFICATION.md)
- [How rarity scores are calculated](protocol/RARITY.md)
- [Download the English release candidate](https://github.com/LeCisBack/POCP/releases/tag/v1.0.0-rc.2)

**Wallet warning.** An ordinary Bitcoin wallet can spend an output carrying a POCP asset without recognizing it. This read-only release candidate cannot protect wallet outputs, sign transactions or broadcast them. A rarity score does not guarantee market value.

Original code is licensed under [Apache 2.0](LICENSE).
