# POCP v1 · Public registry launch

The POCP v1 registry starts at **Bitcoin mainnet block 981,612, inclusive**. The block height determines eligibility. The starting block had already been mined when it was selected, so the reader reconstructs the registry retroactively. The registry begins empty, with no preallocation or assets carried over from test networks.

A P2WPKH origin may have received funds before launch. Its initialization transaction must be included at or after block 981,612 and meet the POCP v1 rules, including a minimum rarity score of **40.00 bits**. Operations require six confirmations. At block 981,617, operations in the starting block first reach that threshold.

Bitcoin network fees are real. Rarity does not set a market price. An ordinary Bitcoin wallet may spend an output without recognizing the POCP asset it carries. The public reader verifies registry state but cannot protect outputs in other wallets.

See the [protocol specification](../protocol/SPECIFICATION.md) and [rarity rules](../protocol/RARITY.md). To compare registries, first check that both readers are on the same branch at the same height, then compare their state digests.
