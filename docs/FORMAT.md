# Rule format

FILia's inspection add-on (`filia scan --inspect`, `filia inspect`) reports anomalies in files.
*What* counts as an anomaly is defined here, in rule files; FILia's code only gathers the facts
the rules look at.

## How FILia checks a file

1. **Scope:** the **name** of every file (since FILia 0.1.3); the **content** by default of
   files with a photo or video extension (`jpg`, `heic`, `png`, `mp4`, `mov`, `mkv`, …) and,
   since 0.1.5, of PDFs and archives (`pdf`, `zip`, `7z`, `tar`, `gz`, `tgz`, `bz2`, `xz`, `zst`,
   `rar`, …), and since 0.2.0 of audio files (`wav`, `aiff`, `mp3`, `aac`, `m4a`, `flac`, `ogg`,
   `opus`, …); `filia inspect --all-files` checks the content of every file.
2. **Built-in format checks** identify the real type from the content, then follow the file's
   structure through its whole length without decoding pixels (no size limit since 0.1.5; a
   time limit per file, `limit` signal when it is reached). Archives, compressed files, PDF
   attachments and data appended after an image are opened, and **every file inside is checked
   like a file on disk**: its rules fire on it, and FILia shows the way in (`in a.tar › b.jpg: …`).
   The checks produce:
   - **signals**: facts such as "the content is DjVu, the name says .jpg" or "data after the
     end of the image", each with a detail text and a byte offset;
   - **regions**: text-bearing parts of the file (metadata, appended data, …).
3. **Rules** turn signals and text matches into **findings** with a severity.

FILia never runs exiftool, ImageMagick, ffmpeg or other programs on the files and never
changes them. The signals, regions and types it produces are listed in
[`schema/vocabulary.toml`](../schema/vocabulary.toml).

## Layout of a ruleset

A ruleset is a folder under `rulesets/`:

```
rulesets/media/
  ruleset.toml      # name, version, id prefix, oldest FILia that can load it
  disguised.toml    # one file per category: [category] + [[rule]]...
  appended.toml
  ...
tests/media/
  disguised.toml    # test cases for the rules of that category
  ...
```

### `ruleset.toml`

```toml
[ruleset]
name = "filia-media"          # unique; findings show it as name@version
version = "2026.12.1"         # YYYY.MM.N, raise it with every change
description = "What this set is for"
id_prefix = "FM"              # every rule id is <prefix>-<3 digits>
min_filia = "0.1.2"           # oldest FILia that knows everything the rules use
```

FILia refuses a ruleset whose `min_filia` is newer than itself, with a message that names both
versions. A ruleset loaded with `--rules` that has the **same name** as the bundled one
**replaces** it, so a newer checkout of this repository updates the rules without a new FILia.

### Category files

```toml
[category]
id = "appended"                    # the file name without .toml
title = "Appended data (polyglots)"
ids = "FM-010..FM-019"             # the id range of this category

[[rule]]
id = "FM-010"                      # unique among all loaded rules, inside the category range
severity = "high"                  # info | low | medium | high
title = "Program appended to a photo or video"
description = "Why this matters; shown under 'why?' in FILia's web page"
references = ["CVE-…", "https://…"]   # optional
signals = ["trailing:executable"]  # optional
text = '''(?i)<\?php'''             # optional regular expression
regions = ["metadata", "trailing"] # optional, where `text` is searched
types = ["jpeg", "png"]            # optional, only for these detected formats
```

A rule needs `signals`, `text`, or both:

- **`signals`**: fires if *any* listed signal is present. A trailing `*` matches a prefix
  (`"trailing:*"`).
- **`text`**: a regular expression in [Rust `regex` syntax](https://docs.rs/regex/latest/regex/#syntax),
  applied to bytes (size limit 1 MiB per compiled expression). Use `'''…'''` literal strings so
  backslashes stay as written. The first match is reported with some context.
- **both:** fires only if a signal is present *and* the text matches.
- **`regions`** (for `text`): `metadata`, `trailing`, `content`, `name`, `shell`. Default: `metadata`,
  `trailing`, `content`. Compressed image and video data is never searched: it is nearly
  random, and short patterns would match by chance in large files.
- **`types`**: the rule applies only to files whose *content* was detected as one of these.

### File name facts (FILia 0.1.3 and later)

For every file FILia reads the name like bash would and checks its Unicode. The facts are
`name:*` signals (see `schema/vocabulary.toml`) and two kinds of text region:

| Region | Location shown | Text |
|---|---|---|
| `name` | `file name` | the name as it is |
| `name` | `file name, normalised` | the name after Unicode compatibility mapping (NFKC) without invisible characters, only when that differs: what Windows' best-fit conversion and many backends work with |
| `shell` | `file name, read as shell commands` | one line per command bash would run, including commands inside `$(…)` and backticks; only when the name has any |

So `invoice;rm -rf ~;.pdf` gives the `shell` text `invoice` / `rm -rf ~` / `.pdf` and the signal
`name:shell-chain`, and a rule can look for `(?m)^rm\b` in it instead of guessing from
characters.

### Severity guide

| Severity | Use for | Examples |
|---|---|---|
| `high` | content that is dangerous for a tool processing the file, no legitimate reason | disguised DjVu, programs or scripts appended or hidden in metadata |
| `medium` | strongly unusual, worth a look; occasionally legitimate | archives appended, length fields beyond the data |
| `low` | unusual but often harmless | unexplained trailing data, broken checksums |
| `info` | context, not a problem on its own | cut-off files, JSON written by phones |

### Single-file rulesets

For a few rules of your own, one file is enough: `[ruleset]` and `[[rule]]` tables in the same
file (categories, `id_prefix` and `min_filia` optional). Load it with `--rules my-rules.toml`
or put it in a folder you pass with `--rules`.

## Test cases

Every rule needs at least one case where it must fire. Every text rule also needs a case with
harmless, realistic text where it must stay silent: those cases keep the expressions from
raising false alarms on real photo metadata.

```toml
ruleset = "filia-media"

[[case]]
rule = "FM-011"
fires = true
signals = ["trailing:script"]      # the signals the file would have
note = "GIF89a…<?php web shell"    # optional

[[case]]
rule = "FM-042"
fires = false
region = "metadata"                # default metadata
text = "<?xpacket begin=…?>"       # text found in that region
type = "jpeg"                      # optional detected type, for rules with `types`
```

A case gives the facts of one imagined file; the runner evaluates the named rule on them.

## Loading rules in FILia

```sh
filia rules                                   # the bundled rules
filia rules --rules ~/filia-detect            # a checkout of this repository
filia rules --rules ~/filia-detect --test ~/filia-detect/tests   # run the test cases
filia scan ~/Pictures --inspect --rules ~/filia-detect -o photos.filia
```

`--rules` (repeatable) takes a checkout of this repository, a ruleset folder, a folder of
single-file rulesets, or one file. On a rescan, unchanged files keep their findings only if the
same rulesets in the same versions are loaded.
