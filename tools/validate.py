#!/usr/bin/env python3
"""Checks the rulesets and test cases of this repository.

    python3 tools/validate.py            # from the repository root

Checks the structure (required keys, id ranges, unique ids, versions), that
every signal, region and type is in schema/vocabulary.toml and known to the
FILia version the ruleset requires, that every rule has test cases, and runs
the cases. Python's `re` (on text, as FILia's byte expressions match UTF-8
text) stands in for Rust's `regex` here, so the run is a close approximation; FILia's own tests (and `filia rules --test`) run the same
cases with the real engine.

Needs Python 3.11 or newer, nothing else.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEVERITIES = {"info", "low", "medium", "high"}
DEFAULT_REGIONS = ["metadata", "trailing", "content"]
RULE_KEYS = {"id", "severity", "title", "description", "references", "signals", "text", "regions", "types"}
META_KEYS = {"name", "version", "description", "id_prefix", "min_filia"}
CATEGORY_KEYS = {"id", "title", "ids", "description"}
CASE_KEYS = {"rule", "fires", "signals", "text", "region", "type", "note"}

errors: list[str] = []
warnings: list[str] = []


def err(where: str, msg: str) -> None:
    errors.append(f"{where}: {msg}")


def ver(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.match(r"^(\d+)\.(\d+)\.(\d+)", v).groups())


def load(path: Path) -> dict:
    try:
        with path.open("rb") as f:
            return tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as e:
        err(str(path.relative_to(ROOT)), str(e))
        return {}


def vocabulary() -> dict[str, dict[str, str]]:
    v = load(ROOT / "schema" / "vocabulary.toml")
    out: dict[str, dict[str, str]] = {}
    for kind in ("signal", "region", "type"):
        out[kind] = {}
        for e in v.get(kind, []):
            if e["id"] in out[kind]:
                err("schema/vocabulary.toml", f"{kind} {e['id']} is listed twice")
            out[kind][e["id"]] = e["since"]
    return out


def compile_text(where: str, pattern: str):
    try:
        return re.compile(pattern)
    except re.error as e:
        warnings.append(f"{where}: Python cannot compile the expression ({e}); only FILia's tests check it")
        return None


def check_ruleset(d: Path, vocab, all_ids: dict[str, str]) -> dict | None:
    rel = d.relative_to(ROOT)
    meta_file = d / "ruleset.toml"
    if not meta_file.is_file():
        err(str(rel), "a ruleset folder needs ruleset.toml")
        return None
    m = load(meta_file).get("ruleset", {})
    where = f"{rel}/ruleset.toml"
    for k in META_KEYS - m.keys():
        err(where, f"[ruleset] needs `{k}`")
    for k in m.keys() - META_KEYS:
        err(where, f"unknown key `{k}`")
    if not re.fullmatch(r"\d{4}\.\d{2}\.\d+", m.get("version", "")):
        err(where, "version must look like YYYY.MM.N")
    if not re.fullmatch(r"\d+\.\d+\.\d+", m.get("min_filia", "")):
        err(where, "min_filia must look like 0.1.2")
        return None
    prefix, min_filia = m.get("id_prefix", ""), ver(m["min_filia"])

    def known(kind: str, name: str, where: str) -> bool:
        since = vocab[kind].get(name)
        if since is None:
            err(where, f"unknown {kind} `{name}` (see schema/vocabulary.toml)")
            return False
        if ver(since) > min_filia:
            err(where, f"{kind} `{name}` needs FILia {since}, but min_filia is {m['min_filia']}")
        return True

    rules: dict[str, dict] = {}
    for f in sorted(d.glob("*.toml")):
        if f.name == "ruleset.toml":
            continue
        where = str(f.relative_to(ROOT))
        doc = load(f)
        for k in doc.keys() - {"category", "rule"}:
            err(where, f"unknown table `{k}` (rule files hold [category] and [[rule]])")
        cat = doc.get("category")
        lo = hi = None
        if cat is None:
            err(where, "needs a [category] table")
        else:
            for k in CATEGORY_KEYS - {"description"} - cat.keys():
                err(where, f"[category] needs `{k}`")
            for k in cat.keys() - CATEGORY_KEYS:
                err(where, f"[category] has unknown key `{k}`")
            if cat.get("id") != f.stem:
                err(where, f"[category] id must be the file name `{f.stem}`")
            r = re.fullmatch(rf"{prefix}-(\d+)\.\.{prefix}-(\d+)", cat.get("ids", ""))
            if not r:
                err(where, f"[category] ids must look like {prefix}-010..{prefix}-019")
            else:
                lo, hi = int(r[1]), int(r[2])
        for rule in doc.get("rule", []):
            rid = rule.get("id", "?")
            w = f"{where} {rid}"
            for k in {"id", "severity", "title", "description"} - rule.keys():
                err(w, f"needs `{k}`")
            for k in rule.keys() - RULE_KEYS:
                err(w, f"unknown key `{k}`")
            r = re.fullmatch(rf"{prefix}-(\d{{3}})", rid)
            if not r:
                err(w, f"id must look like {prefix}-001")
            elif lo is not None and not lo <= int(r[1]) <= hi:
                err(w, f"id is outside the category range {cat['ids']}")
            if rid in all_ids:
                err(w, f"id is already used in {all_ids[rid]}")
            all_ids[rid] = where
            if rule.get("severity") not in SEVERITIES:
                err(w, "severity must be info, low, medium or high")
            if not rule.get("signals") and "text" not in rule:
                err(w, "needs `signals` or `text`")
            for s in rule.get("signals", []):
                if s.endswith("*"):
                    if not any(x.startswith(s[:-1]) for x in vocab["signal"]):
                        err(w, f"signal pattern `{s}` matches no known signal")
                else:
                    known("signal", s, w)
            for x in rule.get("regions", []):
                known("region", x, w)
            for x in rule.get("types", []):
                known("type", x, w)
            rule["_re"] = compile_text(w, rule["text"]) if "text" in rule else None
            rules[rid] = rule
    if not rules:
        err(str(rel), "the ruleset has no rules")
    return {"name": m.get("name"), "dir": d.name, "rules": rules}


def fires(rule: dict, case: dict) -> bool | None:
    """The rule's verdict on a case, like FILia's evaluation; None: cannot run."""
    if rule.get("types") and case.get("type") not in rule["types"]:
        return False
    signals = case.get("signals", [])
    if rule.get("signals"):
        if not any(
            (s.startswith(p[:-1]) if p.endswith("*") else s == p) for p in rule["signals"] for s in signals
        ):
            return False
    if "text" in rule:
        if rule["_re"] is None:
            return None
        if "text" not in case:
            return False
        region = case.get("region", "metadata")
        if region not in rule.get("regions", DEFAULT_REGIONS):
            return False
        return rule["_re"].search(case["text"]) is not None
    return True


def check_cases(rs: dict, vocab) -> tuple[int, int]:
    d = ROOT / "tests" / rs["dir"]
    if not d.is_dir():
        err(f"tests/{rs['dir']}", f"missing: every ruleset needs test cases (ruleset {rs['name']})")
        return 0, 0
    positive: set[str] = set()
    negative: set[str] = set()
    run = passed = 0
    for f in sorted(d.glob("*.toml")):
        where = str(f.relative_to(ROOT))
        doc = load(f)
        if doc.get("ruleset") != rs["name"]:
            err(where, f"`ruleset = \"{rs['name']}\"` is missing or wrong")
        for i, c in enumerate(doc.get("case", []), 1):
            w = f"{where} case {i} ({c.get('rule', '?')})"
            for k in c.keys() - CASE_KEYS:
                err(w, f"unknown key `{k}`")
            rule = rs["rules"].get(c.get("rule"))
            if rule is None:
                err(w, "names no rule of this ruleset")
                continue
            if not isinstance(c.get("fires"), bool):
                err(w, "needs `fires = true` or `fires = false`")
                continue
            for s in c.get("signals", []):
                if s not in vocab["signal"]:
                    err(w, f"unknown signal `{s}`")
            if "region" in c and c["region"] not in vocab["region"]:
                err(w, f"unknown region `{c['region']}`")
            (positive if c["fires"] else negative).add(c["rule"])
            got = fires(rule, c)
            if got is None:
                continue
            run += 1
            if got == c["fires"]:
                passed += 1
            else:
                err(w, f"expected the rule to {'fire' if c['fires'] else 'stay silent'}, it did {'not ' if c['fires'] else ''}fire")
    for rid, rule in rs["rules"].items():
        if rid not in positive:
            err(rid, "has no test case with `fires = true`")
        if "text" in rule and rid not in negative:
            err(rid, "is a text rule without a `fires = false` case (harmless text that must not match)")
    return run, passed


def main() -> int:
    vocab = vocabulary()
    all_ids: dict[str, str] = {}
    names: set[str] = set()
    total_rules = total_run = total_passed = 0
    dirs = sorted(p for p in (ROOT / "rulesets").iterdir() if p.is_dir())
    for d in dirs:
        rs = check_ruleset(d, vocab, all_ids)
        if rs is None:
            continue
        if rs["name"] in names:
            err(str(d.relative_to(ROOT)), f"ruleset name {rs['name']} is used twice")
        names.add(rs["name"])
        run, passed = check_cases(rs, vocab)
        total_rules += len(rs["rules"])
        total_run += run
        total_passed += passed
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(
        f"{len(dirs)} ruleset(s), {total_rules} rules, {total_passed}/{total_run} test cases passed, "
        f"{len(errors)} error(s), {len(warnings)} warning(s)"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
