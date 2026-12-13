# Public Procurement Intelligence

A research workbench for understanding published procurement notices, supplier concentration and the evidence behind procurement timelines. The first implementation is a conservative OCDS award-observation engine, not a full procurement record compiler.

Run the synthetic contract tests (Python 3.11+):

```sh
python -m unittest discover -s tests -v
```

**Source acquisition is paused after HTTP 429.** The command below documents the original acquisition procedure; do not run it until source availability and rate guidance have been reviewed.

```sh
python -m procurement.source 2024-06-03 --confirm-source-terms
```

Use `--aggregate-only` to avoid persisting source documents. Otherwise exact response bytes are stored in a new ignored runs directory; analyse them locally with `python -m procurement --as-of 2024-06-03T23:59:59Z runs/2024-06-03/page-01.json`. Acquisition follows only same-endpoint continuation links, caps requests and bytes, fingerprints responses and records why it stopped. The first live source gate passed: 338 releases over four pages, 221 distinct included awards, and 45.35% value allocation to explicit single-supplier identities. Final page omitted continuation links; completeness is unverified. See [source protocol](docs/SOURCE_PROTOCOL.md) and [frozen aggregate](docs/evidence/initial-source-probe.json). The record-history study is a separate bounded research gate.

Currency partitions, explicit identifiers and joint-award allocation exclusions prevent common double-counting errors. Missing values are not zero. Conflicting releases and malformed award histories are excluded conservatively. Latest explicit observations are not a standards-compliant merged OCDS record. Partial revisions require further validation.

Published award values are not actual government expenditure. A data-quality exception is not evidence of misconduct. Contracts Finder is not all UK procurement. Original source data retains its own terms.

