# FILia-detect – Architecture and key decisions

FILia-detect holds the **detection rules** of [FILia](https://github.com/mrwiora/FILia)'s
optional inspection add-on, with their test cases and the vocabulary of facts FILia produces.
It contains no code that runs at scan time: FILia embeds every ruleset folder of this repository
at build time (submodule `detect/`) and evaluates the rules with its own engine.

Rule format and severity guide: [FORMAT.md](FORMAT.md). Tests: [../TESTING.md](../TESTING.md).
Rules for AI agents: [../AGENTS.md](../AGENTS.md). FILia's own design:
[FILia docs/ARCHITECTURE.md](https://github.com/mrwiora/FILia/blob/dev/docs/ARCHITECTURE.md),
section 0.

## 1. Binding rules (shared with FILia)

| Rule | What it means here |
|---|---|
| **Offline at runtime (MUST)** | Rules are compiled into FILia; FILia never downloads rules. A newer checkout is loaded from disk with `inspect.rules = ["PATH"]` |
| **Models are optional** | The rules are the complete detector and always give the explanation. A model may add a low finding; it never replaces a rule |
| **Reuse open source** | Rules cite the public research and CVEs they come from. Third-party YARA rule sets are **not** copied here: the user installs them with `filia models bundle/install`, and one rule here (FM-080) reports their matches |
| **No size limits** | Rules never depend on a file being small. Guards in FILia (time, memory, temp disk) that stop a check produce a signal, and a rule here turns it into a finding |
| **Never skip compressed formats** | Every archive and compressed file gets its own finding (FM-060, the container warning). Every "could not look inside" state (archive not opened, RAR, encrypted member or PDF, damaged container, guard stop, sandbox not run) is a rule of **at least medium** |
| **Scope** | Media (photos, videos) plus PDF, and archives as containers of those; file names of every file. Office is out of scope; audio is deferred |

## 2. How the pieces fit

```
FILia (Rust)                                     FILia-detect (this repository)
stage 1  content type      ─┐
stage 2  structure walk     ├─ signals, regions, types ──► schema/vocabulary.toml (the contract)
         (containers opened)│                                        │
sandbox  phase 5 (optional) ┘                                        ▼
stage 3  rule engine  ◄──────────── embedded at build time ── rulesets/<set>/*.toml
         findings (id, severity, title, why, evidence)      tests/<set>/*.toml
```

* **FILia gathers facts, the rules decide.** A signal (`trailing:executable`,
  `container:zip`, `pdf:javascript`, `bitstream:…`, `sandbox:link-out`, …) is a fact with a detail
  and an offset; a region is a piece of text (metadata, appended data, script). A rule fires on
  any of its signals and/or on a regular expression in given regions, optionally limited to
  detected types.
* **The vocabulary is the contract.** Every signal, region and type a rule uses must be listed
  in `schema/vocabulary.toml` with the FILia version (`since`) that produces it. A ruleset's
  `min_filia` is at least the newest `since` it uses, so an older FILia refuses it with a clear
  message instead of silently missing findings. FILia's tests compare its own vocabulary with
  this file.
* **Ids are permanent.** `<prefix>-<3 digits>`, in the category's range. A removed id is never
  reused, because older result files still point to it.

## 3. Rulesets and id ranges

| Ruleset | Prefix | Categories (ranges) |
|---|---|---|
| `filia-media` (`rulesets/media`) | FM | disguised 001–009, appended 010–019, structure 020–029, embedded 030–039, code 040–049, filenames 050–059, containers 060–069, pdf 070–079, yara 080–089, bitstream 090–099, **sandbox 100–119 (reserved for the `filia sandbox` findings)** |
| `filia-names` (`rulesets/names`) | FN | shell 001–019, options 020–029, unicode 030–049, extensions 050–069, platform 070–089, tools 090–109, injection 110–129, secrets 130–139 |

A new source of findings gets its own range or prefix here **before** FILia emits it. FILia
must not hard-code a finding whose id is not defined here.

## 4. Key decisions

| Decision | Detail |
|---|---|
| Severities | `info`, `low`, `medium`, `high`. High is reserved for things a normal file never has and that are a known attack path. "Not inspected" is at least medium, so `--fail-on medium` never passes an unchecked file |
| Container warning | Archives and compressed files always get FM-060 for separate investigation, opened or not; the members are checked when FILia opens them (off by default until the sandbox is settled, then on) |
| PDF | Only active content and structure tricks (JavaScript, launch/submit/import actions, attachments, XFA, `#xx` escapes, automatic actions), encryption and broken structure. `/OpenAction` alone is info |
| YARA | FM-080 reports a match of a user-installed rule set; no third-party rule text lives here |
| Sandbox | The sandbox's observations (canary changed, writes or links outside the target folder, programs started, network, crash, limits, not run) become signals and rules in FM-100…119, so ids and severities stay owned here. A quiet sandbox run never lowers a static finding |
| Name rules | `filia-names` checks names of every file. Families outside media plus PDF (injection, secrets) are kept but are candidates for an optional ruleset |
| Licence | AGPL-3.0-or-later, like FILia (changed from MIT OR Apache-2.0 on 17 Dec 2026), so the owner can dual-license later and offer a hosted service. Contributions only under [CLA.md](../CLA.md). Rules are our own text; references link to sources |

## 5. Known gaps (from the review of 17 Dec 2026)

* Test cases feed a rule the signal it listens for: they validate the rule files, not detection.
  Real samples run end to end through FILia, and an evasion set, are needed (TESTING.md part B).
* Rules are flat "any of these signals"; combinations (for example `/OpenAction` plus JavaScript)
  need a combined signal from FILia or a new rule form.
* Missing signals: `/JBIG2Decode`, `/ObjStm`, `/URI`, `/AcroForm`; ZIP parser disagreements;
  total expansion over all members; container formats such as ISO, CAB, VHD.
