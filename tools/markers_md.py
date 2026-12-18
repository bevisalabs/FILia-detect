#!/usr/bin/env python3
"""Prints the Markdown tables of FILia's docs/PLATFORM-MARKERS.md from platforms/markers.toml.

    python3 tools/markers_md.py privacy        # section 1: privacy-relevant markers, ranked
    python3 tools/markers_md.py group meta     # section 2: the table of one group
    python3 tools/markers_md.py counts         # markers per group and per privacy class

The page in FILia is the readable side of the catalogue; regenerate its tables with this script
after changing the data, so both say the same. Python 3.11+, nothing else.

The printed tables are part of the catalogue: CC BY-SA 4.0, see platforms/LICENSE.
"""

from __future__ import annotations

import sys
import tomllib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASS_ORDER = ["identifies-sender", "identifies-recipient/downloader", "identifies-post", "device/location"]
STRENGTH_ORDER = ["direct", "resolvable", "weak"]
DETECTION = {
    "static": "yes",
    "static-combined": "yes, as a combination (a hint, not proof)",
    "needs-pixel-decoding": "no: needs pixel decoding",
    "not-offline": "no: no offline decoder",
    "unknown": "unknown",
}


def load() -> list[dict]:
    with (ROOT / "platforms" / "markers.toml").open("rb") as f:
        return tomllib.load(f)["marker"]


def text(s: str) -> str:
    return s.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def code(s: str) -> str:
    s = s.replace("|", "\\|")
    return f"`{s}`" if "`" not in s else text(s)


def seen(m: dict) -> str:
    a, b = m.get("first_seen"), m.get("last_seen")
    if a and b:
        return a if a == b else f"{a} – {b}"
    return b or (f"{a} –" if a else "not dated")


def privacy_cell(m: dict) -> str:
    cls = " + ".join(m["privacy"])
    if m.get("strength"):
        cls += f" ({m['strength']})"
    ours = " *[our classification]*" if m["privacy_by"] == "catalogue" else ""
    detail = m["privacy_detail"]
    if detail.lower().startswith(m["privacy"][0] + " "):
        detail = detail[len(m["privacy"][0]) + 1 :]
    return f"**{text(cls)}**{ours}: {text(detail)}"


def group_table(markers: list[dict], group: str) -> str:
    rows = [
        "| id | platform · media · path | location | pattern / example | meaning | privacy: what leaks | FILia can see it statically? | seen | confidence |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for m in markers:
        if m["group"] != group:
            continue
        where = f"{', '.join(m['platforms'])} · {', '.join(m['media'])} · {', '.join(m['paths'])}"
        rows.append(
            "| "
            + " | ".join(
                [
                    f"`{m['id']}`",
                    text(where),
                    text(m["location_text"]),
                    code(m["example"]),
                    text(m["meaning"]),
                    privacy_cell(m),
                    DETECTION[m["detection"]],
                    seen(m),
                    text(m["confidence_note"]),
                ]
            )
            + " |"
        )
    return "\n".join(rows)


def privacy_table(markers: list[dict]) -> str:
    out = []
    n = 0
    for cls in CLASS_ORDER:
        sel = [m for m in markers if m["privacy"][0] == cls]
        sel.sort(key=lambda m: STRENGTH_ORDER.index(m["strength"]))
        out.append(f"\n#### {cls} ({len(sel)})\n")
        out.append("| # | id | platform | strength | what leaks, and to whom it points | FILia can see it statically? | confidence | seen |")
        out.append("|---|---|---|---|---|---|---|---|")
        for m in sel:
            n += 1
            also = [c for c in m["privacy"][1:]]
            detail = text(m["privacy_detail"]) + (f" (also: {', '.join(also)})" if also else "")
            if m["privacy_by"] == "catalogue":
                detail += " *[our classification]*"
            out.append(
                f"| {n} | `{m['id']}` | {text(', '.join(m['platforms']))} | {m['strength']} | {detail} | "
                f"{DETECTION[m['detection']]} | {m['confidence']} | {seen(m)} |"
            )
    sel = [m for m in markers if m["privacy"][0] == "unknown"]
    out.append(f"\n#### unknown: payload or content not published ({len(sel)})\n")
    out.append("| id | platform | what could leak | FILia can see it statically? | confidence | seen |")
    out.append("|---|---|---|---|---|---|")
    for m in sel:
        ours = " *[our classification]*" if m["privacy_by"] == "catalogue" else ""
        out.append(
            f"| `{m['id']}` | {text(', '.join(m['platforms']))} | {text(m['privacy_detail'])}{ours} | "
            f"{DETECTION[m['detection']]} | {m['confidence']} | {seen(m)} |"
        )
    return "\n".join(out).lstrip("\n")


def counts(markers: list[dict]) -> str:
    g = Counter(m["group"] for m in markers)
    p = Counter(m["privacy"][0] for m in markers)
    s = Counter(m.get("strength", "-") for m in markers)
    c = Counter(m["confidence"] for m in markers)
    by = Counter(m["privacy_by"] for m in markers)
    lines = [f"{len(markers)} markers"]
    for name, cnt in (("group", g), ("privacy (main class)", p), ("strength", s), ("confidence", c), ("classified by", by)):
        lines.append(f"{name}: " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda x: -x[1])))
    return "\n".join(lines)


def main() -> int:
    markers = load()
    args = sys.argv[1:]
    if args[:1] == ["privacy"]:
        print(privacy_table(markers))
    elif args[:1] == ["group"] and len(args) == 2:
        print(group_table(markers, args[1]))
    elif args[:1] == ["counts"]:
        print(counts(markers))
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
