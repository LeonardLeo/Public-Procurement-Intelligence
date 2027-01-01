# Public Procurement Intelligence

An offline research workbench for examining published UK procurement notices, tracing award observations and measuring how much recorded value can be attributed to identifiable buyers and suppliers.

![Research overview: frozen historical evidence, captured in Chromium](docs/screenshots/overview-1440.png)

**Bounded Research Edition — release candidate.** The Contracts Finder study covers three observed search windows and a bounded record-history sample; a separate Scottish 2024/2025 study describes contract observations and lot-level bid-count reporting. The wider twelve-window study, additional empirical competition/lifecycle analysis and full publisher-specific compilation are deferred research. See [approved edition scope](docs/RELEASE_SCOPE.md). Not yet released.

## Start locally

Python 3.11 or later. The core viewer uses the standard library; no API access or optional library installation is required.

```sh
python -m unittest discover -s tests -v
python -m procurement.server
```

Open http://127.0.0.1:8000. The viewer reads frozen aggregate evidence and makes no source requests.

For the separate local evidence desk, generate a fictional example and launch the reviewer:

```sh
python -m scripts.review_fixture
python -m procurement.review_server runs/synthetic-review.json
```

Open http://127.0.0.1:8001. The evidence desk identifies this example as fictional; locally supplied ledgers are labelled unverified. Neither constitutes a historical finding without further verification. Neither viewer is an authenticated network service; keep both on loopback.

## What the research establishes

The three search windows on 3–5 June 2024 contain 973 retrieved releases across 11 response packages. The figures below are separate daily cohorts, not additive totals or estimates of public expenditure.

| Publication window | Retrieved releases | Included active award observations | Supplier-attributed value | Both parties identified |
| --- | ---: | ---: | ---: | ---: |
| 3 June 2024 | 338 | 221 | 45.35% | 42.82% |
| 4 June 2024 | 274 | 184 | 63.05% | 61.11% |
| 5 June 2024 | 361 | 233 | 29.86% | 13.05% |

The record-history sample validated 19 of 20 requested histories, comprising 50 observed releases, of which 44 were at or before the cutoff. A separate core-schema reference comparison matched ten included awards, but an explicit-null discrepancy prevents treating it as a complete compiler.

[Three-window evidence](docs/evidence/cohort-network.json) · [Record-history evidence](docs/evidence/record-history.json) · [Reference comparison](docs/evidence/reference-merge.json) · [Recovered identity categories](docs/evidence/identity-diagnostics-recovered.json)

## Research workspaces

| Workspace | Purpose |
| --- | --- |
| Overview | Release classification, observed values and identity coverage |
| Record histories | Bounded history results and an explicitly fictional lifecycle inspector |
| Identity & network | Exact identifier coverage, allocation reasons, sensitivity scenarios and recovered category cross-tabs |
| Source ledger | Acquisition fingerprints, execution provenance and aggregate downloads |
| Competition & sectors | Historical field presence and an explicitly fictional tender/sector demonstration |
| Local evidence desk | Read-only, locally supplied technical award observations and history inspection |

[Desktop network capture](docs/screenshots/network-1440.png) · [Mobile history capture](docs/screenshots/history-390.png) · [Fictional local desk capture](docs/screenshots/synthetic-review-1440.png) · [Capture provenance](docs/screenshots/manifest.json)

## Analyse existing local data

The conservative engine selects latest explicit active award observations as of a cutoff. Exact identifiers determine eligible single-supplier allocation. Currencies remain separate; ambiguous or malformed histories are withheld rather than guessed.

```sh
python -m procurement --as-of 2024-06-03T23:59:59Z runs/2024-06-03/page-01.json
python -m procurement.competition_export --as-of 2024-06-03T23:59:59Z runs/2024-06-03/page-01.json > runs/competition-local.json
```

The second command adds competition, sector, lifecycle and restricted experimental financial reconstruction aggregates. Reconstructed values do not replace the conservative observations. Local exports are unverified unless independently reconciled.

To create the private local ledger:

```sh
python -m procurement.local_review --as-of 2024-06-03T23:59:59Z --output runs/review.json runs/2024-06-03/page-*.json
python -m procurement.review_server runs/review.json
```

Keep technical identifiers and original source packages local. Do not publish the ledger. For exact original search pages, the [offline recovery protocol](docs/SOURCE_RECOVERY.md) specifies the fingerprint and baseline revalidation command.

## Architecture

- `procurement/core.py`: release inventory, cutoff and conservative financial observations.
- `procurement/network.py`, `identity.py`: exact buyer/supplier resolution and graph aggregates.
- `procurement/competition.py`, `sector.py`, `lifecycle.py`: separate reporting populations and explicit version histories.
- `procurement/financial_projection.py`: restricted experimental revision comparison, not a full compiler.
- `procurement/server.py`, `review_server.py`: separate read-only loopback interfaces.
- `docs/evidence/`: frozen historical aggregates; `runs/`: ignored private inputs and local outputs.

Optional, separately validated integrations:

```sh
python -m pip install xplora==0.1.0 xplora-automated-eda==0.1.0
python -m scripts.readiness_check
python -m scripts.eda_profile_check
```

Xplora checks declared count and exact-pence partitions; Xplora Automated EDA profiles fixed non-identifying projections. Neither repairs source data or certifies authenticity.

## Verification and research boundaries

The [consolidated workflow](.github/workflows/verify.yml) runs numerical contracts, both integration checks, both browser suites, axe-core accessibility checks and evidence provenance. Screenshots are published to the development branch only after automated gates pass and the source commit remains current. The latest release status and remaining independent review requirements are in the [release review](docs/RELEASE_REVIEW.md).

