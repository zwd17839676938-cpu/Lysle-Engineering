# R23 实际工程复核与验收

基线：V1.8.0；继承项目来源中的唯一 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五控制平面、五设备配置、十二进化活动、78项初始需求、V01–V08及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R22 五次运行最终复核

| Run / job | 实际结果及范围 |
|---|---|
| 48362804494 / 148513637218 | completed/success；实际原生Android UI完成回复日志 "Original native UI completed a greeting response: Hello!"，固定GGUF模型校验、输入/发送控件生成结束可用、实际问候文本、二次读取稳定、无崩溃。R21仅捕获<think>的证据不足已由R22严格测试弥补。AOSP API33/x86_64模拟器，不是物理ARM64手机或完整Lysle APK。 |
| 48362658781 / 148513122469 | completed/success；签名软件源适配、磁盘前置检查、两个原生镜像分步构建通过；本地文档嵌入/释义查询、工作区命名空间、重启及索引移除；两个竞争文档排名、SQLite与LanceDB停机备份、restic snapshot 436a9274、no errors were found、独立目录恢复、应用重新创建后排名一致、匿名拒绝通过。非跨物理设备恢复，非完整五层记忆。 |
| 48362670819 / 148513164961 | completed/success；R21 ENOSPC经磁盘释放及分步构建复测解决；同一测试Runner真实AnythingLLM/llama.cpp/Envoy/OPA-Envoy、Gitea、Node-RED、Authelia及NGINX专项代理、有限Renovate扫描、restic；外网入口断开后的本地推理、MFA项目只读授权及拒绝、任务生命周期、工作区知识记忆、实际存储恢复及应用组恢复后检查通过。snapshot 6290d023。MFA会话随后退出、身份服务在测试末尾被停止；不能说全部服务持续同时在线或正式生产统一部署。 |
| 48362566738 / 148512795097 | completed/success；两个实际Gitea历史版本v1.24.6/v1.24.7启用原生SQLite编译标签、启动、创建合成任务、停机快照5cc5b386、实际替换二进制升级并读取旧数据、新修改保存、恢复A程序和升级前快照、实际读取及拒绝验证通过。B-only写入保留于测试副本，不是无损回滚或正式生产升级。 |
| 48362996083 / 148514332392 | completed/failure；Authelia原生服务、管理员/普通身份及拒绝通过；独立systemd服务启动前退出 status=226/NAMESPACE，未运行Gitea业务、跨账户文件断言、有效MFA会话故障验证。原任务仅收集Authelia日志，没有准确systemd journal，具体失败系统调用未知。原业务目录位于/var/tmp且启用PrivateTmp，为合理候选冲突，非已证实唯一根因。 |

继承原台账：70次工作流（46成功、24历史失败、0进行中）。R21三个未闭合故障已通过R22完整复测确认解决，不删除历史失败。

### R22 临时归档（私有仓库权限）
- Android 16314232921，sha256:02ed67adf077136e7692b87031c434ff3a4ccc31749286be9fa37444e69e273b，至2026-12-16T17:35:53Z。
- 记忆恢复 16315718592，sha256:1b305009d6dc435e65e61548e9b66b4d40aff52f963fbfc177108485dc60c036，至2026-12-16T18:04:55Z。
- 统一运行 16316163591，sha256:339d337b79f368de27c256566fc86df24896e10f721d93a2ceef1562a174a901，至2026-12-16T18:15:39Z。
- 应用回滚 16314347394，sha256:423b60209671f8023693adf4e2d24c5ee202f4600412850b683d4f16c5dbb499，至2026-12-16T17:41:23Z。
上述为GitHub归档ZIP摘要，不等同内部APK或数据摘要，临时产物非最终交付。

## R23 实际提交及当前运行

