# Competition and sector desk — protocol

## Evidence status

The first-Monday 2024 study is incomplete after source HTTP 429. No new requests are authorised by this phase. The three previously frozen June cohorts contain network aggregates, not the new tender cross-tabs. No empirical values for these cross-tabs can be reconstructed from those aggregates. The public competition view starts in an explicit unavailable state and requires a click to display a fictional, deterministic example. It never loads a local export.

## Analytical populations

* Process reporting: distinct accepted process identifiers from the as-of release inventory, including processes without a tender object. Quarantined release-key conflicts and releases after the cutoff do not enter this population. Latest explicit tender ties are withheld. Later omission does not erase earlier explicit observations. Invalid tender objects, absent objects and latest ties have distinct coverage reasons.
* Published tenderer count: non-negative integers only, excluding booleans. Zero is an observed count, not a missing count. A missing/invalid count is excluded from the reported-count denominator; it remains in the accepted-process denominator. One / reported is undefined when no count was reported. No count is inferred from awards or suppliers.
* Duration: explicit timezone-bearing start and end timestamps, non-negative elapsed 24-hour days. Bands are zero, (0,7), [7,30), [30,90), and [90,infinity); no legal or working-day interpretation.
* Monetary award context: latest included explicit active award observations from the conservative core, partitioned by currency, same-release method, tenderer-count category and CPV division. Missing, invalid and multiple item classifications remain separate as defined in the sector protocol. No future tender context, cross-currency totals or fractional joint-supplier allocation.
* Identity: fixed buyer/supplier reason labels from the exact identity policy; no source identifiers emitted.

Monetary and process partitions are reconciled independently. These are not measures of market competition, expenditure or legal compliance.

## Fictional arithmetic oracle

Eight accepted fictional processes: five observed tender objects, one missing object, one invalid object, one latest tie. Three published tenderer counts (37.5%), including one zero. Seven included awards: GBP 700 observed, GBP 400 allocated, EUR 50 observed and allocated. An earlier GBP 100 award has one tenderer in its same-release context; the later tender for that process reports multiple tenderers. This demonstrates why the two populations must not be combined. Five valid elapsed durations: zero once, under seven twice, seven to under thirty twice.

These values are synthetic test expectations, not results from public procurement records.

## Offline workflow

Use previously acquired files only:

```sh
python -m procurement.competition_export --as-of 2024-06-03T23:59:59Z runs/2024-06-03/page-01.json > runs/competition-local.json
```

The exporter reads 1–12 files, with existing per-file and total byte budgets, rejects repeated bytes, duplicate JSON keys and non-finite constants, and emits an aggregate marked local_unverified_aggregate. SHA-256 verifies byte identity, not authenticity. The output contains no input paths, party identifiers or raw releases. Source rights, actual coverage, disclosure risk and publication eligibility require review. Do not copy local exports into public evidence automatically. The historic checkpoint v2 format is unchanged; this extension is a separate offline research path.

The core's existing numeric parsing, timestamp acceptance, syntactic CPV rule and conservative award-history limitations remain unchanged. A verified real-data study and independent review are still required before claiming empirical competition findings.
