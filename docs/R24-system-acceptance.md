# R24 工程复核、实际验证与本地验收边界

基线 V1.8.0。继承项目来源中的唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录A—V、78项初始需求、V01–V08及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R23 全部三次运行最终复核

| Run / job | 实际结果 |
|---|---|
| 48373208920 / 148550799331 | completed/success；R22 226/NAMESPACE故障修复后，原systemd所有保护选项及同配置预检通过；实际Gitea非特权服务UID、NoNewPrivs=1、跨账户文件读取拒绝、有效MFA会话时认证服务暂停导致业务拒绝及恢复后读取通过。原目录移至/srv后通过完整复测，但原具体失败系统调用未记录，不能断言唯一根因。 |
| 48373632932 / 148552315080 | completed/success；R22联合测试、M5独立合成治理仓库原生ACL、具备write:repository scope的普通运行身份仍拒绝修改、私有仓库拒绝、所有者修订、撤销访问；合并SQLite/LanceDB排名恢复，restic snapshot 579ed0df，恢复后原生检索排名一致。非实际AI工具执行或正式Owner。 |
| 48373824964 / 148553014184 | completed/success；9个固定上游Git源码包与工程快照、根许可证和锁文件清单、SHA256验证，归档约200MiB/208728262 bytes。未含两个子模块实际文件、全部传递依赖、模型、Git历史、正式部署，非完整分发许可判断。 |

历史台账R23最终73次（49成功、24历史失败、0进行中）。无未闭合的新R23运行失败。R22独立进程故障已完整复测解决，不删除历史记录。

### R23临时证据
- 隔离：artifact 16318624519，sha256:bf304fa95d9175af551e666faf5e641ea5d495ef3e9dc618eddb9b9a0e9a49ee，2026-12-16T18:32:13Z到期。
- 联合：artifact 16323569255，sha256:ac066dae66b22ff2d81a70b88a6fe4c7e6b5a3c2359fffa0f53b9f4b75592960，2026-12-16T19:04:37Z到期。
- 源码：artifact 16320000741，sha256:dbbdf8530ddd7c446db3a1f419b2725f16e9a59bb7c95c9662af6597b39172ae，2026-12-16T18:27:28Z到期。以上摘要为GitHub归档ZIP摘要。

## R24实际提交、验证及运行

| Commit / 文件 | 实际结果或当前观察 |
|---|---|
| bfe302884f3aeca96ff1b395fd05f5d32eda8064 / .github/workflows/r24-protected-chat-memory.yml | 48387398046 / 148601498581 in_progress，Gitea后端编译中。复用R23联合运行与治理/排名恢复，新增实际MFA保护的固定workspace chat路由，沿用Authelia官方NGINX auth_request，精确路径、POST、Origin和Content-Type约束、后端凭证覆盖、首次未完成MFA及伪造头拒绝、有效MFA时真实推理、跨来源及其他路径拒绝、暂停认证服务阻断与恢复、旧会话拒绝。使用Runner内部应用IP及合成全局API key，仅测试；尚非正式细粒度授权、全网络不可绕过安全边界、浏览器完整CSRF机制或Envoy/OPA/Authelia全链集成。工作流名称中的experience memory recovery仅继承历史知识/治理及排序恢复，并非新M4自主经验记忆功能。 |
| 6e058064221f6488bc44364a535d15503f97820b / .github/workflows/r24-independent-artifacts.yml | 48387627986 completed/success；source job148602327977独立Runner重新接收R23归档，全部记录SHA256、9固定身份/清单与tar列表、工程提交635e0a7c...一致，发现AnythingLLM有2个gitlink尚未实体化，其余记录0；记录58个依赖锁文件路径及未发现LFS指针。不是重新获取每个上游树的独立字节比对或全面合规。android job148602328740原R18 APK SHA256、v2签名、zipalign -c -P 16、ARM64/x86_64 ELF LOAD段至少0x4000均通过，未修改APK、未重新签名、未新增SDK许可。非物理设备或16KiB运行时通过。 |
| 2910016b127c6bbc1fab9625686f322234b828d2 / integrations/security/r24-owner-local/configuration.yml | 无真实凭证的本机候选配置，原生Authelia默认deny、精确user:owner AND group:lysle-owner two_factor，禁用管理界面/自行重置与修改密码/remember me，外部私密文件提供密钥，本机TLS；使用示例域且仍为候选，未经真实可信环境登记。 |
| 08df72b5fad78461d7d2a6bb524f122c2cb62191 / .github/workflows/r24-owner-and-submodules.yml | 48388353078 in_progress；owner job148604939073编译固定Authelia原生API开发二进制，随后验证上述本地候选配置，随机测试密码经原生Argon2id哈希、私密文件随机密钥、两身份同组且均完成MFA、只有准确Owner用户名获准；无真实个人凭证。submodules job148604939628 completed/success，按固定父树gitlink真实取得browser-extension 385d36c0807221e6674d1325ef06505746c49ceb、embed 35769a6d055f8c4844f359b1504cf40c24cf503a，均核对MIT根许可证及确切commit/tree，源码归档和SHA256校验通过。保留嵌套gitlink/LFS清单，不代表所有依赖及构建验证。 |

