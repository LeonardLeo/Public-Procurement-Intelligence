"""Aggregate identity-resolution explanations; never export identity candidates."""
from .core import identifier,party_key

def status(party,release):
    """Classify existing exact identifier policy without altering eligibility."""
    if party is None:
        return "missing_party"
    if not isinstance(party,dict):
        return "invalid_party"
    embedded=party.get("identifier")
    sid=identifier(party.get("id"))
    parties=release.get("parties")
    references=[p for p in parties if isinstance(p,dict) and sid and p.get("id")==sid] if isinstance(parties,list) else []
    def key(obj):
        if isinstance(obj,dict) and identifier(obj.get("scheme")) and identifier(obj.get("id")):
            return obj["scheme"],obj["id"]
        return None
    direct=key(embedded)
    referenced={k for p in references if (k:=key(p.get("identifier"))) is not None}
    candidates=referenced|({direct} if direct is not None else set())
    actual=party_key(party,release)
    if len(candidates)>1:
        result="conflicting_identifiers"
    elif len(candidates)==1:
        result="resolved_agreement" if direct and referenced else "resolved_embedded" if direct else "resolved_reference"
    elif embedded is not None or references:
        result="invalid_or_missing_identifier"
    elif sid:
        result="unmatched_party_reference"
    else:
        result="no_explicit_identifier"
    if (actual is not None)!=result.startswith("resolved_"):
        raise AssertionError("Identity explanation diverges from exact allocation policy")
    return result

def supplier_status(suppliers,release):
    if not isinstance(suppliers,list):return "invalid_supplier_list"
    if not suppliers:return "empty_supplier_list"
    if len(suppliers)>1:return "multiple_supplier_entries"
    return status(suppliers[0],release)
