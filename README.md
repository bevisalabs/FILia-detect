# FILia-detect

Detection rules for [FILia](https://github.com/mrwiora/FILia)'s optional inspection add-on:
anomalies in photo and video files that can be dangerous for the programs that process them,
such as formats disguised as photos, code hidden in metadata, data appended after the image
and broken length fields.

FILia bundles these rules at build time (this repository is FILia's submodule `detect/`).
A checkout can also be loaded directly, which replaces the bundled copy of a ruleset with
the same name:

```sh
filia scan ~/Pictures --inspect --rules ~/filia-detect -o photos.filia
```

The rules only describe anomalies. They report, they don't block or delete anything, and an
anomaly is not proof of an attack.

## Contents

| Path | What |
|---|---|
| [`rulesets/media/`](rulesets/media) | `filia-media`: photos and videos, 24 rules in 6 categories |
| [`tests/media/`](tests/media) | test cases: every rule must fire on its examples and text rules must stay silent on harmless text |
| [`schema/vocabulary.toml`](schema/vocabulary.toml) | the signals, regions and content types FILia produces, with the version that introduced them |
| [`docs/FORMAT.md`](docs/FORMAT.md) | rule and test case format, severity guide, loading |
| [`tools/validate.py`](tools/validate.py) | checks structure, ids, vocabulary, coverage and runs the cases (Python 3.11+, no dependencies) |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | adding or changing a rule, versions, releasing to FILia |

## filia-media at a glance

| Category | Ids | Looks for |
|---|---|---|
| disguised | FM-001…009 | DjVu, SVG/MVG, PDF/JBIG2, programs, scripts or archives with a photo or video extension; photo formats with the wrong extension |
| appended | FM-010…019 | programs, scripts, archives or unknown data after the end of the image or video |
| structure | FM-020…029 | lengths beyond the data, nesting too deep, wrong checksums, cut-off files |
| embedded | FM-030…039 | programs or archives inside metadata |
| code | FM-040…049 | shell commands, Perl/system calls, PHP, script and JSON in metadata, appended data or disguised files |
| filenames | FM-050…059 | shell characters in file names |

## Check your changes

```sh
python3 tools/validate.py
```

The same check runs on GitHub for every push and pull request. FILia's own tests run the test
cases again with the real engine when the submodule is updated.

## License

MIT OR Apache-2.0, like FILia.
