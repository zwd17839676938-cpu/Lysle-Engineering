# R36 工程复核与验收

基线 V1.8.0；继承原项目全部建设要求：唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录 A—V、78项初始需求、V01—V08 及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R35 全部终态
- 48552837931 / job149174101340 failure：五项冻结依赖与同环境联合运行到第74步。模型和安全链、加密存储恢复、向量排序、经验来源前后比较通过；原始恢复后实际经验问答断言失败。R35 原始证据 artifact16412251151。其余两项恢复后运行组、模型与镜像身份复核被跳过，不能算通过。
- 48553452960 success：Telegram 原生 Fetch、request 异常闭合及本地智能回归，实际六项候选通过，仍有 form-data；真实 Telegram 未测试。
- 48553777902 failure：Cohere 缺失 @aws-crypto/sha256-js；后续 48554158405 success 独立原生 SDK 验证闭合，保留历史失败。
- 48554579187 / job149180225263 failure：form-data 原目标名已消失，本地候选构建/智能回归到第26步，但原生 npm 出现三个新的 Smithy 问题，仍残留 request；未取得六项无新错误终态。原始证据 artifact16410830761。
- 48555516556 skipped：原 R35 条件任务按前置失败门禁跳过，不是成功或新的运行故障。
R35 最终累计109次：74成功、33历史失败、2条件跳过，全部结束。

## R36 实际新增工程与严格门禁
1. 32f14ab0f2bec6f807d21e746f3e97f48aa01839 / .github/workflows/r36-failure-evidence.yml / run48561416949 job149204482004 success。直接读取两份失败任务原始归档，无需重复构建。恢复前合成经验回答 48373208920；恢复后 48373208，均为 textResponse、无 error、两份来源且含正确编号；向量恢复一致，确认实际失败是生成完整性而不是已证实的存储损坏。具体截断根因未确认。npm 精确父路径：@langchain/community@0.0.53 要求 @smithy/eventstream-codec ^2.0.5（实际1.1.0）；@smithy/protocol-http ^3.0.6（实际1.2.0）；@smithy/signature-v4 ^2.0.10（实际5.7.6）。Cohere 7.11.1 的 AWS SDK 分支需要并行版本，不能全局强制单一版本。
2. ebfff68145efe3cb0eab59205348d11bb87cd020 / .github/workflows/r36-form-data-smithy-candidate.yml / run48561862896 job149206064909 in_progress（查询时22步骤通过、安装本地镜像）。在 R35 失败候选基础上显式精确根直接依赖 @smithy/eventstream-codec@2.0.5、@smithy/protocol-http@3.0.6、@smithy/signature-v4@2.0.10，核验真实发布元数据、完整性及许可声明、保留其他分支原生 Yarn 解析，不增加 Smithy 全局 resolution；要求 LangChain 原生模块加载与精确版本、原 manifest 只发生预期修改、安全 form-data 覆盖、实际 SDK、本地推理与记忆回归。最终门禁要求六个目标问题名全部消失、无新增问题，只允许尚未合并的 request。尚未取得终态。
3. 9bd2eb65e25c494ba8451f20c7e09f097e0211ac / .github/workflows/r36-seven-edge-combined.yml 已配置。仅新 R36 Smithy 候选同一私有仓库 main push completed/success 后触发，精确用事件 run ID 的成功 manifest/lock 与 R35 Telegram 成功证据，不使用失败候选。要求实际原生 npm ls --all --omit=dev exit0、七项问题名消失且无其他问题，保留 SDK、原生 Fetch、实际智能及语义记忆回归；条件跳过不算验收。尚未观察到新实际 run。
4. 5470c3b611a31840a1963cb52e01911f3cba82ae / .github/workflows/r36-five-edge-grounded-recovery.yml / run48562094636 job149206896311 in_progress（查询时9步骤通过、Gitea原生编译）。核对固定 AnythingLLM 原生 workspace.js openAiTemp 验证支持0、原生 /v1/workspace/new 支持附加配置、GenericOpenAiLLM 传递温度。仅合成经验工作区设置 openAiTemp:0 并断言实际返回值；加强完整编号复制提示，不向问题注入答案，不放宽来源、空库负对照、恢复和安全门禁；前后均要求去首尾空白后实际回答严格等于完整编号、记录合成输出。低随机性是修复候选，尚不能认定为已证实根因或已修复，失败则需重新定位模型输出与终止原因。
5. 5ae98721beb67908a41d066fd100b72f89c8d784 / .github/workflows/r36-private-asset-preservation.yml / run48561583505 job149205076390 completed/success。确认仓库 private；原R32镜像 artifact16368622852、R25源码 artifact16338823107、R30模型 artifact16356019530 内部 SHA256SUMS 全部重新验证，归档 ZIP 测试通过。创建未发布私有草稿 archive release id476751174 (r36-intermediate-archive)，不作为正式产品发行。远程六项资产状态 uploaded 且 SHA256 与本地一致。资产：
   - intelligence.zip id860630726，1639641584 bytes，sha256:d86239ef8b319bd4f2e20b92529fa00868116ea131ca0ac33510f44fe02e5222
   - source.zip id860630732，219612080 bytes，sha256:3e6b840bc362f7fd2eda9bef8b98badcbf67cadd3c2c54c713e50372bba45931
   - model.zip id860630728，454820561 bytes，sha256:3a19727652d4217bf9cfdd7b9c4d1c2ae474459871baaf47aa0daa0933d00365
   - SHA256SUMS、source-artifact-identities.txt、README.txt；完整证据 artifact16411304744。已脱离 Actions 资产自动过期，不代表不可删除或完整最终交付。Android APK、其余完整依赖和全部运行镜像尚未永久保存。
