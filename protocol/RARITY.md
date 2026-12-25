# POCP rarity · bip39-5plus-o0-v3

The reference document is *Rarity rules*, dated December 15, 2026. The four-page source PDF is stored separately from the regtest distribution. The [published table](regle-bip39-5plus-o0-v3.json) is reproduced byte for byte. Its SHA-256 digest is `bc0e064abc7dc01a15e9d6718dde79574a5206fec42e8be176fc51c23ec912e0`. This rule supersedes an earlier proposal to rank addresses by their longest word alone.

## Scoring algorithm

1. Start with English BIP39 words of at least five letters. Replace `o` with `0` and discard patterns containing letters outside the Bech32 alphabet. After substitution, those letters are `b` and `i`. The table contains 827 patterns. The counts for lengths 5, 6, 7 and 8 are 361, 274, 163 and 29 respectively.
2. Find all occurrences, including overlaps, in the 38 symbols following lowercase `bc1q`. Search the 32 data symbols and the six checksum symbols. Exclude the prefix, including its final `q`. A match starts at the left edge if it begins at the first symbol and ends at the right edge if it finishes at the last symbol. All other matches are interior.
3. A reading is a nonempty set of nonoverlapping matches. For each reading, construct a shape from the lengths at both edges, the multiset of interior lengths and the groups of identical words. Include repetitions between edges and interior positions. Both edges are symmetric. Word meaning, adjacency and exact interior position earn no bonus.
4. For a shape that fixes L symbols, the reference frequency is `A / 32^L`. A counts word choices and compatible placements. For a given length with N available words, k distinct word groups have `N × (N − 1) × … × (N − k + 1)` choices. Count nonoverlapping arrangements and permutations consistent with the lengths and repetition structure. For example, the same five-letter word at both edges has 361 choices. Two different words have 361 × 360 choices.
5. Select the shape with the lowest frequency, even when rounded scores tie. Compare all 8,727 shapes using the integer weight `X = A × 32^(38 − L)`. Let T be the sum of the weights of all shapes whose weight is less than or equal to the selected weight. Include every tie. The integer score in hundredths of a bit is `19000 − ceil(log₂(T^100))`. Compute `ceil(log₂(n))` as the bit length of `n − 1`. Return zero if there are no matches. For example, 3,962 represents 39.62 bits.

The ratio `T / 32^38` sums frequencies in the published model. A single address can satisfy multiple shapes, and the checksum depends on both the network and the data. The ratio therefore does not establish an exact empirical probability over valid addresses. The table defines the score. Statistical rarity, estimated search cost and market price are separate measures.

## Version 1 integration

- For scoring only, reconstruct lowercase Bech32 text from the P2WPKH program with the `bc` prefix and recompute its checksum on every network. For settlement, use the actual network. Text examples with artificial checksums do not prove a spend.
- Derive the score from the script. The marker does not declare it. JSON stores an integer in hundredths of a bit. Binary encoding uses an unsigned 32-bit big-endian integer.
- Return all readings tied for minimum weight, sorted by position and then pattern. Their order does not affect the score.

## Initialization threshold

The December 15, 2026 decision sets an inclusive minimum of **40.00 bits**. Apply `score_centi_bits >= 4000` only at initialization, after computing the v3 score. Lower scores retain their calculated values, including zero for addresses without a match.
