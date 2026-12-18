# Source recovery and empirical validation

Source acquisition remains paused. The 9 December 2026 study stopped with HTTP 429 after logging nine completed windows. No completed aggregate or original record payloads are available from the run. The 49 retained Actions artifacts inspected at the release review contained no original source pages or wider-study aggregates.

The official [open contracting guidance](https://www.gov.uk/government/publications/open-contracting) documents the JSON search and record interfaces and the publisher's historical OCDS implementation limitations. Its specific search API help link could not be accessed during review. [Government procurement guidance](https://www.gov.uk/government/publications/procurement-and-contracting-transparency-requirements-guidance) identifies ContractsFinder@crowncommercial.gov.uk as the service support contact.

## Provider clarification (draft, not sent)

Subject: Contracts Finder public OCDS API research access and rate guidance

Hello,

I am conducting a bounded historical research study of Contracts Finder's public OCDS search and record interfaces. On 9 December 2026, the search API returned HTTP 429 during a study of the first Mondays of 2024. I stopped the acquisition and have not resumed it.

Could you confirm the current permitted request rate, any required waiting period or other conditions for resuming after throttling, and whether there is an approved bulk export of the original JSON release packages and record histories for this historical period? I would also appreciate clarification of the published partial-update and explicit-null semantics, including any relevant OCDS version or extension differences.

The study retains only aggregate outputs for publication; no personal contact information or linked documents are required.

Thank you.

## If the original pages are available locally

For the exact 3 June 2024 page bytes, in original page order:

```sh
python -m procurement.frozen_revalidation --day 2024-06-03 runs/2024-06-03/page-01.json runs/2024-06-03/page-02.json runs/2024-06-03/page-03.json runs/2024-06-03/page-04.json > runs/revalidated-2024-06-03.json
```

The same procedure supports 4 and 5 June. The frozen cohort manifests give the expected page counts and hashes. Missing, reordered, changed or repeated pages are rejected; metadata, schema, conservative award/network and identity aggregates must exactly reproduce before any new diagnostics are emitted. Output stays local pending rights, disclosure and methodological review. This validates consistency with the frozen search sample, not source authenticity, full record coverage or the twelve-window study. The source pause is not lifted by obtaining a local copy.

Original record histories, if separately available, must be validated through a source-specific record-history comparison and explicit version/extension review before claiming full compilation. Do not treat a search release package as a complete record.

The owner approved the Bounded Research Edition on 13 December 2026. Wider study and full compilation are deferred to future research; this protocol remains the recovery path for those milestones. The approval does not authorise renewed source access or publication of local inputs.
