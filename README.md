# POCP · Power of Calcul Proof

POCP is an experimental registry built on Bitcoin. Its public reader reconstructs the registry from **Bitcoin mainnet block 981,612**, including that block. The starting height was selected after the block was mined.

The reader follows each asset from its origin to the Bitcoin output that currently carries it. It reports both the latest state and the state at six confirmations.

## Why Power of Calcul Proof?

The natural order would be **Proof of Calcul Power**. It captures the original goal of POCP, to provide a proof of computational power.

Then the author flipped the first and last words. **Power of Calcul Proof** asks a second question. What power does the proof itself give us?

Anyone can check the result independently without repeating the search. That is what the author finds powerful about having the proof. The rarity score describes the result. It cannot tell us exactly how many attempts, how much time or how much energy went into finding it.

## Get started

- [Launch announcement](mainnet/ANNONCE.md)
- [Install and run the reader on macOS](mainnet/README.md)
- [Registry rules and transaction formats](protocol/SPECIFICATION.md)
- [How rarity scores are calculated](protocol/RARITY.md)
- [Download the English release candidate](https://github.com/LeCisBack/POCP/releases/tag/v1.0.0-rc.3)

**Wallet warning.** An ordinary Bitcoin wallet can spend an output carrying a POCP asset without recognizing it. This read-only release candidate cannot protect wallet outputs, sign transactions or broadcast them. A rarity score does not guarantee market value.

Original code is licensed under [Apache 2.0](LICENSE).
