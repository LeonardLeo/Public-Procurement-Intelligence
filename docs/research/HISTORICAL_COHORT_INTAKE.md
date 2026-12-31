# January tender cohort intake

## Question and sample

This is the pre-analysis protocol for the requested ten historical notice files. It asks whether a January tender can be linked by its exact OCID to a subsequently observed active award within 90 days, with one resolvable supplier identifier as the existing conditional outcome. It is not a measure of competition, a probability of an award, actual spending, compliance or misconduct.

Use individual OCDS release-package exports from one documented publisher. For the planned Find a Tender F2/F3 sample, provide these ten slots:

| Year | Tender notice export | Award notice exports |
| --- | --- | --- |
| 2024 | January F2 | January, February, March, April F3 |
| 2025 | January F2 | January, February, March, April F3 |

These are selected notice types, not all procurement activity. Other notice types, earlier tenders, missing notice families, cancelled or unobserved outcomes and differing publication conventions can affect coverage. Do not substitute compiled snapshots, search results, CSV, Scottish or Welsh exports, or mix publisher populations. If an actual export has a different envelope or notice type, document and inspect it before adapting the intake. The Scottish December 2026 snapshot remains separate.

## Run locally

Store files in the ignored `runs/` directory. Filenames below are examples; paths must refer to the supplied files.

```sh
python -m procurement.historical_cohorts \
  --tender-2024 runs/fts-f2-2024-01.json \
  --awards-2024 runs/fts-f3-2024-01.json runs/fts-f3-2024-02.json runs/fts-f3-2024-03.json runs/fts-f3-2024-04.json \
  --tender-2025 runs/fts-f2-2025-01.json \
  --awards-2025 runs/fts-f3-2025-01.json runs/fts-f3-2025-02.json runs/fts-f3-2025-03.json runs/fts-f3-2025-04.json
```

The award arguments are ordered January through April. All ten slots are required. This command makes no network requests and does not fit a model, produce individual predictions or write a private ledger. Redirect the aggregate output to an ignored local file only if needed.

For each slot the reader verifies a regular local file, byte fingerprint, strict JSON, a declared OCDS 1.1 publisher/licence/extension profile, individual release identity, recognised release tags, stage and UTC calendar month. Package publication date must not precede the end of the assigned month. The declared profile must agree across all ten files; this is not independent publisher authentication or a licence review. Each file is capped at 16 MiB and the complete batch at 128 MiB. If an export exceeds the budget, stop and review a bounded partitioning approach; do not truncate or silently drop releases.

A tender slot accepts tender-stage tags, but not award/contract-stage tags or award/contract objects. Award slots require a recognised award-stage tag. Exact repeated release identities are deduplicated; conflicting versions of a release identity quarantine the affected process. Any process seen in both years is excluded from both cohorts. Award-only processes remain in the diagnostics and are not additional tender observations. All process outcomes, including unlabelled exclusions, reconcile to the January tender population. Returned metadata consists of counts, hashes, dates and fixed status labels, not party names, OCIDs, release IDs or paths.

## Follow-up horizon

The award lists cover declared calendar months January through April only. Each cohort has an independent observation cutoff of 30 April at 23:59:59.999999 UTC. A 90-day horizon must finish by that cutoff even if an active award has already been observed; this avoids preferentially admitting early-award cases in partially mature periods.

| Cohort | Last January UTC day fully within the declared 90-day window | Rationale |
| --- | --- | --- |
| 2024 | 31 January | Leap-year February has 29 days |
| 2025 | 30 January | A 31 January tender reaches its 90-day point on 1 May |

The CLI reports the actual first/last observed release dates per file, matched and unmatched process counts, cross-year exclusions, label counts and minimum label support. Empty input slots are explicit; absence is not a negative label. The temporal split is 1 January 2025 UTC. The existing 30-observation and 10-per-class floors are checked per partition. Passing these floors is not permission to train, proof of statistical adequacy, or proof that files cover their assigned months. Do not pass the same ten files to the generic research CLI with an artificially later global cutoff to bypass this boundary.

Prior tender amendments/updates without an earlier explicit initial tender, duplicate stage tags, simultaneous initial/revision tags, and award objects without award-stage tags now exclude a process from the predictive extraction. This is conservative and may exclude publisher-specific valid histories until their semantics are reviewed.

Before any actual model fitting, inspect source provenance and rights, actual file completeness, notice family histories, label semantics, selection effects and matched/follow-up coverage. The fixed conditional endpoint and feature set are unchanged. Do not tune thresholds to force an eligible result.

## Verification and limits

The local fixture covers 42 selected tender processes per year, exact matches, award-only observations, one unobserved outcome, the late January leap-year boundary, overlapping OCIDs, duplicate and conflicting release keys, profile/date/stage rejection, input budgets, insufficient class support, and privacy-preserving CLI output. It is fictional and is not an empirical FTS sample. The originally planned Find a Tender historical source files have not been supplied. The owner supplied ten Scottish Government files instead; see [the separate Scottish study](SCOTTISH_HISTORICAL_STUDY.md) and use the opt-in Scottish mode. Existing Contracts Finder acquisition and Scottish API pilot remain paused.
