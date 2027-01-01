"""Derive descriptive indicators from the preserved Scottish aggregate.

No raw input, model, currency conversion, or publisher completeness inference.
Rates are percentages rounded half-up to two decimals; undefined is None.
"""
from decimal import Decimal, ROUND_HALF_UP
import re

YEARS=("2024","2025")
BID_BUCKETS=("zero","one","multiple")
CONTRACT_BUCKETS=("active_with_unique_same_release_award","ambiguous_or_malformed",
                  "not_explicitly_active","active_without_unique_same_release_award")

def count(n):
    if type(n) is not int or not 0<=n<=2**53-1:
        raise ValueError("Invalid aggregate count")
    return n

def total(mapping):
    return count(sum(count(n) for n in mapping.values()))

def ratio(n,d):
    n,d=count(n),count(d)
    if n>d:raise ValueError("Numerator exceeds denominator")
    return None if not d else str((Decimal(n)*100/Decimal(d)).quantize(Decimal(".01"),rounding=ROUND_HALF_UP))

def indicator(n,d):
    return {"numerator":n,"denominator":d,"percent":ratio(n,d)}

def population(contracts,bids):
    c=contracts["counts"]; k=count(contracts["distinct_contract_keys"])
    if sum(count(c.get(x,0)) for x in CONTRACT_BUCKETS)!=k:
        raise ValueError("Contract key partition")
    linked=count(c.get(CONTRACT_BUCKETS[0],0));missing=count(c.get("linked_active_missing_or_invalid_value",0))
    currency=contracts["currency_summary"]
    valued=0
    for code,entry in currency.items():
        if not re.fullmatch("[A-Z]{3}",code):raise ValueError("Invalid currency label")
        v=entry["observed_contract_value"]
        if not isinstance(v,str) or not re.fullmatch(r"\d+(\.\d+)?",v):raise ValueError("Invalid decimal amount")
        valued+=count(entry["contract_count"])
    if valued+missing!=linked or total(contracts["linked_award_status"])!=linked:
        raise ValueError("Contract value or status partition")
    accepted=count(bids["inventory"]["accepted_releases"])
    coverage=bids["accepted_release_coverage"];latest=bids["latest_lot_counts"]
    keys=count(bids["distinct_process_lot_keys"])
    eligible=sum(count(latest.get(x,0)) for x in BID_BUCKETS)
    raw=total(bids["bid_count_observations"])
    if total(coverage)!=accepted or total(latest)!=keys or keys>raw or count(bids["repeated_process_lot_keys"])>keys:
        raise ValueError("Bid population partition")
    return {"award_releases":accepted,"linked_contracts":linked,"eligible_lot_counts":eligible,
            "withheld_lot_keys":keys-eligible,
            "bid_measure_coverage":indicator(coverage.get("bid_count_measure_present",0),accepted),
            "one_bid_share":indicator(latest.get("one",0),eligible),
            "multiple_bid_share":indicator(latest.get("multiple",0),eligible),
            "valid_contract_value_coverage":indicator(valued,linked)}

def summarise(report):
    if report["publisher_study"]!="scottish_declared_eu_extension" or report["source_coverage_verified"] is not False:
        raise ValueError("Unexpected source profile")
    if set(report["cohorts"])!=set(YEARS):raise ValueError("Unexpected cohort years")
    cohorts={}
    for year in YEARS:
        c=report["cohorts"][year];full=c["scottish_award_list"]
        n=count(c["tender_processes"]);excluded=count(c["cross_cohort_tender_processes"])
        before=count(c["exact_ocid_matches_before_quarantine"]);after=count(c["exact_ocid_matches_after_cross_cohort_exclusion"])
        if excluded>n or after>before or before>n or after>n-excluded:
            raise ValueError("Cohort partition")
        cohorts[year]={
            "tender_processes":n,"cross_cohort_tender_processes":excluded,
            "exact_ocid_matches_before_quarantine":before,"exact_ocid_matches_after_cross_cohort_exclusion":after,
            "match_coverage":indicator(after,n-excluded),
            "observed_contracts":c["observed_contracts"],
            "scottish_candidate_award_bids":c["scottish_candidate_award_bids"],
            "scottish_award_list":full,
            "descriptive":{"full":population(full["contracts"],full["bids"]),
                           "candidate":population(c["observed_contracts"],c["scottish_candidate_award_bids"])}
        }
    return {"kind":"scottish_descriptive_summary","source_coverage_verified":False,
            "inputs":report["inputs"],"cohorts":cohorts,
            "scope":"Separate observed populations; no annual totals, market shares, expenditure or predictive claims."}
