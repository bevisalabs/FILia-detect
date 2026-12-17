# Changelog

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
