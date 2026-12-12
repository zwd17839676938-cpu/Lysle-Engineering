# R61 system acceptance ledger (verified in R62)
Baseline V1.8.0; retain R1–R61. This is test-environment evidence, not production acceptance.

## Terminal engineering results
- R60 six specialized runs: five successes, one failure (49031451486, incorrect artifact input name at step 34), none running.
- R61 corrected historical input name and unique output name without weakening gates; commit 6d00dfadc694494ca0c3509f97cbb9508e1e0e64.
- R61 joint run 49032620452 / job 150819964522: success, 93 successful steps and one skipped failure-only diagnostics step. Artifact 16641444714. 29 npm, 3 Go, 46 OS source repairs; 2285 npm/Go identities, 343 baseline matches, 246 remaining, 97 removed, zero introduced, 53 affected. Test environment native inference, independent restricted identity, experience ingestion and exact source-backed answers before and after encrypted recovery passed.
- R60 ten-candidate signed OS installation run 49031561039 / job 150816540162: success, 15 steps, 54 source identities and 120 binary targets installed. Artifact 16641452040. Full independent rescan and joint runtime for the expanded scope remain open.
- Prior complete OS scope: 596 identities, 3535 matches on updated snapshot, 130 affected; 269 original matches removed by installation; 6 identity deduplications not counted as installation fixes. 366 combined original match removals in the last joint scope. Ten candidate reductions (22 on updated snapshot) not counted as completed whole-scope reductions.
- R61 CodeQL run 49032618976 succeeded, not a credential clearance.

## Asset recovery
R61 independent Library retrieval returned all five file references; four complete byte/hash/CRC verified. R30 retrieval measured 331350016 bytes vs expected 454818049. R62 repeated independent retrieval from the same existing Library snapshot into a new directory; actual bytes 454818049, SHA256 d633ffe20ce0df23dbd3680bebd4a5741a9eff577ee0c466dfb95d7ae7b93f64, ZIP CRC passes, 29 entries. No overwrite or public publication; prior truncation cause not established. No claim of permanent retention or resolved draft release 403.

## Outstanding gates
54-source full-scope re-scan and joint runtime; remaining npm/Go and OS risk; exact distro mapping; historical credential classification; license distribution obligations; original historical missing asset recovery; authorized GHCR migration. Formal Owner and trusted device, physical Android, production isolation, all 78 functions and V01–V08 remain open. Phase evidence 8/8; formal functional acceptance 0/78, formal system acceptance 0/8. No final unified delivery.
