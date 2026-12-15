#!/usr/bin/env python3
"""Build a self-contained Workforce case from the shared warehouse snapshot."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
SLOT = "<!-- WAVE_DATA -->"
ORDER = re.compile(r"[A-Za-z0-9._-]{1,32}\Z")
OPERATOR = re.compile(r"OP-[0-9]{3}\Z")


def whole(value, field):
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a nonnegative integer")
    return value


def balanced(allocations):
    """Split indivisible units over the wave's existing operators, conserving units."""
    if not allocations:
        return {}
    total = sum(allocations.values())
    floor, remainder = divmod(total, len(allocations))
    # Prefer those with larger published loads for any unavoidable extra unit.
    ranked = sorted(allocations, key=lambda a: (-allocations[a], a))
    return {a: floor + int(i < remainder) for i, a in enumerate(ranked)}


def model(data, examples=None):
    summary = data["summary"]
    rows = []
    peaks = []
    operators = Counter()
    seen = set()
    for w in data["waves"]:
        key = w["id"]
        if not isinstance(key, str) or not ORDER.fullmatch(key) or key in seen:
            raise ValueError(f"Bad or duplicate wave ID: {key!r}")
        seen.add(key)
        ordered, planned, mapped = [whole(w[x], x) for x in ("ordered", "planned", "mapped")]
        if mapped > planned:
            raise ValueError(f"Mapped exceeds planned: {key}")
        raw = w["allocations"]
        alloc = {k: whole(v, "allocation") for k, v in raw.items()}
        if not all(OPERATOR.fullmatch(k) for k in alloc) or sum(alloc.values()) != planned:
            raise ValueError(f"Allocation mismatch or unapproved operator label: {key}")
        alloc = {k: v for k, v in alloc.items() if v}
        operators.update(alloc)
        date = w.get("firstOrder") or ""
        date = date[:10] if re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[T ].*)?", date) else ""
        scenario = balanced(alloc)
        a, b = max(alloc.values(), default=0), max(scenario.values(), default=0)
        if len(alloc) > 1:
            peaks.append((key, a, b, mapped == planned))
        rows.append([key, ordered, planned, mapped, date, [[int(k[3:]),v] for k,v in sorted(alloc.items())]])
    if sum(r[1] for r in rows) != summary["orderUnits"] or sum(r[2] for r in rows) != summary["pickUnits"]:
        raise ValueError("Wave unit totals do not reconcile to the source summary")
    if len(rows) != summary["sharedWaves"] + summary["orderOnlyWaves"]:
        raise ValueError("Wave counts do not reconcile to the source summary")
    # Default to a fully mapped example when possible, then largest reduction.
    selected = min(peaks, key=lambda p: (not p[3], -(p[1]-p[2]), -p[1], p[0]))[0] if peaks else (rows[0][0] if rows else "")
    examples = [] if examples is None else list(examples)
    if len(set(examples)) != len(examples) or not all(i in seen for i in examples):
        raise ValueError("Invalid shared demo-wave shortlist")
    if examples:
        selected = examples[0]
    return {
        "examples": examples,
        "summary": {k: summary[k] for k in ("orderRows","pickRows","orderUnits","pickUnits","sharedWaves","orderOnlyWaves","mappedPickRows","firstOrder","lastOrder")},
        "waves": sorted(rows, key=lambda r: r[0]),
        "defaultWave": selected,
        "stats": {
            "listedOperators": len(operators),
            "multiOperatorWaves": len(peaks),
            "reducibleWaves": sum(a > b for _, a, b, _ in peaks),
            "medianPeakBefore": median([a for _, a, _, _ in peaks]) if peaks else None,
            "medianPeakAfter": median([b for _, _, b, _ in peaks]) if peaks else None,
        },
    }


def render(template, report):
    if template.count(SLOT) != 1:
        raise ValueError("Expected exactly one data slot")
    payload = json.dumps(report, ensure_ascii=True, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    return template.replace(SLOT, payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Shared waves.json from the audited importer")
    parser.add_argument("--examples", type=Path, help="Common demo wave shortlist (optional)")
    parser.add_argument("--examples-only", action="store_true", help="Embed only reviewed demo waves; retain all-snapshot metrics")
    parser.add_argument("--output", type=Path, default=HERE / "index.html")
    args = parser.parse_args()
    raw = args.snapshot.read_bytes()
    guess = args.snapshot.with_name("demo_waves.json")
    examples_path = args.examples or (guess if guess.exists() else None)
    examples = json.loads(examples_path.read_bytes()) if examples_path else None
    report = model(json.loads(raw),examples)
    if args.examples_only:
        if not report["examples"]:
            parser.error("--examples-only requires a shortlist")
        approved = set(report["examples"])
        report["waves"] = [r for r in report["waves"] if r[0] in approved]
    report["examplesOnly"] = args.examples_only
    report["snapshotSha256"] = hashlib.sha256(raw).hexdigest()
    args.output.write_text(render((HERE / "template.html").read_text(encoding="utf-8"), report), encoding="utf-8", newline="\n")
    print(json.dumps({k:report[k] for k in ("defaultWave","stats","snapshotSha256")}, indent=2))


if __name__ == "__main__":
    main()
