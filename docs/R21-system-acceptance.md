# R21 工程建设与实际验收台账

基线 V1.8.0；继承 R1–R20、三大核心、八大管理中心、唯一 Owner、合法开源复用原则、78项初始需求、V01–V08及最终统一源码交付。原规划不变，不新增原创应用功能，不用局部测试替代完整验收。

## R20 七次运行最终复核（2026-12-09 UTC）

- 48310073991 / 148324583628：记忆模型目录权限失败，历史保留。
- 48310325119 / 148325449124：Android adb及AVD路径失败，历史保留。
- 48310898964 / 148327460284：Renovate RegExp.escape兼容失败，六个来源子作业成功，历史保留。
- 48310724511 / 148326845273：completed/success；目录权限修复完整复测通过。固定本地嵌入模型、原生知识写入、释义查询、工作区命名空间分离、重启后检索及索引移除全部通过。artifact 16290994100，sha256:54d92975476aa39bc9bfe04b370a629291a69fe9a4a535dbbaef2f60d698a502，到期2026-12-16T13:46:44Z。仅合成数据，非完整五层记忆、细粒度授权或彻底删除。
- 48310592014 / 148326376170：completed/success；原生Authelia密码+TOTP会话及NGINX auth_request代理至Gitea只读实际项目，未完成MFA、匿名伪造身份、越权写入、旧会话及身份服务中断拒绝均通过。artifact 16291030278，sha256:f8747a71ecbdc09a01df6ddf540a1f063f7aa0a400bd92ca64e1d3d3f8e7c798，到期2026-12-16T13:23:20Z。测试身份及共享宿主，非正式Owner及全面业务隔离。
- 48311149325：completed/success，七个子作业全部成功；Node24兼容修复通过，Renovate45.23.1扫描44份工作流及252次依赖引用、候选查询、文件摘要一致与干净工作树；六个固定上游源码根许可证及锁文件来源核验。artifact 16290465138，sha256:7c16c5e50c54c0db6ccb8dc31e9b1caf7f21d9767ea6f640bcddd77dfe0871c4，到期2026-12-16T13:21:26Z。不是252个不同组件或全依赖合规，也未自动升级业务。
- 48310761737 / 148326974564：completed/failure；SDK、ADB、AVD路径已通过，emulator 37.3.10.0在启动时因userdata空间不足退出，available 7154.94 MB / need 7372.80 MB，ADB timeout退出124。APK未安装。

R20最终累计58次工作流（40成功、18历史失败）。历史R15根因未知，R16重跑成功，仍保留原始失败。

## R21实际提交与结果

| Commit | 文件及实际结果 |
|---|---|
| 93766dcfc8f335563fcbbfa200441910ddf0ac53 | .github/workflows/r21-android-runtime.yml；48340153110 / 148432043255 completed/failure；2GB分区配置及存活检查仍未越过模拟器固定空间要求：available7150.03MB/need7372.80MB。 |
| ea9ca5de0868cc5426f982124f0e96eebfc7e1ce | 同文件；48340724151 / 148434097900 completed/success。清理本次不使用的托管Runner SDK CMake 3.31.5/4.1.2、NDK 27.3.13750724/29.0.14206865/30.0.16248370，磁盘约7.0G→14G，保留目标镜像、ADB、APK签名工具；9,000 MiB前置检查通过。AOSP API33/x86_64模拟器启动、原APK安装返回Success、飞行模式设置及Wi-Fi/数据关闭、应用启动Status: ok、进程存活及崩溃检查通过。artifact 16301654385，sha256:c586cc6b4acf2e4f38f4b8dda606a2331158da3c8ed13480fa0a327dfd69eb0a，到期2026-12-16T15:50:05Z。并非真实手机或实际推理。 |
| 26b268981b03c5db7bec6ecf64365322452c715c | .github/workflows/r21-memory-recovery.yml；48340381063 / 148432851967 completed/failure。restic、固定模型准备通过，llama.cpp原生Dockerfile apt install层四项Ubuntu安全软件源包返回404（libheif-plugin-aomdec/libheif1/libcups2t64/libheif-plugin-aomenc），exit100。未执行新排序及恢复断言。 |
| 4f225500630fd5e0d13002a49a97c004ab6cef6d | 同文件，遇实际404才执行最多3次原生Compose build --pull、有界等待、失败层重新执行、保留日志；不关闭APT签名校验。48341565523 / 148437127813 queued（最后一次观测）。具体镜像同步原因未经独立证实，修复复测未通过前不认定已解决。 |
| f2a89417eb1af4963d90e25981624f25408c7f5a | .github/workflows/r21-application-rollback.yml；48340605146 / 148433660467 in_progress，两个实际发行版本源码构建中；Gitea v1.24.6 commit08c6ea6728ee35a16f9a39588e725044b7f389cd及v1.24.7 commit99053ce4fa2b45f1bca5837418c0c57f793ca824已核实。隔离合成环境测试原生应用A→B→A，升级前加密快照，升级后原始Issue一致性，新写入单独保留，回滚恢复原始快照与版本及越权拒绝。旧发行版非生产推荐。不是保留升级后全部写入的无损回滚。 |
| 1d9659a6d171bbce3f9d72a17baa4ba7e3168a75 | .github/workflows/r21-unified-mfa-memory.yml；48340996150 / 148435092209 in_progress，Gitea后端构建中。合并R19三核心同环境测试及R20原生MFA项目业务、离线记忆验证，资源分阶段；仍是候选统一研发环境，不是完整产品部署。 |
| 5dcdc6908696040fc41243d9f7ae90222de1259f | .github/workflows/r21-android-inference.yml；前置Android smoke成功后GitHub workflow_run实际触发48341351272 / 148436366280，in_progress，SDK工具准备中。复用同一APK，不改原生应用；固定Qwen3 0.6B GGUF及SHA-256经ADB导入，在模拟器禁用网络设置下使用原生文件选择器、消息UI及模型输出断言。uiautomator测试编排，不新增业务逻辑。尚无推理通过证据。 |

