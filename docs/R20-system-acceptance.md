# R20 工程建设、实际故障与验收记录

基线：V1.8.0；继承 R1–R19、二十大建设体系、九层架构、21阶段、三大核心、八大管理中心、唯一 Owner、合法开源复用原则、78项初始需求、V01–V08及最终统一源码交付。原规划不变，不新增原创应用功能，不以候选或局部测试替代完整验收。

## R19 最终结果（2026-12-09 UTC复核）

| Run / job | 实际结果及证据 |
|---|---|
| 48195459320 / 147933941934 | completed/success；R16/R18组合分区同环境运行、restic原生编译、Gitea原生编译、四服务真实推理与安全网关、Gitea/Node-RED项目生命周期、私有仓库/项目/关联Issue创建关闭重开和结果保存、只读令牌权限拒绝及撤销、Renovate只读扫描均通过。网关直接模型IP探测超时（curl 28），切断外部入口后四容器仅内部网络，宿主外部TLS正向对照、应用外部连接拒绝及本地新会话推理成功。restic snapshot 7a279e36，no errors were found，原始和恢复SQLite均返回 [('ok',)]，应用恢复及历史一致性通过。宿主仍联网，不是物理设备断网。 |
| 48195838432 / 147935265286 | completed/success；R19 YAML修复后原生Authelia身份服务启动、密码与TOTP合成双因素会话、身份绑定的双因素路由授权、退出后旧会话拒绝和测试凭证删除通过。真实服务、合成身份；并非正式Owner注册或完整业务权限绑定。 |
| 48195748489 / 147934954001 | completed/success；R18 APK独立Runner复核SHA-256、v2签名、最终Manifest、API33最低/API36目标、ARM64及x86_64原生ELF、不声明INTERNET权限、allowBackup=false。非实机。 |
| 48195661430、48195746457 | 历史YAML格式失败，无job。修复提交5435104634e0c7645be2a7029e3089beff7927f0已通过完整复测。 |

R19台账累计51次（37成功、14历史失败）。R19临时运行证据artifact 16236710920，ZIP SHA-256 bcfcd89038ee9cb79862513797268189a9bb5af56f1b48fe085ce07fa164e24a，到期2026-12-16T01:00:27Z；Gitea编译诊断16237275005，到期2026-12-16T01:00:28Z。R18 APK artifact 16229659841，约130MB，到期2026-12-15T23:58:58Z；R19 APK检查artifact 16234301120，到期2026-12-16T00:24:55Z。临时归档非永久交付。

## R20 实际新增工程与故障修复

| Commit / 文件 | 实际运行及最新观察 |
|---|---|
| b20ad6c5763e49c7d35c500b4dc9d0933d295c3a / .github/workflows/r20-memory-runtime.yml | 48310073991 / 148324583628 completed/failure。准备嵌入模型时 mkdir: cannot create directory ... Permission denied；原流程先将storage归属切换至1000:1000，随后runner下载无法写入。 |
| 86287d8cc0e4ba23457ac25be7418a108b3cdfb7 / 同文件 | 将模型下载、SHA校验及.env配置准备移到既有权限切换之前，不扩大运行时权限。48310724511 / 148326845273 in_progress，模型准备和合并配置已通过，智能镜像编译中。 |
| 386f6250cbb98a0a64aa57e8f99c1b4f7fb499cc / .github/workflows/r20-android-runtime.yml | 48310325119 / 148325449124 completed/failure。APK校验、KVM权限和已许可SDK包安装通过；启动时 adb: command not found、Unknown AVD name。 |
| 74d42a5d0a8910dea6f4b2a9d6f6c0ec3db4f642 / 同文件 | 安装platform-tools，验证绝对adb路径，显式共享临时ANDROID_AVD_HOME与--path，启动前检查AVD配置及列表，限制等待时间。不自动接受额外许可。48310761737 / 148326974564 in_progress，工具链准备通过，AOSP API33模拟器启动中。 |
| b0c036894ca50790f1918ed9ff6adb184376a18f / .github/workflows/r20-mfa-project-gateway.yml | 48310592014 / 148326376170 in_progress，Gitea后端编译中。复用R19 Authelia MFA及原生Gitea API、Authelia官方NGINX auth_request集成配置裁剪，临时loopback TLS代理保护合成项目的只读入口；验证未完成MFA、匿名伪造身份头、非GET写入、内部鉴权路由、退出后旧会话与身份服务中断拒绝。 |
| a2f6ee8792eb53f078321d8817bd798df62b53b8 / .github/workflows/r20-evolution-provenance.yml | 48310898964 completed/failure。六个源码来源矩阵job均completed/success；discover job148327460284在extract阶段失败，原生Renovate日志 TypeError: RegExp.escape is not a function。 |
| f0a378646e3aabff8d9eea391af151e809eb5ba8 / 同文件 | 复用R19成功的固定setup-node action及Node24工具链，增加RegExp.escape支持前置断言。不修改Renovate功能代码。48311149325 in_progress，Node24环境准备中。 |