Source acquisition is paused after HTTP 429. Do not resume until provider access and rate guidance have been reviewed. The original acquisition procedure is documented in the [source protocol](docs/SOURCE_PROTOCOL.md), not part of the local quick start.

Published award observations are not government expenditure. Identity gaps do not establish misconduct; allocated-subset concentration is not market concentration. Field presence is not valid tender coverage. Fictional diagnostics are explicitly labelled. The project is independent research, not an official government service.

[Master plan](docs/MASTER_PLAN.md) · [Network](docs/NETWORK_PROTOCOL.md) · [Concentration](docs/CONCENTRATION_PROTOCOL.md) · [Competition](docs/COMPETITION_PROTOCOL.md) · [Lifecycle](docs/LIFECYCLE_PROTOCOL.md) · [Financial projection](docs/FINANCIAL_PROJECTION_PROTOCOL.md)

Source: [GOV.UK Open Contracting](https://www.gov.uk/government/publications/open-contracting). Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) where applicable. Third-party data retains its own terms. Original project software is licensed under [Apache-2.0](LICENSE); see [NOTICE](NOTICE) for separate source-data and third-party terms.

## Reopened research tools

Core OCDS 1.1 compilation with a supplied local schema:
```sh
python -m procurement.compiler --schema runs/release-schema.json --as-of 2024-06-03T23:59:59Z --output runs/compiled.json runs/2024-06-03/page-01.json
```
Use `--versioned` to include a versioned-release projection for supported core histories. The compiled and versioned outputs are private; they may contain raw fields. The official reference examples are checked separately. Extensions and publisher-specific legacy semantics are not certified.

Optional future attribution study:
```sh
python -m pip install buildml==2.7.1
python -m scripts.predictive_check
```
This is a fictional temporal validation, not historical model performance. The local research CLI accepts supplied release packages with mature followup and an explicit temporal split. See [reopened workstreams](docs/REOPENED_RESEARCH.md) for methods and security verification.

For optional Draft 4 validation of compiled records against the supplied local schema, install `'jsonschema[format-nongpl]==4.25.1'` and pass `--validate-output`. The validation does not fetch remote references or certify publisher conformance. The retained fictional BuildML demonstration is a regression check, not a release feature or empirical predictive claim. Active security tests run against ephemeral loopback viewers using only fictional inputs; see the research notes for limitations.

### Research preflight and publisher reference checks

```sh
python -m procurement.research --as-of 2025-01-01T00:00:00Z --split 2024-07-01T00:00:00Z runs/records.json
```

Accept embedded record histories or release packages. Reports sample eligibility and exclusions before training. Use `--schema runs/release-schema.json` to compare supplied compiled/versioned references without exporting raw diffs; `--evaluate` runs the fixed model only on eligible inputs. See [empirical validation handoff](docs/EMPIRICAL_VALIDATION.md). The source pause remains in place.

For compilation comparison alone, omit `--split` and supply `--schema` and a local record package. The schema fingerprint is recorded. For a verified fictional CLI walkthrough, install BuildML and the optional JSON Schema format dependencies above, then run `python -m scripts.local_workflow_check`. It creates temporary local fixtures and removes them afterwards; the aggregate integration report stays in runs. It exercises compilation, preflight, model evaluation and both analytics/ledger commands without contacting a procurement source.

### Scottish tender snapshot and historical cohort intake

The owner-supplied 14 December 2026 Scottish export contains 32 distinct tender-only releases. It is separate from the frozen Contracts Finder viewer and contains no observed predictive outcomes. See the [Scottish snapshot analysis](docs/research/SCOTTISH_TENDER_SNAPSHOT.md) and [original-file revalidation](docs/research/scotland-snapshot-revalidation-2026-12-18.json).

If you have the exact original export, revalidate it offline:

```sh
python -m scripts.revalidate_scotland "runs/Notices 2026-12-14.json"
```

For the planned two-year historical study, the [January cohort intake protocol](docs/research/HISTORICAL_COHORT_INTAKE.md) shows the ten input slots and a complete command. The intake checks exact OCID matching, source profile consistency, publication months, separate 90-day observation cutoffs and temporal partition support. It does not train a model or establish complete publication coverage. The ten Scottish exports have been supplied and independently reconciled; the separately planned Find a Tender study remains deferred. No new historical files are required for this edition.

### Separate Scottish historical study

Start the same loopback viewer and open http://127.0.0.1:8000/scottish. Choose year and award population independently. The viewer serves only the fingerprint-pinned aggregate and derived descriptive indicators, never raw input records. Reporting coverage and one-bid shares display their own denominators, with no cross-year totals or market inference. See [study protocol](docs/research/SCOTTISH_HISTORICAL_STUDY.md).


## Reproduce the release checks

Run the following local commands from the repository root. The first two require the optional pinned schema validator documented above.

```sh
python -m unittest discover -s tests -v
python -O -m unittest discover -s tests -v
python -m scripts.performance_check
python -m scripts.clean_room_check
python -m scripts.dynamic_security_check
```

The workload benchmark uses 100 fictional processes and 1,000 releases, not production traffic. The clean-room check starts both loopback viewers in a fresh standard-library-only virtual environment. Each writes an aggregate result to the ignored `runs/` directory. The consolidated GitHub workflow also checks official OCDS examples and browser accessibility, and publishes captures only after all required jobs pass.

![Scottish historical viewer (previous verified capture)](docs/screenshots/scottish-1440.png)

See [final strengthening and acceptance record](docs/FINAL_STRENGTHENING.md) for the scope, evidence and remaining independent review gates.
