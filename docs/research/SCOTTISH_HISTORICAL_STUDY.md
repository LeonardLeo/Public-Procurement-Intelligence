# Scottish historical notice study

Independent of the frozen Contracts Finder research and the planned Find a Tender study. Ten owner-supplied Scottish Government OCDS 1.1 exports, declaring the EU extension and Open Government Licence v3, were processed offline on 31 December 2026. The package metadata is a declaration, not independent authentication, coverage confirmation or a rights determination. All ten byte fingerprints are in the aggregate report. No raw release data or private identifiers are stored here.

## Results

| Population | 2024 | 2025 |
|---|---:|---:|
| January tender releases | 81 | 97 |
| Distinct January tender processes | 80 | 97 |
| January–April award-stage releases | 542 | 487 |
| Exact tender-to-award OCID matches per cohort | 30 | 30 |
| January tender processes excluded for cross-year overlap | 5 | 0 |
| Eligible predictive labels | 0 | 0 |
| Distinct observed contract keys in full award lists | 891 | 920 |
| Ambiguous or malformed contract keys withheld | 7 | 4 |
| Latest explicit active contracts with unique same-release award link | 884 | 916 |
| Linked active contracts with missing or invalid value | 40 | 0 |
| Accepted award releases with lot bid-count measure | 486 | 435 |
| Accepted award releases without statistics | 56 | 52 |
| Lot bid-count observations (including revisions) | 909 | 936 |
| Distinct process-lot keys | 892 | 924 |
| Latest lot keys withheld for ambiguity | 7 | 3 |
| Latest eligible lot keys reporting one bid | 210 | 205 |
| Latest eligible lot keys reporting multiple bids | 675 | 716 |

Seven process identifiers occur across the two full year populations; five are January 2024 tender candidates. No exact match is lost by that exclusion. The 90-day eligibility boundary is 31 January 2024 and 30 January 2025; 11 January 2025 candidates are immature. Neither award list contains explicit active award status. Linked active **contracts** are not active awards, and cannot supply the existing prediction labels. Supplier references in the linked contracts have no resolvable exact scheme/identifier under the existing method. No model was fitted.

The latest eligible contract values, grouped by their original reported currency:

| Currency | 2024 (count; value) | 2025 (count; value) |
|---|---:|---:|
| GBP | 842; 6,344,802,661.64 | 910; 7,620,371,482.93 |
| USD | 2; 494,322.24 | 3; 5,579,350.84 |
| EUR | none | 2; 1,453,016.0 |
| USN | none | 1; 284,600.0 |

The adapter checks syntactic three-letter currencies, not currency validity or exchange rates. USN is retained as reported, not assumed to be USD. These are published contract-value observations, not expenditure, annual totals, market size or sums of individual lot estimates. All-award-list values include processes outside the January tender cohort. Candidate-only contract and bid summaries are separately reported through April, not restricted to the 90-day model window.

A bid count is a publisher-reported lot statistic, not a verified distinct bidder count. A missing statistic is not zero. Repeated key observations are not independent; latest explicit observations require a unique same-release tender lot, and ambiguous or malformed histories are withheld. No comparison of market competition, causal inference, legal compliance or supplier misconduct is supported by these windows.

## Reproduce

Use the existing historical intake command documented in [HISTORICAL_COHORT_INTAKE.md](HISTORICAL_COHORT_INTAKE.md) with the explicit `--scottish` flag and the actual ten local exports. The flag checks the declared Scottish profile separately and refuses unrelated profiles. The generic route refuses this Scottish profile to avoid silently treating it as Find a Tender.

The aggregate output is preserved as [scottish-history-2024-2025.json](scottish-history-2024-2025.json). To independently verify it against originals, run:

```sh
python -m scripts.revalidate_scottish_history docs/research/scottish-history-2024-2025.json <ten-original-files-in-report-input-order>
```

Input order for this independent oracle is 2024 January award, January tender, February–April awards, followed by the analogous 2025 sequence. It checks exact bytes, release/process counts, explicit status absence, revision groupings, lot observations and Decimal currency totals directly against the original JSON, without importing the production analysis functions. All ten slot checks and both year-population reconciliations passed locally. The oracle is specific to this preserved sample, not a general Scottish compiler.

The study does not resolve publisher compilation semantics, complete acquisition coverage, the original twelve-window Contracts Finder study or independent security/accessibility gates. No change to the initial edition scope, UI, or publication approval.
