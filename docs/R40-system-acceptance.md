# R40 工程复核与验收

严格继承 V1.8.0 总体建设规划、唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录 A—V、78项初始需求、V01—V08 及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R39 全部实际终态
- 48618073828 completed/success：四项原历史版本许可核查。pause0.0.1完整MIT正文、combine-errors3.0.3原README声明MIT、buffers及voyageai旧版证据缺口。artifact16439915548。
- 48618576615 completed/success：4条实际依赖父路径及候选包核查。artifact16438597781。
- 48617688903 completed/failure：hydrate149407034513 5步骤、package149407583448 10步骤均成功；此前R38实际导出ENOSPC越过。实际导出预算required7617820912 bytes/available33502711808 bytes，完整3分卷，artifact16439028235，2029000170 bytes，sha256:3f930b3cc340e651cdc6d2b63e7b98ef09dfd832c8e3d632ac4957d7d1e592d7，到期2026-12-17T18:44:52Z。install149415072609第20步所有包内摘要通过后docker load实际write /app/server/node_modules/cheerio/dist/commonjs/api/extract.js.map: no space left on device。后续无拉取安装、实际原生npm、推理、语义/经验门禁均跳过；artifact16440997411。不能将导出成功认定独立安装成功。
- 48618865312 completed/failure：hydrate149411312201 4步骤、package149411511438 26步骤均通过。实际原生四组件构建包artifact16441455871，239737466 bytes，sha256:78b57a76eb7b6d5ee3333dfe8aa9285530f9ee71c02d39b7644f1c0a725ace14，到期2026-12-17T18:52:45Z。verify149420613412第4步四二进制、配置与锁摘要、共享库与版本通过，Gitea端口持续连接失败，systemd exit4，Node-RED与restic业务后续未完成。原失败未保存进程日志，不能断定唯一根因；原artifact16442210124。
- 48620932197 completed/skipped：条件归档正确拒绝未通过独立安装的智能资产。
R39最终累计133次：88成功、41历史失败、4条件跳过，全部结束。

