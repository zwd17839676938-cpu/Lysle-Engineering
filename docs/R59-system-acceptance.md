# R59 system acceptance ledger (reconstructed and verified in R60)

Baseline: V1.8.0; retain R1–R59 evidence. This ledger records historical R59 outcomes, not a production release.

## Verified GitHub terminal jobs

| Run | Commit | Result |
|---|---|---|
| [49023154686](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/49023154686) | 4b0cead11f5b49b4c8fdc28b0e0001a06a7bcfba | verify job 150789335648 success, 94 steps |
| [49023160915](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/49023160915) | b380e0c79a01dbb092b467139d52aa268203836e | preflight success, package job 150789395977 failure at step 21 |
| [49023210916](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/49023210916) | 170103cb580e34b30efc79520282384571ca1f89 | plan, five audit shards and aggregate success |

The failed package log reports 2128 original and actual graph paths, no missing or added paths, 34 changed paths, 24 selected identities. The actual failed assertion is in the second scan Python block, line 14: `assert len(new)<258 and not introduced`. Its two conditions must be independently measured; no gate relaxation. AnythingLLM cross-spawn is not accepted. The OS candidate aggregate reports 10 original identities, 3 zero-match candidates, 7 remaining affected, 0 runtime repairs applied; signed availability and installation remain unproven.

## Inherited reported evidence (not all bytes independently reread in R60)

- 28 npm repairs (23 AnythingLLM, 4 Node-RED, 1 Renovate), 3 Go components, 46 OS source packages / 85 binary targets; joint run 94 steps.
- npm/Go: 343 original matches, 249 remaining, 94 removed, zero introduced. OS: 596 identities rescanned, 3535 remaining matches, 130 affected; 269 original matches removed by installation, 6 identity deduplications and net 98 database changes not counted as installation fixes.
- 53/53 license gaps mapped to sources; full distribution obligations not cleared. Credential classification not complete; never publish actual credential material.
- V01–V08 stage evidence 8/8; formal functional acceptance 0/78, formal system acceptance 0/8. No final unified delivery.

## Urgent asset preservation check in R60

GitHub per-run artifact metadata confirms the five original ZIPs are still unexpired and match the exact expected byte counts and SHA256 in `manifests/r55-owner-original-artifacts.json`. Earliest expiry 2026-12-16T21:58:44Z. Nine existing draft releases and their 57 assets remain present. The five corresponding draft asset metadata digests differ from the original outer Actions ZIP digests; not proof of byte-identical original backups. No new permanent copy or new public distribution is claimed. Preserve Owner-only authorized backup path; never bypass access controls or distribute uncleared packages. Existing stable assets remain unchanged.

## Next gate

Diagnose exact scan predicates and newly introduced advisories against the original snapshot, preserve all original gates, then validate the candidate and only then promote to joint run. Independently validate signed OS candidates and exact recovery assets. Production Owner/device and formal system acceptance remain open.
