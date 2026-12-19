# R98 upstream scan recovery request (draft; not submitted)

Recipient: security@huggingface.co (official security contact: https://huggingface.co/docs/hub/security)

Subject: Historical pinned model revisions: incomplete security scans and absent file-level metadata

Hello Hugging Face Security team,

We are validating pinned public model revisions of Xenova/all-MiniLM-L6-v2 without changing the model or publishing private assets.

On 2026-12-19, the documented model-info endpoint with securityStatus=true and blobs=true returned HTTP 200 and the exact requested SHA for both revisions:

- 751bff37182d3f1213fa05d7196b954e230abad9 (13:58:12.655754 UTC; 8 ONNX files; response SHA256 41e6dce4ed12a48880e2e2c6ece3fd149154026b8b96eb69df0829c383d3bcf3)
- cb3d680149bf9a3209564e1b27ab3bb355b65707 (13:58:13.774356 UTC; 4 ONNX files; response SHA256 89734003436094b2655db51f85d5a6887681405bb1e6358c13eb1093e56aa205)

Both responses contain securityRepoStatus.scansDone=false and filesWithIssues=[]. Expanded file tree responses have also omitted securityFileStatus for all 12 ONNX records. Historical raw API response digests and model file identities are preserved separately; the historical payloads are not being treated as a current scan.

Reproduction endpoints:
https://huggingface.co/api/models/Xenova/all-MiniLM-L6-v2/revision/751bff37182d3f1213fa05d7196b954e230abad9?securityStatus=true&blobs=true
https://huggingface.co/api/models/Xenova/all-MiniLM-L6-v2/revision/cb3d680149bf9a3209564e1b27ab3bb355b65707?securityStatus=true&blobs=true

Could you please confirm whether security scanning of these exact historical revisions is pending, failed, or no longer supported? Is there an official way to request a rescan of the unchanged revisions, or retrieve authenticated current file-level scanner results? We are not the publisher and will not create commits, change the public model, or infer safety from an empty issues array.

Thank you.

Engineering gate: retain the exact historical response and 28-file manifest gates, require the existing current file-level gate; no repository-level status substitution, no scan status fabrication, no private weights/credentials attached. A support reply is not itself a successful scan. The official malware scanning documentation (https://huggingface.co/docs/hub/security-malware) describes commit-triggered scanning and missing badges; no documented public historical-revision rescan API has been established. This draft has not been sent.
