# FILia-detect

Detection rules for [FILia](https://github.com/mrwiora/FILia)'s optional inspection add-on:
anomalies in photo and video files that can be dangerous for the programs that process them,
such as formats disguised as photos, code hidden in metadata, data appended after the image
and broken length fields; archives and the files inside them; active content in PDFs; and tricks in the names of any file, such as shell commands,
direction overrides, look-alike letters and fake extensions.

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
| [`rulesets/media/`](rulesets/media) | `filia-media`: photos, videos, PDFs and archives, 42 rules in 9 categories |
| [`rulesets/names/`](rulesets/names) | `filia-names`: file names of any file, 61 rules in 8 categories |
| [`tests/media/`](tests/media), [`tests/names/`](tests/names) | test cases: every rule must fire on its examples and text rules must stay silent on harmless text |
| [`schema/vocabulary.toml`](schema/vocabulary.toml) | the signals, regions and content types FILia produces, with the version that introduced them |
| [`AGENTS.md`](AGENTS.md) | guidance for AI agents working on the rules |
| [`docs/FORMAT.md`](docs/FORMAT.md) | rule and test case format, severity guide, loading |
| [`platforms/markers.toml`](platforms/markers.toml) | the platform and provenance marker catalogue: what Meta, TikTok, messengers, AI generators, cameras and apps write into files, privacy first (data only, no rule uses it yet); licensed **CC BY-SA 4.0** ([`platforms/LICENSE`](platforms/LICENSE)), not AGPL; readable page: FILia's [docs/PLATFORM-MARKERS.md](https://github.com/bevisalabs/FILia/blob/dev/docs/PLATFORM-MARKERS.md) |
| [`tools/validate.py`](tools/validate.py) | checks structure, ids, vocabulary, coverage and runs the cases, and checks the marker catalogue (Python 3.11+, no dependencies) |
| [`tools/markers_md.py`](tools/markers_md.py) | prints the catalogue's tables for PLATFORM-MARKERS.md |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | adding or changing a rule, versions, releasing to FILia |

## filia-media at a glance

| Category | Ids | Looks for |
|---|---|---|
| disguised | FM-001…009 | DjVu, SVG/MVG, PDF/JBIG2, programs, scripts or archives with a photo or video extension; photo formats with the wrong extension |
| appended | FM-010…019 | programs, scripts, archives or unknown data after the end of the image, video or audio |
| structure | FM-020…029 | lengths beyond the data, nesting too deep, wrong checksums, cut-off files |
| embedded | FM-030…039 | programs or archives inside metadata |
| code | FM-040…049 | shell commands, Perl/system calls, PHP, script and JSON in metadata, appended data or disguised files |
| filenames | FM-050…059 | shell characters in file names |
| containers | FM-060…069 | every archive or compressed file (opened, the files inside checked too), encrypted members, decompression bombs, paths that leave the target folder, damaged or unsupported archives, nesting too deep |
| pdf | FM-070…079 | JavaScript, launch, submit and import actions, attached files, Flash and XFA forms, keywords hidden with `#xx` escapes, automatic actions, encryption, broken structure |
| yara | FM-080…089 | a rule of a YARA rule set the user installed with `filia bundle install` matched |
| bitstream | FM-090…099 | JPEG and PNG coding tables, H.264/HEVC parameter sets and audio format headers no encoder writes, image data that does not decode, data hidden inside the coded image data (acropalypse) |
| audio | FM-140…159 | text or noise written as WAV/AIFF samples, DeepSound headers, only-LSB content, filler that is not empty, unknown chunks and frames, second streams, data between MP3/AAC/FLAC frames or Ogg pages, MP3 header bits used as a channel, chained Ogg (thresholds of FM-140/142/143 provisional) |
| sandbox | FM-100…119 | **defined in FILia's code** (`crates/filia-sandbox`, Linux only), listed here so the range stays theirs: FM-100…114 what opening a file did in the sandbox (home folder or files outside the target changed, links out, other programs, network, crashes, limits, not checked, notes, escape-only system calls, guest kernel faults, sensitive reads, behaviour harmless files never show, the phone's deviations); FM-115 an invisible watermark found (info), FM-116 statistical traces typical of steganography from an opt-in model (experimental, at most low), FM-117 hidden data in the decoded audio of a file or a video's audio stream (DeepSound payload, LSB, echo), FM-118 a tracking signal in the audio (near-ultrasonic beacons, infrasound; privacy); FM-119 free |

## filia-names at a glance

| Category | Ids | Looks for |
|---|---|---|
| shell | FN-001…019 | names bash would run as commands: `$(…)`, backticks, `;`, pipes, redirects, `$'\x..'`, `${IFS}`, reverse shells, download-and-run, dangerous commands |
| options | FN-020…029 | names read as options (`-rf`, `--checkpoint-action=exec=`, `-oProxyCommand=`) |
| unicode | FN-030…049 | direction overrides, invisible and tag characters (hidden text), mixed alphabets and look-alikes, best-fit (WorstFit) characters, control characters, Zalgo, invalid UTF-8 |
| extensions | FN-050…069 | double extensions, padding before the real extension, WinRAR's space trick, trailing dots, Explorer link types, ransom notes and ransomware extensions |
| platform | FN-070…089 | Windows device names, NTFS streams, names that turn into `.git`, backslash traversal, encoded traversal, UNC paths |
| tools | FN-090…109 | names that make ExifTool, ImageMagick, Ghostscript, Ruby/Perl `open`, ffmpeg, less or zgrep run commands; line breaks |
| injection | FN-110…129 | spreadsheet formulas, HTML, SQL, Log4Shell, template injection, format strings, instructions to AI assistants, XXE, header injection, query syntax, internal addresses |
| secrets | FN-130…139 | access keys, tokens and passwords in names |

## Architecture, tests and open points

FILia is the main project and keeps them for this repository too: how the rules fit into FILia
and the id ranges in [ARCHITECTURE.md section 16](https://github.com/mrwiora/FILia/blob/dev/docs/ARCHITECTURE.md),
all tests in [TESTING.md part J](https://github.com/mrwiora/FILia/blob/dev/TESTING.md), open
points in [ROADMAP.md](https://github.com/mrwiora/FILia/blob/dev/docs/ROADMAP.md).

## Check your changes

```sh
python3 tools/validate.py
```

The same check runs on GitHub for every push and pull request. FILia's own tests run the test
cases again with the real engine when the submodule is updated.

## License

AGPL-3.0-or-later ([LICENSE](LICENSE)): the GNU Affero General Public License, version 3 or (at your option) any later version. The project owner plans to offer FILia under other terms as well (dual licensing, for example for a hosted media-analysis service); contributions are therefore accepted only under the [contributor licence agreement](CLA.md) (draft, pending legal review).

Exception: the platform-marker catalogue in [`platforms/`](platforms) is licensed CC BY-SA 4.0 ([`platforms/LICENSE`](platforms/LICENSE); owner, 18 Dec 2026).
