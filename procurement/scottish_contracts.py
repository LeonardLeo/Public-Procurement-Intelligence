"""Separate Scottish observed contract research; never infer award status."""
from collections import Counter, defaultdict
from decimal import Decimal
from .core import identifier, money, party_key, release_inventory

def analyse_contracts(packages, as_of):
    accepted, inventory = release_inventory(packages, as_of)
    if inventory.get("invalid_release"):
        raise ValueError("Invalid release inventory")
    latest = {}
    ambiguous = set()
    malformed = set()
    for date, release, _ in accepted:
        ocid = release["ocid"]
        contracts = release.get("contracts", [])
        if not isinstance(contracts, list):
            malformed.add(ocid)
            continue
        seen = set()
        for contract in contracts:
            cid = identifier(contract.get("id")) if isinstance(contract, dict) else None
            if not cid:
                malformed.add(ocid)
                continue
            key = (ocid, cid)
            if key in seen or (key in latest and latest[key][0] == date):
                ambiguous.add(key)
            seen.add(key)
            latest[key] = (date, release, contract)
    counts = Counter()
    award_status = Counter()
    totals = defaultdict(Decimal)
    valued = Counter()
    supplier_refs = Counter()
    for key, (_, release, contract) in sorted(latest.items()):
        if key[0] in malformed or key in ambiguous:
            counts["ambiguous_or_malformed"] += 1
            continue
        if contract.get("status") != "active":
            counts["not_explicitly_active"] += 1
            continue
        awards = release.get("awards")
        aid = identifier(contract.get("awardID"))
        matches = [a for a in awards if isinstance(a, dict) and aid and a.get("id") == aid] if isinstance(awards, list) else []
        if len(matches) != 1:
            counts["active_without_unique_same_release_award"] += 1
            continue
        counts["active_with_unique_same_release_award"] += 1
        award = matches[0]
        status = award.get("status")
        award_status[status if isinstance(status, str) and status in ("active","pending","cancelled","unsuccessful") else "missing_or_other"] += 1
        suppliers = award.get("suppliers")
        if isinstance(suppliers, list):
            for supplier in suppliers:
                supplier_refs["resolved" if party_key(supplier, release) else "unresolved"] += 1
        value = contract.get("value")
        amount = money(value.get("amount")) if isinstance(value, dict) else None
        currency = value.get("currency") if isinstance(value, dict) else None
        if amount is None or not isinstance(currency, str) or len(currency) != 3 or not currency.isascii() or not currency.isalpha() or not currency.isupper():
            counts["linked_active_missing_or_invalid_value"] += 1
            continue
        totals[currency] += amount
        valued[currency] += 1
    if sum(counts[k] for k in ("ambiguous_or_malformed","not_explicitly_active","active_without_unique_same_release_award","active_with_unique_same_release_award")) != len(latest):
        raise ValueError("Contract partition mismatch")
    if sum(valued.values()) + counts["linked_active_missing_or_invalid_value"] != counts["active_with_unique_same_release_award"]:
        raise ValueError("Value partition mismatch")
    return {"inventory": inventory, "distinct_contract_keys": len(latest), "counts": dict(counts),
            "linked_award_status": dict(award_status), "supplier_reference_counts": dict(supplier_refs),
            "currency_summary": {c: {"contract_count": valued[c], "observed_contract_value": str(v)} for c,v in sorted(totals.items())},
            "scope": "Latest explicit active contracts with unique same-release award link; not award values, expenditure, or inferred award status. No lot values added."}
