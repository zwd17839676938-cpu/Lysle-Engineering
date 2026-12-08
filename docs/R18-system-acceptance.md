# R18 实际工程证据与验收

基线：V1.8.0；继承 R1–R17。唯一 Owner、二十大体系、九层架构、Stage0–20、三核心、八大管理中心、合法开源复用、一次性完整源码交付及78项/V01–V08验收目标不变。无新增逐阶段批准或验收降级。

## 本轮已复核的实际成功（2026-12-08 UTC）

| Run / job | 结果与边界 |
|---|---|
| 48182019583 / 147887208945 (R16) | completed/success；原 Gitea 编译中断已由完整重跑越过。固定源码构建、四服务运行、原生本地模型回答、历史重启一致性、只读健康路由授权/拒绝/故障恢复、Gitea+Node-RED 合成项目及撤销、Renovate 有限只读扫描、运行时网络检查、实际 AnythingLLM 存储一致备份及恢复、恢复后历史读取通过。R15 原始失败日志缺失，唯一根因仍未确认；非正式 Owner、非全部业务容器隔离、非生产部署。 |
| 48185185677 / 147898225511 (R17) | completed/success；原生 Gitea、Node-RED、restic 构建和合成项目创建，撤销令牌、停机备份、独立目录恢复、SQLite 完整性、原生应用恢复启动、项目字段一致、撤销令牌仍被拒绝、只读令牌越权拒绝通过。同一 Runner，不等于独立设备。 |
| 48185413906 / 147899026003, 147899026495 (R17) | identity 与 android-static completed/success；固定 Authelia 上游第一因素、退出、TOTP 回归测试通过；Android 原生备份限制补丁应用、XML 及静态断言通过；android-build job 147899149224 skipped，非失败。 |
| 48185626842 / 147899779519 (R17) | completed/success；R17 四服务原生 Compose 分离网络合并、成员及回环端口配置断言通过；不是运行时隔离结果。 |

日志已读：R16 restic snapshot 19e572c9，no errors were found，恢复数据库原始及恢复副本 integrity_check、应用重建及历史 cmp 步骤成功；R17 snapshot 3f8da8ca，no errors were found，原始/恢复 SQLite integrity_check、项目 cmp 及旧令牌拒绝步骤成功。R17 Authelia handler 和 TOTP 日志 PASS。仅合成数据。

Artifacts（GitHub 临时证据，不是永久归档）：
- R16 runtime 16229557396 / sha256:e73fe6c93f2eff7afea5e4cf759eb699ff997ec79308304c162e3de65630f959，至 2026-12-15T23:27:22Z。
- R16 Gitea diagnostics 16229008497，至 2026-12-15T23:27:24Z；摘要以 GitHub artifact API 为准。
- R17 recovery 16230225292 / sha256:a0f380d20823cd1488f880fd27234fb274fdeea4d7b4b11d9e52e9b1080ab830，至 2026-12-15T23:27:26Z。
- R17 config 16228637683 / sha256:f17824c757ee767f203075e4256e8176949d8e89eb3777bfee13971a981fbac1，至 2026-12-15T23:20:11Z。

历史 R15 38 次（26成功12失败）；R16及R17四项工作流已成功，累计42次（30成功12失败）。保留历史失败，不将跳过的 Android job 算作编译成功。R18 四项新运行尚未结束，按工作流次数观察为46次（30成功12失败4进行中），不是独立功能数。

## R18 新增实际提交和运行

