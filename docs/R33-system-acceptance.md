# R33 工程复核与验收

基线 V1.8.0；继承原项目来源中的唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录A—V、78项初始需求、V01–V08及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R32 三次实际运行终态
- 48474254389 / 148905819626 completed/success，独立审计2982条组件/生态/名称/版本依赖记录，跨组件重复不去重。artifact16367995944。仅审计成功，非完整依赖合规。
- 48474506720 / 148906646854 completed/success，分类确认AnythingLLM npm ELSPROBLEMS exit1，5 invalid与2 missing原生独立问题，Node-RED exit0且原生问题0。artifact16367336372。诊断成功不等于修复。
- 48474376384 / package148906207986、install148918998938 均completed/success。R25源码/R30模型归档核验，两个智能镜像实际构建，docker save压缩1639636832 bytes，独立Runner验证归档与镜像ID、docker load、--no-build --pull never、无端口发布、1000:1000及NoNewPrivileges、内部网络隔离、host外部连通正对照、应用外部连接curl7拒绝、原生本地聊天、重启历史一致、语义嵌入、工作区隔离、索引删除均通过。镜像归档artifact16368622852，ZIP1639641368 bytes，sha256:82d2a25d725cc6e7584de9e6b3d99a633b3e9d216ea7edbb79b208265bf07ff4，2026-12-11T05:15:48Z到期。运行证据artifact16368334892，sha256:b9be62cf1a12d7cde137512751cc7d0cd276b953f31316f641a1a108525e4382，2026-12-17T05:21:27Z到期。仅两个智能镜像独立安装，宿主仍联网取得归档及正对照，不是全部系统离线安装或离线源码构建。
继承历史台账R32最终95次（65成功、29历史失败、1条件跳过）。R32无失败工作流待修复，但7条原生npm问题未闭合。

## R33 新增工程及实际终态
- 14a916818e96401f87a9003958bfc68db3b1ffa6 / .github/workflows/r33-exact-dependency-edges.yml，run48479833775 / job148924407059 completed/failure。复用配置时遗漏合成环境变量LYSLE_TEST_LLM_KEY，实际Compose插值校验失败，exit1，未执行镜像诊断。
- b2b18efa4dd2fce7e96157fd10abe8e46cc2b83c / .github/workflows/r33-exact-dependency-edges-retry.yml，run48479977454 / job148924898780 completed/success，修复上述合成配置变量，固定R32工程commit及归档身份，独立恢复镜像。在--network none、--read-only、1000:1000、cap-drop ALL、no-new-privileges下通过实际已安装package.json、Node createRequire解析路径、父依赖与peerDependenciesMeta重新复现七条npm ELSPROBLEMS。artifact16368564322，sha256:2a883c281a44ecd08cf88442542ad58d65d8555ebd543f7b21acd9a598ce498d，2026-12-17T05:33:44Z到期。首次R33配置失败已实际修复。依赖本身没有修改。
- 5ebc01c206d4fe635e104fecdf9c31f0d8ac7051 / .github/workflows/r33-dependency-source-lookup.yml，run48479893677 / job148924609445 completed/success。原始依赖树路径结合精确npm发布方元数据；elevenlabs版本字符串v0.5.0的精确查询404保留，不把它当作许可或来源验证通过；实际镜像中父包声明已由复测证实。artifact16369591644，sha256:2dac4ec1ab9af12eb6f536043bec1f37d5ed54727d06fb44c96421e404bd9a4d，2026-12-17T05:29:20Z到期。
- 1337138aa310291a1bbf1b461788efedd2a09b68 / .github/workflows/r33-four-edge-repair.yml，run48480174668 / job148925524949 in_progress，最后查询17步骤成功、正在加载原R32镜像。保留原稳定镜像，固定发布方元数据、原生Yarn安装及frozen-lockfile复核；隔离衍生候选使用apache-arrow@18.1.0、ws@8.20.0、zod@3.23.8、typescript@5.9.3。保留原form-data安全resolutions，复用已验证ripgrep发布资产缓存，记录前后package.json/yarn.lock/diff与镜像ID、实际npm诊断和推理/历史/语义嵌入/隔离/删除回归，要求四个目标问题名不再出现且无新增问题名。不是四项已修复或全部依赖已清；不发布、不替换稳定镜像。仍需独立许可证、安全公告及全部云端集成兼容审查。
- 955405b5d0b68a5914d54b468b4369b4e3fca5b0 / .github/workflows/r33-isolated-evolution.yml，run48480426250 / job148926364476 completed/success。固定Renovate 45.23.1和Node24，独立lysleevolution非登录UID、root所有只读输入与工具、独立scratch、systemd ProtectSystem/ProtectHome/PrivateTmp/PrivateDevices/PrivateNetwork/NoNewPrivileges/RestrictSUIDSGID，真实NoNewPrivs=1、仅lo、无repo token、合成受保护文件读取拒绝、原始工作流前后摘要一致、工程仓库未修改。原生config-validator及--platform=local --dry-run=extract提取5文件33依赖引用；git ls-files因无.git失败后原生glob回退，最终成功。npm安装阶段联网准备，传递锁和实际日志已记录；仅独立离线提取，非自主修改或部署、非三核心同环境完整隔离。artifact16369582203，sha256:11d7a9e05efbdac36e4df012e8a06920df03859d6f8051bdf9b028d2ef02b47b，2026-12-17T05:34:02Z到期。

