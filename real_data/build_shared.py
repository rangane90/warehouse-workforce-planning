"""Reproduce the two public warehouse case studies from four licensed CSVs.

Only the original release's SHA-256-verified bytes are accepted. Optional
download uses a pinned public redistribution of CC BY 4.0 source files.
"""
import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import tempfile
import urllib.request

DOI = "10.17632/pf2w725pw3.1"
SOURCE = "https://data.mendeley.com/datasets/pf2w725pw3/1"
MIRROR = "https://raw.githubusercontent.com/irisli0926/warehouse-lab-portfolio/b55d48eab71b46dc41729e4fa942311a06b1d039/data/raw/"
HASHES = {
    "Customer_Order.csv": "e28ae8ac9b368b9496b153fafb5af685bd94ba1530ffcb308dfcd5403601f325",
    "Picking_Wave.csv": "4065a8a94f68c402ef4543245373ac91f6835ecdf34a1e4674cb6981b394b88c",
    "Storage_Location.csv": "2895d9da16b4d63e85a17bfe050cc77b72d5654298072d6fa3b1732b1c1d6cc3",
    "Product.csv": "416527e5260c17003177e1389fd48042d9790be9ef9cabe4c6c07e583e01eb2f",
}
SCHEMA = {
    "Customer_Order.csv": (";", ("Reference", "quantity (units)", "creationDate", "waveNumber", "operator")),
    "Picking_Wave.csv": (";", ("waveNumber", "reference", "quantityToPick (units)", "locations", "operator")),
    "Storage_Location.csv": (",", ("originalLocation", "x", "y", "z")),
    "Product.csv": (";", ("Reference",)),
}


def validate_bytes(name, data):
    if hashlib.sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f"{name}: file does not match the published release checksum")


def ensure_files(folder, download=False):
    for name in HASHES:
        path = folder / name
        if not path.exists() and download:
            folder.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(MIRROR + name, timeout=30) as response:
                data = response.read(13_000_001)
            validate_bytes(name, data)
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as out:
                out.write(data)
                pending = Path(out.name)
            pending.replace(path)
        validate_bytes(name, path.read_bytes())


def rows(folder, name):
    delimiter, required = SCHEMA[name]
    with (folder / name).open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src, delimiter=delimiter)
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError(f"{name}: missing expected fields")
        for record in reader:
            if None in record or any(record[k] is None for k in required):
                raise ValueError(f"{name}: malformed row {reader.line_num}")
            yield {k: record[k].strip() for k in required}


def units(raw):
    q = int(raw)
    if q < 0:
        raise ValueError(f"Negative quantity: {q}")
    return q