6. 62f7660d4b6bb9beb3ecbdd2949dbff6cb810db4 / .github/workflows/r36-durable-archive-install.yml / run48562778296 in_progress。复用实际成功 R32 install job，固定原 R32 工程提交，独立 Runner 从上述私有 draft release 三个固定 asset ID 读取，检查私有属性、draft、远程摘要、本地 ZIP SHA256、内部原始 SHA256SUMS，禁止再使用过期 Actions 资产。加载两个原始智能镜像且镜像身份必须完全一致，禁止重新构建与拉取、保留非特权/内部网络/外连失败负对照、实际推理、会话及语义记忆回归。尚未取得终态，不是全系统物理离线安装。

## 原八大中心与五层记忆
独立安全中心：继承R34合成Owner、MFA/mTLS/OPA项目与Chat双路及交叉隔离，R36保留门禁；正式Owner可信设备登记、全部工具/进程/网络/密钥隔离待验。
自主智能中心：继承本地模型、Android模拟器原生推理、六项依赖候选；R36精确恢复问答及最后依赖复测在运行。
长期记忆中心：M1会话，M2项目任务，M3语义检索排序，M4经验来源及问答，M5治理ACL、版本与撤销有历史实证；R35恢复后向量排序与来源一致但回答不完整，R36复测待定。完整来源、可信度、有效期、冲突/历史、删除恢复、恶意指令防护、自主经验提取与受控利用仍未闭合。
项目管理中心、任务执行中心：继承项目/任务/成果及Node-RED原生工作流；完整统一入口未验。
工具扩展中心：继承只读最小权限、拒绝及撤销，全部工具不可绕过待验。
自主进化中心：继承Renovate独立提取、依赖发现、开源源码重组、实际版本回滚；本轮实际失败分析、候选修复及条件门禁已实施，但不等于系统自主完成进化。
数据资产中心：R36私有持久归档三类资产成功；独立重取安装运行中，完整系统源码/依赖/镜像、正式密钥和真实数据灾难恢复待验。

