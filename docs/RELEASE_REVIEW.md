# Release readiness review

## Decision

Hold release against the existing master plan. The current workbench is useful as a bounded, offline research instrument, but the full empirical study and publisher-specific compilation remain incomplete. A narrower first release would need explicit owner approval to amend the scope; it must not be represented as completing the original plan.

## Three preparatory review rounds

These are separate review passes of the current implementation, not three independent external reviewers or final acceptance.

### 1. Research and numerical evidence

The five frozen aggregate files were checked against each other using a separately implemented JavaScript integer-pence reconciliation. All 77 assertions passed, including the 11 page fingerprints, observed/allocated/both-identified values, the 18 joint identity categories, release count partitions, and the 19-record/44-as-of-release reference comparison with ten matched awards. The checks validate published aggregate relationships only; they cannot validate the unavailable underlying records. The original reference library's whole-object null discrepancy remains open.

The 9 December systematic study (run 48366338092) logged completed windows for January through September, then HTTP 429. Its logs contain dates, not the analytical output. The repository artifact inventory contained 49 artifacts at the audit, none holding raw source packages or that wider aggregate. No wider-study values can be recovered from these artifacts. Existing frozen search-page results are not substitutes for complete record histories.

### 2. Engineering, security and reproducibility

The consolidated capture job 49170793709 passed 133 numerical tests, including frozen evidence/capture integrity and shared loopback boundary tests, before failing at a CSP-incompatible keyboard polling expression. The application policy was not weakened. Commit c17c1ddce76a478b6c592d20afea8985e9b8d87b corrected the test and consolidated CI. Run 49171272727 was still queued at this review. Earlier complete browser run 49170376384 passed 126 tests and 28 research viewport checks; 49169516794 passed 113 tests and the four local review widths. Both Xplora integrations have passed separately.

The new offline exact-byte revalidation command rejects missing, reordered or changed pages and differences in original schema, network or identity aggregates before reporting new diagnostics. Its implementation and additional synthetic tests require execution on the latest revision; no genuine source payloads were available. A financial projection edge case involving an unknown or explicitly removed currency was also tightened. Independent penetration testing is outstanding; local loopback clients remain within the trust boundary, and these servers must never be exposed on a network.

### 3. Usability, accessibility and documentation

The published desktop overview and mobile competition captures from Phase 7 were inspected again, alongside earlier desktop network and mobile lifecycle inspections. Clear evidence labels, source limitations and conditional concentration are visible. The Phase 7 mobile competition screenshot predates the historical field-presence addition. The newer consolidated browser run and regenerated captures must pass before assessing the current interface. Earlier axe-core verification had 20 checks, zero detected violations and two manual-review results. The native keyboard test and manual screen-reader review remain separate gates. Documentation now separates a quick start, empirical evidence and experimental methods.

## Acceptance matrix

| Gate | Position |
| --- | --- |
| Frozen evidence consistency | 77 separate aggregate assertions passed |
| Numerical/security regression | 133 tests passed on pre-consolidation revision |
| Latest consolidated CI | Queued at review; not accepted |
| Real historical competition/lifecycle research | Blocked: original packages unavailable |
| Full publisher-specific compilation | Blocked: original record histories unavailable and reference discrepancy |
| Systematic twelve-window study | Blocked: provider guidance and missing aggregates |
| Independent security review | Outstanding |
| Manual accessibility review | Outstanding |
| Latest screenshots | Await consolidated successful publication and inspection |
| Software licence | Recommend Apache-2.0 for original software only; owner decision pending |
| Final three independent critical reviews and 18/20 | Outstanding |
| Main merge/release | Not authorised |

Provisional score remains 16.50/20 (analytical depth 3.25, engineering 3.50, practical usefulness 3.00, visual design 3.25, documentation 3.50; each out of four). Do not score unexecuted work or a narrower scope as full completion.

## External source resolution

See [source recovery instructions](SOURCE_RECOVERY.md). Do not retry the service, change hosts, use a mirror or switch datasets to evade access restrictions. The owner can provide original locally retained pages, obtain provider guidance, or expressly approve a narrower research scope. No data acquisition, external message, licence grant or release is authorised by this review.

## Manual review handoff

Use a clean local checkout. Run both viewers as documented in the README. Test keyboard-only navigation and focus order, skip-link and visible focus, native scrolling in named table regions, zoom/reflow, and screen-reader announcements for view changes, selections and empty results. Record browser and assistive technology versions, state, expected/actual behaviour and failure evidence. Examine the outstanding axe-core targets from the consolidated artifact. Review the local server trust boundary, dependency integrity, data handling and provenance separately. The final reviewers must use the same verified commit and explicitly record their findings before owner acceptance.
