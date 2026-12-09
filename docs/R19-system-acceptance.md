# R19 工程结果与验收台账

基线：V1.8.0；继承 R1–R18 项目来源的二十大体系、九层架构、21阶段、三大核心、八大管理中心、唯一 Owner、合法开源复用、78项初始需求、V01–V08及最终统一源码交付。原规划不变，不新增原创应用功能，不以候选或局部测试替代完整验收。

## R18 结果实证（2026-12-09 UTC复核）

| Run / job | 实际结果及证据 |
|---|---|
| 48187966113 / 147907938704 | completed/success；SDK许可已按用户2026-12-08T23:33:17Z明确同意执行；固定 llama.cpp 原生 debug APK 构建日志 BUILD SUCCESSFUL，耗时23m39s；最终Manifest检查、APK v2签名及SHA-256生成成功。不是正式签名/完整产品或实机验收。 |
| 48188075511 / 147908313754 | completed/success；四服务分区实际运行、真实本地推理、授权与故障阻断、网关与应用正向连通、应用与模型正向连通、网关直接模型IP探测超时（curl 28）、模型非root及只读挂载检查成功。仍是合成环境和上游演示授权。 |
| 48188676635 / 147910434132、147915136382 | 两个独立托管作业 completed/success；Gitea、Node-RED、restic源端构建，合成项目和撤销，停机一致备份，独立环境下载/校验、restic check、SQLite integrity_check返回 [('ok',)]、恢复后原生Gitea启动、记录一致性及匿名/只读越权拒绝成功；此跨Runner测试未传输旧明文令牌，旧令牌恢复后拒绝已由R17同Runner测试证明。 |
| 48188889466 / 147911178961 | completed/success；Authelia原生API开发二进制、独立loopback TLS、真实文件身份库、正确/错误密码、管理员/普通身份响应、匿名与单因素访问双因素路由拒绝通过；真实测试身份不是正式Owner，未证明完整MFA会话。 |

R18四项工作流、五个作业均成功。历史R15原始中断根因仍未知，但R16完整重跑已通过。继承R18台账累计46次工作流：34成功、12历史失败。此计数不等于功能实现数量。

### R18临时产物（需私有仓库权限）
- Android 16229659841，129949848 bytes，ZIP SHA-256 d9d631721afcdd428472d58a7074c1f228d3d8ea3840af14db8cbec2726aaa00，到期2026-12-15T23:58:58Z。
- 网络运行证据 16232390915，ZIP SHA-256 61c7bf480837784cfb823a7210d33b46f5a3d9fc04bffa2b5f4da761a504b600，到期2026-12-16T00:01:14Z。
- 独立项目恢复证据 16231121451，ZIP SHA-256 9999b8b4c01b823d5fe3351f86c24ee1c8ea76a996c54725b9a25aadaf7bf2f9，到期2026-12-15T23:47:46Z。
- 合成传输归档 16229818495，到期2026-12-15T23:47:24Z；只用于公开测试凭证/合成数据，不能作为正式密钥管理示范。归档ZIP摘要不是内部APK摘要。

## R19实际提交及最新观察

| Commit | 工程内容 | 实际运行 |
|---|---|---|
| 13c9198ba6c143e2b5fe6af545fad89fcb74efa5 | .github/workflows/r19-unified-offline-lifecycle.yml；复用R16/R18已通过原生集成及R17网络覆盖、R3/R17原生restic构建（替换将到期的历史依赖产物）。增加网关外部网络断开、四服务内部网络检查、宿主外部TLS正向对照、应用外部连接负向验证及本地新会话推理；原生Gitea私有仓库/项目/关联Issue创建、关闭、重开、结果保存及权限撤销测试。 | 48195459320 / 147933941934，in_progress；restic原生编译、固定源码及Gitea依赖准备成功，Gitea后端编译中。 |
| 186fc5827d57f84b887a1b041462d7845dfbae15 | .github/workflows/r19-native-mfa-session.yml 初始提交。 | 48195661430、48195746457 均在创建作业前失败；无job。 |
| 5435104634e0c7645be2a7029e3089beff7927f0 | 修复上述实际失败；生成器字符串替换把两处正则结尾的美元符号与单引号误识别为替换元字符，导致重复YAML片段。已移除损坏片段，保留原始断言及临时凭证清理。 | 48195838432 / 147935265286，in_progress；工作流成功解析、已启动并取得固定身份源码，原生API二进制编译中。尚未证明MFA测试运行通过。 |
| ab57b79bd184c023280b4e28ea5330b9bc81d2db | .github/workflows/r19-android-artifact-verify.yml；在独立Runner复核已经授权构建的R18 APK，不新增SDK安装或许可证接受。 | 48195748489 / 147934954001，completed/success。APK原始SHA-256一致、v2签名验证、包名com.example.llama.aichat、API 33最低/API36目标、ARM64及x86_64 ELF架构检查、未声明INTERNET权限、allowBackup=false。实机未运行。证据artifact 16234301120，ZIP SHA-256 2c02b58ad3bd7c8464f433bb1db613f5ae32f4448946f0cec82317b64262b395，到期2026-12-16T00:24:55Z。 |

