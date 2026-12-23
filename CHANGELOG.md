# Changelog

## Unreleased

- New: `platforms/markers.toml`, the catalogue of platform and provenance markers (149 entries:
  Meta, TikTok/YouTube/Snapchat/X/Pinterest/LinkedIn/Reddit, messengers, C2PA/CAWG/SEAL/IPTC, AI
  generators, cameras, phones and apps), each with a structured location, a pattern, a privacy class
  (sender, recipient or downloader, post, device or location) with what leaks, confidence, first and
  last evidence dates and sources. Data only: no rule and no vocabulary entry uses it yet, because
  FILia does not emit the field-level signals it needs. `tools/validate.py` checks it (keys, allowed
  values, unique ids, expressions compile without look-around and match their synthetic samples,
  dates); `tools/markers_md.py` prints the tables of FILia's docs/PLATFORM-MARKERS.md.
- The catalogue (`platforms/`) is licensed CC BY-SA 4.0 (`platforms/LICENSE`, owner 18 Dec 2026);
  the rest of the repository stays AGPL-3.0-or-later.

- Vocabulary: signal `trailing:padding`, which FILia has produced since 0.1.2 for more than 4 KiB of
  zero or 0xFF bytes after an image or video, but which was missing from the list. No rule uses
  it; it is listed so `filia features` has a fixed set of columns.

## filia-media 2026.12.4

- New category `audio` (FM-140…159), needs FILia 0.2.0 with the static audio checks (owner
  decisions of 23 Dec 2026: audio is checked by default; the raw bytes of WAV/AIFF samples may be
  counted on the host). FM-140 (high): Base64 text in place of WAV/AIFF samples. FM-141 (medium):
  DeepSound header. FM-142 (low): noise-like sample data. FM-143 (medium): only the lowest bit
  carries content. FM-144 (medium) and FM-153 (low): filler that is not empty. FM-145 (low):
  unknown chunks, blocks or frames. FM-146 (medium): second stream or data chunk. FM-147
  (medium): data between audio frames or Ogg pages. FM-148 (medium): MP3 header bits used as a
  channel. FM-154 (info): chained Ogg streams. FM-149…152 are reserved for the next slice. The
  thresholds of FM-140, FM-142 and FM-143 are provisional until measured on a clean corpus.
- FM-013 also fires on `trailing:audio`; FM-090 also on `audio:bad-config`.
- Vocabulary: signals `trailing:audio`, `audio:*` (12); types `wav`, `rf64`, `aiff`, `flac`,
  `ogg`, `mp3`, `adts`, `m4a`, `amr`, `caf`, `ape`, `au`, `asf`. `min_filia` 0.2.0.

## filia-media 2026.12.3

- New category `bitstream` (FM-090…092), needs FILia 0.1.5 with the bitstream checks: FILia now
  decodes the coded data of sequential JPEGs and inflates PNG image data. FM-090 (medium): JPEG
  tables, PNG headers or H.264/HEVC parameter sets no encoder writes. FM-091 (low): image data
  that does not decode. FM-092 (medium): data hidden after the last JPEG block or inside the PNG
  image data, as in acropalypse-cropped screenshots.
- Vocabulary: signals `jpeg:bad-table`, `jpeg:bad-scan`, `jpeg:scan-extra`, `png:bad-header`,
  `png:bad-filter`, `png:idat-damaged`, `png:idat-extra`, `video:bad-parameter-set`.

## filia-media 2026.12.2

- Needs FILia 0.1.5, which identifies types with a fallback to the `file-format` signatures,
  walks every file through its whole length (no 8 MiB budget), opens archives, compressed files,
  PDF attachments and appended files and checks every file inside them, and finds active
  content in PDFs.
- New category `containers` (FM-060…066): every archive gets a low finding of its own (FILia
  opens archives only with `--open-archives`, off by default until it runs in a sandbox);
  encrypted members, decompression bombs, Zip Slip paths, damaged archives, nesting too deep,
  archive formats FILia cannot open yet (RAR).
- FM-066 (medium) covers everything that was not opened: archives while opening is off
  (`unpack:closed`), RAR, and PDFs not fully checked (`pdf:uninspected`). `unpack:opened` says
  that an archive was opened. FM-024 (a check stopped at a guard) and FM-078 (encrypted PDF)
  are medium, so `--fail-on medium` catches every incomplete check.
- New category `pdf` (FM-070…079): JavaScript, launch, submit and import actions, attached
  files, Flash and XFA forms, keywords hidden with `#xx` escapes, automatic actions,
  encryption, broken structure.
- New category `yara` (FM-080): a rule of a YARA rule set the user installed with
  `filia models` matched (FILia ships no third-party YARA rules).
- FM-003 also fires on `disguised:document` (document formats found by the fallback signatures);
  FM-005 covers all archive and compressed formats; FM-024 describes the time, temporary disk
  space and memory guards and what to do for each.
- Vocabulary: signals `disguised:document`, `container:*`, `unpack:*`, `pdf:*`; the types `zip`,
  `rar`, `7z`, `gzip`, `bzip2`, `xz`, `zstd`, `tar` (the type `archive` still matches all of
  them); the `content` region also holds PDF scripts and XFA forms, whole, in overlapping parts.

## filia-names 2026.12.1

- New ruleset for the names of any file (needs FILia 0.1.3): 61 rules in 8 categories (shell,
  options, unicode, extensions, platform, tools, injection, secrets) with 240 test cases.
- New vocabulary: twelve `name:*` signals and the `shell` region; the `name` region also holds
  the normalised name.
- `tools/validate.py` matches expressions on text instead of bytes, so `\uXXXX` escapes work as
  in FILia.

## filia-media 2026.12.1

- First version, moved from FILia (`crates/filia-inspect/rules/media.toml`) without changes to
  the rules: 24 rules in the categories disguised, appended, structure, embedded, code and
  filenames, with 51 test cases.