## 完整验收边界及后续工程依赖
V01：正式Owner须在Owner控制的可信设备本地登记实际身份、唯一性、MFA、恢复密钥与撤销；不将密码、TOTP种子、私钥或真实个人数据写入GitHub/对话/CI。当前仅合成身份验证。现有 integrations/security/r24-owner-local/configuration.yml 仍为 example.com 本地候选，不是生产配置。
V02：Android ARM64实体手机真实安装、16KiB运行、模型与离线推理及完整产品交互待验；历史 x86_64模拟器通过不能替代。
V03：继续验证真实经验恢复后的生成完整性；五层全部来源、可信度、有效期、冲突/历史、删除恢复、恶意指令防护及自主抽取利用待验。
V04：统一八中心用户入口、实际任务链、完整功能逐项映射待验。
V05：三核心全部进程、网络、密钥、文件、工具权限及故障阻断/恢复待验，继承双路真实安全链。
V06：等待R36 form-data+Smithy及七项组合；通过后将确切成功manifest/lock和原生导入适配纳入统一源码冻结构建，不能仅凭隔离镜像候选认定全部依赖修复。补齐完整许可证、依赖归档、SBOM、供应链验证和全组件离线包，在隔离设备禁止外网、禁止重新下载/构建镜像条件下验证。R36私有资产保存已通过，不是全系统包。
V07：合成数据库及向量、跨Runner恢复已有实证；正式Owner真实密钥、真实数据和物理设备灾难恢复待验。私有GitHub归档不能代替Owner独立备份。
V08：继承Gitea实际升级与回滚，完整跨组件回滚与回归仍需完成。
完整功能验收仍0/78、完整端到端验收0/8、阶段性实证覆盖8/8；最终一次性完整源码包未交付。

本轮最后查询累计114次实际工作流：76成功、33历史失败、2条件跳过、3运行中。R36新增5次实际运行，2成功、3运行中；另1条件工作流尚未触发，不计入统计。本轮新增6份工程工作流和本台账。没有正式Owner身份注册、真实数据、生产部署或新增原创应用业务逻辑；未购买额外资源，但私有草稿存储和托管CI消耗现有额度。自主实施选择：显式精确Smithy根依赖、原生低随机性和完整编号提示、严格条件组合、未发布私有归档及独立恢复回归。没有降低原验收标准。


## R36 后续实际终态与追加修复（最后查询）
- run48561862896 / job149206064909 completed/success，30步骤通过。实际原生 npm 仅剩 request，原六项目标名消失且未引入新的 Smithy 问题；原生三模块实际版本2.0.5/3.0.6/2.0.10加载、SDK及智能回归通过。原七项分别取得修复证据（request见R35），尚非同一最终图。成功 artifact16413184956。条件触发 run48563073550 in_progress；仍要求 npm exit0 和全回归，不提前登记七项联合验收。
- run48562778296 / job149209311372 completed/failure。独立读取私有未发布草稿时 GH 返回 HTTP403 Resource not accessible by integration；未执行 ZIP 重取、镜像加载或安装。清理步骤也因源码目录尚未建立而失败。此前持久归档及远程摘要匹配的成功证据仍有效。新增 4c3360fd0251cab75b38e68a6b96a45d190a2e90 / .github/workflows/r36-durable-archive-install-retry.yml / run48563334934 queued。将未发布草稿读取权限局限在独立 hydrate 作业（contents:write，仅读取固定资产、不检出和执行源码、不修改仓库内容），核验 ZIP 摘要后以1日临时中转交给 contents:read 安装作业重新核验、运行原生无拉取回归；清理步骤先检查目录存在。实际修复尚待终态，不公开发行、不要求真实凭证。
- run48562094636 in_progress，原五项冻结联合及精确经验问答恢复仍待终态。
- 最后查询累计116次实际工作流：77成功、34历史失败、2条件跳过、2运行中、1排队；R36新增7次实际运行，3成功、1失败（已提交修复候选）、2运行中、1排队。上文较早快照保留，不覆盖历史。累计新增7份工作流及本台账；尚未完成最终七项联合验收和全部实际失败的闭合。V01—V08及78项完整功能验收仍0，阶段性8/8。未新增真实Owner凭证、生产部署或正式产品发布。