## 七条原生依赖问题
1. @lancedb/lancedb@0.30.0 peer apache-arrow >=15.0.0 <=18.1.0，而实际19.0.0：18.1.0候选，实际向量回归待验。
2. @langchain/community及langchain peer ws ^8.14.2、openai ^8.18.0（可选peer），实际7.5.10；@mintplex-labs/express-ws@5.0.7自身依赖^7.5.10。候选显式8.20.0，必须依赖树兼容、保留7.x原生需要，不全局覆盖。
3. openai@4.95.1 peer zod ^3.23.8（可选），实际3.23.5；候选3.23.8；仅兼容性候选，非所有安全公告清除。
4. @qdrant/js-client-rest@1.18.0 peer typescript >=4.7缺失；5.9.3候选。是否全部功能兼容另验。
5. @langchain/community@0.0.53可选peer @datastax/astra-db-ts ^1.0.0，而固定AnythingLLM直接依赖^0.1.3、实际0.1.4。不得盲目替换云集成API；尚需上游迁移及测试。
6. elevenlabs及cohere-ai@7.9.5固定form-data 4.0.0，原resolutions实际4.0.4。原发布方安全公告 https://github.com/form-data/form-data/security/advisories/GHSA-fjxv-7rqg-78g4 明确4.0.0至4.0.3受CVE-2025-7783影响，4.0.4为该公告修复版本；不降级、不撤销覆盖、不声称全部漏洞已清。需兼容的上游SDK迁移及完整功能回归。
7. node-telegram-bot-api@0.67.0→@cypress/request-promise@5.0.0→request-promise-core@1.1.3声明缺失request ^2.34。Cypress上游lib/rp.js使用@cypress/request注入configure；查询tag v5.0.0时package.json自报4.2.5，故仅作源码线索，不作为实际npm5.0.0精确身份。需核对已安装真实文件及原生功能，不能仅安装陈旧request消除peer提示。
截至本轮最后查询新增5次实际工作流（3成功、1历史失败且专项复测已通过、1运行中），继承累计100次（68成功、30历史失败、1条件跳过、1运行中）。上述五工作流及本台账共6次实际提交。未使用真实个人数据、未生成正式Owner凭证、未部署生产、未购买额外资源；托管CI及归档消耗现有额度。R32镜像仅一天有效，不能视为永久归档。

## 体系与验收边界
独立安全中心：R30/R31独立项目进程与双路安全链通过；其他核心及正式Owner、全部工具尚未验收。
自主智能中心：本地推理、Android归档模型完整回答、经验问答、双镜像独立安装通过；四项依赖候选回归中，物理手机待验。
长期记忆中心：M1即时会话局部实证，M2项目任务与成果，M3本地语义检索排序恢复，M4真实经验问答与恢复，M5独立治理ACL、版本及撤销；完整来源、可信度、期限、冲突、版本、删除恢复与恶意指令隔离机制未闭合。
项目管理中心：项目/任务业务及独立环境恢复。
任务执行中心：任务关联、关闭、重开、成果保存及Node-RED原生工作流。
工具扩展中心：原生只读工具、权限拒绝及撤销；真实全部工具隔离待验。
自主进化中心：只读依赖扫描、源码归档及重组、实际Gitea升级及回滚；R33独立进化UID及离线原生提取通过，七条依赖问题仍待实际闭合；完整许可、自主进化与正式发布待验。
数据资产中心：两套实际应用数据库、向量存储及跨Runner项目恢复；同字节模型来源、归档及直接安装、双镜像独立转移通过；正式数据与密钥未验。

V01：单Owner合成身份MFA实际项目与Chat授权、同组非Owner拒绝及独立进程双路链通过；正式Owner可信本地登记和全部业务绑定未完成。
V02：实际离线本地推理、Android原生归档模型完整回复及16KiB静态检查通过；实际模拟器页大小4096，ARM64物理设备及完整产品待验。原APK artifact16229659841到期2026-12-15T23:58:58Z；本轮没有设备连接。
V03：语义检索、排序、向量恢复、治理ACL及M4真实经验问答与空库对照、恢复后再次利用通过；自主经验抽取/受控执行、完整五层、来源可信度及期限管理未完成。
V04：项目任务与成果、跨环境恢复通过；完整管理中心交互未完成。
V05：MFA业务保护、有效会话故障阻断、独立进程及跨账户读取拒绝、mTLS/OPA双路链同环境通过；R33独立进化离线提取专项通过，全部工具、其他核心网络文件密钥隔离及实际AI工具执行权限未完成。
V06：六组件源码模型直接联合安装、实际依赖审计、双镜像独立安装、历史Gitea实际升级回滚通过；四项依赖候选运行中，另外三项未闭合，完整依赖合规、离线统一安装、自主进化未完成。
V07：两套实际应用数据库、向量库及跨环境恢复；真实Owner密钥、真实数据和物理设备灾难恢复待验。
V08：实际Gitea A→B→A及快照回滚通过；完整跨组件版本回滚和兼容性回归未完成。

完整功能验收仍0/78、完整端到端验收0/8、8/8阶段性实证覆盖。下一轮优先核查48480174668终态及失败日志、四项原生诊断是否真正消失与本地功能回归；保留原稳定候选及剩余三项上游兼容与安全缺口，进一步统一独立进化身份、智能和安全执行链、完整离线资产。最终一次性完整源码包尚未交付。
