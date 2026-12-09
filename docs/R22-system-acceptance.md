# R22 工程建设与实际验收台账

基线 V1.8.0；继承项目来源中的唯一 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五控制平面、五设备配置、十二进化活动、78项初始需求、V01–V08及最终一次性完整源码交付。原规划不变，不新增原创应用功能，不将局部测试替代完整验收。

## R21七次运行最终复核

- 48340153110 / 148432043255：completed/failure；模拟器分区配置未越过固定空间要求，历史保留。
- 48340724151 / 148434097900：completed/success；实际AOSP API33/x86_64安装启动、网络设置关闭及崩溃检查通过。
- 48341351272 / 148436366280：completed/success；原APK、固定GGUF模型校验及ADB传输、原生文件选择器导入、原生UI输出、无崩溃断言通过。**证据校正**：日志实际捕获的非空输出只有 <think>，原R21测试提前满足条件，不能证明完整有效回答。artifact 16302543703，sha256:fe483d8e48f1a9e823170fae159ed2558866db001d9b0012816cafc035ddeaad，到期2026-12-16T15:53:59Z。真实手机仍未验收。
- 48340381063 / 148432851967：completed/failure；Ubuntu软件包404，历史保留。
- 48341565523 / 148437127813：completed/failure；三次有界重试仍失败。AnythingLLM Noble libcups2t64 2.4.7-1.2ubuntu7.16及llama.cpp Ubuntu26.04 libheif-plugin-aomdec/libheif1/libcups2t64/libheif-plugin-aomenc等包由security.ubuntu.com返回404。未执行新排序及恢复断言；具体服务端原因未确认。
- 48340605146 / 148433660467：completed/failure；Gitea历史版本A/B及restic原生编译通过，A启动后健康端口连接拒绝，30次重试未成功。未保存原始服务启动日志。固定A源码 modules/setting/database.go 明确要求SQLite3编译支持；原TAGS仅bindata，已确认配置缺陷，但未经启动日志及复测证实为唯一根因。
- 48340996150 / 148435092209：completed/failure；restic、Gitea、Authelia原生编译成功，AnythingLLM Yarn生产依赖安装阶段ENOSPC，尚未运行新增联合验证。

继承历史台账R21累计65次（42成功、23历史失败），零运行中。Android工作流成功不等于完整回复或V02验收。R20 MFA真实只读业务、知识记忆及全量依赖扫描此前实证仍保留。

## R22实际新增提交和复测

| Commit / 文件 | 实际运行及最新观察 |
|---|---|
| 06acebe53451bb76687362b31ff78ed71ea3bfb2 / .github/workflows/r22-application-rollback.yml | 48362566738 / 148512795097 in_progress；两个实际Gitea历史版本编译中。按上游Makefile、Dockerfile及modules/setting/database.go使用bindata sqlite sqlite_unlock_notify；版本输出须证明sqlite编译标签，保留健康及安全断言，增加进程存活及限定诊断。A→B→A真实应用升级与快照回滚尚未通过。 |
| bddfa6a44bab25dd04731a1303c569d07018b609 / .github/workflows/r22-memory-recovery.yml | 48362658781 / 148513122469 in_progress；restic编译中。保持Ubuntu原security pocket与签名验证，给deb822原官方security URI加入官方archive备用路径，APT重试、HTTP no-cache、Update Error-Mode any；原生Dockerfile仅构建获取适配，保留diff证据。清理一次性托管Linux Runner不用的Android SDK/NDK/CMake/system images、.NET、GHC目录；16,000 MiB前置检查；分服务build --pull及清理未使用构建缓存，不删除已标记运行镜像。 |
| 239486dd1fccee3c3ce92c500fb2a73376b3b738 / .github/workflows/r22-unified-mfa-memory.yml | 48362670819 / 148513164961 in_progress；restic编译中。复用同一签名软件源适配及临时磁盘清理、分服务构建以处理真实ENOSPC。原三核心联合、MFA业务、记忆、任务、离线推理、恢复断言保留。 |
| c3ed92a3147e7dc3832b4ea4166f9d8b696de5ab / .github/workflows/r22-android-completed-response.yml | 48362804494 / 148513637218 in_progress；模拟器启动中。复用R21已签名核验的APK和固定GGUF，不更改应用、不重新接受许可证。根据固定MainActivity.kt原生Flow.onCompletion重新启用user_input和fab的行为，要求两个控件可用、原始问题可见、完整回答含实际问候文本、排除仅<think>输出，二次读取稳定结果及无崩溃。 |
| 784ad7fbf7a13117756adaaa7bbe72dbc4aac775 / .github/workflows/r22-isolated-project-mfa.yml | 48362996083 / 148514332392 in_progress；原生Gitea后端编译中。复用R20通过的MFA业务测试，真实Gitea独立非特权服务账户及native systemd-run transient unit，NoNewPrivileges、ProtectSystem=strict、ProtectHome、PrivateTmp、PrivateDevices、RestrictSUIDSGID及仅项目目录写入；核对实际/proc UID/NoNewPrivs、项目账户可读自身库且不可读身份密钥/网关令牌、身份运行用户无特权时不能读项目库。有效MFA会话尚未退出时暂时暂停测试身份服务，网关限时拒绝，恢复后业务重新读取，再执行退出旧会话拒绝。不是完整进程/网络/密钥隔离或生产Owner权限。 |

