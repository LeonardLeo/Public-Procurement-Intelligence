"""Offline intake for two January tender cohorts and January–April award lists.

This is an observation-window audit, not a publisher authentication service or
an approval to train. The ten input slots describe the user's download selection.
"""
import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .core import canonical, identifier, instant, release_inventory
from .predictive import extract, partition, HORIZON, TAGS, POST_TENDER
from .source import MAX_BYTES, MAX_TOTAL, strict_json
from .scottish_contracts import analyse_contracts
from .scottish_bids import analyse_bids

YEARS = (2024, 2025)
MONTHS = (1, 2, 3, 4)
TENDER_TAGS = frozenset(("tender", "tenderUpdate", "tenderAmendment", "tenderCancellation"))
AWARD_TAGS = frozenset(("award", "awardUpdate", "awardCancellation"))

def month_start(year, month):
    return datetime(year, month, 1, tzinfo=timezone.utc)

def slot_end(year, month):
    return month_start(year, month + 1)

def metadata(doc):
    """Exact declared publisher/profile agreement, not verified legal identity."""
    publisher = doc.get("publisher")
    license_url = doc.get("license")
    extensions = doc.get("extensions", [])
    if (doc.get("version") != "1.1" or not isinstance(publisher, dict)
            or not identifier(publisher.get("name")) or not identifier(license_url)
            or not isinstance(extensions, list)
            or not all(identifier(e) for e in extensions)
            or len(set(extensions)) != len(extensions)):
        raise ValueError("Expected declared OCDS 1.1 publisher, licence and extension metadata")
    return canonical([publisher, license_url, sorted(extensions)])

def checked_slot(raw, year, month, role):
    doc = strict_json(raw)
    if (not isinstance(doc, dict) or "records" in doc
            or not isinstance(doc.get("releases"), list)):
        raise ValueError("Individual release packages required")
    profile = metadata(doc)
    published = instant(doc.get("publishedDate"))
    begin, end = month_start(year, month), slot_end(year, month)
    if published < end:
        raise ValueError("Package predates the end of its assigned observation month")
    rows = doc["releases"]
    dates = []
    processes = set()
    for row in rows:
        if not isinstance(row, dict) or not identifier(row.get("ocid")) or not identifier(row.get("id")):
            raise ValueError("Invalid release identity")
        date = instant(row.get("date"))
        if not begin <= date < end or date > published:
            raise ValueError("Release outside assigned UTC publication month or package date")
        tags = row.get("tag")
        if (not isinstance(tags, list) or not tags
                or not all(isinstance(t, str) and t in TAGS for t in tags)
                or len(set(tags)) != len(tags)):
            raise ValueError("Unknown, duplicated or compiled release tags")
        tagset = set(tags)
        if role == "tender":
            if not tagset & TENDER_TAGS or tagset & POST_TENDER or "awards" in row or "contracts" in row:
                raise ValueError("Non-tender or post-tender release in tender slot")
        elif not tagset & AWARD_TAGS:
            raise ValueError("Non-award-stage release in award slot")
        dates.append(date)
        processes.add(row["ocid"])
    return rows, processes, profile, {
        "year": year, "month": month, "role": role,
        "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        "release_count": len(rows), "distinct_processes": len(processes),
        "first_release_utc": min(dates).date().isoformat() if dates else None,
        "last_release_utc": max(dates).date().isoformat() if dates else None,
    }

