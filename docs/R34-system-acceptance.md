# R34 工程复核与验收

基线 V1.8.0；继承原项目来源中的唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录A—V、78项初始需求、V01–V08及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R33 全部五次实际运行终态
- 48479833775 / 148924407059 completed/failure。遗漏合成测试环境变量导致Compose校验失败；复测48479977454已闭合。
- 48479893677 / 148924609445 completed/success，依赖来源追踪；elevenlabs版本字符串v0.5.0的发布方精确查询404仍为来源缺口。artifact16369591644。
- 48479977454 / 148924898780 completed/success，原镜像只读、无网络诊断再次复现7条原生npm问题；修复前述配置失败。artifact16368564322。
- 48480426250 / 148926364476 completed/success，独立Evolution UID、PrivateNetwork、只读输入、无凭证、NoNewPrivs、受保护测试文件拒读与原生Renovate提取5文件33引用通过。artifact16369582203。
- 48480174668 / 148925524949 completed/success。R32精确原镜像加载，隔离候选原生Yarn安装apache-arrow@18.1.0、ws@8.20.0、zod@3.23.8、typescript@5.9.3；保留原form-data安全覆盖、原生依赖锁定。实际npm图仅剩invalid @datastax/astra-db-ts@0.1.4、invalid form-data@4.0.4、missing request@^2.34；四个目标问题名全部消失且未引入新问题名。实际本地推理、会话持久性、语义嵌入、改述检索、工作区隔离、重启及索引删除通过。原始稳定镜像未替换，非全部云端集成兼容或完整安全许可证明。artifact16369817684，302075 bytes，sha256:da6e136ea934d2e22df35a54ce32348f6764233e1bca8c2f1048abb70a3494e8，2026-12-17T05:37:53Z到期。
继承历史台账R33最终100次（69成功、30历史失败、1条件跳过）。R33历史配置失败已复测闭合，四项依赖异常专项闭合，原7项剩3项；不删除历史失败。

## R34 实际工程
- b873f275ae0b8bd4816512ac780726540c1bae39 / .github/workflows/r34-unified-isolated-evolution.yml，run48481645714 / job148930429213 in_progress，最后查询9步骤成功、Gitea原生编译中。复用R31已验证六组件归档与直接模型资产安装、独立项目进程、MFA/mTLS/OPA双路、安全故障阻断、治理ACL、真实经验问答、加密恢复。直接取得R33成功证据归档中的before/after package.json与after-yarn.lock，核验原固定应用清单、仅四项预期依赖变化与安全resolutions，冻结原生Yarn安装，比较安装前后清单/锁摘要、实际npm图不得新增异常。将R33通过的Renovate独立非登录UID、私有网络、只读输入、独立scratch和禁止权限提升并入真实身份与网关已启动的联合环境；新增Evolution UID对七项实际合成身份/网关私密文件和项目数据库读取拒绝、项目UID与runner对Evolution私有scratch拒读，实际host项目健康正对照及独立网络拒绝访问，提取原工程依赖、输入摘要不变，之后继续真实MFA业务和恢复测试。仍使用测试身份和信任宿主；其他核心全部独立权限、完整正式Owner和所有工具链未完成。新增联合工作流未取得终态。
- 7b77a2948f646dd0a2f3c268b5c1904f6fc29c31 / .github/workflows/r34-residual-dependency-runtime.yml，run48481812130 / job148930989676 in_progress，最后查询正在恢复R32镜像。固定归档摘要、原始工程commit及两镜像ID，--network none、--read-only、非特权1000:1000、cap-drop ALL、禁止权限提升；从实际已安装模块核对Cypress request-promise@5.0.0、core@1.1.3、原始request缺失及实际@cypress/request加载路径；使用本地loopback合成HTTP fixture验证原生GET、403拒绝及multipart发送。检查ElevenLabs/Cohere实际解析form-data@4.0.4、原生multipart序列化；验证旧AstraDB构造接口和应用适配器身份，获取发布方迁移候选元数据。未运行外部Telegram、ElevenLabs、Cohere、Astra真实服务，不掩盖原三条npm诊断，不安装陈旧request、不降级form-data、不将模块测试等同于依赖完全修复。新任务未取得结果。
- 544c77ff21bce085281fac58130f464fab6c5a2a / .github/workflows/r34-astra-dual-version.yml，run48481948653 / job148931432486 in_progress，最后查询3步骤成功、获取R25源码归档中。精确重用R33通过的四项manifest/lock和原R32镜像，核对原始Astra适配器唯一直接导入及文件身份；依据固定旧版应用AstraDB构造接口和LangChain 1.x peer约束，隔离候选保留原发布方0.1.4通过Yarn alias lysle-astra-legacy引用，根@ datastax/astra-db-ts（实际包名无空格）固定1.0.0，唯一应用导入路径改为别名，不改写业务逻辑。检查两个实际模块版本与不同解析路径、AstraDB及DataAPIClient原生接口，保留form-data安全覆盖，原生npm必须不再报告5个目标问题且无新增问题名，复用实际本地推理、会话、嵌入和隔离回归。候选未部署、未替换稳定镜像；不代表真实Astra云功能兼容或第五项已修复。官方1.x API说明：https://docs.datastax.com/en/astra-api-docs/_attachments/typescript-client-1x/index.html 。