R24已观察3次新增工作流（1整体成功、2未结束），继承累计76次（50成功、24历史失败、2进行中）。成功的子作业不重复计为工作流成功。此台账加前四次提交，共5次实际工程提交。未发现R24终态失败；两项进行中不得认定已通过。

### R24 临时产物
- source independent 16326073898，sha256:c30f3a3835e7055e7f66cbd1c56c18a1e0d5d1ff476466dc6c8185d899401032，2026-12-16T19:35:42Z到期。
- Android static 16325049407，sha256:48d457a5a7af625d8f55566b79c8c53d51ff25e9abae98d57a7cd19f5dd826af，2026-12-16T19:35:20Z到期。
- AnythingLLM supplemental 16326879725，190984 bytes，sha256:4997c24f2ff02b3c1a742dde57e90dd192706cf4c0967ca6ddfec81619b5af2b，2026-12-16T19:39:04Z到期。九个主快照与两个子模块为11份源码快照，尚非统一安装包。

## 本地 Android 实机验证交接（人工自愿执行，不是已完成）

原上游Debug APK，非完整Lysle产品。固定llama.cpp 0a59041a37667478c8dd35f5b37ed264455372ef；Android13/API33最低，target36，ARM64/x86_64。原artifact https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/48187966113/artifacts/16229659841 （2026-12-15T23:58:58Z到期，需私有仓库权限）。内部APK实际SHA256：
0373ac6b940fd5f2829352fb9576f2feefb3c1a35a6a0be1732c7fc8bd63a791
固定公开模型 https://huggingface.co/ggml-org/Qwen3-0.6B-GGUF/resolve/a41486f827d17edd055fe6b3b0ba3f8d427c0519/Qwen3-0.6B-Q4_0.gguf
模型SHA256 da2572f16c06133561ce56accaa822216f2391ef4d37fba427801cd6736417d4 。

仅在愿意进行调试测试的兼容设备上，校验APK与模型内部摘要、确认原始签名、安装原APK（遇设备保护提示或签名不匹配不要绕过、不要清除已有应用数据），导入固定GGUF，关闭网络设置，输入 Say hello in one short word. /no_think，确认生成实际非空问候、控件恢复、进程存活；重开应用后重复测试。可选ADB仅查询非敏感规格：adb shell getprop ro.build.version.sdk、adb shell getprop ro.product.cpu.abilist、adb shell getconf PAGE_SIZE。记录设备型号（可省略）、系统版本、ABI、页大小、是否成功、错误文本；不上传设备序列号、个人数据、密码、MFA密钥。不要将调试APK用于正式私人数据。原APK到期应重新合法构建或使用此前完整可信归档。

官方16KiB核验依据：https://developer.android.com/guide/practices/page-sizes 与 https://developer.android.com/tools/zipalign 。16KiB静态对齐只是必要的兼容性检查，不是运行时保证。