def intake(slots, *, scottish=False):
    """All ten declared slots required; no file names or source identities returned."""
    expected = {(y, 1, "tender") for y in YEARS} | {
        (y, m, "award") for y in YEARS for m in MONTHS}
    if set(slots) != expected:
        raise ValueError("Expected exactly ten study slots")
    collected = {y: {"tender": [], "award": [], "tender_ids": set(), "award_ids": set()} for y in YEARS}
    manifest = []
    profile = None
    seen = set()
    total = 0
    for year, month, role in sorted(expected):
        path = Path(slots[year, month, role])
        if not path.is_file():
            raise ValueError("Expected a local regular file")
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        total += len(raw)
        digest = hashlib.sha256(raw).hexdigest()
        if len(raw) > MAX_BYTES or total > MAX_TOTAL or digest in seen:
            raise ValueError("Input size budget exceeded or repeated file bytes")
        seen.add(digest)
        rows, ids, signature, entry = checked_slot(raw, year, month, role)
        if profile is not None and signature != profile:
            raise ValueError("Declared publisher, licence or extension profiles differ")
        profile = signature
        manifest.append(entry)
        collected[year][role].extend(rows)
        collected[year][role + "_ids"].update(ids)

    publisher, licence, extensions = json.loads(profile)
    is_scottish = publisher.get("name") == "The Scottish Government"
    if scottish:
        if (not is_scottish or licence != "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
                or extensions != ["https://standard.open-contracting.org/profiles/eu/master/en/extension.json"]):
            raise ValueError("Expected declared Scottish EU-extension OGL v3 profile")
    elif is_scottish:
        raise ValueError("Use the separate Scottish study explicitly")

    # A process seen in both cohorts cannot contribute to either model partition.
    overlapping = ((collected[2024]["tender_ids"] | collected[2024]["award_ids"])
                   & (collected[2025]["tender_ids"] | collected[2025]["award_ids"]))
    cohorts = {}
    all_rows = []
    for year in YEARS:
        batch = collected[year]
        candidates = batch["tender_ids"]
        award_ids = batch["award_ids"]
        kept = candidates - overlapping
        cutoff = slot_end(year, 4) - timedelta(microseconds=1)
        as_of = cutoff.isoformat()
        histories = [r for r in batch["tender"] + batch["award"] if r["ocid"] in kept]
        packages = [{"releases": histories}]
        accepted, inventory = release_inventory(packages, as_of)
        rows, excluded = extract(packages, as_of)
        excluded = Counter(excluded)
        excluded["cross_cohort_process"] = len(candidates & overlapping)
        if len(rows) + sum(excluded.values()) != len(candidates):
            raise ValueError("Cohort process partition does not reconcile")
        all_rows.extend(rows)
        counts = Counter(str(r["y"]) for r in rows)
        # Count dates that cannot possibly mature in the declared observation window.
        boundary_days = [month_start(year, 1) + timedelta(days=i) for i in range(31)]
        cohorts[str(year)] = {
            "tender_processes": len(candidates),
            "exact_ocid_matches_before_quarantine": len(candidates & award_ids),
            "award_only_processes": len(award_ids - candidates),
            "cross_cohort_tender_processes": len(candidates & overlapping),
            "exact_ocid_matches_after_cross_cohort_exclusion": len(kept & award_ids),
            "observed_contracts": analyse_contracts(packages, as_of),
            "candidate_history_inventory": {
                **{k: inventory.get(k, 0) for k in ("input_releases", "accepted_releases",
                     "exact_duplicate", "conflicting_release_keys", "quarantined_processes",
                     "invalid_release", "after_cutoff")},
                "accepted_processes": len({r["ocid"] for _, r, _ in accepted}),
            },
            "observation_end_utc_inclusive": as_of,
            "last_fully_observable_january_day_utc": max(
                d.date().isoformat() for d in boundary_days
                if d + timedelta(days=1) - timedelta(microseconds=1) + HORIZON <= cutoff
            ),
            "labelled_processes": len(rows),
            "class_counts": {k: counts[k] for k in ("0", "1")},
            "excluded_processes": dict(sorted(excluded.items())),
        }
        if scottish:
            award_packages = [{"releases": batch["award"]}]
            candidate_awards = [{"releases": [r for r in batch["award"] if r["ocid"] in kept]}]
            cohorts[str(year)]["scottish_award_list"] = {
                "population": "All supplied January–April award-stage releases; not restricted to January tender matches.",
                "contracts": analyse_contracts(award_packages, as_of),
                "bids": analyse_bids(award_packages, as_of),
            }
            cohorts[str(year)]["scottish_candidate_award_bids"] = analyse_bids(candidate_awards, as_of)
    split = month_start(2025, 1).isoformat()
    try:
        train, test, purged = partition(all_rows, split)
    except ValueError:
        minimum_support = False
    else:
        if purged or len(train) != cohorts["2024"]["labelled_processes"] or len(test) != cohorts["2025"]["labelled_processes"]:
            raise ValueError("Cohort and temporal partitions disagree")
        minimum_support = True
    empty_slots = sum(m["release_count"] == 0 for m in manifest)
    return {
        "kind": "local_unverified_january_cohort_intake",
        "publisher_study": "scottish_declared_eu_extension" if scottish else "generic_declared_profile",
        "protocol": "january-2024-2025-tender-april-award-v1",
        "inputs": manifest,
        "declared_profile_consistent": True,
        "empty_slots": empty_slots,
        "cross_cohort_processes": len(overlapping),
        "cohorts": cohorts,
        "temporal_split_utc": split,
        "minimum_label_support_met": minimum_support,
        "nonempty_slots_and_minimum_label_support": minimum_support and empty_slots == 0,
        "model_training_authorised": False,
        "source_coverage_verified": False,
        "scope": (
            "Exact OCID matches within each January tender cohort and supplied "
            "January–April award files. Assigned months and declared metadata are "
            "checked, not independently authenticated. Empty or incomplete feeds do "
            "not establish negative outcomes. The first observed active award within "
            "90 days is conditional on observation; no population or model claim. "
            "No identifiers, file paths, raw fields or individual outcomes exported."
        ),
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scottish", action="store_true", help="Separate declared Scottish EU-extension study")
    for year in YEARS:
        parser.add_argument(f"--tender-{year}", required=True, type=Path)
        parser.add_argument(f"--awards-{year}", required=True, nargs=4, type=Path,
                            metavar=("JAN", "FEB", "MAR", "APR"))
    args = parser.parse_args()
    slots = {}
    for year in YEARS:
        slots[year, 1, "tender"] = getattr(args, f"tender_{year}")
        for month, path in zip(MONTHS, getattr(args, f"awards_{year}")):
            slots[year, month, "award"] = path
    try:
        report = intake(slots, scottish=args.scottish)
    except (ValueError, OSError, TypeError, KeyError, OverflowError):
        parser.exit(2, "Historical intake rejected: invalid slot, date, metadata, size or history.\n")
    print(json.dumps(report, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
