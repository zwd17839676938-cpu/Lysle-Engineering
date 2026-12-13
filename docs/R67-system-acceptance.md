# R67 system acceptance ledger
V1.8.0, inherits R1–R66. No original application business logic introduced, stable assets not replaced, no extra paid resources or weakened final acceptance. 
## R66 terminal reconciliation
18 terminal runs: 11 successes, 7 failures; five execution failures superseded; two security gate failures unresolved. R66 ledger amended at ffcf39368ac6eadbebe09c9519579b58aa94261f.
- 49135043559 / 151146736493, artifact 16685612857: 32 npm risk repairs and one supporting jwa, 237 matches, 50 affected; 54 OS sources/120 binaries; joint model and encrypted recovery checks passed.
- 49135683909 / 151148835276, artifact 16685845935: native 2128 paths, 45 changed paths, 30 selected identities including two supporting jwa; 236 matches, 49 affected.
- 49135822865 / 151149219342, artifact 16686456344: 33 npm risk repairs and two supporting dependencies, 3 Go, 54 OS sources; 95 successful executed steps, one failure-only diagnostic skip; 2281 npm/Go identities, 236 matches, 49 affected, zero introduced. Exact source-backed model answers before and after independent encrypted recovery passed.
- 49136385934 / 151151005305, artifact 16685329927: 127 affected OS source identities, 280 binary targets, two later signed gnupg2 versions. 
- 49136490041 / 151151342653, artifact 16685860759: form-data/hasown preflight successful but zero eligible, exact root declaration blocker.
## R67 measured run checkpoint
| Run | Actual checkpoint | Evidence |
|---|---|---|
| 49143603865 | success | 16688058957, fresh public npm/Go database, 2281/2281 identities, 236 matches, 49 affected, no database additions/removals |
| 49143635123 | success, candidate blocked | 16688742422, exact root constraint was a resolution not a direct dependency; zero eligible |
| 49143671289 | success | 16688841762, both signed gnupg2 versions scanned against full retained matching shard; two affected |
| 49143900889 | success | 16689210224, exact root and lock constraints, including existing graphql-request form-data 3.0.4 exception |
| 49143928275 | success | 16689130880, Ubuntu 24.04 gnupg2 2->2 and Ubuntu 26.04 1->1 matches, no removed or introduced advisory IDs, no repair counted |
| 49143973799 | success | 16688238839, form-data 4.0.4->4.0.6 and hasown 2.0.2->2.0.4, exact resolution change, two lock blocks, 14 projected paths, 2279 global identities, 235 matches in both databases, zero introduced |
| 49144056957 | success | 16689131125, DOMPurify 3.3.3->3.5.0, identical optional type dependency in both publisher manifests, one root pin and one lock block, 217 independent candidate matches, zero introduced |
| 49144216147 | running, native build step 31 | actual form-data/hasown candidate build; target 235 matches; not promoted |
| 49144280662 | running, native success gate | 34 npm risk repair joint test; retains full OS and runtime gates |
| 49144347476 | running, restore baseline step 26 | combined form-data/hasown and DOMPurify native build, 15 projected path changes, target 216 matches |
| 49144406220 | running, native success gate | 35 npm risk repair joint test; retains full OS and runtime gates |
| 49144444953 | success | 16688118567, 45 original combinations, 15 blockers, 145 prior second-level queries, all 60 previously screened second-ancestor candidate records examined, 70 third-level queries across 17 registry packages; zero independently eligible combinations; not an exhaustive Cartesian search |
| 49144502846 | security gate failed | 16688773411, R64 13 and R66 18 log archives scanned; 344 history, 336 current, 12 new range, R64 5 unresolved log matches (previous 10 on earlier scope; no proven clearance), R66 15 unresolved; 2298 pinned action references, 0 unpinned; no raw values or locations exported |
| 49144621909 | success | 16688652416, two exact publisher ELFs and two toolchain declarations; both compiler metadata, one build ID, zero original pinned base digests; no exact binary reconstruction |
| 49144645101 | success | 16687969554, 488 live nonexpired Actions assets, 43 missing original digests, zero exact matches |
| 49144734461 | running | accepted 33-risk native frozen offline rebuild from original base with separately acquired cache, no network during reinstall or patch; target 2128 paths and frozen hashes. Does not prove full self-contained OS install. |
## Remaining gates
Accepted scope remains 33 npm risk repairs plus two supporting dependencies, 3 Go, 54 OS sources/120 binaries; 236 npm/Go matches, 49 affected; 3513 OS matches, 127 affected. 398 cumulative observed removals (107 npm/Go + 291 OS), not unique CVEs. 20 projected further removals not promoted. Official 647 mapped records retained, two newly signed candidates have no same-snapshot reductions. 53 license origins, 28 extracted archives and five replayed patches retained; original mutable toolchain environment and exact binary rebuild not recovered, complete corresponding source redistribution/relinking obligations unproven. Original five assets and four functional offline probes retained; independent complete repaired system installation not proven. 43 historical originals remain unrecovered. Authorized connector sees 9 drafts / 57 assets, no public releases; Actions read identity sees none. Ruleset 29364723 active, no bypass, deletion/non-fast-forward forbidden. Draft binary authorization 403/GHCR migration unresolved, no bypass or publication. Local container could not be opened during R67, conclusions based on actual CI logs and checksum gates, not independent local revalidation. Formal Owner/trusted device, production isolation, Android physical device and final delivery remain open; V01–V08 stage evidence 8/8, formal acceptance 0/78, 0/8. 
Checkpoint: 16 new workflows, 10 successes, 1 security gate failure, 5 running. Prior ledger update and this new ledger are additional commits.
