# R98 R30 model replacement: native upstream source review / A05 (research only)

New named closure scope R01-03, R06-02, R08-03, R11-03 / A05. This is a fixed-source review, not runtime equivalence, a new weight admission, formal P13 closure, or a model migration run. No current stable source or runtime configuration is changed. Based on R2 original APP source candidate Mintplex-Labs/anything-llm commit 6addb45d6659a573e35d7b33794d2e9e81c7e0ba; direct GitHub fixed-tree and source reads. Exact inherited deployed build and all modifications still need separate mapping.

| Fixed upstream path | Git blob SHA | Actual source observation |
|---|---|---|
| LICENSE | cc42d1d080250fb38c47b81ed8f9fb1d64dc2965 | MIT, Mintplex Labs Inc.; retain copyright and permission notice; not a clearance of dependencies/weights |
| server/utils/EmbeddingEngines/native/constants.js | 76c4d96c3ce7cf5f98c0355afc541dea9312262c | Three native choices: Xenova/all-MiniLM-L6-v2, Xenova/nomic-embed-text-v1, MintplexLabs/multilingual-e5-small; E5 uses passage/query prefixes |
| server/utils/EmbeddingEngines/native/index.js | 763b7b9ad5c19905d3a0d1ef304e62c4011f518a | Lines 68–72,105–107 unsupported EMBEDDING_MODEL_PREF falls back to default; model cache keyed by model; remote fallback host exists; native list is not arbitrary publisher ID support |
| server/utils/helpers/index.js | 15f6932fa0cefeabfed86f13ae36fcde5b0be1ec | Lines 314–363 chooses embedding engine; default native |
| server/utils/helpers/updateENV.js | a443737ef5568f858364882e7e835f27e4dfb27b | Lines 262–273 engine/model preferences trigger handleVectorStoreReset; model preference also may trigger download; reset calls 1438/1451/1469 |
| server/utils/vectorStore/resetAllVectorStores.js | 41b44914aef001ccff699bc608534efacbc1afde | Lines 18–44 purge vector cache, delete document vector records and document associations, reset/drop namespaces; not non-destructive migration |
| server/models/documents.js | ba7e6db9eb3ef9a9d4ad635e124e8d5b3f9ea654 | Lines 41–44 deleteMany workspace_documents; addDocuments at 85 and vectorization at157; no evidence original uploaded files deleted by reset, no such claim |
| server/models/vectors.js | 3653303da24ff31b0b20ae386ac9fc7f446e3826 | Lines 68–70 deleteMany document_vectors |
| server/utils/vectorDbProviders/lance/index.js | d3f6e0e4b3ee783630a9fe4564ade59b33ffcd67 | Workspace namespace search and native collection operations, STORAGE_DIR separate path |
| server/utils/EmbeddingWorkerManager.js | 88eee1a2a594d071c770b8b2e2f45e9fd383b766 | Native per-workspace worker management |
| server/jobs/embedding-worker.js | 29f45ff2dabc46e09f191a535652abdbe5261876 | Actual native addDocumentToNamespace path line108–112 |

Source URLs use https://github.com/Mintplex-Labs/anything-llm/blob/6addb45d6659a573e35d7b33794d2e9e81c7e0ba/ followed by each path. This records fixed source evidence; no new upstream files copied to the production build and no assertion current patched runtime has this exact behavior. Exact license scope and final path provenance remain open.

## Candidate and preservation decision
The native publisher ID MintplexLabs/multilingual-e5-small was not in the previous eight metadata screen. The fixed source directly identifies it with intfloat E5 model card and native prefix handling. It is an additional research candidate, not equivalent to upstream intfloat weights or the Xenova conversion, not admitted. Separate read-only metadata workflow adapted from the previous diagnostic .github/workflows/r98-r30-alternative-model-screen.yml at 313ab31be973fc87f436d6a35cdb68c5c3e90607 (blob bec1af81cfa1664ad2202472d3ddd58ef7826025), changing only the candidate ID, name/path and output labels. No download of model payload, no secret, no inference, no production change. Raw GET and immutable revision evidence, not proof of scan clearance. Diagnostic adapter is not a production P13 acceptance.

Do not use the native global settings/reset path against an active memory store as a migration. Prior to any authorized change, preserve consistent raw text, project and workspace identity, document relationships, vector and cache metadata, model identity and index version in a verified separate backup. Evaluate qualified fixed model assets in a distinct test store; explicitly reject unknown configuration instead of silently selecting the default; verify actual runtime uses the intended admitted model and approved network restrictions. No production switch without independent acceptance and authorization. A05 requires real same-corpus semantic comparison, rebuild from original text, project boundary/identity preservation and failed-cutover rollback. No such functional result claimed here. R30 historic original and candidate51 gate unchanged. No R99.
