# Public Procurement Intelligence

A local Python application for analysing UK procurement notices. It traces award histories, checks buyer and supplier identifiers, and measures how much published award value can be attributed to identifiable organisations.

![Contracts Finder dashboard](docs/screenshots/overview-1440.png)

## Research scope

The Contracts Finder study covers three publication dates in June 2024 and a sample of record histories. A separate Scottish study uses ten exports covering January tenders and awards published from January to April in 2024 and 2025.

This is a release candidate. The findings describe the records available to the project, not the whole UK procurement market. Predictive modelling and wider historical acquisition are outside the first release.

## Run locally

Python 3.11 or later. The viewer requires no API key or third-party Python packages.

```sh
python -m procurement.server
```

Open http://127.0.0.1:8000 in a browser. Select **Scottish study** for the separate historical dashboard.

To try the local award-history viewer with invented records:

```sh
python -m scripts.review_fixture
python -m procurement.review_server runs/synthetic-review.json
```

Open http://127.0.0.1:8001. Both servers are for local use only. They are not authenticated services and must not be exposed to a network.

## Contracts Finder results

The study retrieved 973 releases in 11 response packages. Each row represents a separate publication date. Values and counts must not be added across dates.

| Publication date | Releases retrieved | Active award observations | Value attributed to suppliers | Value with both parties identified |
| --- | ---: | ---: | ---: | ---: |
| 3 June 2024 | 338 | 221 | 45.35% | 42.82% |
| 4 June 2024 | 274 | 184 | 63.05% | 61.11% |
| 5 June 2024 | 361 | 233 | 29.86% | 13.05% |

The history sample validated 19 of 20 requested records. It contained 50 releases, 44 dated on or before the study cutoff. Ten included awards matched a separate reference compilation. The reference comparison also found different treatment of explicit null values, so it does not establish complete compiler conformance.

[Publication-date results](docs/evidence/cohort-network.json), [record history](docs/evidence/record-history.json), [reference comparison](docs/evidence/reference-merge.json), [identity results](docs/evidence/identity-diagnostics-recovered.json).

## Scottish results

![Scottish dashboard](docs/screenshots/scottish-1440.png)

The Scottish study assessed 1,207 releases. It found 30 exact tender-to-award process matches in each year. The dashboard distinguishes active contract observations from award status and uses a separate denominator for each measure.

| Measure | 2024 | 2025 |
| --- | ---: | ---: |
| Award releases with a reported bid-count measure | 486/542 | 435/487 |
| One bid among eligible latest lot counts | 210/885 | 205/921 |
| Linked active contracts with valid values | 844/884 | 916/916 |

These figures cover the supplied award populations, not the Scottish procurement market. Select matched January candidates to view the narrower population. The published aggregate preserves currencies separately.

[Scottish study and methods](docs/research/SCOTTISH_HISTORICAL_STUDY.md). [Mobile screenshot](docs/screenshots/scottish-390.png).

## Application views

| View | What it shows |
| --- | --- |
| Overview | Release categories, published award values and supplier identification |
| Record histories | History retrieval, reference comparisons and fictional lifecycle examples |
| Identity and network | Exact identifiers, attribution outcomes and concentration sensitivity |
| Source ledger | File fingerprints, acquisition records and aggregate downloads |
| Competition and sectors | Historical field coverage and fictional competition examples |
| Scottish study | Contract and bid-count reporting by year and award population |
| Local evidence desk | Search, filter and inspect locally supplied award histories |

## Analyse local files

The analysis uses the latest explicitly active award observed by a cutoff date. It allocates value only when the required exact identifiers are available. Unresolved or ambiguous records are reported separately.

```sh
python -m procurement --as-of 2024-06-03T23:59:59Z runs/2024-06-03/page-01.json
python -m procurement.competition_export --as-of 2024-06-03T23:59:59Z runs/2024-06-03/page-01.json > runs/competition-local.json
```

The competition export also includes sector and lifecycle summaries and an experimental financial revision comparison. Reconstructed values do not replace the observed values.

