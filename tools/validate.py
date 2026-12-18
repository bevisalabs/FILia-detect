#!/usr/bin/env python3
"""Checks the rulesets and test cases of this repository.

    python3 tools/validate.py            # from the repository root

Checks the structure (required keys, id ranges, unique ids, versions), that
every signal, region and type is in schema/vocabulary.toml and known to the
FILia version the ruleset requires, that every rule has test cases, and runs
the cases. Also checks the platform-marker catalogue platforms/markers.toml
(required keys, allowed values, unique ids, expressions compile and match their
samples, dates parse). Python's `re` (on text, as FILia's byte expressions match UTF-8
text) stands in for Rust's `regex` here, so the run is a close approximation; FILia's own tests (and `filia rules --test`) run the same
cases with the real engine.

Needs Python 3.11 or newer, nothing else.
"""

from __future__ import annotations

import datetime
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


# --- platform-marker catalogue (platforms/markers.toml) ---------------------

MARKER_GROUPS = {"meta", "video-social", "messengers", "provenance-standards", "ai-generators", "devices-apps"}
MARKER_MEDIA = {"image", "video", "audio", "text", "pdf", "other"}
MARKER_PATHS = {"upload-download", "upload", "forward", "send-as-file", "app-camera", "upload-copy", "export", "screenshot"}
MARKER_PRIVACY = {"identifies-sender", "identifies-recipient/downloader", "identifies-post", "device/location", "none", "unknown"}
MARKER_STRENGTH = {"direct", "resolvable", "weak"}
MARKER_DETECTION = {"static", "static-combined", "needs-pixel-decoding", "not-offline", "unknown"}
MARKER_CONFIDENCE = {"verified", "secondary", "unverified"}
# what FILia would have to emit to use a marker (none of these is a signal yet)
MARKER_SIGNALS = {
    "iptc-iim", "xmp-property", "exif-tag", "icc-profile", "jpeg-segment", "jpeg-coding", "png-text", "chunk-id",
    "tiff-tag", "bmff-box", "bmff-handler", "bmff-metadata", "bmff-sample-entry", "matroska-info", "id3", "pdf",
    "c2pa", "trailer", "text-unicode", "file-name", "file-path", "dimensions", "xattr", "archive-member",
}
# location kinds and the keys each needs; every kind may also have note, container, uuid, folder, key
MARKER_LOCATIONS = {
    "iptc-iim": {"record", "dataset"}, "xmp": {"namespace", "property"}, "exif": {"ifd", "tag"}, "icc": {"field"},
    "jpeg-segment": {"segment"}, "jpeg-coding": {"field"}, "png-chunk": {"chunk"}, "riff-chunk": {"chunk"},
    "gif-extension": {"identifier"}, "tiff-tag": {"tag"}, "bmff-box": {"path"}, "bmff-handler": {"path"},
    "bmff-metadata": {"path", "key"}, "bmff-sample-entry": {"field"}, "matroska": {"element"}, "id3-frame": {"frame"},
    "pdf-object": {"key"}, "c2pa": {"field"}, "trailer": {"name"}, "file-name": set(), "xattr": {"name"},
    "archive-member": {"path"}, "dimensions": set(), "pixels": set(), "text": set(), "absence": {"what"},
    "unknown": set(),
}
LOCATION_OPTIONAL = {"kind", "note", "container", "uuid", "folder", "key"}
MATCH_KINDS = {"regex", "exact", "any_of", "hex", "present", "profile"}
MARKER_REQUIRED = {
    "id", "group", "platforms", "media", "paths", "privacy", "privacy_detail", "privacy_by", "location_text",
    "example", "meaning", "how_to_detect", "detection", "signals_needed", "confidence", "confidence_note",
    "seen_note", "checked", "sources", "location", "match",
}
MARKER_OPTIONAL = {"strength", "first_seen", "last_seen", "research_note", "samples"}
# Rust's regex crate has no look-around and no back-references
NOT_RUST = re.compile(r"\(\?<?[=!]|\\[1-9]|\(\?P=")
PARTIAL_DATE = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")


