# R84 system acceptance checkpoint

V1.8.0 and R1–R83 inherited. Original repository and stable accepted artifacts retained. No production deployment, paid resource purchase, replacement business logic, or lowered safety gate. Account billing not independently verified. Final unified source delivery remains pending.

## R83 terminal reconciliation
All three recorded runs terminal: one success and two failures. Eight returned jobs: six successful, two failed.
- 49351628989 /151874197444 failed at native replacement Sharp probe; 64 successful steps, one failure, 45 skipped. Actual loader diagnostics identify libexif.so.12, libwebpdemux.so.2 and liborc-0.4.so.0 absent. First Sharp loader error explicitly reports libexif.so.12. Artifact 16791193350. Authenticated builder had installed libexif12 0.6.24-1ubuntu0.24.04.1, libwebpdemux2 1.3.2-0.4build3 and liborc-0.4-0t64 1:0.4.38-1ubuntu0.1. Full application relink and exact binary reproduction not proven.
- 49354129174 /151883181814 failed at root manifest comparison before graft; 66 successful, one failed, 44 skipped. Actual cmp EOF at byte 4158 line 138. Exact semantic equality and cause of byte discrepancy not established. Artifact 16792662062. MCP independent candidate remains valid evidence, not accepted as repair41.
- 49354393428 /151889213869 aggregate success; plan, four shards and aggregate all passed. Seven source identities, all seven remain affected, zero eligible partial repairs, zero projected removals, zero projected introductions, zero runtime repairs. Artifact 16792741522. No installation or formal OS repair credited for these seven versions.

## R84 actual repository changes and runs
| Commit | Run | Observed state |
|---|---|---|
| ac9fc221f694084eb1593e375d20aa8af32c7920 | 49357164484 | In progress at last query; no terminal acceptance |
| 821b9a48eb76b71e7a1a6883df03652bd4e8d814 | 49357515138 | Failure, no returned jobs |
| 79bd513061067e5ecb508ff8e249b6f693afd2b7 | 49357651058 | Failure, no returned jobs |
| 5683bd988bcb50e1c635ea003a6c1a1c09404c26 | 49357863210 | Failure, no returned jobs |
| 6694ec1d34bcb1e404e7529f18832e284390d894 | 49357980893 | Failure, no returned jobs |

R84 MCP workflow r84-mcp-root-manifest-joint.yml anchors original application root bytes against original verified build manifest and independent native manifest bytes against combined candidate artifact, compares exact parsed content with duplicate-key rejection and retains digests and differing top-level keys without rewriting root manifest. Post-graft root byte equality, previous frozen lock, exact dependency graph, physical inventory and full joint gates retained. Candidate not promoted before full success.

R84 LGPL first workflow attempted authenticated exact-package extraction and candidate library hash comparison. A string-replacement expansion accidentally duplicated workflow text; this is a confirmed authored definition flaw. R84 corrected definition with function replacement and verified line count; subsequent minimal original-workflow extension and small standalone signed-package/ELF-SONAME proof also returned terminal failures with no jobs. Their precise definition or dispatch failure causes are not available in returned job data. No claim any of these four runs acquired or installed dependencies. Keep all original failure evidence. Need actual workflow definition/dispatch diagnostics and successful native execution before relink acceptance. Private library directory approach preserves original dpkg inventory but must separately account for copied libraries in security and distribution scope. No distribution clearance.

## Formal inherited baseline
40 npm repairs, 456 observed same-snapshot removals, 178 remaining npm/Go matches, 3 Go repairs, 54 OS sources/120 targets, 3513 remaining OS matches. MCP combined candidate: 2177 paths, 922 physical identities, 2285 scan identities, 170 remaining, eight fewer matches, zero introduced. Not formal repair41. Seven signed candidates gave zero reductions. 127 OS source identities/280 binary targets remain. No new formal repair count.

## Remaining formal gates
Body-parser1.20.9 strict logical discrepancy (8 paths), 2088 physical declarations with zero unexpected resolution changes retained; 15 minimatch blockers unchanged. Historical credential gate closed; 60 unresolved ledger retained, production credential revocation/rotation not proven. LGPL source/distribution 53 obligations not closed, exact original ELF reproduction0/2. 43 missing original ZIPs, 0/43 recovered; Release403/GHCR migration unresolved. Formal Owner/trusted device, production isolation, eight centers/five memories full acceptance, complete autonomous evolution, physical Android tests, self-contained installation and final unified delivery remain incomplete. Stage evidence V01–V08 8/8; formal functional acceptance0/78, formal end-to-end0/8. No claim all actual failures repaired.