Create a private award ledger:

```sh
python -m procurement.local_review --as-of 2024-06-03T23:59:59Z --output runs/review.json runs/2024-06-03/page-*.json
python -m procurement.review_server runs/review.json
```

Keep source packages, ledgers and files containing identifiers in the ignored `runs/` directory. Do not publish them. The [source recovery instructions](docs/SOURCE_RECOVERY.md) explain how to check original search files against the recorded fingerprints.

## OCDS compiler

Compile supported OCDS 1.1 histories using a supplied local release schema:

```sh
python -m procurement.compiler --schema runs/release-schema.json --as-of 2024-06-03T23:59:59Z --output runs/compiled.json runs/2024-06-03/page-01.json
```

Add `--versioned` for the versioned-release output. Install `jsonschema[format-nongpl]==4.25.1` and add `--validate-output` for optional Draft 4 validation. The compiler does not fetch remote references or certify publisher-specific extensions. Its output may contain original fields and must remain private.

To compare local record packages with supplied compiled and versioned references, use `python -m procurement.research` with `--schema`, without a temporal split. See the [technical validation notes](docs/EMPIRICAL_VALIDATION.md). Experimental prediction code is retained for regression testing, not as a release feature.

## Code structure

| Path | Responsibility |
| --- | --- |
| `procurement/core.py` | Release inventory, dates, award observations |
| `procurement/compiler.py` | Supported OCDS compiled and versioned records |
| `procurement/network.py`, `identity.py` | Buyer and supplier identification |
| `procurement/competition.py`, `sector.py`, `lifecycle.py` | Reporting, sectors and release histories |
| `procurement/scottish_summary.py` | Scottish coverage indicators and population checks |
| `procurement/server.py`, `review_server.py` | Read-only local viewers |
| `docs/evidence/`, `docs/research/` | Preserved aggregate results |
| `tests/`, `scripts/` | Regression, integration, browser and reproducibility checks |

## Tests

Install the optional schema dependency for the full regression suite:

```sh
python -m pip install 'jsonschema[format-nongpl]==4.25.1'
python -m unittest discover -s tests -v
python -O -m unittest discover -s tests -v
python -m scripts.performance_check
python -m scripts.clean_room_check
python -m scripts.dynamic_security_check
```

The optional Xplora checks can be run separately:

```sh
python -m pip install xplora==0.1.0 xplora-automated-eda==0.1.0
python -m scripts.readiness_check
python -m scripts.eda_profile_check
```

The [GitHub workflow](.github/workflows/verify.yml) also checks official OCDS examples, Xplora integrations, fictional BuildML regression tests, browser behaviour and accessibility. It publishes screenshots only after the required checks pass.

The verified run on 1 January 2027 passed 236 tests in both Python modes, 220 active local security checks, 36 responsive browser checks and 24 automated accessibility checks. No automated accessibility violations were detected; three contrast findings require manual review. All 18 capture files passed fingerprint and dimension checks. The independent security and assistive-technology reviews remain outstanding.

[Verification run](https://github.com/LeonardLeo/Public-Procurement-Intelligence/actions/runs/53062572333), [capture manifest](docs/screenshots/manifest.json), [release review](docs/FINAL_STRENGTHENING.md).

## Limitations and licensing

The source acquisition stopped after HTTP 429 and remains paused. The viewer uses preserved aggregate results and does not make new source requests. Published award or contract values are not actual expenditure. Missing identifiers and incomplete reporting are not evidence of misconduct. Concentration measures describe attributable values, not market shares. Fictional examples are labelled in the application.

Source: [GOV.UK Open Contracting](https://www.gov.uk/government/publications/open-contracting). Public sector information is subject to the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) where applicable. The project software uses [Apache-2.0](LICENSE). See [NOTICE](NOTICE) for separate source and third-party terms.

[Research scope](docs/RELEASE_SCOPE.md), [source protocol](docs/SOURCE_PROTOCOL.md), [research plan](docs/MASTER_PLAN.md).
