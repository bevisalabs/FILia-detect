# Contributing rules

## Licence and contributor agreement

This repository is licensed under AGPL-3.0-or-later ([LICENSE](LICENSE)). The owner plans to
also license it under other terms (dual licensing). Every contributor other than the owner must
agree to the [Individual Contributor License Agreement](CLA.md) first (one line in the first pull
request, see the end of CLA.md). The agreement is a draft that still needs legal review; until
then, outside contributions are not merged.

## Adding a rule

1. **Pick the category** in `rulesets/<set>/`. The id is the next free number in the category's
   range (`ids` in its `[category]` table). Never reuse the id of a removed rule: findings in
   older result files still point to it.
2. **Write the rule.** Use only signals, regions and types from
   [`schema/vocabulary.toml`](schema/vocabulary.toml). Choose the severity with the guide in
   [docs/FORMAT.md](docs/FORMAT.md#severity-guide). The `description` is what users read when
   they ask "why?", so say what the anomaly is, why it matters, and name the known attack
   (CVE, advisory) in `references`.
3. **Add test cases** in `tests/<set>/<category>.toml`: at least one where the rule fires. For a
   text rule, add harmless text from real cameras, phones or editors that must not match.
4. **Raise the ruleset `version`** in `ruleset.toml` (`YYYY.MM.N`).
5. **Run `python3 tools/validate.py`** until it reports no errors.
6. Add a line to [CHANGELOG.md](CHANGELOG.md).

## Rules that need something new from FILia

If a rule needs a signal, region or type FILia doesn't produce yet, the check has to be built
in FILia first. Then add the entry to `schema/vocabulary.toml` with `since` set to the FILia
version that produces it, and raise `min_filia` of the ruleset to at least that version. Older
FILia versions then refuse the ruleset with a clear message instead of silently missing it.

## A new ruleset

Create `rulesets/<name>/ruleset.toml` with a new `name` and `id_prefix` (e.g. `filia-documents`,
`FD`), category files and `tests/<name>/`. FILia bundles every ruleset folder of this
repository.

## Getting rules into FILia

FILia bundles this repository as the submodule `detect/`. After a change is merged here, update
the submodule in FILia:

```sh
cd FILia
git -C detect pull origin main
cargo test -p filia-inspect      # runs every test case with the real engine
git add detect && git commit -m "Rules: filia-media 2026.12.2"
```

Until then, users can load a checkout directly with `--rules`.
