# Notes for AI agents working on FILia-detect

This repository holds the rules (TOML), test cases and the vocabulary of FILia's inspection.
FILia is the main project. Read its documents first; they cover this repository too:
[AGENTS.md](https://github.com/mrwiora/FILia/blob/dev/AGENTS.md) (rules),
[docs/ARCHITECTURE.md](https://github.com/mrwiora/FILia/blob/dev/docs/ARCHITECTURE.md)
(sections 0 and 16: binding rules, how the rules fit in, id ranges),
[TESTING.md](https://github.com/mrwiora/FILia/blob/dev/TESTING.md) part J (every test here) and
[docs/ROADMAP.md](https://github.com/mrwiora/FILia/blob/dev/docs/ROADMAP.md) (open points).
Do not start a separate architecture, test plan or to-do list here. Here: the rule format in
[docs/FORMAT.md](docs/FORMAT.md), how to add a rule in [CONTRIBUTING.md](CONTRIBUTING.md).

## Rules you must never break

1. **Offline.** Rules are compiled into FILia. Never add anything that makes FILia fetch rules,
   lists or updates at runtime.
2. **No third-party rule text.** Do not copy YARA, Sigma or other projects' rules here.
   Third-party rule sets reach FILia only through the user-run `filia bundle prepare/install`;
   FM-080 reports their matches.
3. **"Not inspected" is at least medium.** A rule for a state where FILia could not look inside
   (unopened or encrypted archive, RAR, PDF not fully parsed, guard stop, sandbox not run) is
   never info or low. Every archive or compressed file keeps its own container warning (FM-060).
4. **Ids are permanent.** Never reuse or renumber an id. Use the next free id in the category's
   range. FM-100…119 are reserved for the sandbox (a Linux-only feature of FILia):
   FILia's code defines them (FM-100…118 in use, see the README), not the rule files here.
5. **Only the vocabulary.** A rule may use only signals, regions and types listed in
   `schema/vocabulary.toml`. A new one needs the FILia code first, an entry with `since`, and a
   raised `min_filia`.
6. **Scope:** media (photos, videos and, since FILia 0.2, audio: owner, 23 Dec 2026) plus PDF
   and their containers, and file names. No Office rules.
7. **Licence:** AGPL-3.0-or-later; outside contributions need [CLA.md](CLA.md).
8. **Licences never block testing or integrating** (owner, 23 Dec 2026; FILia AGENTS rule 11).
   Any third-party rule set, tool or data may be tested and integrated through the user's bundle,
   whatever its licence; record the licence, and list one that is a problem for a hosted or paid
   service in FILia's
   [docs/HOSTED-SERVICE-LICENCES.md](https://github.com/bevisalabs/FILia/blob/dev/docs/HOSTED-SERVICE-LICENCES.md).
   Rule 2 (no third-party rule text in this repository) stays.
9. **No Windows tools in the toolchain** (owner, 23 Dec 2026; FILia AGENTS rule 12), not even
   under Wine: test cases, samples and checks here are made and run with our own code and Linux
   tools only. A future Windows guest in FILia's sandbox is an analysis target, not a toolchain
   tool, and needs its own owner decision.

## Check

```sh
python3 tools/validate.py          # must end with 0 error(s), 0 warning(s)
```

Every rule change: test cases, a raised ruleset `version` (`YYYY.MM.N`), a CHANGELOG line.
Work on a branch, pull requests against `dev`; then update the submodule `detect/` in FILia.
Do not weaken or delete test cases to make validation pass, and never add real malware here.
