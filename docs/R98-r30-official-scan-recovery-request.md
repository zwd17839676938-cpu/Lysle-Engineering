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

Follow-up reproduction (2026-12-19 UTC; all four requests HTTP 200):

| Fixed revision | UTC retrieval | Endpoint | Raw response SHA256 |
|---|---|---|---|
| 751bff37182d3f1213fa05d7196b954e230abad9 | 20:25:50.098462 | model-info | 41e6dce4ed12a48880e2e2c6ece3fd149154026b8b96eb69df0829c383d3bcf3 |
| 751bff37182d3f1213fa05d7196b954e230abad9 | 20:25:51.249635 | expanded onnx tree | 43d23d519a81c6c4c35459bed493f5418c901a3b1b070db45ffd0d045b41e42e |
| cb3d680149bf9a3209564e1b27ab3bb355b65707 | 20:25:51.682342 | model-info | 89734003436094b2655db51f85d5a6887681405bb1e6358c13eb1093e56aa205 |
| cb3d680149bf9a3209564e1b27ab3bb355b65707 | 20:25:52.757117 | expanded onnx tree | 658766e5d42f1e4cbbcb64285666328bb6bb24b3e3f85dbae72b3578daa5e304 |

The expanded tree endpoints are https://huggingface.co/api/models/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9/onnx?expand=true and https://huggingface.co/api/models/Xenova/all-MiniLM-L6-v2/tree/cb3d680149bf9a3209564e1b27ab3bb355b65707/onnx?expand=true. Both model-info responses still report scansDone=false and filesWithIssues=[], with matching revision identities; all 8+4 ONNX records lack usable securityFileStatus. The two model-info response byte digests are unchanged from 13:58 UTC. This is a new retrieval of public metadata, not a rescan or a safety assertion. We would appreciate guidance on official recovery/rescan for these exact immutable revisions and authenticated file-level results. No credentials or private model bytes are included.

Thank you.

