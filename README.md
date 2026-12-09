# Public Procurement Intelligence

A research workbench for understanding published procurement notices, supplier concentration and the evidence behind procurement timelines. The first implementation is a conservative OCDS award-observation engine, not a full procurement record compiler.

Run the synthetic contract tests (Python 3.11+):

```sh
python -m unittest discover -s tests -v
```

Review source terms before acquiring the fixed initial publication window:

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

The local review server is read-only. It checks consistency of the supplied ledger, not authenticity of the underlying procurement source. The synthetic fixture is used exclusively for browser interaction tests and screenshots; its figures are not empirical findings. Do not expose either loopback server to a network. See [capture manifest](docs/screenshots/manifest.json).
