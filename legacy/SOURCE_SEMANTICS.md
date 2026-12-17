# Source semantics and reproduction boundary

This portable implementation was checked against the following code-only
sources. The hashes identify the exact local snapshots used during development;
the public release does not depend on their filesystem locations.

| Source | SHA-256 |
|---|---|
| sensitivity `README.md` | `ff8c9f434a2f464722c9d779a54a15f0a5eae98b6d58f0143138052eb93873bc` |
| sensitivity `run.py` | `760c0e14d21279badf9930a65f008a5d0ad8f2cb014c4c493582346145636ae7` |
| sensitivity `analysis.py` | `8524bdce334ea05f81c8ad0406edc12de3ae852c3d7cdbebfa71e4dcc1f129c7` |
| SQ1 figure estimator | `59ea64e2c6dd4eadba493adca4b0f7c2ce64003cfb07edbcdbd5f8ff0d1fb380` |
| SQ2 score-error figure estimator | `3135d51932f6815ad0e4eae1abb02ffc69c0f548cdd57456a66f184695b01815` |
| SQ2 change figure estimator | `ee7a80e6499c046d9b0f71e1eb38ce5c324c0b92ad8eeccd9c1a825f9e95850b` |
| SQ3 figure estimator | `2cd8da1e0148100ffdd554b0774b89e6a23c8afd1d54aa57ec888832bd8c7263` |
| consolidated result calculator | `71582327338657ea816c5d441c0e2b1403d18095486a503a7d181c9d19dfe6e0` |

The implementation preserves these central operations: a common item mask
across all three waves, per-repetition errors before averaging repetitions,
adjacent-wave paired changes, fixed-band direction categories, a zero-change
Human baseline, and within-model History-minus-Current comparisons. Error
reduction is `Current error - History error`; direction gain is `History
agreement - Current agreement`.

This is an estimator implementation, not a data release. It requires authorized
local scored arrays. Exact published confidence intervals additionally require
the matching stratified whole-person bootstrap count matrix. It does not
reconstruct prompts, model outputs, respondent records, strata, or the legacy
S8 table, and no claim of byte-for-byte S8 replication is made.
