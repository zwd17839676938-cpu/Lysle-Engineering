# Lysle R17 结果与继续建设记录

总体建设基线 V1.8.0；继承 R1–R16，保留二十大体系、九层架构、21阶段、三大核心、八大管理中心、唯一 Owner、合法开源复用与一次性统一源码交付。原78项初始需求和V01–V08验收目标不降低；不新增逐阶段人工批准制度。

## 实际复核（本轮观察）
- R15 run 48176286979：失败，最后可见 Gitea 编译，详细日志此前404；具体根因未知。
- R16 run 48182019583 / job 147887208945：in_progress。原中断环节 Gitea native backend 已实际成功，Go 缓存释放成功；固定智能源码、补丁、SQLite 初始化、模型 SHA256、Compose 配置通过。当前两智能服务镜像构建中；未宣告统一运行通过或原始根因确认。
- R17 run 48185185677 / job 147898225511：in_progress，restic 固定源码与工具链已通过，正在原生构建。Gitea/Node-RED 数据恢复与撤销试验尚无结论。
- R17 run 48185413906 / job 147899026003：in_progress，Authelia 固定源码与 Go 工具链通过，原生登录/退出回归正在运行。
- 同一 run 的 android-static job 147899026495：completed/success；固定原件 checkout、git apply --check、git apply、git diff --check、XML 解析及9类存储域排除断言通过。android-build job 147899149224：skipped（未取得 SDK 许可证明确同意）。不等于 APK 编译、合并 manifest、Android 厂商备份行为或实机验收。
- R17 run 48185626842 / job 147899779519：in_progress，配置验证候选，未启动业务容器。
- 本轮复核未观察到新终态失败；历史失败保留，不把进行中计为成功。

## 已提交实际工程
| Commit | 文件及范围 |
|---|---|
| d956a6c5752cfe13ee38ec369aa5331bed6253b8 | .github/workflows/r17-project-recovery.yml：复用 R3 restic 原生构建、R14 项目工作流、固定 Gitea 原生 DeleteAccessToken API；撤销令牌、停机备份、独立目录恢复、SQLite integrity_check、应用重新读取项目及恢复后拒绝旧令牌 |
| 7a62f8347b270c3c52625661580eff0576473fd3 | patches/r17-android-backup-restrictions.patch：固定 llama.cpp Android 示例的原生 manifest 与备份 XML 配置裁剪 |
| 7fa0546ab935ff776f6982c862f45f3cefc70dc9 | .github/workflows/r17-identity-android.yml：复用固定 Authelia 上游第一因素、退出、TOTP 测试；Android 静态测试及明确同意后才允许的 APK 构建 |
| 4aa1ca63a977eb86817a1da302406023d9ffdf79 | integrations/security/r17-network-test/compose.overlay.yml：候选网络分段，移除 Envoy 与模型服务共享网络，保留网关到应用和权限裁定连接 |
| 2e8d1cff67195d2c84ce5b228b9d79d97f4f708f | .github/workflows/r17-security-network-config.yml：合并原生 Compose 并校验实际声明网络成员及端口；仅配置验证，不启动业务服务 |

来源：既有 R3/R14/R15/R16 工程工作流；Gitea 2e315998d3ea05cdb674568ec7eb96871a1c709e routers/api/v1/user/app.go；restic f6b8187e1065245e3fb86c652e5aae0cb7880dde doc/020_installation.rst；Authelia 2c2e5980c5acfbf9dd68583c5194876f8f3fcca3 internal/handlers/handler_firstfactor_password_test.go, handler_logout_test.go, internal/totp/totp_test.go；llama.cpp 0a59041a37667478c8dd35f5b37ed264455372ef examples/llama.android/app/src/main/ 下 AndroidManifest.xml（blob 8f7c606b41ecb1b1ee3316e3f2755c94908363cd）, res/xml/backup_rules.xml（148c18b6593d922c6d96567bb22251a151668f5b）, data_extraction_rules.xml（0c4f95cab912665e8bfd0f0856471908c4d10d5b）；Android 官方 https://developer.android.com/identity/data/autobackup；Docker 官方 https://docs.docker.com/compose/how-tos/networking/ 及 https://docs.docker.com/reference/compose-file/merge/。

## 验收边界及剩余工作
- V01：正式 Owner 本地登记、真实 MFA、身份和业务授权网关联通、撤销及绕过拒绝未完成；R17 测试是上游组件/模拟上下文证据，不是正式账号。
- V02：R16 智能联合重跑中；需明确断网负向验证及目标设备。
- V03：历史持久化已有证据，真实授权记忆范围和语义检索未验收。
- V04：项目创建读取已有证据，R17 实际数据库恢复及恢复后重读待运行；完整任务成果生命周期仍缺。
- V05：原配置 Envoy 与 llama-server 同网络；R17 分段是候选变更，仍需真实业务容器运行/负向网络探测、进程文件密钥隔离及真实受控工具授权。
- V06：已有 Renovate 只读候选发现及 CI 工具版本回滚，未实现完整系统组件进化与依赖合规。
- V07：已有文件恢复；R16 智能应用存储恢复和 R17 项目存储恢复待结果。同一 Runner 不等于独立设备。测试数据与令牌不得作为真实凭证或生产数据库使用。
- V08：实际应用版本回滚及数据兼容、完整回归未验收。
- Android：静态配置通过仅证明配置文本；API 36.1 跨平台传输及厂商具体行为尚未验证；SDK 许可证须由 Owner 阅读同意，之后才构建 debug 候选，正式签名及实机测试另有证据需求。

完整功能验收仍0/78，完整端到端验收0/8；8/8有阶段性证据。R17 未修改原总体规划、冻结历史版本或生产环境；未生成正式 Owner 账户/私钥、未使用真实个人数据、未配置新增付费资源。三项新增 Actions 任务均使用已有托管 runner，仍受账户额度限制。候选配置及测试编排不引入原创业务功能或原创授权策略。暂不将测试通过或任务提交等同于系统完成。