R21已观察7次新工作流（1成功、2失败、4未结束，其中1 queued）；累计65次（41成功、20历史失败、4未结束）。上述为工作流计数，不是功能实现比例。

## 原生来源与本轮工程边界

- Android：R18已授权debug APK及R19独立核验，原生SDK/ADB/emulator；固定llama.cpp 0a59041a37667478c8dd35f5b37ed264455372ef 的 examples/llama.android/app/src/main/java/com/example/llama/MainActivity.kt、MessageAdapter.kt及 res/layout/activity_main.xml、item_message_assistant.xml、item_message_user.xml，复用原生OpenDocument与消息控件。模型复用R19已校验Qwen3 0.6B，revision a41486f827d17edd055fe6b3b0ba3f8d427c0519，SHA256 da2572f16c06133561ce56accaa822216f2391ef4d37fba427801cd6736417d4。只移除一次性Runner不使用的SDK组件，不改用户手机；不自动接受新许可证。模拟器关闭网络设置不等于验证所有网络路径物理断网。
- 记忆恢复：复用R20原生AnythingLLM raw-text/vector-search/update-embeddings及R19固定restic，增加同一工作区内两个竞争文档的排序、SQLite及LanceDB完整存储停机备份、恢复后排名及访问拒绝。实际恢复仍待验证，不能认定完整长期记忆。
- 业务版本回滚：固定历史Gitea发行标签、Makefile、custom/conf/app.example.ini及 tests/integration/api_issue_test.go，原生编译与REST API，restic快照恢复。没有修改正式工程使用的Gitea版本。
- 统一运行：复用R19与R20成功工作流；安全网关仍为测试适配，未引入原创应用功能或授权规则，未建立真实Owner凭证，未实现完整进程、文件及密钥隔离。
- 未使用真实个人数据、未部署生产、未购买资源；CI消耗现有额度。临时GitHub证据不是永久统一交付档案。

## V01–V08

V01：原生MFA真实项目只读授权通过；正式Owner本地登记、全业务权限绑定未完成。
V02：四业务容器隔离外网后推理通过，AOSP模拟器APK安装启动通过；Android实际推理与ARM64实机待验。
V03：原生语义记忆、重启、工作区命名空间、索引移除通过；排序与向量库恢复复测待验，完整五层记忆未完成。
V04：项目恢复、任务关闭重开及成果保存通过；完整管理中心交互未完成。
V05：实际网络隔离、真实项目MFA业务只读入口、撤销及故障拒绝通过；完整业务进程文件密钥隔离及实际Owner权限未完成。
V06：44工作流252次依赖引用、六源核验成功；全传递依赖合规、实际应用升级回滚待验。
V07：两套真实应用数据库及项目跨Runner恢复通过；向量恢复、正式数据、正式密钥及物理设备待验。
V08：故障阻断与恢复、旧工具回滚通过；实际业务版本回滚候选运行中。

完整功能验收仍0/78、完整端到端验收0/8、8/8阶段性证据。原标准不变，尚未完成统一源码包交付。下一轮优先检查48341565523、48340605146、48340996150、48341351272。