R19实际失败是工作流生成错误，不是Authelia原生运行失败。修复已使工作流启动，完整复测仍在进行。继承台账46次并增加5次已观察运行，累计51次（35成功、14历史失败、2进行中）。不删除历史失败，也不宣称新候选运行已通过。

## 来源与边界

- Gitea 2e315998d3ea05cdb674568ec7eb96871a1c709e：tests/integration/api_issue_test.go、api_repo_test.go、api_project_test.go、modules/structs/issue.go、repo.go，复用原生 REST API 与既有合成工作流。
- Authelia 2c2e5980c5acfbf9dd68583c5194876f8f3fcca3：api/openapi.yml 中 firstfactor/state/secondfactor/totp/logout，docs/content/reference/cli/authelia/authelia_storage_user_totp_generate.md 与 delete.md，docs/content/configuration/security/access-control.md 原生 subject AND 语法；沿用R18临时TLS运行、上游测试用户John/Harry与默认拒绝。R19生成随机合成TOTP种子，仅在Runner中使用；独立RFC6238测试数据生成器是测试编排，不是原创应用认证逻辑。会话、CSRF、种子及验证码不得作为真实凭证或归档。正式Owner密码、MFA及本地唯一身份仍未建立。
- 网络复用R17/R18原生Compose配置与运行测试；R19外部隔离仅限四个智能/安全容器，宿主仍联网以作为对照并运行工程工具，不能称为整台设备物理断网。
- Android APK本次独立验证使用现有SDK工具，未安装新SDK或接受新许可证。包名与签名仍属上游debug示例，不具备完整Lysle产品UI、Owner身份和三核心Android统一部署。API/ABI兼容是静态产物证据，非全部对应设备的运行证明。
- R19 未修改生产数据或生产权限，没有新增付费资源，CI消耗现有账户额度。未经来源核验的业务代码不引入。

## V01–V08 完整验收边界

| ID | 累计证据 | 尚未闭合 |
|---|---|---|
| V01 | 原生身份与角色响应、TOTP组件及退出单元回归已通过 | R19实际双因素会话/退出复测，正式Owner登记及唯一身份实际绑定业务授权 |
| V02 | 真实本地推理、Android原生APK及独立签名/ABI/权限检查通过 | R19外部网络隔离推理复测、Android目标设备安装/推理 |
| V03 | AnythingLLM实际数据库及历史恢复 | 授权长期记忆和语义检索、独立环境智能库恢复 |
| V04 | 项目数据库独立Runner恢复 | R19任务关联与关闭/重开、成果保存；完整管理中心交互 |
| V05 | 实际四服务网络隔离、令牌撤销及权限拒绝 | 全业务容器、进程、文件、密钥隔离及真实Owner授权链 |
| V06 | 同环境有限Renovate只读扫描和CI工具回滚 | 系统业务组件进化、版本与依赖完整合规、应用升级回滚 |
| V07 | 两套实际应用库恢复、Gitea独立Runner恢复 | 正式Owner密钥与真实数据、独立设备灾难恢复 |
| V08 | 授权服务故障阻断/恢复、旧工具版本回滚 | 业务应用版本回滚与数据兼容、完整回归 |

完整功能验收仍0/78；完整端到端验收0/8；8/8有阶段性证据。保留所有原始验收标准和项目来源建设要求。尚未完成正式生产部署和一次性统一源码交付。临时GitHub产物不是永久证据档案。
