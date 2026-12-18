# Observed lifecycle research protocol

## Boundaries

OCDS v1.1.5 distinguishes releases, compiled releases and versioned releases. A later release can contain only part of a process. Contract objects reference award keys through awardID; keys are process-scoped. Sources: https://standard.open-contracting.org/latest/en/schema/reference/ ; https://standard.open-contracting.org/latest/en/schema/merging/ ; https://standard.open-contracting.org/latest/en/schema/codelists/ .

This analysis is not an OCDS merger. It intentionally retains no carried-forward state. It does not establish complete histories, status legality, actual expenditure, completed stages or misconduct. The previous reference merger discrepancy is unresolved. Source requests remain paused; frozen historical results are untouched.

## Populations and rules

* Start from the existing as-of release inventory, excluding quarantined process conflicts, exact duplicates and releases dated after cutoff.
* Observe planning and tender objects, keyed award and contract objects, and implementation objects inside keyed contracts. A stage pattern is a set of observed sections over the available history, not a sequence or evidence of completion.
* Compare explicit tender objects by process and award/contract objects by process plus string identifier. Non-string or absent keys are counted as invalid under the existing conservative identifier policy; OCDS itself allows integer keys. Duplicate keys within one array or multiple observations at one timestamp are ambiguous. Invalid explicit tender objects and ambiguous groups break pairwise comparisons; absent later object sections do not create an observation. No claim is made about versions hidden in malformed arrays.
* Latest explicit status is a fixed codelist value, omitted, null, unknown/invalid, invalid object or ambiguous. Pairs count successive unambiguous explicit observations, including unchanged states; no inference of an allowed transition.
* Selected fields are compared as canonical JSON values. Distinguish both omitted, newly present, newly null, now omitted, now null, null-to-value, unchanged and changed. An omitted field is not a deletion. Arbitrary field values are not exported.
* For each keyed contract object version, classify the award reference as missing/invalid, same-release unique key, same-release duplicate key, earlier observed key, concurrent other release only, not observed by release, or ambiguous contract key within the release. Earlier observation means the key occurred in a strictly earlier accepted release, not that the linked award was unique, active or financially eligible. A concurrent observation is not a prior observation. Never match across processes or retrospectively fill from a future release.

Raw observations, timestamp groups, distinct keys, status pairs and contract reference counts are separate denominators. Stage patterns partition accepted processes; reference reasons partition keyed contract versions. The field change ledger contains one category per tracked field per comparable pair.

## Offline and interface verification

The existing local competition exporter now also returns a lifecycle aggregate, with bounded file acquisition, original-byte fingerprints and no source identifiers in the result. Local files are never exposed by the public viewer. The separate record-histories inspector requires an explicit click and uses only the fixed fictional fixture: three processes, four contract versions; one each of same-release unique, earlier observed, absent by release and missing reference. The tender example contains a tied latest timestamp. No empirical lifecycle claims are made.

## Optional Xplora assessment

Install xplora==0.1.0 and run python -m scripts.readiness_check. The separate CI workflow validates exact integer count identities and uniqueness on a fixed projection of synthetic lifecycle summaries and the five groups in the frozen record-history aggregate. These are declared arithmetic checks, not verification of source authenticity or data fitness. No changes are proposed or applied. Corrupted count, duplicated population and empty-table cases must be blocked. The frozen aggregate is not recomputed from raw records. The core has no Xplora dependency. BuildML is deferred: no predictive target or independently validated label exists.

## Exact-pence extension

The frozen three June cohorts use GBP only. The separate Xplora projection compares two count identities and four exact monetary identities per day (six count rows and twelve pence rows total): included awards against all supplier outcomes, unallocated awards against unresolved outcomes, observed and allocated values against reason partitions, and graph baseline/allocation values against the conservative engine. Require exact integral pence within the declared integer bound; do not round, convert currencies or sum across days. Independently check both-identified value is no greater than supplier-allocated value, which is no greater than observed value. No raw data was used. The expanded verification workflow is separate from the earlier verified count-only run.
