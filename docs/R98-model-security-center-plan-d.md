# R98 / V1.9.0 方案D — 独立模型安全准入建设

Owner 在项目会话选择方案D（2026-12-21 项目日期）。本文件确定工程优先级，不是生产授权或替代原安全门禁的批准。Model Security Center 是现有 Security Core 内部模块，不增加第四核心或第九管理中心。Intelligence Core 只消费独立准入结果；Evolution Core 只提供候选与研究证据，不得修改安全规则或批准自身。继续 R98，保留原始 R30/repair51 历史资产及全部原门禁。当前独立结果仅补充，不替代官方扫描；待完整覆盖验证、独立实际执行点验收及真实 Owner 明确批准具体制度后，方可考虑替代证据制度。方案A官方请求保留（未发送）；B/C候选替换和合法构建保留，不阻塞独立工程。

## 第一阶段：实际检测能力与拒绝条件
| ID | 必须独立通过的检查 | 实际验收条件 |
|---|---|---|
| D01 | 固定来源、权重与完整清单、许可 | 确认精确修订、每个输入及外部数据摘要、来源链和许可；篡改/缺失/不明即拒绝 |
| D02 | 恶意文件与格式覆盖 | 固定扫描器及规则库版本、扫描状态和覆盖矩阵；官方无害测试样本与格式拒绝对照；未扫描/错误/不支持不可当作安全 |
| D03 | 模型结构、算子、外部数据与资源 | 固定版本结构校验器、图/外部数据/自定义算子范围检查；无效结构、危险路径、未知类型、超限即拒绝；结构正确不等于安全 |
| D04 | 运行依赖和供应链 | 固定依赖、漏洞清单、签名/摘要、许可及构建证据；未知或不合格项拒绝 |
| D05 | 隔离实际推理与行为 | 单独授权的隔离测试环境，禁止非授权网络/文件访问，资源限制，实际执行点及负例测试；未通过不得部署 |
| D06 | 独立策略与审计 | Security Core 独立执行点核验固定产物和完整证据，拒绝缺失/失效/撤销/摘要不符；Owner真实审批、版本回滚和可信锚点 |
| D07 | 完整模型业务验收 | A05同语料真实检索、记忆重建、项目身份、数据完整性与回滚；旧模型及索引保留 |

D01—D07 是原 R03、R06、R08、R17、A02/A03/A05/A07/A08 的专项分解，不新增原78或A01—A08正式通过数。禁止用阶段成功代替正式准入。初始所有D项未完成；不引入生产权限、不买资源。扫描器候选 ClamAV/YARA、ONNX checker、ModelScan/PickleScan（仅支持的格式）、Trivy、已有OPA与隔离机制，后续逐项固定源码/许可和版本；不能假定任何扫描器覆盖所有ONNX/GGUF/其他格式。官方有明确恶意结果时必须拒绝，不因本地无告警抵消。

## 第一个隔离诊断：D01/D03 部分
ONNX 官方 v1.24.0 fixed commit 1cdc48478a72bc507b0a1efce4188383ce28b22e。上游原始 LICENSE blob d645695673349e3947e8e5ae42332d0ac3164cd7、onnx/checker.py blob 31f1e41b2f7b77f6e1741641dc918f4629079cf1、docs/PythonAPIOverview.md blob 15bb71af523de620fa0a4527036efb742ffec0ed；Apache-2.0 源码，不等于依赖及二进制完全证明。复用文档原生 Pad 示例和 checker API，继承 R30 固定下载及sha256sum方式（.github/workflows/r30-model-provenance.yml blob 1f5cfa3fa1262f276386092016868fe95b8b6745）。原生已验证模型归档身份来自 manifests/r30-model-provenance.json blob d35a2711a615529a00a4eb069fa13d9ea9aedf9b。新增工作流仅为研究诊断的编排：固定原生工具版本、下载并记录实际wheel依赖摘要、隔离结构解析；未完成二进制复建等价或全部P13。读取固定原始模型公开权重到临时检疫目录，先核验原SHA256；不恢复或执行未经准入模型，不进行推理，不触碰长期记忆。正例原生示例、无效文件负例、摘要不符负例，记录非零拒绝。诊断环境使用独立网络命名空间、低权限用户、清理环境变量、超时/资源限制；不是正式三环境隔离或生产准入。工具或网络失败保留失败证据，不跳过。正式R30、repair51、A05均保持未通过。