def partial_date(where: str, key: str, v) -> datetime.date | None:
    m = PARTIAL_DATE.match(v) if isinstance(v, str) else None
    if not m:
        err(where, f"`{key}` must be \"YYYY\", \"YYYY-MM\" or \"YYYY-MM-DD\"")
        return None
    try:
        return datetime.date(int(m[1]), int(m[2] or 1), int(m[3] or 1))
    except ValueError as e:
        err(where, f"`{key}` is no date ({e})")
        return None


def check_markers() -> int:
    path = ROOT / "platforms" / "markers.toml"
    if not path.is_file():
        return 0
    doc = load(path)
    rel = str(path.relative_to(ROOT))
    for k in doc.keys() - {"catalogue", "marker"}:
        err(rel, f"unknown table `{k}`")
    cat = doc.get("catalogue", {})
    for k in ("name", "licence", "attribution", "version", "updated", "page"):
        if k not in cat:
            err(rel, f"[catalogue] needs `{k}`")
    for k in cat.keys() - {"name", "licence", "attribution", "version", "updated", "page"}:
        err(rel, f"[catalogue] has unknown key `{k}`")
    if cat.get("licence") != "CC-BY-SA-4.0":
        err(rel, "[catalogue] licence must be \"CC-BY-SA-4.0\" (owner, 18 Dec 2026)")
    if not (path.parent / "LICENSE").is_file():
        err("platforms/LICENSE", "missing: the catalogue's CC BY-SA 4.0 notice")
    if not re.fullmatch(r"\d{4}\.\d{2}\.\d+", str(cat.get("version", ""))):
        err(rel, "[catalogue] version must look like YYYY.MM.N")
    if not isinstance(cat.get("updated"), datetime.date):
        err(rel, "[catalogue] updated must be a date")
    seen: set[str] = set()
    markers = doc.get("marker", [])
    for i, m in enumerate(markers, 1):
        mid = m.get("id", f"#{i}")
        w = f"{rel} {mid}"
        for k in MARKER_REQUIRED - m.keys():
            err(w, f"needs `{k}`")
        for k in m.keys() - MARKER_REQUIRED - MARKER_OPTIONAL:
            err(w, f"unknown key `{k}`")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+", str(mid)):
            err(w, "id must look like <platform>-<short-name> (lower case)")
        if mid in seen:
            err(w, "id is used twice")
        seen.add(mid)
        if m.get("group") not in MARKER_GROUPS:
            err(w, f"group must be one of {sorted(MARKER_GROUPS)}")
        for key, allowed in (("media", MARKER_MEDIA), ("paths", MARKER_PATHS), ("privacy", MARKER_PRIVACY),
                             ("signals_needed", MARKER_SIGNALS)):
            v = m.get(key, [])
            if not isinstance(v, list) or (key != "signals_needed" and not v):
                err(w, f"`{key}` must be a non-empty list")
                continue
            for x in v:
                if x not in allowed:
                    err(w, f"`{key}`: unknown value `{x}` (allowed: {', '.join(sorted(allowed))})")
            if len(set(v)) != len(v):
                err(w, f"`{key}` lists a value twice")
        if not isinstance(m.get("platforms"), list) or not m.get("platforms"):
            err(w, "`platforms` must be a non-empty list")
        else:
            for p in m["platforms"]:
                if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p):
                    err(w, f"platform `{p}` must be lower case with hyphens")
        privacy = m.get("privacy") or ["none"]
        if privacy[0] in ("none", "unknown"):
            if len(privacy) > 1:
                err(w, "privacy `none` or `unknown` cannot be combined with another class")
            if "strength" in m:
                err(w, "`strength` is only for markers that identify something")
        elif m.get("strength") not in MARKER_STRENGTH:
            err(w, f"`strength` must be one of {sorted(MARKER_STRENGTH)}")
        if m.get("privacy_by") not in ("researcher", "catalogue"):
            err(w, "`privacy_by` must be researcher or catalogue")
        for key in ("privacy_detail", "location_text", "example", "meaning", "how_to_detect", "confidence_note", "seen_note"):
            if not isinstance(m.get(key), str) or not m.get(key, "").strip():
                err(w, f"`{key}` must be a non-empty text")
        if m.get("detection") not in MARKER_DETECTION:
            err(w, f"`detection` must be one of {sorted(MARKER_DETECTION)}")
        if m.get("detection") in ("static", "static-combined") and not m.get("signals_needed"):
            err(w, "a statically detectable marker must say which signals FILia would need")
        if m.get("confidence") not in MARKER_CONFIDENCE:
            err(w, f"`confidence` must be one of {sorted(MARKER_CONFIDENCE)}")
        checked = m.get("checked")
        if not isinstance(checked, datetime.date):
            err(w, "`checked` must be a date (YYYY-MM-DD, unquoted)")
            checked = None
        first = partial_date(w, "first_seen", m["first_seen"]) if "first_seen" in m else None
        last = partial_date(w, "last_seen", m["last_seen"]) if "last_seen" in m else None
        if first and last and first > last:
            err(w, "first_seen is after last_seen")
        if last and checked and last > checked:
            err(w, "last_seen is after checked")
        if "research_note" in m and not re.fullmatch(r"[a-z0-9-]+\.md", m["research_note"]):
            err(w, "`research_note` must be a file name like meta.md")
        src = m.get("sources", [])
        if not isinstance(src, list) or any(not isinstance(x, str) or not x.strip() for x in src):
            err(w, "`sources` must be a list of texts")
        elif not src and m.get("confidence") != "unverified":
            err(w, "needs at least one source (only unverified markers may have none)")
        else:
            for x in src:
                if x.startswith("http") and not re.match(r"https?://[^\s<>\"]+(?: \(.+\))?$", x):
                    err(w, f"source `{x}` is not a clean URL (URL, optionally followed by ` (note)`)")
        loc = m.get("location", {})
        kind = loc.get("kind")
        if kind not in MARKER_LOCATIONS:
            err(w, f"location kind must be one of {sorted(MARKER_LOCATIONS)}")
        else:
            for k in MARKER_LOCATIONS[kind] - loc.keys():
                err(w, f"location kind `{kind}` needs `{k}`")
            for k in loc.keys() - MARKER_LOCATIONS[kind] - LOCATION_OPTIONAL:
                err(w, f"location kind `{kind}` has unknown key `{k}`")
            if "uuid" in loc and not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", loc["uuid"]):
                err(w, "location uuid must be lower-case 8-4-4-4-12 hex")
            if kind == "iptc-iim" and not (isinstance(loc.get("record"), int) and isinstance(loc.get("dataset"), int)):
                err(w, "IPTC record and dataset must be numbers")
            if kind == "pixels" and m.get("detection") in ("static", "static-combined"):
                err(w, "a marker in the pixels needs pixel decoding (or is not detectable offline)")
        mt = m.get("match", {})
        kinds = MATCH_KINDS & mt.keys()
        if len(kinds) != 1:
            err(w, f"[marker.match] needs exactly one of {sorted(MATCH_KINDS)}")
        for k in mt.keys() - MATCH_KINDS - {"applies_to", "note"}:
            err(w, f"[marker.match] has unknown key `{k}`")
        if "regex" in mt:
            rx = mt["regex"]
            if NOT_RUST.search(rx):
                err(w, "the expression uses look-around or back-references, which FILia's regex engine lacks")
            try:
                c = re.compile(rx)
            except re.error as e:
                err(w, f"the expression does not compile ({e})")
                c = None
            samples = m.get("samples", [])
            if not samples:
                err(w, "a regex needs `samples` (synthetic values it must match)")
            for x in samples if c else []:
                if not c.search(x):
                    err(w, f"the expression does not match its sample {x!r}")
        elif "samples" in m:
            err(w, "`samples` are only for regex matches")
        if "hex" in mt and not re.fullmatch(r"(?:[0-9A-F]{2})+", str(mt["hex"])):
            err(w, "match hex must be upper-case hex bytes")
        if "any_of" in mt and (not isinstance(mt["any_of"], list) or not mt["any_of"]):
            err(w, "match any_of must be a non-empty list")
        if "profile" in mt and mt["profile"] is not True:
            err(w, "match profile must be true")
        if "present" in mt and not isinstance(mt["present"], bool):
            err(w, "match present must be true or false")
        if kind == "file-name" and not ({"regex", "exact", "any_of"} & mt.keys()):
            err(w, "a file-name marker needs a regex, exact or any_of match")
    return len(markers)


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
    n_markers = check_markers()
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(
        f"{len(dirs)} ruleset(s), {total_rules} rules, {total_passed}/{total_run} test cases passed, {n_markers} platform markers, "
        f"{len(errors)} error(s), {len(warnings)} warning(s)"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