## 仍有三条原生依赖异常
- @datastax/astra-db-ts：LangChain可选peer ^1.0.0 与固定AnythingLLM ^0.1.3不兼容。固定原应用server/utils/vectorDbProviders/astra/index.js明确使用旧版AstraDB构造接口（https://github.com/Mintplex-Labs/anything-llm/blob/6addb45d6659a573e35d7b33794d2e9e81c7e0ba/server/utils/vectorDbProviders/astra/index.js）。R34双版本候选运行中，需实际npm与原生行为及最终外部集成验证。
- form-data：原ElevenLabs/Cohere固定4.0.0，实际4.0.4。已知CVE-2025-7783影响4.0.0–4.0.3，见 https://github.com/advisories/GHSA-fjxv-7rqg-78g4 。保留4.0.4/3.0.4覆盖，不降低到受影响版本；这不代表清除所有安全公告。R34原生本地序列化与发布方候选核对运行中；后续需精确SDK迁移和完整功能验证。
- request：request-promise-core@1.1.3声明缺失request ^2.34；Cypress分支上游使用@cypress/request。R34实际安装模块及原生本地HTTP行为测试运行中；不能因peer提示安装旧request，或仅凭本地功能测试宣告原生依赖清洁。上游新版node-telegram-bot-api存在fetch迁移线索（https://github.com/yagop/node-telegram-bot-api/issues/1274），需固定精确源码、包版本、API兼容及实际回归后方可作为候选。

截至本轮最后查询新增3次实际工作流（3运行中），继承累计103次（69成功、30历史失败、1条件跳过、3运行中）。上述三工作流及本台账共4次实际提交。未使用真实个人数据、未生成正式Owner凭证、未部署生产、未购买额外资源；托管CI及归档消耗现有额度。R32镜像归档artifact16368622852，2026-12-11T05:15:48Z到期，非永久资产；R25源码及R30模型仍是有限保存期中间资产。

## 八大管理中心与五层记忆
独立安全中心：R30/R31独立项目进程与双路安全链通过；R34真实联合环境中新增Evolution交叉UID/网络测试尚待结果，正式Owner、其他核心及所有工具尚未验收。
自主智能中心：本地推理、Android归档模型完整回答、经验问答、双镜像独立安装及四项依赖候选本地回归通过；源码级冻结构建和Astra候选回归待验，物理手机待验。
长期记忆中心：M1即时会话局部实证，M2项目任务与成果，M3语义检索排序恢复，M4实际经验问答与恢复，M5独立治理ACL、版本及撤销；完整来源、可信度、期限、冲突、版本、删除恢复、恶意指令防护、自主经验抽取与受控利用仍未闭合。
项目管理中心：项目/任务业务及独立环境恢复。
任务执行中心：任务关联、关闭、重开、成果保存及Node-RED原生工作流。
工具扩展中心：原生只读工具、权限拒绝及撤销；真实全部工具隔离待验。
自主进化中心：只读依赖扫描、源码归档及重组、实际Gitea升级及回滚；独立进化UID及离线原生提取通过，四项依赖专项修复通过，三项剩余；真实同环境隔离、完整许可、自主进化与正式发布待验。
数据资产中心：两套实际应用数据库、向量存储及跨Runner项目恢复；同字节模型来源、归档及直接安装、双镜像独立转移通过；正式数据与密钥未验。

## 完整验收边界
V01：单Owner合成身份MFA实际项目与Chat授权、同组非Owner拒绝及独立进程双路链通过；正式Owner可信本地登记和全部业务绑定未完成。
V02：实际离线本地推理、Android原生归档模型完整回复及16KiB静态检查通过；实际模拟器页大小4096，ARM64物理设备及完整产品待验。原APK artifact16229659841到期2026-12-15T23:58:58Z；本轮没有设备连接。
V03：语义检索、排序、向量恢复、治理ACL及M4真实经验问答与空库对照、恢复后再次利用通过；自主经验抽取/受控执行、完整五层、来源可信度及期限管理未完成。
V04：项目任务与成果、跨环境恢复通过；完整管理中心交互未完成。
V05：MFA业务保护、有效会话故障阻断、独立项目进程及跨账户读取拒绝、mTLS/OPA双路链同环境通过；R33独立Evolution专项通过，R34合并复测中，全部工具、其他核心网络文件密钥隔离及实际AI工具执行权限未完成。
V06：六组件源码模型直接联合安装、实际依赖审计、双镜像独立安装、历史Gitea实际升级回滚、四项原生依赖修复候选通过；三项仍未闭合，R34冻结源码锁联合验证中，完整依赖合规、全系统离线统一安装、自主进化未完成。
V07：两套实际应用数据库、向量库及跨环境恢复；真实Owner密钥、真实数据和物理设备灾难恢复待验。
V08：实际Gitea A→B→A及快照回滚通过；完整跨组件版本回滚和兼容性回归未完成。

完整功能验收仍0/78、完整端到端验收0/8、8/8阶段性实证覆盖。下一轮优先核查48481645714、48481812130、48481948653终态及真实失败日志，判定Astra候选是否使原生问题降至两项、冻结锁源码重建是否保持四项修复与三核心隔离联合实证；根据精确模块/发布方证据推进剩余兼容迁移，不以空壳或降级代替实际功能。最终一次性完整源码包尚未交付。