## 首次诊断失败及实际修复
Run 50673727741 / job156363398329 终态6成功1失败。首次原始权重实际22,972,370字节，SHA256 afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1 正确，错误摘要负例真实拒绝，ONNX及依赖安装与原始固定源码校验通过。但低权限UID65534无法穿过Runner私有目录执行venv Python，exit126 Permission denied，未发生ONNX结构校验；/sys/class/net未作为隔离证明。原始失败证据 artifact17384234414,15092 bytes,SHA25640c0e4478b3172bdf4226ac4b0f760f866bb334482d90c2ab93ad1de1b9ced66，本地ZIP15/15、内部14/14、私有库上传与独立回读字节一致。277+1=278归档记录。修复：使用新鲜/tmp检疫目录而不放宽Runner家目录权限，venv --copies，首次实际4个wheel精确版本和摘要锁定，实际ip link及网络命名空间标识核对，不依赖sysfs。原始模型与正式门禁不变。本修复后运行结果尚未取得；四wheel锁只是首次观察的包身份固定，不声称独立发布者签名或漏洞清除。

修复提交5bcc7c2424db878aedfc966bc172ff2b56b76521触发run50674071924终态failure、0 jobs，实际回读发现配置替换误展开后缀使正则行截断且尾部重复，未执行检测。修正该YAML文本、保留严格校验；结果待实际任务完成。


## 首个独立结构检测实测通过（仅阶段证据）
Run [50674198167](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/50674198167), job156364889216, 7/7成功。源代码固定blob及四个wheel版本/hash锁安装通过。实际原R30 ONNX权重22972370 bytes，SHA256 afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1 正确，负例错误摘要拒绝，检测前后真实权重摘要不变。ONNX官方checker1.24.0对上游Pad示例及实际原模型结构检查通过；无效protobuf文件被DecodeError真实拒绝。正例原生checker进程UID65534，host net:[4026531833]，checker net:[4026532311]，实际ip只见lo且DOWN，其他检查分别使用同样的低权限unshare与超时资源限制；未独立记录每个进程命名空间标识，不证明完整生产隔离。未运行模型推理、未检测恶意文件/自定义算子/外部数据全部覆盖、未验收运行时漏洞、签名、完整许可、独立安全执行点或迁移。D01/D03仅阶段证据，D01—D07正式0/7；原正式0/78、V01—V08 0/8、A01—A08 0/8保持。官方硬门禁及repair51不变。
实际artifact17385337887,16838 bytes SHA256d4e0f6ffee63fb1df526cf563c2d0928b806cf333f07b00033314bb294a11938，独立ZIP CRC21/21、内部SHA25620/20，私有Library上传和单独回读字节完全一致。首次失败原件也保存，277+2=279份继承归档记录。下一专项D02：固定扫描器与规则库、ONNX实际覆盖矩阵、无害正负例；D03扩展外部数据/算子/资源拒绝；D04—D07继续独立建设。不得因结构通过直接放行原模型。


## D02/D03 independent new diagnostics
See [D02/D03 scope and provenance](R98-model-security-d02-d03-review.md). Native scan and strict graph controls are separate new test targets, not yet formal passes.

D03 strict full/native custom-domain check and six external-data controls passed in run50675842972; partial evidence only. D02 run50675843013 failed at portable CA path initialization; corrected native CA configuration. See detailed D02/D03 review; formal0/7 unchanged.

D04 first scoped live wheel advisory evidence: [source and scope](R98-model-security-d04-wheel-advisories.md). No formal D04 result yet.