| Commit / 文件 | 实际运行及最后观察 |
|---|---|
| f503617742d3c9cc43c94e2b1022c1e584c353f5 / .github/workflows/r23-isolated-project-mfa.yml | 48373208920 / 148550799331 in_progress；Gitea后端编译中。将项目状态移至/srv/lysle-r23-project，避免原/var/tmp和PrivateTmp可能冲突；保留User/Group、NoNewPrivileges、ProtectSystem=strict、ProtectHome、PrivateTmp、PrivateDevices、RestrictSUIDSGID及ReadWritePaths。以相同配置启动原生/bin/sh预检后再运行Gitea，增加systemd journal和状态诊断；保留真实UID、跨账户文件、有效MFA会话暂停认证服务及恢复、注销重放断言。未宣告修复成功。 |
| aa33793038ff700a87a873ef0520f3b7a8ea666f / .github/workflows/r23-unified-governance-memory.yml | 48373632932 / 148552315080 in_progress；restic原生编译中。复用R22联合运行及排名恢复的已通过原生接口/步骤，同一应用存储恢复后再次验证排序。新增原生Gitea独立普通运行身份与合成治理私有仓库；运行令牌具有write:repository scope但仓库原生ACL仅read，验证真实读取、写入拒绝、独立私有仓库拒绝、治理记录内容不变、合成所有者修订、撤销协作者后访问拒绝。源：固定Gitea routers/api/v1/repo/collaborators.go、file.go、modules/structs/repo_file.go、repo_collaborator.go。仅M5局部权限验证，非正式Owner或实际AI工具自动执行；未引入原创应用权限逻辑。 |
| 635e0a7c60924097383b1d71cbfa987b1a252c86 / .github/workflows/r23-source-archive.yml | 48373824964 / 148553014184 in_progress；固定源码快照获取中。复用原生git archive，九个已有固定开源提交（AnythingLLM、llama.cpp、Authelia、Gitea、Node-RED、restic、OPA、OPA-Envoy Plugin、Envoy）及当前工程树；保留Git tree、根许可证、锁文件摘要、gitlink及LFS指针缺口、归档SHA256并校验。OPA c8bb7436f4764cda5218d8ef502e567809de984d、OPA-Envoy 8bda54761dbbdca06488ebefc49be98f95e5e4e7、Envoy fd6e88216085390a852072ebc946596250e04175 已经GitHub上游提交核验。不证明固定源码与当前预构建镜像二进制对应；不含完整Git历史、未解析子模块/LFS、全部传递依赖、模型及正式部署包；非完整分发许可判断。 |

最后观察3次新增工作流全部未结束；继承累计73次（46成功、24历史失败、3进行中）。以上3项工程工作流及本台账共4次实际提交。未使用真实个人数据、未生成正式Owner凭证、未修改生产权限、未部署生产、未购买额外资源；托管CI及归档消耗现有额度。

## 八大管理中心（项目来源正式名称）

独立安全中心：实际MFA项目授权、网络隔离；systemd独立进程复测中。
自主智能中心：本地推理、Android原生完整回答；正式手机及完整产品待验。
长期记忆中心：M3局部语义知识及排序恢复；M5原生权限候选；M1–M5完整体系未闭合。
项目管理中心：项目/任务业务及独立环境恢复。
任务执行中心：任务关联、关闭、重开与成果保存、Node-RED原生工作流。
工具扩展中心：原生只读工具、权限拒绝及撤销；真实全部工具隔离待验。
自主进化中心：有限只读依赖扫描、六源核验、实际Gitea历史版本升级回滚；九源归档运行中。
数据资产中心：两套真实应用数据库及向量存储恢复，Gitea跨Runner恢复；正式数据与密钥未验。

## 完整验收边界

V01：合成MFA实际项目只读授权通过；正式Owner可信本地注册与全业务绑定未完成。
V02：四业务容器隔离外网后推理通过，AOSP模拟器原生完整回复Hello!通过；ARM64物理设备及完整产品待验。
V03：知识记忆、命名空间、重启、排序及向量库恢复通过；M5治理记录专项待验，五层完整体系未完成。
V04：实际项目、任务、独立环境恢复及成果保存通过；完整管理中心交互未完成。
V05：真实业务MFA只读授权、网络隔离、撤销与故障拒绝通过；独立进程与全部文件密钥隔离待验，正式Owner权限未完成。
V06：44工作流252次引用、六源核验、历史Gitea实际升级回滚通过；全依赖合规、完整自主进化及永久归档未完成。
V07：两套实际应用库、向量库和独立Runner项目恢复通过；正式Owner密钥、真实数据和物理设备灾难恢复待验。
V08：实际Gitea A→B→A加快照回滚通过；完整跨组件版本回滚和兼容性回归未完成。

完整功能验收仍0/78、完整端到端验收0/8、8/8阶段性实证覆盖。未将单一应用版本回滚或合成模拟器成功作为完整系统验收。下一轮优先核查48373208920、48373632932、48373824964终态及日志。最终一次性完整源码包尚未交付。
