"""Independent exact-decimal oracle for the ten preserved Scottish export slots.

Run with an aggregate intake report and the ten original files in report
slot order (year, month, role, alphabetically). No identifiers are emitted.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from datetime import datetime
from pathlib import Path


def require(ok):
    if not ok:
        raise ValueError("Scottish historical reconciliation failed")


def check(report, paths):
    require(report["publisher_study"] == "scottish_declared_eu_extension")
    require(len(paths) == len(report["inputs"]) == 10)
    awards = defaultdict(list)
    tenders = defaultdict(list)
    for entry, path in zip(report["inputs"], paths):
        raw = Path(path).read_bytes()
        require(len(raw) == entry["bytes"] and hashlib.sha256(raw).hexdigest() == entry["sha256"])
        releases = json.loads(raw, parse_float=Decimal)["releases"]
        require(len(releases) == entry["release_count"])
        require(len({r["ocid"] for r in releases}) == entry["distinct_processes"])
        (awards if entry["role"] == "award" else tenders)[entry["year"]].extend(releases)
    for y in (2024, 2025):
        rows = awards[y]
        c = report["cohorts"][str(y)]
        t = {r["ocid"] for r in tenders[y]}
        a = {r["ocid"] for r in rows}
        require(len(t) == c["tender_processes"] and len(t & a) == c["exact_ocid_matches_before_quarantine"])
        require(len(a - t) == c["award_only_processes"])
        require(not any(award.get("status") == "active" for r in rows for award in r.get("awards", [])))
        require(c["labelled_processes"] == 0)
        require(sum(c["excluded_processes"].values()) == len(t))
        # Group all exact process/contract and process/lot references, rather
        # than relying on the production inventory or money helpers.
        require(len({(r["ocid"], r["id"]) for r in rows}) == len(rows))
        contract_groups, lot_groups = defaultdict(list), defaultdict(list)
        raw_bids = Counter()
        releases_with_bids = 0
        for r in rows:
            date = datetime.fromisoformat(r["date"].replace("Z", "+00:00"))
            for contract in r.get("contracts", []):
                contract_groups[r["ocid"], contract["id"]].append((date, r, contract))
            measures = [s for s in r.get("bids", {}).get("statistics", []) if s["measure"] == "bids"]
            releases_with_bids += bool(measures)
            for s in measures:
                require(sum(l["id"] == s["relatedLot"] for l in r["tender"]["lots"]) == 1)
                bucket = "one" if s["value"] == 1 else "multiple" if s["value"] > 1 else "zero"
                require(s["value"] >= 0 and int(s["value"]) == s["value"])
                raw_bids[bucket] += 1
                lot_groups[r["ocid"], s["relatedLot"]].append((date, bucket))
        totals, valued, contract_counts = defaultdict(Decimal), Counter(), Counter()
        for versions in contract_groups.values():
            times = [v[0] for v in versions]
            if len(set(times)) != len(times):
                contract_counts["ambiguous_or_malformed"] += 1
                continue
            _, r, contract = max(versions, key=lambda v: v[0])
            require(contract["status"] == "active")
            require(sum(a["id"] == contract["awardID"] for a in r["awards"]) == 1)
            contract_counts["active_with_unique_same_release_award"] += 1
            value = contract.get("value", {})
            amount, currency = value.get("amount"), value.get("currency")
            if amount is None or not currency:
                contract_counts["linked_active_missing_or_invalid_value"] += 1
                continue
            require(isinstance(amount, (int, Decimal)) and 0 <= amount <= 10**18)
            require(len(currency) == 3 and currency.isascii() and currency.isupper() and currency.isalpha())
            totals[currency] += Decimal(amount)
            valued[currency] += 1
        observed = c["scottish_award_list"]["contracts"]
        require(len(contract_groups) == observed["distinct_contract_keys"])
        require(dict(contract_counts) == observed["counts"])
        require(set(totals) == set(observed["currency_summary"]))
        for currency, total in totals.items():
            require(Decimal(observed["currency_summary"][currency]["observed_contract_value"]) == total)
            require(observed["currency_summary"][currency]["contract_count"] == valued[currency])
        latest = Counter()
        for versions in lot_groups.values():
            dates = [v[0] for v in versions]
            latest["ambiguous_or_malformed" if len(set(dates)) != len(dates) else max(versions)[1]] += 1
        bids = c["scottish_award_list"]["bids"]
        require(dict(raw_bids) == bids["bid_count_observations"])
        require(dict(latest) == bids["latest_lot_counts"])
        require(len(lot_groups) == bids["distinct_process_lot_keys"])
        require(sum(len(v) > 1 for v in lot_groups.values()) == bids["repeated_process_lot_keys"])
        require(bids["accepted_release_coverage"] == {"bid_count_measure_present": releases_with_bids, "no_statistics": len(rows)-releases_with_bids})
    return {"source_slots_reconciled": 10, "year_populations_reconciled": 2,
            "exact_decimal_currency_reconciliation": True, "revision_aware_bid_reconciliation": True,
            "zero_explicit_active_awards": True, "model_training_authorised": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("files", nargs=10, type=Path)
    args = parser.parse_args()
    try:
        result = check(json.loads(args.report.read_bytes()), args.files)
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
        parser.exit(2, "Scottish historical reconciliation failed.\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
