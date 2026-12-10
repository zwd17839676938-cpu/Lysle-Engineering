# R30 工程复核与验收

基线 V1.8.0；继承原项目来源中的唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录A—V、78项初始需求、V01–V08及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R29 全部四次实际运行终态

- 48446204582 / 148810372812 completed/success，全部业务步骤通过。从R25资产解包六固定源码树，restic、Gitea、Authelia、Node-RED、AnythingLLM、llama.cpp实际构建并联合运行；原发布资产与实际ripgrep程序SHA256、完整版本输出15.0.0 (rev 3a612f88b8)、原生搜索对照一致，R28版本断言失败闭合。实际合成Owner MFA、NGINX HTTP/1.1、mTLS、Envoy、OPA、项目及Chat双路授权、同组非Owner拒绝、有效会话故障阻断与恢复、注销重放、治理ACL、离线入口隔离、真实经验问答空库对照及恢复后再次利用均通过。restic snapshot f7e3e5ca。artifact16356746217，sha256:8c8b3b4f3d01b16fb50d878975a61a2dd59e3a13212bf63d265d8454b466eb10，2026-12-17T01:43:49Z到期。仍是一次性Runner、合成身份、host-network本地链、全局Chat API key；并非正式Owner或全部业务不可绕过隔离。
- 48446332760 / 148810816869 completed/failure，独立恢复job skipped；两份权重摘要通过，后续断言失败。
- 48446505129 / 148811423907 completed/failure，独立恢复job skipped；两个权重摘要及GGUF header通过，精确固定版本许可元数据检查失败。
- 48446622057 / 148811828091 completed/success，仅诊断成功；固定提交cb3d680149bf9a3209564e1b27ab3bb355b65707身份与HTTP响应x-repo-commit一致，API license:null，原许可门禁未通过。artifact16354631410，sha256:30dbc0ab4b12895a21ef436f93d67521ac1eae16a510cf0f83a1ca934ca4b4e9，2026-12-17T01:13:59Z到期。

继承历史台账R29最终88次（58成功、29历史失败、1条件跳过）。原始失败保留。

## R30 实际工程
- d6367260d57c8c452c1118e9286ad568ed9fa20c / .github/workflows/r30-model-provenance.yml，run48451752923，gate148829461801、archive148829557508、verify148829766534 全部completed/success。先检索两确切提交的公开元数据及文件树；原cb3d680... license null，后续同发布方751bff37182d3f1213fa05d7196b954e230abad9 registry cardData.license=apache-2.0且tag license:apache-2.0；两个提交model_quantized.onnx Git blob oid bdb02d11c4446148e92a9210ab4d1013b3450a72 与LFS oid afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1相同。实际比较config.json、tokenizer.json、tokenizer_config.json、special_tokens_map.json、vocab.txt五文件一致；两版README及来源证据保留，不声称相同。Qwen固定a41486f827d17edd055fe6b3b0ba3f8d427c0519模型卡实际license: apache-2.0。门禁通过后获取实际ONNX/GGUF及许可证文本，两个原已测权重SHA256一致，生成SHA256SUMS并校验，独立Runner重新接收全部归档文件、无远程模型再获取，全部摘要通过。修复R29模型资产归档技术门禁；不将旧提交缺失字段改成许可通过，不宣称完整分发义务已清。固定页面参考 https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9 与 https://huggingface.co/ggml-org/Qwen3-0.6B-GGUF/tree/a41486f827d17edd055fe6b3b0ba3f8d427c0519 。
  - 模型候选归档artifact16356019530，454818049 bytes，sha256:d633ffe20ce0df23dbd3680bebd4a5741a9eff577ee0c466dfb95d7ae7b93f64，2026-12-17T01:51:35Z到期。
  - 来源证据artifact16357223003，sha256:8b60ce97eb9f93c8dc206002f4695cd7f85c0fece2f212a748fa6deb73d8d590，2026-12-17T01:51:16Z到期。