## Current D02–D04 result index (research, not formal passes)
D01 partial retained; D02 known-signature scan8/8, D03 strict model graph8/8, D04 exact four wheel advisory query6/6; actual evidence and limits in [D02/D03](R98-model-security-d02-d03-review.md) and [D04](R98-model-security-d04-wheel-advisories.md). D02/D03/D04 now partial; D05–D07 remain unaccepted, D formal0/7. Original official scan gate unchanged; no inference or production admission. Inherited records284. Do not equate any diagnostic pass with complete model safety or gate replacement authorization.


## D05–D07 independent synthetic fixture construction
See [native boundary/migration scope](R98-model-security-d05-d07-fixtures.md). New three independent jobs target weight-free reference evaluation, native OPA default-deny fixture and different-dimension native index rollback. No R30 execution or production activation; results not yet obtained. Formal D0/7 unchanged.

D05–D07 actual independent fixture jobs6/6,6/6,8/8 success; all seven D targets now partial evidence only, formal0/7. See detailed fixture report. Archive287. D04 additional actual OPA module source/notice/advisory audit started, result pending; official gate unchanged.

D04 OPA actual binary audit run50678580752 9/9; 84/84 embedded module h1/source/notice matches,58 distinct notices,86 actual public advisory queries zero matching at retrieval with positive control32. See [D04 OPA report](R98-model-security-d04-opa-build-provenance.md). D01–D07 partial7/7 only; formal0/7, archive288. No actual R30 inference, production authorization or gate replacement.


## Joint evidence and exact rule original recovery
See [joint evidence and boundary scope](R98-model-security-joint-evidence.md). Two independent workflows: recover nine existing frozen evidence archives and test signed historical R30 refusal; recover official signed rule bytes and require exact prior hashes. No model execution, new formal acceptance or gate change. Results pending.

Exact prior D02 signed CVD set recovered3/3, originals privately retained and independently read back. First joint evidence run50683087993 failed during final export after evidence checks and refusal logs; bounded correction retains private directory. See joint report. Archive291; formal0/7 unchanged.

Corrected joint run50683402897 7/7, archived292; actual gate still blocked. Additional actual target Node1.14.0 scoped official no-weight fixture job started; result pending. See [target Node scope](R98-model-security-d05-target-node-fixture.md).

Actual target Node run50684156798 8/8, root npm node/common1.14.0 exact locked publisher SRI and accepted50 manifest identities, official no-trained-weight float fixture actual CPU native binding output correct under scoped isolation. D05 partial strengthened, not actual R30 or deployment. Rule exact prior originals3/3 restored; joint evidence9/9 and refusal fixture7/7. 293 retained original records; formal0/7 and official gate unchanged.

D04/P13 source retention gap for84 OPA compiled dependency identities closed: actual run50702558308 10/10, 84 exact prior ZIPs and native mod/info originals privately retained, archive295. Main source/toolchain/full P13 remain open, no formal admission or gate change.

D04/P13 fixed publisher OPA and Go source snapshot originals preserved, run50710028475 7/7, all23756 Git blob hashes/modes matched, archive298; full build equivalence/license/P13 and formal D0/7 unchanged. No model admission or execution.


## 2026-12-21 actual official request and independent D04 native dependency/notice work
Official request now actually sent under explicit user instruction; see [recovery request current status](R98-r30-official-scan-recovery-request.md). Actual read-only run50712484912/job156485897447 5/5, new original17399899765 SHA256264df4d4e30f34d517cfc4707ec990420ca62b7d4220a10b24bfb4c11f2853f3 independently downloaded and checked CRC6/6 inner5/5, private original archive uploaded and separately read back byte-identical. Archive299. Both official revisions scansDone=false and all12 file statuses absent. No support acknowledgement, rescan, formal gate change, or actual Owner identity.