Engineering gate: retain the exact historical response and 28-file manifest gates, require the existing current file-level gate; no repository-level status substitution, no scan status fabrication, no private weights/credentials attached. A support reply is not itself a successful scan. The official malware scanning documentation (https://huggingface.co/docs/hub/security-malware) describes commit-triggered scanning and missing badges; no documented public historical-revision rescan API has been established. This draft has not been sent.

## Additional upstream reproduction (2026-12-20 UTC; draft remains unsent)

Fresh unauthenticated public GETs in diagnostic run 50562615901 (artifact 17340076054, ZIP SHA256 388e8bc94702d6d5ae6fb45c6090976ee68cce63e01865bec4cd37acd4488e3a) returned HTTP 200 on all four endpoints already listed above:

| Fixed revision | UTC retrieval | Endpoint | Raw response SHA256 |
|---|---|---|---|
| 751bff37182d3f1213fa05d7196b954e230abad9 | 01:02:17.697335 | model-info | 41e6dce4ed12a48880e2e2c6ece3fd149154026b8b96eb69df0829c383d3bcf3 |
| 751bff37182d3f1213fa05d7196b954e230abad9 | 01:02:18.832626 | expanded onnx tree | 43d23d519a81c6c4c35459bed493f5418c901a3b1b070db45ffd0d045b41e42e |
| cb3d680149bf9a3209564e1b27ab3bb355b65707 | 01:02:19.253128 | model-info | 89734003436094b2655db51f85d5a6887681405bb1e6358c13eb1093e56aa205 |
| cb3d680149bf9a3209564e1b27ab3bb355b65707 | 01:02:20.334736 | expanded onnx tree | 658766e5d42f1e4cbbcb64285666328bb6bb24b3e3f85dbae72b3578daa5e304 |

Independent inspection of the original raw responses confirms exact requested revisions, both scansDone=false and filesWithIssues=[], and the securityFileStatus key absent in all 8+4 ONNX file records. All four response digests match the previous 2026-12-19 20:25 UTC retrieval. This is a new metadata observation, not an initiated rescan, a completed scan, or a full R30 gate evaluation. No model payload download, publisher change, or credentials included. Request remains unsent; existing full gate unchanged.

## Further fresh upstream reproduction (2026-12-20 13:12 UTC; draft remains unsent)

Diagnostic run 50629626790, job 156225233932, artifact 17367267760 (ZIP SHA256 3e7a98e54c7f62d04e94b5dec8f0bbc7f99a23ecb4cf8e09cd15901bb7375da1) returned HTTP 200 on all four fixed endpoints. Exact requested revisions and expected ONNX counts were checked explicitly in the diagnostic.

| Fixed revision | UTC retrieval | Endpoint | Raw response SHA256 |
|---|---|---|---|
| 751bff37182d3f1213fa05d7196b954e230abad9 | 13:12:19.382130 | model-info | 9598d4f43fff7c98e1815162313661198dc630a7a6105e516b3a60bd1cba7335 |
| 751bff37182d3f1213fa05d7196b954e230abad9 | 13:12:20.453205 | expanded onnx tree | 43d23d519a81c6c4c35459bed493f5418c901a3b1b070db45ffd0d045b41e42e |
| cb3d680149bf9a3209564e1b27ab3bb355b65707 | 13:12:20.833345 | model-info | 4382a2c76ae8f444c41fb5c8c85c2d5c2384bfecdb7ec73a4b4d61eebb67c0ef |
| cb3d680149bf9a3209564e1b27ab3bb355b65707 | 13:12:21.862093 | expanded onnx tree | 658766e5d42f1e4cbbcb64285666328bb6bb24b3e3f85dbae72b3578daa5e304 |

Independent raw JSON comparison with the 01:02 UTC originals shows only top-level downloads (7104098 -> 7335977) and likes (180 -> 181) changed in each model-info response; both ONNX tree responses are byte-identical. Both exact revisions still report scansDone=false and filesWithIssues=[], with securityFileStatus absent in all 8+4 ONNX records. No model payload download, initiated rescan, publisher mutation, completed scan, or full R30 gate evaluation. Existing formal acceptance gate unchanged. This request is still unsent.


## Current status: request sent and new original evidence retained (2026-12-21 UTC)

The preceding unsent statements are historical. The user explicitly authorized sending the existing Gmail draft; Gmail send_draft returned SENT for the request to security@huggingface.co. No upstream acknowledgement, support case number, rescan or new qualifying scan is confirmed. No private model bytes or credentials attached. The engineering authorization does not activate Lysle's real Owner runtime identity or authorize gate replacement.

Actual diagnostic commit e09fe2524d29345db044de17f8128fcd0342727a, run 50712484912/job 156485897447 terminal success 5/5. Four public GET responses HTTP 200, exact revisions, both scansDone=false and filesWithIssues=[], all 12 ONNX records omit securityFileStatus. Independent raw JSON verification confirms these results. All four raw response digests are byte-identical to the 2026-12-20 13:12 UTC originals in the table above. New retrieval timestamps in corresponding table order: 2026-12-21T02:11:21.347017Z, 02:11:22.391700Z, 02:11:22.764575Z, 02:11:23.784110Z.

Original artifact 17399899765, 10220 bytes, SHA256 264df4d4e30f34d517cfc4707ec990420ca62b7d4220a10b24bfb4c11f2853f3, independently checked CRC 6/6 and inner SHA256 5/5. Private Library original upload and separately materialized byte-identical readback repeated checks. 298+1=299 inherited original records; no full historical re-audit or perpetual retention guarantee. No full R30 gate evaluation, model execution, formal repair51 acceptance, or official file-level gate change.

## 2026-12-29 UTC 官方请求与两个固定修订回查

已核对原请求会话，只有既有发件，未见该会话内的答复或退信。没有再次发件。回查时间为 18:16 UTC。逐字复用 `e09fe25` 的诊断段，本地执行退出 0。四次公开查询均返回 HTTP 200。与作业 161935943661 的原件比较，两份文件树字节一致，模型信息仅下载量和点赞数有变化。两处目标文件均有状态字段，但 Protect AI、JFrog 和 Pickle 检查仍为 `unscanned`，两个修订均为 `scansDone=false`。既不认定已重扫，也不恢复准入。[原始响应、归档及对照](../manifests/r98-r30-official-status-readback.json)

## 2026-12-30 官方状态复核

原支持邮件会话仍只有已发送的原件，未见回信或退信。两份固定修订的公开文件目录均与 12 月 29 日原件逐字节一致。未发送新邮件。继续等待官方扫描覆盖证据。[响应与回读](../manifests/r98-r30-official-status-20261230.json)
