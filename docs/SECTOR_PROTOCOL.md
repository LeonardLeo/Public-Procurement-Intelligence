# Systematic 2024 publication-cohort study

Predeclare first Monday of each calendar month of 2024 (12 daily windows, including public holidays). This is a systematic descriptive sample, not an estimate of the UK procurement population. Use existing per-day request and byte budgets. No source payloads published. Report each day's acquisition stop reason and metadata, exact identity network and tender-field completeness. Latest explicit tender object per process, tied timestamps withheld. Closed procurement method classes open/selective/limited/direct; numberOfTenderers integer zero/one/two-or-more/missing/invalid. Count missing separately; never infer bidder counts from supplier entries. Calendar duration only for valid explicit start/end, no legal minimum or breach inference.

Award sector classification uses same-release tender items' primary CPV codes. Require every item to have syntactically valid CPV code and same two-digit division; multiple, incomplete or missing stay separate. Do not count one award value in multiple divisions. Not a CPV code-list validation or inferred sector. Currency separated, HHI only allocated subset, no names, identifiers or edges published. Compare sums to baseline. Source definitions: https://standard.open-contracting.org/latest/en/schema/reference/ . No daily values added into unique spending total.

Initial run 48366338092 completed nine acquisition windows before HTTP 429 in October. Results were held in process memory and lost on exit; no empirical figures are asserted. Updated checkpoint implementation writes aggregate-only progress after each completed day, stops on HTTP/network error, and resumes only the planned prefix. Adds five-second inter-window pause. No immediate retry; manual workflow only after source availability and rate guidance are reviewed. A new CI run does not automatically restore prior artifacts; download the checkpoint and resume locally. Historical coverage remains incomplete.

## Checkpoint protocol v2

The 12 dates and descriptive sample design are unchanged. The prior in-memory loss is not recovered. V2 records a canonical SHA-256 of the aggregate checkpoint, validates its protocol and chronological prefix, bounds the checkpoint size, rejects duplicate JSON keys, and uses an exclusive local writer lock plus a flushed temporary file and atomic replacement. A checksum detects accidental corruption, not forgery or source authenticity; only resume trusted locally produced or verified CI checkpoints. V1 files are not automatically accepted because tender ambiguity semantics have changed.

The latest explicit tender timestamp determines ties: an older tie is superseded by a later explicit tender object; ties at the latest timestamp remain withheld. Missing later tender fields do not resolve earlier ties. This correction does not alter the separate conservative award-history policy.

Source requests remain paused after HTTP 429. When explicitly authorised following source terms and rate guidance review, run:

```sh
python -m procurement.wider_study --confirm-source-terms --max-windows 1 --checkpoint runs/wider-study.json
```

One window is the default. The optional manual CI run also requires affirmative terms review and starts one window only; download the aggregate artifact to resume locally. Never dispatch repeatedly to restart the same day. Review stop reasons before any continuation; no automatic retry or bypass. A stale lock after process termination requires manual verification that no writer is active before removal. Do not publish arbitrary checkpoint content. No new empirical results are claimed by this protocol change.