New D04 static native dependency and legal notice diagnostic commit1fea16b0a763d49b4539e5f06615a3465a136c96, [workflow](../.github/workflows/r98-model-security-d04-native-elf-notices.yml). Uses exact prior D05 package acquisition workflow blob a130a15e695e4ec1c734dcb3a8f657dfc5e2a330, two fixed npm1.14.0 package tarball SRI and prior SHA256 and manifest digests, two prior native Linux SHA256 identities. Nine fixed upstream ONNX Runtime source records at6ccaeddefa65ccac402a47fa4d9cad8229794bb2 independently read via GitHub: license, third-party notices, CMake dependency list, Node/common manifests and npmignore, native build/prepack scripts. Native prepack changes common dependency to ~version; source and published package manifests need not be byte-identical. Native GNU readelf header/dynamic/version inspection and actual package notice inventory, no target binary execution, no model download, no install scripts, no complete source-to-binary proof. Upstream CMake dependency list/notice file not a measured linked-component or licensing applicability conclusion. Test-only orchestration with inherited acquisition, native CLI; complete P13 upstream adapter provenance still unproven. Actual workflow result pending at this entry. D formal0/7 unchanged, no R99.


### Actual D04 static diagnostic and corrected independent archive acceptance
First run50713286656/job156488461471 terminal6/6. Exact npm tarball identities (two prior SRI/SHA256 and manifests), 14 native file hashes, four Linux ELF static metadata reports. Both actual package member inventories have no filenames matching license/notice/copying; both manifests declare MIT. Upstream root MIT, ThirdPartyNotices and fixed build dependency list preserved; binary-specific license attribution and redistribution obligations unresolved. Dynamic dependencies and symbol-version requirements recorded but not actual runtime resolution or complete static-linked SBOM. First original17400728778 size57196 SHA256b0088c9297304e20edce5d895c62f5deac5626ebad36d16a3bd35ce051bb5e7a CRC28/28, inner27/29; two .npmignore originals excluded by default artifact upload. Original privately retained and separate readback byte-identical; incomplete export not accepted. Repair32ee722739c9f2e932fc6f7b3481a1402be03a9c scoped include-hidden-files:true for public source/report evidence only. Corrected run50713488915/job156489121481 terminal6/6, artifact17401337409 size57655 SHA25697fe2bec532c1187eb051b5d3c0e808ccc1d4a23b6f2eaf7eb5224f8a154d4b5, independent CRC30/30, inner29/29 and nine fixed upstream Git blobs verified, all28 preceding members byte-identical plus the two missing files. Private Library upload and separately materialized byte-identical readback repeated CRC/hashes/source identities. 299+2=301 original records. No model or target binary execution, no full D04/P13 acceptance, no formal gate change, D formal0/7. Actual sent-thread recheck showed one SENT request only, no support reply at observation. Do not resend without reason. No R99.


## Native cgroup boundary and measured Ubuntu library advisory continuation (2026-12-21 UTC)
See [D05/D04 systemd scoped actual result](R98-model-security-d05-systemd-cgroup-native.md). Run50714569229 actual native boundary success but package ownership mapping failed at libc6 diversion; repaired67db0b09346cd3440bfdc78ca03b95140cdd9b27. Corrected50714815105 8/8; actual isolated cgroup512MiB/swap0/tasks64/CPU50%, protected read and readonly write denied, scoped write allowed, unchanged weight-free native Node fixture result correct, 14/14 system library paths mapped, 9 binary/8 source package identities; actual OSV 24 unique advisory matches on four Ubuntu source packages, two npm identities no matches, positive control18. No source-to-binary proof or real model. Actual two originals archived and read back (303). Subsequent actual24/24 full advisory originals recovered in two runs, both APT candidate stage rejected host mirror+file source format; both failed originals privately retained (305). Explicit temporary official signed-source correction1c784690ea397ad9a791e020adb7bef2e16eb507, run50715596336 pending at observation; no candidate patch installation or formal acceptance. Real Owner identity and actual R30 admission remain blocked; no official reply at latest thread inspection. D stage7/7 formal0/7, original gate and baseline unchanged.