def build(folder):
    product = {row["Reference"] for row in rows(folder, "Product.csv")}
    coords = {}
    for row in rows(folder, "Storage_Location.csv"):
        key = row["originalLocation"]
        xyz = tuple(float(row[k]) for k in ("x", "y", "z"))
        if not key or key in coords or not all(math.isfinite(x) for x in xyz):
            raise ValueError("Invalid or duplicate coordinate")
        coords[key] = xyz
    orders, picks = collections.Counter(), collections.Counter()
    first, last = None, None
    stamps, order_ops = {}, collections.defaultdict(set)
    pick_ops, locations = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    mapped, mapped_rows = collections.Counter(), 0
    order_count, pick_count = 0, 0
    for row in rows(folder, "Customer_Order.csv"):
        w, k, op = row["waveNumber"], row["Reference"], row["operator"]
        if not w or k not in product or not op:
            raise ValueError("Invalid order join fields")
        t = dt.datetime.strptime(row["creationDate"], "%d/%m/%Y %H:%M")
        stamps[w] = min(stamps.get(w, t), t)
        first = t if first is None else min(first, t)
        last = t if last is None else max(last, t)
        orders[w, k] += units(row["quantity (units)"])
        order_ops[w].add(op)
        order_count += 1
    for row in rows(folder, "Picking_Wave.csv"):
        w, k, op, loc = row["waveNumber"], row["reference"], row["operator"], row["locations"]
        if not w or k not in product or not op:
            raise ValueError("Invalid picking join fields")
        q = units(row["quantityToPick (units)"])
        picks[w, k] += q
        pick_ops[w][op] += q
        if loc in coords:
            mapped[w] += q
            mapped_rows += 1
            locations[w][loc] += q
        pick_count += 1
    ow, pw = collections.Counter(), collections.Counter()
    for (w, _), v in orders.items():
        ow[w] += v
    for (w, _), v in picks.items():
        pw[w] += v
    # Deliberately do not match unvalidated shoe-size codings, delete repeated
    # rows without event IDs, or publish source customer/operator identifiers.
    all_ops = sorted(set().union(*(set(d) for d in pick_ops.values())))
    aliases = {k: f"OP-{i:03d}" for i, k in enumerate(all_ops, 1)}
    wave_rows = []
    for w in sorted(ow.keys() | pw.keys()):
        stop_rows = [{"id": loc, **dict(zip(("x", "y", "z"), coords[loc])), "units": q}
                     for loc, q in locations[w].items()]
        wave_rows.append({"id": w, "ordered": ow[w], "planned": pw[w], "mapped": mapped[w],
                          "firstOrder": stamps[w].isoformat(timespec="minutes") if w in stamps else None,
                          "allocations": {aliases[k]: v for k, v in sorted(pick_ops[w].items())},
                          "stops": stop_rows})
    summary = {"orderRows": order_count, "pickRows": pick_count, "orderUnits": sum(ow.values()),
               "pickUnits": sum(pw.values()), "sharedWaves": len(ow.keys() & pw.keys()),
               "orderOnlyWaves": len(ow.keys() - pw.keys()), "pickOnlyWaves": len(pw.keys() - ow.keys()),
               "mappedPickRows": mapped_rows, "mappedPickUnits": sum(mapped.values()),
               "firstOrder": first.isoformat(timespec="minutes") if first else None,
               "lastOrder": last.isoformat(timespec="minutes") if last else None,
               "matchedWaveProduct": len(orders.keys() & picks.keys()),
               "orderOnlyWaveProduct": len(orders.keys() - picks.keys()),
               "pickOnlyWaveProduct": len(picks.keys() - orders.keys()),
               "unmatchedDemandAtWaveProduct": sum((orders - picks).values()),
               "excessPlanAtWaveProduct": sum((picks - orders).values()),
               "waveOperatorSetMismatches": sum(order_ops[w] != set(pick_ops[w]) for w in ow.keys() & pw.keys())}
    return {"schemaVersion": 1, "source": {"doi": DOI, "url": SOURCE, "license": "CC BY 4.0"},
            "summary": summary, "waves": wave_rows}


def validate_report(doc):
    s, waves = doc["summary"], doc["waves"]
    if len({w["id"] for w in waves}) != len(waves):
        raise ValueError("Duplicate output wave ID")
    for w in waves:
        if sum(w["allocations"].values()) != w["planned"] or sum(k["units"] for k in w["stops"]) != w["mapped"] or not 0 <= w["mapped"] <= w["planned"]:
            raise ValueError(f"{w['id']}: output unit conservation failed")
    for wave_key, summary_key in (("ordered", "orderUnits"), ("planned", "pickUnits"), ("mapped", "mappedPickUnits")):
        if sum(w[wave_key] for w in waves) != s[summary_key]:
            raise ValueError(f"{wave_key}: aggregate unit conservation failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/source"))
    parser.add_argument("--out", type=Path, default=Path("waves.json"))
    parser.add_argument("--download", action="store_true", help="Download missing hash-pinned files from the credited CC BY mirror")
    args = parser.parse_args()
    ensure_files(args.raw, args.download)
    report = build(args.raw)
    validate_report(report)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