- 436b3430e2996b6bcd625b43b77803c91531529f / .github/workflows/r30-isolated-unified-runtime.yml，run48451830109 / job148829726958，查询时尚未结束。将R27已通过的非特权systemd Gitea服务账户、独立/srv状态目录、NoNewPrivileges、ProtectSystem、ProtectHome、PrivateTmp、PrivateDevices、RestrictSUIDSGID及预检并入R29六组件双路安全链；所有Gitea原生管理CLI以独立账户执行，不给业务进程宿主提权能力；检查runner非特权读数据库拒绝、业务账户实际能读自身数据库却不能读七个身份/网关私密文件（jwt-key、session-key、storage-key、tls.key、project-read.private、chat-read.private、chain-client.key），保留原MFA、mTLS/OPA双路及恢复断言。新增联合测试尚未通过；host-network及信任宿主边界仍存在，其他核心仍非完整独立进程/网络隔离。此工作流沿用原固定模型直接获取，尚未验证从新模型归档启动完整系统。
- 74791619eb7fba039c8071641be70d1be06ac197 / manifests/r30-model-provenance.json，锁定实际成功的来源、归档编号、摘要与独立恢复证据，区分原运行版本与同字节许可声明版本。

截至本轮最后查询新增2次实际工作流（1成功、1运行中），继承累计90次（59成功、29历史失败、1条件跳过、1运行中）。上述两工作流、模型来源清单及本台账共4次实际提交。未使用真实个人数据、未生成正式Owner凭证、未部署生产、未购买额外资源；托管CI及归档消耗现有额度。

## 八大管理中心与五层记忆
独立安全中心：实际唯一Owner合成身份、独立进程、MFA项目与Chat、统一mTLS/OPA双路链通过；独立进程并入双路同环境复测中。
自主智能中心：本地推理、Android原生完整回答及16KiB静态检查、基于经验实际问答通过；物理手机待验。
长期记忆中心：M1即时会话局部实证，M2项目任务与成果，M3本地知识排序和恢复，M4真实经验检索、来源问答和恢复通过，M5独立治理ACL、版本及撤销通过；完整来源、可信度、期限、冲突、版本、删除恢复与外部恶意指令隔离机制未闭合。
项目管理中心：项目/任务业务及独立环境恢复。
任务执行中心：任务关联、关闭、重开、成果保存及Node-RED原生工作流。
工具扩展中心：原生只读工具、权限拒绝及撤销；真实全部工具隔离待验。
自主进化中心：只读依赖扫描、源码归档及重组、实际历史Gitea升级及回滚；六组件归档构建联合通过；依赖许可、自主进化与正式发布待验。
数据资产中心：两套实际应用数据库、向量存储及跨Runner项目恢复；同字节模型来源、归档和独立校验通过，正式数据与密钥未验。

## 完整验收边界
V01：单Owner合成身份MFA实际项目与Chat授权、同组非Owner拒绝及mTLS/OPA双路链通过；正式Owner可信本地登记和全部业务绑定未完成。
V02：实际离线本地推理、Android模拟器原生完整回复Hello!及16KiB静态检查通过；ARM64物理设备及完整产品待验。实机交接见docs/R24-system-acceptance.md，原APK artifact16229659841到期2026-12-15T23:58:58Z；本轮没有设备连接。
V03：语义检索、排序、向量恢复、治理ACL及M4真实经验问答与空库对照、恢复后再次利用通过；自主经验抽取/受控执行、完整五层、来源可信度及期限管理未完成。
V04：项目任务与成果、跨环境恢复通过；完整管理中心交互未完成。
V05：MFA业务保护、有效会话故障阻断、独立进程及跨账户读取拒绝、mTLS/OPA双路链通过；独立进程双路同环境复测中，全部工具、网络文件密钥隔离及实际AI工具执行权限未完成。
V06：44工作流252次引用、11份固定源码快照及重组包、历史Gitea实际升级回滚；六组件归档构建及联合运行通过，同字节模型归档和独立复核通过；完整依赖合规、直接使用全部归档资产的离线统一安装、自主进化未完成。
V07：两套实际应用数据库、向量库及跨环境恢复；真实Owner密钥、真实数据和物理设备灾难恢复待验。
V08：实际Gitea A→B→A及快照回滚通过；完整跨组件版本回滚和兼容性回归未完成。

完整功能验收仍0/78、完整端到端验收0/8、8/8阶段性实证覆盖。下一轮优先核查48451830109终态和原始日志，并用已验证模型归档替代直接模型获取开展实际离线部署验证；完整分发许可、依赖闭包、正式设备与Owner验收仍为缺口。最终一次性完整源码包尚未交付。
