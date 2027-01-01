# Experimental financial projection and release-readiness review

## Decision and scope

The conservative latest-explicit-award engine remains the empirical authority. The separate financial projection tests whether selected status, date, amount and currency observations can be reconstructed from partial revisions. It does not compile a complete OCDS record, and it does not reconstruct supplier identity or contract state.

The OCDS 1.1.5 merging specification (https://standard.open-contracting.org/latest/en/schema/merging/) distinguishes omission, null removal, literal values and identifier-merged arrays. The changelog (https://standard.open-contracting.org/latest/en/history/changelog/) records different supplier-array merge rules between 1.0 and 1.1. The previously pinned reference library retained a value after a whole-object null in the synthetic characterization. That result does not establish the publisher's actual semantics.

## Restricted policy

* Group by process and award identifier, order by accepted as-of release time, and retain only the selected financial fields. Omitted fields retain earlier observations; explicit null removes a field or the entire value object. An empty award array does not imply deletion.
* Withhold a process on malformed or null award arrays, invalid award keys or financial patches, and repeated versions of the same award at the same timestamp. Do not silently select an order for ambiguous versions.
* A change of an existing currency without a fresh amount is withheld rather than relabel an earlier monetary amount. This is a deliberately conservative diagnostic restriction, not a claim that it is mandated by OCDS.
* Compare eligible active awards on the same non-withheld process population. Partition currency totals without conversion. Do not calculate supplier allocations from reconstructed values. Report the number of excluded explicit observations separately.
* No raw identifiers or reconstructed individual values leave the local aggregate exporter. Input package fingerprints indicate byte identity only.

The local competition exporter now includes the comparison under experimental_financial_projection. Synthetic cases cover null/omission, currency changes, zero values, cancellation, ties, malformed patches, cutoff and process isolation. The new projection has not been validated against the original record payloads. The full compilation gate remains open.

## Historical field presence

The frozen three-window schema inventory establishes top-level tender presence for 338/338, 274/274 and 361/361 observed releases. Awards fields appear in 224, 186 and 232 releases respectively, with 229, 187 and 235 award objects. These are field-presence counts, including explicit nulls or invalid field values; they are not valid tender counts, competition measurements or distinct award counts. No new source requests were made. Detailed historical tenderer counts, methods, durations and sector cross-tabs remain unavailable.

## Evidence and security verification

Pin the five frozen evidence blobs to the verified Phase 7 commit 47ba2cc9cf9630dbf1e1d921d99e39a7ec18f0bf; check the 16 screenshot files against their recorded SHA-256, dimensions and evidence labels. These checks detect accidental evidence modification; they are not signatures, evidence of authenticity or proof of an independent visual review.

Both viewers share strict loopback host, origin and fetch metadata validation, enforce loopback binding, bound idle socket time and reject cross-view access. The local ledger reader requires a regular file and the package reader rejects duplicate JSON keys, non-finite constants and duplicate bytes. The local viewer is not an authenticated multi-user service. Local clients can still access it. The HTTP regression is not an independent penetration test.

## Release blockers

The source-specific rate guidance and complete 12-window research are unresolved. Raw historic record packages are not available for a new comparison. Manual screen-reader assessment and the two earlier axe-core incomplete results are outstanding. Source pause, software licensing, owner approval, minimum 18/20 and three final independent critical reviews remain unchanged. No main merge or release.

A subsequent conservative edge-case correction also withholds a new currency on a retained amount when the previous currency was explicitly removed or never observed. A fresh amount may accompany the new currency. This prevents relabelling a retained number through a null intermediate state; it does not establish publisher-specific compilation semantics.