Source: [Crown Commercial Service Open Contracting](https://www.gov.uk/government/publications/open-contracting). [Project plan](docs/MASTER_PLAN.md). Software licence pending release.

## Research viewer

Run `python -m procurement.server` and open http://127.0.0.1:8000. The editorial interface shows the verified initial cohort, record-history sample, source fingerprints and downloadable aggregates. It does not retrieve raw data or contact details. [Network protocol](docs/NETWORK_PROTOCOL.md). The three-window network study is a separate execution gate. Browser verification is required before visual acceptance.

The three-window study compares 3–5 June 2024 as separate cohorts. All eleven packages declared OCDS 1.1 and OGL v3. Exact buyer/supplier graph value coverage ranged from 13.05% to 61.11%. The Identity & Network view permits switching the observed cohorts and inspecting allocation reasons without publishing entity identifiers. See [aggregate](docs/evidence/cohort-network.json) and [protocol](docs/NETWORK_PROTOCOL.md).

## Local evidence ledger

For locally acquired packages, run `python -m procurement.local_review --as-of 2024-06-03T23:59:59Z --output runs/review.json runs/2024-06-03/page-*.json`. The output must stay in the ignored runs directory; existing files are not overwritten. It contains technical release and award identifiers, hashes, observed histories and transparent identity-resolution reasons, not names, addresses, contact fields or source descriptions. It is a local review aid, not a compiled record or compliance verdict. The public aggregate viewer does not serve this ledger.

The reference merger comparison matched ten included awards across 19 validated histories; the synthetic whole-object null discrepancy prevents adopting it as a complete compiler. [Aggregate evidence](docs/evidence/reference-merge.json). The systematic 2024 study stopped at source HTTP 429 after nine windows; no completed aggregate was retained. The revised manual workflow checkpoints aggregate progress and stops on throttling rather than retrying immediately. See [sector protocol](docs/SECTOR_PROTOCOL.md).

The network workspace includes [attribution sensitivity](docs/CONCENTRATION_PROTOCOL.md): hypothetical full-cohort concentration bounds under fixed identified values, not an estimate of market concentration. Derived from the previously verified three-window results without further source acquisition.

Launch the separate read-only local evidence desk with `python -m procurement.review_server runs/review.json` and open http://127.0.0.1:8001. It checks the ledger's technical identifiers, cutoff, provenance references, exact totals and size limits before serving a fixed projection. It has filters, pagination and history inspection. It is not a shared multi-user service; do not expose it externally. The public viewer never serves these local files. Use `python -m scripts.review_fixture` for synthetic exploration. Synthetic browser captures contain no real technical identifiers.

### Evidence desk and capture provenance

The local review server is read-only. It checks consistency of the supplied ledger, not authenticity of the underlying procurement source. The local evidence desk's synthetic fixture is used exclusively for browser interaction tests and screenshots; its figures are not empirical findings. Do not expose either loopback server to a network. See [capture manifest](docs/screenshots/manifest.json).

## Competition and sector research

The fifth research view distinguishes absent historical results from a separately labelled fictional demonstration. It shows tenderer reporting coverage by method, elapsed-day distributions, same-release award context and identity resolution outcomes, with separate currency views. The twelve-window historical study remains incomplete; no new empirical competition findings are asserted.

Previously acquired local packages can be analysed without any network access:

```sh
python -m procurement.competition_export --as-of 2024-06-03T23:59:59Z runs/2024-06-03/page-01.json > runs/competition-local.json
```

The output is an aggregate marked local and unverified. Input byte fingerprints are retained; raw releases, file paths and party identifiers are not. The viewer does not expose the output automatically. See [competition protocol](docs/COMPETITION_PROTOCOL.md) for denominators, fictional arithmetic checks, source limitations and publication review requirements.

## Observed lifecycle research and independent count checks

The Record histories view includes an opt-in fictional lifecycle inspector. It compares tender, award and contract versions, classifies explicit field changes and checks when award references were observed. It does not compile missing fields or infer completed stages. The local competition exporter now includes the same lifecycle diagnostics for supplied packages. See [lifecycle protocol](docs/LIFECYCLE_PROTOCOL.md).

An optional, read-only Xplora check verifies count partitions of the frozen historical record sample and synthetic lifecycle aggregates:

```sh
python -m pip install xplora==0.1.0
python -m scripts.readiness_check
```

The checks assess arithmetic and key uniqueness; no transformations are approved or applied, and no raw procurement data is accessed. The [verified Xplora run](https://github.com/LeonardLeo/Public-Procurement-Intelligence/actions/runs/49168349961) includes expected failure cases. Passing the policy does not certify completeness or authenticity.

### Recovered historical identity evidence

The [recovered identity cross-tabs](docs/evidence/identity-diagnostics-recovered.json) are now visible in the Identity & Network view. They came from a successful 9 December 2026 automated rerun whose eleven response fingerprints and original aggregate fields matched the frozen three-day study. This is not a new acquisition or the missing twelve-window competition study. The audit identified an old automatic acquisition trigger; all four source workflows now require manual dispatch with explicit confirmation of source terms and rate guidance.

## Optional field-presence profiling

```sh
python -m pip install xplora-automated-eda==0.1.0
python -m scripts.eda_profile_check
```

For already acquired local packages, use `python -m procurement.eda_profile --as-of 2024-06-03T23:59:59Z runs/2024-06-03/page-01.json`. The fixed projection separates omitted, null, invalid and present fields; no raw keys or source values enter the EDA frame. Output is local and unverified. The executed [EDA check](https://github.com/LeonardLeo/Public-Procurement-Intelligence/actions/runs/49169716200) profiles a fictional ten-release sample and three six-row historical identity-category tables separately. Category rows are not individual awards; no award-level distribution or predictive claim follows.

## Verification and accessibility

The [Phase 7 test and local browser run](https://github.com/LeonardLeo/Public-Procurement-Intelligence/actions/runs/49169516794) passed 113 numerical/route tests. A separate [axe-core accessibility audit](https://github.com/LeonardLeo/Public-Procurement-Intelligence/actions/runs/49169560639) detected no violations across 20 state/viewport checks; two rule results require manual review. This is not a WCAG certification or independent penetration test. The loopback servers are not public deployments. The latest source and capture limitations are in the project plan.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) where applicable. Independent research, not endorsed by the source publisher.

## Experimental financial reconstruction

The offline competition exporter now includes a restricted comparison of selected financial fields reconstructed from partial revisions. Omission, explicit null and conflicting timestamps are handled separately. Reconstructed values are not substituted for the conservative award observations; supplier allocation and full OCDS compilation are outside this method. See [projection protocol](docs/FINANCIAL_PROJECTION_PROTOCOL.md).

The competition desk also displays verified top-level field-presence counts from the three frozen search windows. These do not establish actual tenderer counts, valid tender objects or competition measurements.

Both local viewers share stricter loopback request checks. Frozen aggregate bytes and screenshot manifests are checked in the regression suite. These controls do not make the viewers authenticated network services or certify source authenticity.

## Consolidated verification

The default development-branch and pull-request checks run the numerical contracts, both optional integration checks, both browser suites, automated accessibility checks and screenshot provenance against one commit. Captures are published to the development branch only after all automated checks pass and only if the branch still points to that commit. The original individual diagnostic workflows remain available for targeted manual testing where GitHub permits dispatch. This does not replace independent accessibility/security review or empirical validation.
