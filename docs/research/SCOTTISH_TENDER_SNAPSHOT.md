# Owner-supplied Scottish tender snapshot — 14 December 2026

The owner supplied a JSON notice export from Public Contracts Scotland. Local processing on 14 December verified JSON syntax, unique release/process keys, the declared OCDS 1.1 envelope, exact monetary reconciliation and the SHA-256 in the adjacent aggregate report. This is not full schema validation or independent authentication of the publisher. Contains public sector information licensed under the Open Government Licence v3.0, where applicable; the package declares that licence. Raw data and contact details are not committed.

The 32 tender-only releases span 1–11 December 2026. Each process has just one release; no award/contract objects or publisher reference records. The package declares the EU profile extension (https://standard.open-contracting.org/profiles/eu/master/en/extension.json); no strict core compilation conformance claim is made. All 32 have immature 90-day horizons as of the export. Zero labels; no model fitting or evaluation on this sample. Existing fixed predictive target is unchanged.

Nineteen notices report accepted GBP tender values, totalling £848,935,000. The largest is £708,000,000 (83.4%); the remainder totals £140,935,000. These are tender values only, not awards or spending. One repeated local buyer/tender-key group crosses distinct OCIDs; local keys are not global identities and do not justify merging. No buyer resolves through the exact scheme-and-ID rule. All notices omit tenderer count and tender-period start; one deadline predates release. No correction or compliance inference. 55 lot objects in 32 notices, six multi-lot notices; lots are not added to the tender totals.

Reproduce locally (original file kept outside git):
```sh
python -m scripts.profile_scotland "runs/Notices 2026-12-14.json"
```

The dedicated profile uses Decimal JSON parsing and is intentionally restricted to one tender release per process. Six malformed-input rejection cases and actual-file reconciliation were checked in the local analysis environment; repository CI tests the profile on fictional input and aggregate reconciliation, not the private original. The existing BuildML, Xplora and compiler workflows are not claimed to have been run on the private source in this cycle.

Next input: choose “Download a notice family by OCID” with OCDS JSON on the official Notice Download page for mature historical examples, preferably from 2024–2025, containing initial tender and subsequent award and embedded releases. If using monthly lists, obtain historic F2 tender and F3 award notices, plus corresponding utility/site types as applicable, and match OCIDs without treating absent awards as negatives. Full sample design and sufficient temporal partitions (at least 30 per partition, 10 per class, purged 90-day horizon) required before modelling. A handful of family files can enable publisher-format checks, not validate model performance. See https://www.publiccontractsscotland.gov.uk/NoticeDownload/Download.aspx.

Separate from all frozen Contracts Finder evidence. No acquisition requests, no change to software licence or release approval.

## Original-file revalidation — 18 December 2026

The exact original owner-supplied source was materialised privately in the execution environment. `python -m scripts.revalidate_scotland <local-original-file>` reproduced the committed profile, independently summed 19 GBP amounts as integer pence, and reconciled the generic release inventory and predictive exclusions. All four checks passed: 32 releases, 32 distinct processes, 84,893,500,000 pence total, 70,800,000,000 pence maximum, zero labels and 32 immature horizons. The source fingerprint matches the previously recorded SHA-256. The [aggregate revalidation record](scotland-snapshot-revalidation-2026-12-18.json) pins the source and committed profile hashes; the original data remains private. CI will verify the report and fictional inputs only, not the original.

Historical monthly inputs are governed by the [January cohort intake protocol](HISTORICAL_COHORT_INTAKE.md), a separate planned FTS study. January 2025's last day falls outside a fully observed 90-day horizon when awards are supplied only through April; it is not treated as a negative outcome. No additional procurement data was acquired.
