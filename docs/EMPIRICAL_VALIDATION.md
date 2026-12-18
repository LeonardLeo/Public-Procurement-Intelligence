# Empirical validation handoff

The existing Contracts Finder acquisition pause remains in effect. No fresh procurement records were downloaded. The frozen five historical evidence files are unchanged. The registry's bulk downloads are compiled releases, not dated individual release histories; they cannot establish tender-time features. See https://data.open-contracting.org/en/ and https://standard.open-contracting.org/latest/en/schema/records_reference/.

The separately authorised Scottish documentation-example pilot has stopped; wider acquisition is not authorised: Public Contracts Scotland documents its own API and notice downloads at https://api.publiccontractsscotland.gov.uk/v1 and https://www.publiccontractsscotland.gov.uk/NoticeDownload/Download.aspx. Its publication is independently described at https://data.open-contracting.org/en/publication/39. Sell2Wales also documents record downloads at https://www.sell2wales.gov.wales/helpandresources/ocds/publicationpolicy. Any separate study requires explicit scope approval, source and licence review, bounded access, version/extension mapping and a preregistered sample. It must not replace the missing twelve Contracts Finder windows or evade throttling. No claim about obtainable sample sizes or labels is made.

## Offline preflight

```sh
python -m procurement.research --as-of 2025-01-01T00:00:00Z --split 2024-07-01T00:00:00Z runs/records.json
```

Accept local release packages or record packages containing embedded release histories. Refuse linked-only histories, compiled substitutes in records, duplicate record keys, duplicate bytes and mixed record/release package structure. The command reports hashes, counts, label exclusions and temporal partitions before training. The same fixed feature and label rules apply as in predictive.py. It emits no identifiers, individual scores or raw records. No network calls are made. A release package may still be partial; preflight eligibility is not evidence of completeness. Do not train on snapshots.

Use `--schema runs/release-schema.json` with or without a predictive `--split` for aggregate exact compiled/versioned comparisons against supplied publisher references at the same latest embedded date. Only version 1.1 without declared extensions is compared. Distinguish absent reference, unsupported profile, incompatible cutoff, rejected compilation, exact match and difference. No raw diff is published. The supplied schema SHA-256 is recorded. Record and release package populations cannot be mixed. Predictive eligibility requires at least 30 observations and 10 per class in each temporal partition; prior award, contract or implementation stage tags also exclude a tender. These are conservative research choices, not statistical sufficiency guarantees.

Add `--evaluate` only after source rights, chronology, representativeness and label quality are reviewed and the preflight reports an eligible temporal sample. It uses the existing fixed BuildML/scikit-learn evaluation; the output remains local and unverified. The core preflight needs no optional ML package. The aggregate CLI now uses the same strict release package reader as the other analytics commands (1–12 files, 16 MiB each, 128 MiB total); legacy wrapper objects and larger batches are intentionally refused rather than guessed.

## Independent review

External penetration and assistive-technology testing are not available through repository CI. Reviewers should work on the same verified commit and record environment, expected and observed results and issues. Automated security checks use only loopback, synthetic input, no live sources. Expected peer-disconnect errors during bounded saturation are handled without hiding unexpected runtime exceptions. Manual screen-reader and independent security gates remain open. No source access or release approval follows from this document.

## Initial Scottish pilot

The owner has now proceeded following the separate-study recommendation. The scope is limited to a one-shot format pilot using the two official documentation examples; see [pilot authorisation](SCOTLAND_PILOT_AUTHORIZATION.md). No wider acquisition is authorised. Do not retry provider restrictions or reuse the pilot as a representative training sample.

The one-shot pilot run 49176761274 passed all four pilot regression tests and stopped after a network error on its first documented notice-family request. The month request was not attempted. No source response or model result was obtained, and the precise cause of the network failure is unknown. Do not rerun the pilot. If the owner can access the publisher's official notice-download interface, a locally supplied, licensed JSON record package containing embedded releases can be assessed offline using the commands above. The source pause and separate-study scope are unchanged.

## Historical monthly notice lists

The ten requested historical exports form two selected January tender cohorts (2024 and 2025), with January–April award lists for each year. Keep them separate from the Scottish pilot and frozen Contracts Finder evidence. See [the cohort intake protocol](research/HISTORICAL_COHORT_INTAKE.md) and use `python -m procurement.historical_cohorts --help`. This preflight checks declared slots and exact chronology using independent per-year observation cutoffs. It cannot verify complete provider coverage or authorise model fitting. In particular, the last UTC day of January 2025 remains immature through the end of April even when an early award is observed. No monthly data has been supplied or analysed.