## 正式Owner本地登记边界

新配置基于固定Authelia上游 docs/content/configuration/methods/secrets.md、security/access-control.md、session/introduction.md、first-factor/introduction.md、miscellaneous/administration.md、reference/guides/passwords.md及native CLI。候选中的example.com只用于本机合成测试，真实使用需在Owner可信环境内改为其控制的域名与正确可信TLS，独立专用账户及0700目录、0600私密文件，选择经验证的正式构建、正式安全执行链及备份恢复后再登记。
本地使用原生交互命令 authelia crypto hash generate argon2 生成密码摘要，不将实际密码作为命令行参数；用户文件仅保留owner一项及lysle-owner组。通过本地受限文件提供独立存储加密密钥、会话密钥及必要JWT密钥（AUTHELIA_STORAGE_ENCRYPTION_KEY_FILE、AUTHELIA_SESSION_SECRET_FILE、AUTHELIA_IDENTITY_VALIDATION_RESET_PASSWORD_JWT_SECRET_FILE）。TOTP在可信本地环境用原生登记机制完成并保留离线恢复机制；不上传密码、种子、私钥、cookie或数据库。当前使用本地filesystem notifier、原生开发API二进制及测试证书，不是正式生产登录产品。实际Owner登记、全部业务权限及可信设备最终验收尚未完成。

## 八大管理中心与五层记忆
独立安全中心：实际MFA业务授权、独立进程及有效会话故障阻断实证；实际chat及唯一Owner边界候选运行中。
自主智能中心：本地推理及Android完整原生回复，16KiB静态通过，实机未验。
长期记忆中心：M1即时会话及上下文局部实证；M2项目任务及成果；M3本地知识检索和恢复；M4工程台账与失败经验记录，尚非自动提取/检索/利用的完整经验系统；M5原生独立治理仓库合成ACL/版本/撤销通过，正式Owner/AI执行链和完整治理记忆未完成。
项目管理中心：项目/任务业务及独立环境恢复。
任务执行中心：任务关联、关闭、重开与成果保存、Node-RED原生工作流。
工具扩展中心：原生只读工具、权限拒绝及撤销；真实全部工具隔离待验。
自主进化中心：有限只读依赖扫描、六源核验、11份固定源码快照及实际Gitea历史版本升级回滚；全面合规及授权发布机制未完成。
数据资产中心：两套实际应用数据库、向量存储及Gitea跨Runner恢复，正式数据、密钥及物理设备未验。

## 完整验收
V01：原生MFA项目业务、独立UID及文件拒绝实证；正式Owner可信本地注册、全部业务授权待完成。
V02：四业务容器断开外部入口后推理、Android模拟器原生完整回复Hello!及16KiB静态检查通过；ARM64物理设备、完整产品运行未验。
V03：语义检索、排序、向量恢复、治理记录ACL通过；完整五层记忆、M4和实际AI授权未完成。
V04：项目任务与成果、跨环境恢复通过；完整管理中心交互未完成。
V05：真实业务MFA只读授权、有效会话故障阻断、独立进程/跨账户文件拒绝通过；完整全组件安全隔离及受保护智能入口待验证。
V06：44工作流252次引用、六源核验、九主源码和两子模块归档、实际历史Gitea升级回滚；完整自主进化及传递依赖合规、永久统一交付未完成。
V07：两套实际应用库/向量存储及Gitea跨Runner恢复通过；正式Owner密钥、真实数据和物理设备灾难恢复待验。
V08：实际Gitea A→B→A加快照回滚通过；完整跨组件版本回滚和兼容性回归未完成。

完整功能验收仍0/78、完整端到端验收0/8、8/8阶段性实证覆盖。未将单一应用版本回滚、合成身份、模拟器或源快照认定为完整系统验收。未使用真实个人数据、未生成正式Owner凭证、未修改生产权限、未部署生产、未购买额外资源；托管CI及归档消耗现有额度。下一轮优先核对48387398046及48388353078终态及实际失败。最终一次性完整源码包尚未交付。
