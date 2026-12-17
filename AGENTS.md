# Notes for AI agents working on FILia-detect

This repository holds rules (TOML), test cases and the vocabulary of FILia's inspection. Read
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (rules and decisions), [docs/FORMAT.md](docs/FORMAT.md)
(rule format, severity guide), [CONTRIBUTING.md](CONTRIBUTING.md) (how to add a rule) and
[TESTING.md](TESTING.md) (all tests). FILia has its own
[AGENTS.md](https://github.com/mrwiora/FILia/blob/dev/AGENTS.md).

## Rules you must never break

1. **Offline.** Rules are compiled into FILia. Never add anything that makes FILia fetch rules,
   lists or updates at runtime.
2. **No third-party rule text.** Do not copy YARA, Sigma or other projects' rules into this
   repository. Third-party rule sets reach FILia only through the user-run
   `filia models bundle/install`; FM-080 reports their matches.
3. **"Not inspected" is at least medium.** A rule for a state where FILia could not look inside
   (unopened or encrypted archive, RAR, PDF not fully parsed, guard stop, sandbox not run) must
   never be info or low. Every archive or compressed file keeps its own container warning
   (FM-060).
4. **Ids are permanent.** Never reuse or renumber an id; findings in old result files point to it.
   Use the next free id in the category's range. FM-100…119 are reserved for the sandbox.
5. **Only the vocabulary.** A rule may use only signals, regions and types listed in
   `schema/vocabulary.toml`. A new one needs the FILia code first, an entry with `since`, and a
   raised `min_filia`.
6. **Scope:** media plus PDF and their containers, and file names. No Office rules; audio waits.

## Build and test

```sh
python3 tools/validate.py          # must end with 0 error(s), 0 warning(s)
```

With FILia built next to this checkout: `filia rules test .` (same cases, real engine). The
end-to-end tests with real samples are in TESTING.md part B.

## How to work

- Every rule change: test cases (one that fires; for text rules, harmless real text that must
  not), raised ruleset `version` (`YYYY.MM.N`), a CHANGELOG line.
- Work on a branch and open a pull request against `main`. Never force-push `main`.
- After merging here, FILia's submodule `detect/` must be updated in a FILia PR.

## What not to do

- Do not weaken a test case or delete one to make validation pass.
- Do not add samples of real malware to this repository; test cases are short strings and
  signal lists. Real samples stay outside, in password-protected archives.
- Do not raise a severity to high for something normal files have (it causes false alarms), and
  do not lower a "not inspected" rule below medium.