## R40 实际工程
1. 86877d59fd7c9f7bfb44ab4ddf3efc5a252d0972 / .github/workflows/r40-intelligence-install-retry.yml / run48623546629。复用原R39完整实际导出asset16439028235而不重新构建；持久source/model独立hydrate后交付只读install；在新github-hosted临时runner前置清理无用SDK、构建缓存、空闲镜像，20GiB前置门禁；实际镜像归档校验后在DockerRootDir按两镜像原生Size总和2倍+4GiB预算检查，解包后记录实际空间。保持精确镜像、源码、模型、五文件、原生npm zero、内部网络/无拉取/无构建、真实推理、两条经验问答和空库门禁。hydrate149428008587 4步骤成功；install149428309082最新20步骤成功，原始包独立下载完成，正在原镜像解包步。未取得独立安装最终结果。
2. 672c2fe2e7debb690d48a2876e9d95419b5cb321 / .github/workflows/r40-native-offline-install-retry.yml / run48623654921 completed/success；verify149428394422 7步骤通过。直接复用原R39资产，未重新编译或依赖安装；依据固定Gitea源码cmd/main.go原生work-path默认二进制目录，显式work-path/custom-path指定独立可写状态目录，仍保持只读原生资产、非特权、PrivateNetwork等原安全限制；增加实际进程退出检测与合成服务启动日志。实际日志WorkPath=/srv/lysle-r39-native/state/project、CustomPath=/srv/lysle-r39-native/state/project/custom，健康pass、Node-RED未经授权请求403、restic实际加密check/read-data及恢复snapshot795d1ad1；运行前后摘要一致。原失败完整复测闭合，原始唯一根因未由旧日志证实。Authelia在本项先只完成版本及共享库检查。artifact16444101227，5684 bytes，sha256:65f559f3a89721b47888acf17f5a4d5f71a34dd6c606e68b7b37d8d7f40e1eca。
3. 869f6224549a8a98d626cea985ae4e65f9f5118e / .github/workflows/r40-preserve-frozen-intelligence-runtime.yml。仅同仓main push指定run48623546629/head completed/success触发，原始包固定R39成功导出run48617688903，独立proof固定R40，必须实际镜像与冻结文件、原生npm zero、两准确经验和空库对照通过。尚未触发，不登记归档成功。
4. 1bb898e3de6999a72bc32099e388104477a845f0 / .github/workflows/r40-license-source-candidates.yml / run48623978763 completed/success，audit149429547790 6步骤。buffers0.1.1原包sha256:f8de49c60e467005182d9687b5d87775bbcec6385ac63220b7741327441deb6d；唯一非测试/示例运行JS index.js与Debian node-buffers0.1.1-2实际源码SHA256均97801e296ba5f3c32242f647e1daac5917e300367fed7935ab1e62f40adb1b8a，逐字节相同；Debian历史版权及MIT全文SHA256 97423a03bc4476a98de2bf3fa7efff55b3f338da76a7b3cbf747b4dc6f52a056，来源https://sources.debian.org/data/main/n/node-buffers/0.1.1-2/debian/copyright。第三方历史归属与当前运行源码建立精确对应，不等于原发布者直接授权或完整法律审查。node-buffers0.1.1替换候选实际index.js不完全相同，不直接替换。combine-errors3.0.4真实发布包sha256:652e7377a2749060eea4a44db66dc087eec21da6f7cf007eaad9003b67569b9d、License.md完整MIT文本sha256:6ff58ad508cf3a7fe1b469cfbf47e21d4757a33f8578833cd3b36c34c08b2ede；元数据与manifest仍未声明license，不隐去。voyageai0.0.5及0.0.6未取明确license；0.1.0与0.4.0实际发布方、manifest均MIT，LICENSE完整版权正文sha256:5cfd758ca16044216a8ad15aaec32f4c4fb8bae61ed4bac55eb0077251890d4e。0.1.0原包sha256:c09e621adaaeef601421c65ec8667e058b9a55ea96ac9384a88e3560bb400da0，0.4.0 sha256:2ac8b9e703e28c6ce25697c58f3f972fc53fdbf7813c3e9e74a1caae3dc114b8；均尚未纳入原完整依赖图。artifact16443881397，10329 bytes，sha256:490d3142c691d4fe5ecdd4a632f050ce657cc07a3528b61a69a2b6b1e45186f7。
5. 47f389fea65b252e39ec12046b8cf02ba90b364f / .github/workflows/r40-preserve-native-runtime.yml / run48624145614 completed/success，archive149430141390 8步骤。固定原R39实际成功package job及R40独立复测，重新核对包内摘要及实际健康/403/restic证据；保存6份非生产私有中间资产，远程digest全部匹配。私有未发布draft release477163408，tag r40-native-runtime-archive；native-runtime.tar.gz id861870199，239737110 bytes，sha256:d37511e340546136222775f4d0fb4447935073dcb9ed74bd2d8392ad1e51d535；health.json、native-files.sha256、original-package-SHA256SUMS、README、SHA256SUMS。artifact16444007594，1440 bytes，sha256:84a98e94bf413b56a422ecd7b41e712498d773c7967791aa54b5305c74249b9a。未公开发布、未保存真实Owner身份或真实数据。宿主共享库仍需，全系统离线待验。
6. 67aa727527854307dd5e473c4c79919f8b54cb03 / .github/workflows/r40-licensed-parent-preflight.yml / run48624548482 completed/success。实际精确combine-errors3.0.4发布包摘要、安装License.md字节、@mintplex-labs/bree9.2.6实际父依赖解析、原^3.0.3范围满足、两个原生错误合并、实际Bree worker消息成功、原生fixture npm ls zero。11个Chroma精确元数据版本：2.0.1、2.1.0、2.2.0、2.2.1、2.3.0、2.4.1/2/3/4/6均依赖voyageai ^0.0.3-1，0.1.0与0.4.0不满足；3.0.0无直接voyageai声明，需实际原生接口/完整图回归，不贸然升级。artifact16442887909，8427 bytes，sha256:81e9a1c246a88b869de2171369824825570d0ee1c969853129bd7c66553735d4。独立fixture成功不等于完整AnythingLLM图修复。
7. 0bf5b64ad507468877aee9d069bd3b5024d2e318 / .github/workflows/r40-native-identity-offline.yml / run48624825291 completed/success。hydrate149432574416 4步骤，verify149432832311 8步骤均通过。实际从私有持久draft release477163408固定asset861870199取回原生包，校验远程、本地、内部摘要；独立只读环境实际恢复Authelia原生二进制，固定R38成功配置，PrivateNetwork仅回环、非特权、NoNewPrivs、只读原始配置。实际合成Owner二因素授权200，同组非Owner完整二因素302（未授权），匿名/单因素/退出会话重放均拒绝，原生配置及二进制摘要不变，合成凭证仅临时状态不归档。artifact16443008270，872 bytes，sha256:cafcd19c86bae3eda78ef50a14703260524dd04bb308a4d719bc69701414dd73。原生身份服务专项通过，不是正式Owner登记、全部业务代理或生产级隔离验收。