R22截至观测新增5次实际工作流，均未结束，继承累计70次（42成功、23历史失败、5进行中）。5个工作流提交及本台账共6次工程提交。未宣告修复复测成功。

## 来源与边界

- Ubuntu 官方归档说明 https://ubuntu.com/project/docs/how-ubuntu-is-made/concepts/package-archive/ 与 https://documentation.ubuntu.com/security/software-integrity/archive-verification/ 。保留security.ubuntu.com、原始Ubuntu签名及全部依赖包，未禁用校验或采用未验证第三方源。适配效果待实测，尚非完整可复现依赖锁定。
- Gitea v1.24.6 commit08c6ea6728ee35a16f9a39588e725044b7f389cd、v1.24.7 commit99053ce4fa2b45f1bca5837418c0c57f793ca824 固定上游源码；仅隔离回滚测试，不替换现有工程正式候选。恢复升级前快照不意味着保留升级后全部写入。
- Android 固定llama.cpp 0a59041a37667478c8dd35f5b37ed264455372ef 的 examples/llama.android/app/src/main/java/com/example/llama/MainActivity.kt 原生OpenDocument与Flow.onCompletion。R21已有推理开始证据，不夸大为有效回复完成。
- 业务隔离：复用R20固定Authelia原生API及官方NGINX auth_request适配、Gitea原生服务、systemd原生服务限制。测试在一次性Runner内，宿主仍由CI管理；本轮仅Gitea服务账户隔离、真实MFA业务链测试，不替代正式Owner或完整安全核心隔离。
- 未使用真实个人数据、未生成正式Owner凭证、未部署生产、未购买额外资源。原有CI额度仍消耗。未改变原始总体规划或增加原创应用功能。历史失败不可删除，临时产物非最终源码交付。

## V01–V08验收边界

V01：原生MFA实际项目只读授权通过；正式Owner本地登记、全业务权限绑定未完成；有效会话故障拒绝与服务UID隔离复测中。
V02：四业务容器隔离外网后推理通过，AOSP模拟器APK安装启动及模型开始生成通过；完整原生Android回复及ARM64物理设备待验。
V03：原生本地知识记忆检索、重启、工作区命名空间和索引移除通过；排序与向量库恢复复测中，五层记忆未完成。
V04：项目恢复、任务关闭重开及成果保存通过；完整管理中心交互未完成。
V05：实际网络隔离、真实项目MFA业务只读入口、撤销及故障拒绝通过；完整业务进程文件密钥隔离及实际Owner权限未完成。
V06：44工作流252次依赖引用、六源核验成功；全传递依赖合规、应用升级回滚待验。
V07：两套实际应用数据库及项目跨Runner恢复通过；向量恢复、正式数据、正式密钥及物理设备待验。
V08：故障阻断与恢复、旧工具回滚通过；实际业务版本回滚复测中。

完整功能验收仍0/78、完整端到端验收0/8、8/8阶段性证据。下一轮优先核查48362566738、48362658781、48362670819、48362804494、48362996083终态。正式Owner凭证只能由最终可信环境建立；不得以合成身份替代。最终统一源码包仍未完成。