截至本轮观察，新增7次工作流（3失败、4进行中），继承R19累计58次（37成功、17历史失败、4进行中）。六个来源核验成功属于子作业，不计为该工作流整体成功。未宣告三项修复的完整复测成功。

### 已成功的R20来源核验（仅源码及根许可证清单）
- AnythingLLM 6addb45d6659a573e35d7b33794d2e9e81c7e0ba，artifact 16289235542。
- llama.cpp 0a59041a37667478c8dd35f5b37ed264455372ef，artifact 16289320462。
- Authelia 2c2e5980c5acfbf9dd68583c5194876f8f3fcca3，artifact 16289175571。
- Gitea 2e315998d3ea05cdb674568ec7eb96871a1c709e，artifact 16289445334。
- Node-RED f613ba109eff360a1c8f8cb9add7b39531c75f12，artifact 16289300507。
- restic f6b8187e1065245e3fb86c652e5aae0cb7880dde，artifact 16287683671。
全部核对固定commit、Git tree、根许可证文件及存在的依赖锁文件摘要，证据上传成功。不是完整传递依赖合规或分发许可判断。其他核心组件及所有依赖许可证待核验。归档有效期约7日。

## 开源来源和测试边界

- 长期记忆候选：AnythingLLM 固定提交的 server/endpoints/api/document/index.js raw-text，server/endpoints/api/workspace/index.js vector-search/update-embeddings，server/utils/EmbeddingEngines/native/index.js，docker/.env.example；原生LanceDB，固定Xenova/all-MiniLM-L6-v2模型 revision cb3d680149bf9a3209564e1b27ab3bb355b65707（https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/cb3d680149bf9a3209564e1b27ab3bb355b65707），ONNX SHA-256 afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1。模型卡标注Apache-2.0，尚非全面合规结论。使用合成文本、原生写入、释义查询、工作区命名空间分离、重启持久化和索引移除；单文档命名空间与全局API key不证明排序质量、多用户授权、五层长期记忆或彻底数据删除。R20实际检索尚未运行完成。
- Android：复用已授权R18 APK和R19校验，不重新签名；AOSP API33/x86_64模拟器，使用已许可SDK包、不执行 sdkmanager --licenses、不以yes接受新条款。SDK管理器选择测试工具链版本，记录实际安装版本，非正式可复现发行环境。仅安装、禁用模拟器网络、启动Activity、存活和崩溃检查；尚无模型推理、ARM64物理设备或完整产品运行证据。旧APK产物到期后须重新构建或使用合法归档。
- MFA业务入口：复用固定Authelia源 docs/content/integration/proxies/nginx.md 官方auth_request和转发头配置，R19身份与Gitea原生项目API；使用runner原生NGINX、记录版本，临时TLS及仅合成用户、最小只读令牌；固定本机入口和内置拒绝，不在仓库提交秘密。NGINX仅测试适配，不替换总体规划的正式安全组件。真实Owner、全链业务权限和密钥隔离仍未完成。
- Evolution：复用Renovate45.23.1和已有只读配置，全部工程工作流副本进行extract/lookup，比较SHA-256并检查工程工作树未变。覆盖工程工作流，不是全依赖升级、自动发布或业务版本回滚；Node24修复后的扫描尚无最终结果。
- 未使用真实个人数据、未生成正式Owner凭证、未部署生产、未安装用户设备或引入付费资源。GitHub托管CI消耗现有额度。各项测试编排和声明式配置为开源原生实现的适配，不新增原创业务功能。

## V01–V08 完整验收边界

| ID | 已确认实证 | 尚未闭合 |
|---|---|---|
| V01 | 原生密码+TOTP合成会话及退出拒绝 | 正式Owner本地登记、真实私密凭证及完整业务授权；R20代理测试待结果 |
| V02 | 业务四容器隔离外网后真实推理；Android APK独立检查 | 模拟器安装启动待结果，Android实机推理及完整部署 |
| V03 | AnythingLLM真实数据库与历史恢复 | 原生知识记忆检索/移除待结果、五层记忆、细粒度授权 |
| V04 | 项目跨Runner恢复，关联Issue关闭重开及成果保存 | 全管理中心交互、完整业务生命周期 |
| V05 | 实际四服务网络隔离、令牌撤销、MFA路由拒绝 | 实际业务MFA网关待结果，完整进程、文件、密钥及工具隔离 |
| V06 | 有限原生Renovate只读扫描，六个根许可证来源核验 | 全工作流扫描复测、全依赖合规及实际应用自主升级/回滚 |
| V07 | 两套实际应用库恢复及Gitea独立Runner恢复 | 正式Owner密钥、真实数据和物理设备灾难恢复 |
| V08 | 故障阻断与恢复、旧工具版本回滚 | 业务应用版本回滚、兼容性及完整回归 |

完整功能验收仍0/78；完整端到端验收0/8；8/8阶段性实证覆盖。不降低验收标准，不将成功子作业或候选工作流认定为完整系统交付。下一轮优先复核48310724511、48310761737、48310592014、48311149325的终态及实际失败。