## 继承成果及剩余限制
R38联合运行48605572756已实际通过（七项npm原异常同一冻结源码图闭合、五文件摘要一致、三核心联合测试、项目/Chat MFA/mTLS/OPA与故障阻断、Evolution65依赖引用、真实经验回答48373208920前后相同、合成restic恢复2ed7f633）。R39追加归档操作此前受工具安全检查阻止，原联合证据仍为临时artifact16436399045，2026-12-17T18:16:58Z到期；未绕过或声称持久保存。
八中心：独立安全、自主智能、长期记忆、项目管理、任务执行、工具扩展、自主进化、数据资产均有阶段实证；R40新增原生离线项目/任务/备份/身份专项及持久归档，统一产品入口与完整功能仍待验。
五层：M1会话、M2项目任务、M3语义检索排序与恢复、M4真实经验问答前后加密恢复、M5独立治理ACL版本及撤销均有阶段实证，完整自主提取与可信度/期限/冲突/受控利用尚未验。
V01正式Owner可信实体设备本地登记、实际MFA及密钥恢复/撤销未验；不创建或保存真实Owner密码/TOTP/私钥于CI或仓库。
V02原授权Android debug APK已有持久资产，ARM64实体手机与16KiB运行及完整交互未验。
V03完整五层与自主经验治理未验；真实工程经验加密恢复已有联合实证。
V04八中心统一产品入口及78项完整功能未验。
V05三核心联合测试及R40持久原生身份运行专项通过；所有核心/工具/生产密钥、网络、文件完整隔离未验。
V06原七项npm异常已闭合，真实许可证候选原生父依赖验证通过；完整原图合规替换、全部依赖/分发义务/漏洞/宿主共享库及剩余NGINX/Envoy/OPA/Renovate离线资产待验；智能镜像最新独立安装未取得终态。
V07同一测试环境合成加密恢复通过，R40独立原生restic恢复通过；正式密钥、真实数据和物理设备灾难恢复及Owner独立备份未验。
V08原生Gitea历史升级回滚有实证；完整跨组件升级、回滚、回归未验。
完整功能验收仍0/78、完整端到端验收0/8、阶段性实证覆盖8/8；最终一次性完整源码未交付。

本轮最后查询139次：93成功、41历史失败、4条件跳过、1运行中。R40新增6次实际工作流，5成功、1运行中；另1条件工作流尚未触发。新增7份工作流及本台账共8次实际提交。自主选择复用原资产不重编译、独立解包预算、显式原生工作目录、精确历史源对照及独立父依赖候选、私有持久原生归档和合成身份回归。未修改规划、未新增原创业务逻辑、未部署生产、未购买额外资源，但消耗现有CI及存储额度。正式Owner与Android实机须有可信实体设备接入，目前缺少。所有失败保留，尚未终结工作流不登记成功。