| Commit | 新增工作流 / scope | Run / latest observed |
|---|---|---|
| de9ebb0dcbb9bc9e2bfd7b2323ca94b559ed3b27 | .github/workflows/r18-android-authorized-once.yml。用户于2026-12-08T23:33:17Z在项目会话明确同意 Android SDK 许可证；当前接口无 workflow_dispatch 操作，以新工作流 push 首次运行首次尝试限定执行本次构建，保留原 R17 手动授权门禁。复用固定 SDK/NDK/CMake、原生 Gradle，新增最终 manifest、APK 签名、SHA-256 断言。非正式签名、非完整系统 APK、未安装设备。 | 48187966113 / 147907938704：SDK 安装成功，APK 编译中 |
| d6b77bf9a57a27773e8a2ac2c941dcec65fe9c86 | .github/workflows/r18-network-runtime.yml。复用 R16 真实四服务与 R17 分区配置，运行时检查网络成员、无私有端口发布、模型只读及非 root、网关命名空间正向访问应用及负向直接模型 IP 探测、实际应用正向模型访问。仍用上游演示授权。 | 48188075511 / 147908313754：智能镜像构建中 |
| da41074e0436ef5867f465eed8bdd2bee22bae7a | .github/workflows/r18-cross-runner-project-recovery.yml。复用 R17 合成项目及 restic 停机快照；只传输加密备份、固定原生二进制、合成配置及对照摘要；第二个独立 GitHub 托管 job 验证归档 SHA-256、restic check、SQLite、原生项目重读及只读权限。无真实数据、无明文令牌归档；合成密码公开，不能证明正式密钥保密或生产恢复安全。 | 48188676635 / 147910434132：源端 restic 构建中 |
| 8b508fb8e9eb9d8ce3b0d48c203c940adf139a10 | .github/workflows/r18-native-identity.yml。固定 Authelia 原生 dev API 二进制，无调试器，不关闭内核隔离；复用上游 Standalone 文件身份与权限策略，在独立临时 loopback TLS 环境进行真实凭证、角色响应、匿名/错误密码拒绝及单因素不得满足原有双因素策略。配置适配仅限运行地址、临时路径、本地通知、日志/指标、TOTP 重用防护；不引入原创授权策略。仍是上游公开测试身份，不是正式 Owner 登录/MFA。 | 48188889466 / 147911178961：原生身份二进制构建中 |

上游身份来源固定 commit 2c2e5980c5acfbf9dd68583c5194876f8f3fcca3：
- internal/suites/Standalone/configuration.yml（保留 access_control）和 users.yml；
- internal/suites/suite_standalone_test.go，doAuthzBasicRequest 和 Remote-Is-Admin 等测试；
- internal/suites/example/compose/authelia/resources/air.toml 原生 go build -tags=dev；
- docs/content/reference/cli/authelia/authelia_config_validate.md；
- 官方集成测试 https://www.authelia.com/contributing/development/build-and-test/ 。
原 upstream dev Compose 含调试权限和放宽容器安全配置；未复用该放宽配置，仅在无生产数据的独立 runner 构建和运行 native API。后续完整浏览器 MFA 与正式 Owner 身份、真实业务资源绑定及撤销须分别验证。

## 保持完整验收目标

| ID | 本轮新增实证 | 尚未闭合 |
|---|---|---|
| V01 | Authelia 上游密码、退出、TOTP 组件回归成功 | 正式 Owner 本地登记、真实 MFA、唯一最高权限绑定、授权撤销及真实业务执行 |
| V02 | 同 runner 真实本地推理通过 | 明确断网负向证据、Android 实机资源和运行 |
| V03 | AnythingLLM 真实应用库恢复及历史一致 | 授权长期记忆写入、检索及完整五层记忆 |
| V04 | 合成项目真实库恢复、重读成功 | 完整任务生命周期和成果保存；独立 runner 恢复待结果 |
| V05 | 令牌撤销恢复后仍拒绝，配置分区成功 | 真实业务容器网络负向测试、进程文件密钥隔离、真实 Owner 授权与受控工具 |
| V06 | 同环境有限 Renovate 只读扫描成功 | 全依赖/发行包来源及许可证、系统组件进化、隔离测试与版本回滚闭环 |
| V07 | 两套实际应用 SQLite 停机备份、恢复、完整性、应用重新读取成功 | 跨独立环境恢复待验证，正式 Owner 加密密钥和真实数据灾难恢复 |
| V08 | 授权服务故障阻断/恢复，历史构建工具回滚 | 业务应用版本回滚、兼容数据和完整回归 |

完整功能验收仍0/78；完整端到端验收0/8；8/8有阶段性证据。新增工作流的提交和运行不能计为验收通过。未创建正式 Owner 凭证，未使用真实个人数据或修改生产环境，未自动启用生产部署，未配置新增付费资源；托管 CI 消耗账户已有额度。Android SDK 同意仅用于本次构建，未扩大其他许可或授权。永久源码/依赖许可证归档、业务版本回滚和完整统一交付仍缺。