### Corrected official APT candidate result
Actual run50715596336 terminal8/8; recovered 24 prior raw advisories byte-identical, official main signed index and 5 downloaded candidate package hashes verified. Candidate four source-version query 24->11 matches (13 absent,0 new) at later API retrieval; no installed runtime repair, no formal promotion. Original17402620947 SHA25662c9eb4bb885a035bd18c5a8632893a7664e9b296d07dff724f4514ee6907a26 CRC72/72 inner71/71 privately retained/read back. Archive306. APT logged _apt path access warning and root unsandboxed metadata acquisition; signed verification retained, hardening still open. Raw .deb and InRelease originals not retained, only metadata/hashes/logs. Detailed record [D04/D05](R98-model-security-d05-systemd-cgroup-native.md). D stage7/7 formal0/7, all original gates unchanged.


## Exact signed candidate originals, actual offline installed runtime and source retention (2026-12-21 UTC)
See [D04/D05 actual scoped results](R98-model-security-d04-d05-offline-candidate-runtime.md). Actual candidate recovery run50723260081 terminal7/7: prior _apt fallback repaired with traversable isolated paths and direct _apt UID42 downloads, five exact signed deb originals, three exact prior InRelease, three signed Packages originals, independent local signature/index/payload verification. Original17405042477 retained/read back. Actual offline runtime first run50723769114 failed APT local path resolution; original17405795340 retained. Second run50724036612 invalid workflow text interpolation, no jobs/artifact; corrected f8c1e42c3c7f35e7bffdb5db875d94276b36fe3c. Actual run50724114386 11/11: five candidate debs installed/reinstalled via native dpkg in network-none disposable container, six exact signed dependency originals (one duplicate candidate), ten loaded candidate library bytes independently match exact package payloads, native unchanged no-weight fixture passes, 512MiB/swap0/CPU50%/tasks64 and distinct bounded OOM test32MiB exit137 OOMKilled=true. Fresh same-batch measured prior/installed source identities 24->11 advisory matches, 13 absent/0 new, not whole image/production scan or baseline reduction. Artifact17406065564 retained/read back. Local static review remaining11 (5 gcc/libstdc++,6 glibc) retained as derived diagnostic; all11 remain open. Actual source recovery50724611211 7/7: exact four Ubuntu source packages13 raw files121026156 bytes, signed Sources and original InRelease, 4 dsc references9 verified, artifact17406230060 retained/read back. No source rebuild, installed test image not exported, full P13/redistribution and runtime reachability open. Archive306+5=311. No actual R30 model or real Owner authorization. Official thread one sent message only. D stage7/7 formal0/7; original gate unchanged.


## Native source builds, reconstructed OS image and bounded CPU/PID verification (2026-12-21 UTC)
See [D04/D05 actual scoped results](R98-model-security-d04-rebuild-image-and-d05-resource.md). Actual image reconstruction50726726608 7/7: pinned prior base and exact retained signed debs, new complete OS image saved/reloaded,98 package rows and10 measured library hashes match; not original unexported image or external fixture mount. Original17406872159 retained/read back. Actual native source build50726883674 failed missing signed build dependencies; retained17406651890. Corrected50727146247 8/8: libbpf and libzstd native dpkg-buildpackage completed in isolated nonroot offline container, 344/185 dynamic exports/types match, both deb and ELF bytes differ, nocheck and no full ABI/functional equivalence, gcc/glibc not rebuilt. Original17406103815 retained/read back. Local source/license diagnostic19 root license files,294 patch/changelog rows, installed five copyright notices equal source, no literal remaining11 IDs in searched files; all11 open, complete redistribution obligations not closed. CPU finite3s native throttle0->30 passed in run50727560609; PID fork denial occurred but shell exited before recovery, retained17406394190. CI-green50727846912 independently rejected because denied exit0, original17406378523 retained as inconsistent; Bash AND-list assertion defect. Corrected50728186773 7/7, prior CPU evidence reused byte-identical, supervised native fork denial exit254/pids.events0->5, recovered current1 and positive exec0, container exit0. Original17407077115 independently verified/read back. 311+7=318 retained records; not full P13/D04/D05 acceptance. No D06/D07 actual new functional execution, actual Owner authentication, production gate or R30 execution; official request no reply, no duplicate sent. D stage7/7 formal0/7, original gate and formal baseline unchanged.
