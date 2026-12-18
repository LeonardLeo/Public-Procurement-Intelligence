"""Reconcile the original private Scottish export to the committed aggregate."""
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path

from procurement.core import release_inventory
from procurement.predictive import extract
from procurement.source import strict_json
from scripts.profile_scotland import MAX_BYTES, profile

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / "docs/research/scotland-tender-snapshot-2026-12-14.json"

def verify(raw, expected_bytes):
    expected = strict_json(expected_bytes)
    computed = profile(raw)
    if computed != expected:
        raise ValueError("Snapshot does not match the committed aggregate")
    # Independent integer-pence reconciliation, rather than the profiling sum.
    data = json.loads(raw, parse_float=Decimal)
    pence = []
    for row in data["releases"]:
        value = row["tender"].get("value")
        if not isinstance(value, dict) or value.get("currency") != "GBP":
            continue
        amount = value.get("amount")
        if type(amount) not in (int, Decimal):
            continue
        decimal = Decimal(amount)
        if decimal.is_finite() and 0 <= decimal <= Decimal("1e18") and decimal.as_tuple().exponent >= -2:
            pence.append(int(decimal * 100))
    grand = sum(pence)
    if (len(pence) != expected["reported_gbp_values"]
            or grand != int(Decimal(expected["reported_gbp_sum"]) * 100)
            or (max(pence) if pence else None) != (
                int(Decimal(expected["largest_reported_gbp_value"]) * 100) if pence else None)):
        raise ValueError("Independent pence reconciliation failed")
    # Generic inventory and model extraction must independently account for every
    # process. The original tender-only file supplies no observed outcomes.
    source = strict_json(raw)
    cutoff = source["publishedDate"]
    accepted, inventory = release_inventory([source], cutoff)
    rows, excluded = extract([source], cutoff)
    if (len(accepted) != expected["notice_count"] or rows
            or len({r["ocid"] for _, r, _ in accepted}) != expected["distinct_processes"]
            or sum(excluded.values()) != expected["distinct_processes"]
            or excluded.get("immature_horizon", 0) != expected["quality"]["immature_90_day_horizon"]
            or any(inventory.get(k, 0) for k in ("invalid_release", "after_cutoff", "conflicting_release_keys", "exact_duplicate"))):
        raise ValueError("Generic inventory or predictive exclusion reconciliation failed")
    return {
        "kind": "local_scottish_snapshot_revalidation",
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "committed_profile_sha256": hashlib.sha256(expected_bytes).hexdigest(),
        "source_bytes": len(raw),
        "checks": {
            "exact_profile_match": True,
            "independent_integer_pence_reconciliation": True,
            "generic_inventory_reconciliation": True,
            "predictive_exclusion_reconciliation": True,
        },
        "release_count": len(accepted),
        "gbp_reported_count": len(pence),
        "reported_gbp_pence": grand,
        "largest_reported_gbp_pence": max(pence) if pence else None,
        "labelled_processes": len(rows),
        "excluded_processes": excluded,
        "scope": "Local original-file comparison only. Not schema certification, publisher authentication, source coverage, actual spending or model performance. Raw data and identifiers are not included.",
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    try:
        with args.package.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        report = verify(raw, EXPECTED.read_bytes())
    except (ValueError, TypeError, KeyError, OSError, OverflowError, AttributeError, RecursionError):
        parser.exit(2, "Scottish snapshot revalidation failed.\n")
    print(json.dumps(report, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
