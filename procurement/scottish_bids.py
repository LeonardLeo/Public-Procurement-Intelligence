"""Conservative lot-scoped bid statistic observations; not bidder identities."""
from collections import Counter
from .core import identifier, release_inventory


def _bucket(value):
    if type(value) not in (int, float) or not 0 <= value <= 2**53-1 or int(value) != value:
        return "invalid_count"
    return "zero" if value == 0 else "one" if value == 1 else "multiple"


def analyse_bids(packages, as_of):
    accepted, inventory = release_inventory(packages, as_of)
    if inventory.get("invalid_release"):
        raise ValueError("Invalid release inventory")
    release_counts, observations = Counter(), Counter()
    latest, occurrences, ambiguous, malformed = {}, Counter(), set(), set()
    for date, release, _ in accepted:
        ocid = release["ocid"]
        bids = release.get("bids")
        if "bids" not in release:
            release_counts["no_statistics"] += 1
            continue
        stats = bids.get("statistics") if isinstance(bids, dict) else None
        if isinstance(bids, dict) and "statistics" not in bids:
            release_counts["no_statistics"] += 1
            continue
        if not isinstance(stats, list) or any(not isinstance(s, dict) for s in stats):
            release_counts["malformed_statistics"] += 1
            malformed.add(ocid)
            continue
        measures = [s for s in stats if s.get("measure") == "bids"]
        if not measures:
            release_counts["no_bid_count_measure"] += 1
            continue
        release_counts["bid_count_measure_present"] += 1
        tender = release.get("tender")
        lots = tender.get("lots") if isinstance(tender, dict) else None
        lot_ids = Counter(identifier(lot.get("id")) for lot in lots if isinstance(lot, dict)) if isinstance(lots, list) else Counter()
        seen = set()
        for stat in measures:
            lot = identifier(stat.get("relatedLot"))
            if not lot:
                observations["missing_lot_reference"] += 1
                continue
            key = (ocid, lot)
            bucket = _bucket(stat.get("value")) if lot_ids[lot] == 1 else "nonunique_or_missing_tender_lot"
            observations[bucket] += 1
            occurrences[key] += 1
            if key in seen or (key in latest and latest[key][0] == date):
                ambiguous.add(key)
            seen.add(key)
            latest[key] = (date, bucket)
    revision_counts = Counter()
    for key, (_, bucket) in latest.items():
        revision_counts["ambiguous_or_malformed" if key in ambiguous or key[0] in malformed else bucket] += 1
    if sum(release_counts.values()) != inventory["accepted_releases"] or sum(revision_counts.values()) != len(latest):
        raise ValueError("Bid population partition mismatch")
    if sum(occurrences.values()) + observations["missing_lot_reference"] != sum(observations.values()):
        raise ValueError("Bid observation partition mismatch")
    return {
        "inventory": inventory,
        "accepted_release_coverage": dict(release_counts),
        "bid_count_observations": dict(observations),
        "distinct_process_lot_keys": len(latest),
        "repeated_process_lot_keys": sum(n > 1 for n in occurrences.values()),
        "latest_lot_counts": dict(revision_counts),
        "scope": "Accepted release observations and latest explicit process-lot counts through cutoff. Missing counts are not zero. Same-release unique tender lot required. Repeated or tied observations are not independent. No distinct bidder, market or compliance inference.",
    }
