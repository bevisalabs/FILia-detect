# FILia-detect – Testing

Every test the rules need, with commands and expected results. Part A runs on every push.
Parts B and C need FILia and real samples and have **not** been run yet; run them on the
analysis machine together with [FILia's TESTING.md](https://github.com/mrwiora/FILia/blob/dev/TESTING.md).

Setup: Python 3.11 or newer (no packages), and FILia built next to this checkout:

```sh
git clone https://github.com/mrwiora/FILia-detect.git
git clone --recurse-submodules -b dev https://github.com/mrwiora/FILia.git
(cd FILia && cargo build --release -p filia-cli)
F=$PWD/FILia/target/release/filia
```

## A. Rule files (CI)

| # | Command | Expected |
|---|---|---|
| A1 | `python3 tools/validate.py` | `2 ruleset(s), N rules, M/M test cases passed, 0 error(s), 0 warning(s)` (106 rules and 332 cases at the time of writing; the counts only grow) |
| A2 | `$F rules test .` (from this checkout) | every case passes with FILia's real engine, same count as A1 |
| A3 | `$F rules list --set inspect.rules='["'$PWD'"]'` | the checkout's versions replace the bundled rulesets of the same name |
| A4 | In FILia: `git -C detect fetch && git -C detect checkout origin/main && cargo test -p filia-inspect` | passes, including the vocabulary comparison (every signal FILia emits is in `schema/vocabulary.toml`, and the reverse) |
| A5 | Id hygiene: `grep -rhoE '^id = "F[MN]-[0-9]{3}"' rulesets \| sort \| uniq -d` | no output (no duplicate ids); every id inside its category's range (A1 checks it too) |

## B. End to end on real files (not run yet)

The test cases check that a rule fires on its signal. These check that FILia produces the signal
from a real file, so that the rule fires on the file.

| # | Command | Expected |
|---|---|---|
| B1 | One real sample per rule: `$F inspect /srv/filia-samples/per-rule --set inspect.rules='["'$PWD'"]' --set inspect.open_archives=true --json > b1.jsonl` (samples named `<rule-id>-*.ext`) | every sample produces its rule id. Record the rules without a sample |
| B2 | Evasion set (padding past 64 MiB, other zlib windows and filters, `#xx` and split keywords, encrypted and damaged variants, wrong extensions, the payload inside a zip inside a tar) | every file still has a finding of at least medium (the attack rule, or a "not inspected" rule). A file with no finding or only info is a bug: record it |
| B3 | Clean files: 10,000 or more real camera, phone and editor photos and videos, real PDFs and archives (see filia-detect-train TESTING.md for the corpus) | false alarms at medium or more ≤ 10 per 100,000 files; list every rule that fired with the files |
| B4 | Bitstream rules FM-090…092 on clean files from real cameras and phones (not only Pillow, ImageMagick, ffmpeg output) | no hits; any hit is a false alarm to record with the camera model |
| B5 | Sandbox rules FM-100…119 (with FILia's sandbox, TESTING.md part C there) | each rule fires on the hostile sample of its signal; ids and severities in the result match this repository |

## C. Release into FILia

| # | Command | Expected |
|---|---|---|
| C1 | `version` raised in `ruleset.toml` and a CHANGELOG line for each change | A1 passes |
| C2 | In FILia: update the submodule, `cargo test -p filia-inspect`, `$F rules test detect/` | pass; FILia's PR names the new ruleset version |

Write results into the report of FILia's TESTING.md (section I), rows "FILia-detect A/B/C".
