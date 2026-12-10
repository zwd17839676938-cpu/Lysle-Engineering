# R41 工程复核与验收

严格继承 V1.8.0 总体建设规划、唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录 A—V、78项初始需求、V01—V08 及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R40 全部实际终态
- 48623546629 completed/success，hydrate149428008587 4步骤、install149428309082 30步骤。原R39同一成功导出三卷镜像独立摘要及解包预算required15235641824 bytes/available36932399104 bytes，通过实际docker load、镜像身份及五文件冻结、npm零异常、无重新构建/拉取、内部网络隔离、真实推理、语义检索/命名空间/重启/删除、两条经验问答及空库负对照。真实回答48373208920与48362670819，每条source_count=1、error=null、completion_tokens16。artifact16445094146，52600 bytes。R38导出和R39解包实际ENOSPC均有后续成功证据。
- 48623654921、48623978763、48624145614、48624548482、48624825291均completed/success，细节见R40台账：四原生组件独立运行复测、精确历史许可候选、原生资产归档、Bree父依赖测试及Authelia独立身份验证。
- 48625865536 completed/success，archive149436279902 8步骤；实际私有未发布draft release477174753 tag r40-frozen-intelligence-runtime-archive，7份资产远程摘要匹配。三个镜像分卷：
  - 861913204 intelligence-images.tar.gz.part-000 943718400 bytes sha256:3205162bb7aeb0766825ececfdbb637d461935db1e6592debc0de38e454590aa
  - 861913206 intelligence-images.tar.gz.part-001 943718400 bytes sha256:c06b2d0992eae6ca996c3a815983053d1082daa0476f446ba8dc8eb593fda971
  - 861913205 intelligence-images.tar.gz.part-002 137819847 bytes sha256:ab1e61e23e5f409e34f45cfa62a45af7339d118a5f4930be851ac06ce60a0066
  - 861913272 r38-runtime-metadata.zip 4112915 bytes sha256:654307f4c63f4eac29b27ff3cbf73b855438ab053a5ca3dc521d43733fc85849
  - 861913202 original-package-SHA256SUMS，861913207 SHA256SUMS，861913273 source-identities.txt。
  - archive proof artifact16444758226，2735 bytes。实际独立安装成功后才持久归档，未公开发布、不等于完整系统离线产品。
R40最终140次实际工作流：95成功、41历史失败、4条件跳过，全部结束。

## R41 实际工程
1. 8f9af200371194b0b6775841c8acd2438b57605d / .github/workflows/r41-combine-errors-full-graph.yml；初始三次实际工作流检查48631373153、48631569884、48631829954 completed/failure，无实际验证job。实际生成错误为JS替换字符串把Python正则末尾的dollar+apostrophe识别为替换后缀，导致重复嵌入原workflow后半部并使YAML无效；已直接复核原文件109054字符、修复后41170字符、所有4处实际正则锚点完整且仅1套业务验证。修复commit d36afccf98c22b1f74883e115a8dd0de23355cd5 / run48632004352，hydrate149458137860 4步骤成功，install149458399175最新20步骤成功、正在原R40已验证镜像独立解包。实际设计基于R39完整成功导出原资产和R40实际独立验证，不改持久镜像。只更改实际冻结Yarn lock中一个combine-errors3.0.3→3.0.4块（必须原依赖范围及直接/peer/optional constraints一致，发布包sha256:652e7377a2749060eea4a44db66dc087eec21da6f7cf007eaad9003b67569b9d及SRI、SHA1匹配）；原manifest与三个适配源保持字节不变。原生frozen install及完整npm图必须exit0、路径相同且所有版本差异仅允许combine-errors、实际父依赖错误合并、MIT文件sha256:6ff58ad508cf3a7fe1b469cfbf47e21d4757a33f8578833cd3b36c34c08b2ede、实际运行和经验/空库回归。已修复无效工作流并启动真实验证，尚未取得全图闭合或运行终态；不能把R40独立父依赖试验等同完整图通过。
2. 0a1aebfb9bc6881449dbe280d8d45ab76d80046b / .github/workflows/r41-chroma-native-preflight.yml / run48631572778 completed/failure。原生精确chromadb3.0.0包及真实Chroma1.0.6服务、内部网络、native npm zero且无voyageai已通过，显式向量但embeddingFunction:null时仍触发默认嵌入包初始化，实际ERR_MODULE_NOT_FOUND @chroma-core/default-embed，创建collection失败。失败artifact16447857238 sha256:ea5c65debfeaebd3031f76da52b56d18067f961e40e71b32bcf0533223bb7440。官方变更说明 https://www.trychroma.com/changelog/js-client-v3。
3. 82c47c847d8746ddcc6ecebb314dad0f6cc06e81 / .github/workflows/r41-security-offline-assets.yml / run48631834025 completed/success，package149457534555 5步骤、verify149457850080 7步骤。固定R38实际Envoy镜像digest sha256:a85fb4ac4bce750803b9db6306152db456864486e36f61559731f9033a9293f0、OPA digest sha256:ec8889256b4141e2b9c4509e3a28f457d427b58ff1720d3fca813255736979dc；实际宿主NGINX可执行文件、版权、构建版本和共享库，R38原始OPA策略逐字复制。独立无构建/拉取加载镜像ID一致，Envoy版本、OPA 1.23.0实际版本及7项原生policy eval（2允许5拒绝）；NGINX非特权PrivateNetwork仅回环、NoNewPrivs=1、实际auth_request合成允许/拒绝及内部接口404。package artifact16447722444，107369148 bytes，sha256:305af8c051b4b08c2aa6d5064549fdc2081c1f287ad129dd51c16e414077a9ae；proof artifact16450105125，4220 bytes，sha256:00652653504c4478bce752f6c3e86adc2b312e8437f481172d4278eedfcd91e4。未在此专项重测完整mTLS/MFA实际代理链，Envoy仅版本，NGINX宿主共享库未独立打包。
4. 0f54476ced41e973dcc73234990e959e77be6157 / .github/workflows/r41-chroma-native-preflight-retry.yml / run48632074996 completed/success，verify149458379908 8步骤。固定原生chromadb3.0.0、额外精确原生@chroma-core/default-embed0.1.9（发布方integrity及lock匹配），真实Chroma服务1.0.6 digest sha256:a51351d23cebe4b79a9f7aec4d7fb4ddff967c37a28fb25dc9de3939b31f48e5，Node镜像24.22.3-bookworm-slim digest sha256:873f586f3794f52281bd039bf02c048a0be08fde619338f9941bad1eb6b34530。实际native npm zero且独立fixture无voyageai；实际心跳、collection list对象、显式vectors、排名、命名空间隔离、删除向量/集合均通过。63实际新增包为独立fixture安装数量，不代表完整分发合规。artifact16449631014，22518 bytes，sha256:450ac6697918ab0380311ffa1dd7c969699f76a9656bc721344e5ecba3eae33b。前述Chroma初始化实际失败已复测闭合；未迁移真实Chroma数据、未验证完整应用适配。
5. 7f0877fb534482b06ac99fddd42ec56c3065e880 / .github/workflows/r41-evolution-offline-assets.yml / run48632207323 completed/success；package149458857695 7步骤、verify149459369480 8步骤。原R38实际成功artifact16436399045内原Renovate45.23.1锁唯一定位，按原根manifest重建npm ci冻结，原生npm zero；固定Node24.22.3，打包实际node_modules和原生binary，不含真实数据/密钥。独立runner恢复后不重装依赖，独立非登录UID、只读工具/输入、私有网络、NoNewPrivs=1、无GitHub/Renovate凭证，实际Renovate7文件65依赖引用、输入前后SHA256一致，原工程Git未变化。package16449855363，101585251 bytes，sha256:6822a040a1ae83e1491828a38d0d1431727bf5a398c16dad3a8db43d7d6ada1e；proof16451120235，5899 bytes，sha256:9c6ae25db8f5276524b71e787b5738fd0e07732bf8e963d0d90f5a7cd32afa92。不是自主变更授权或生产升级。
6. b181edd0fe58661502049cdfcf4241926cb01173 / .github/workflows/r41-preserve-security-runtime.yml / run48632445281 completed/success。私有未发布draft release477233514 tag r41-security-runtime-archive；4份资产远程摘要匹配，security-runtime.zip id862045094 107369616 bytes sha256:e042a89417dfab1823b60bb95c93adfee09256eaa6c4325c773b926ea24cd1a4，security-verification.zip id862045095 6903 bytes sha256:e87a5318e3a8b0e12161df57660a0ef3f3f54126133006f6648132e450701a82，README/SHA256SUMS。proof16449341898 sha256:ca0024b5e4d102460148dd95b4dd7f662f3565f5932bdaef37ed1ed875cef335。
7. 49fc7bae0002ef9a2534393b505f9e89c50cee31 / .github/workflows/r41-preserve-evolution-runtime.yml / run48632788126 completed/success。私有未发布draft release477234853 tag r41-evolution-runtime-archive；8份实际资产全部远程摘要匹配，evolution-runtime.tar.gz id862050076 101584886 bytes sha256:2bb178b573be7dbf57215623eee13238a3ea6d4eed7c2fd791eabaf820b01efc；extraction-summary.json id862050084、frozen-inputs.sha256 id862050083、前后输入摘要、原包摘要、README及SHA256SUMS。proof16449212096 sha256:2189da140dcec616f658f7dfb14551257ba9fdcb86c17e1699d1fbb7725dc198。既有私有资产不覆盖、不公开。
8. ec283a4fdafc97077d06061b8124d625dabcea0a / .github/workflows/r41-chroma-application-adapter.yml / run48633085845。固定原R25源和R40实际已验证镜像，原native Chroma adapter字节比对，仅原生接口配置从path改为host/port/ssl，保留原fetchOptions授权配置；对旧式URL前缀、用户名密码、query、hash明确拒绝，不静默更改目标。独立候选安装chromadb3.0.0与原生default-embed0.1.9、保留新实际manifest/lock并冻结复查、完整原生npm zero且要求无voyageai，保留全部实际图变化及三个原生适配摘要；之后从精确1.0.6服务调用真实AnythingLLM adapter的connect、smartAdd、namespaceCount、totalVectors、similarityResponse、smartDelete及deleteVectorsInNamespace等。hydrate149461986129 4步骤成功；install149462211378最新2步骤、临时空间准备中。原稳定图未被更改，新候选尚未终结。真实旧数据迁移、完整API、授权header兼容及原前缀配置需后续专门验证，不宣称已完成适配。
9. 4faf6c7d2c13407bef8edadd4a5441bfb0eafac7 / .github/workflows/r41-buffers-notice-staging.yml / run48633263919。实际原R38安装实体987条记录中buffers身份与R40历史源比较、Debian原版权正文绑定；重新校验精确npm包原SHA256 f8de49c60e467005182d9687b5d87775bbcec6385ac63220b7741327441deb6d，并逐项与Debian历史版本所有发布文件对比，保留明确来源的原始MIT正文和各文件匹配/失败。该候选不制造原作者直接授权、不修改安装包、不宣称分发合规。audit149462617536正在实际证据读取。R40既有唯一运行源码index.js字节一致证据继承。

## 三核心、八中心、五层及完整验收
- 继承R38同一环境联合测试48605572756成功：七项原npm异常冻结闭合、三核心联合安全链、真实经验48373208920前后加密恢复snapshot2ed7f633；该R38联合proof持久归档此前受工具安全检查阻止，原artifact16436399045仍为临时资产（2026-12-17T18:16:58Z到期），未绕过或声称持久保存。
- R40持久智能双镜像真实独立安装通过，R40持久Gitea、Node-RED、restic、Authelia各实际离线专项通过，R41安全/进化独立运行资产成功且持久保存。未验证上述全部持久包在同一新环境整套离线安装；缺宿主OS及共享库、完整安全链、工具隔离、许可证与漏洞分发义务。三核心独立运行与历史联合测试不能替代生产验收。
- 八中心独立安全、自主智能、长期记忆、项目管理、任务执行、工具扩展、自主进化、数据资产均有阶段实证；完整统一入口及所有业务交互仍待验。
- M1即时会话、M2项目任务、M3语义检索排序与恢复、M4实际经验来源问答加密恢复及R40独立双经验、M5独立治理ACL版本及撤销均有阶段实证；完整自主经验提取、可信度、期限、冲突、版本、删除恢复、恶意指令防护、受控利用仍待完整验收。
- V01正式Owner可信实体设备本地登记、实际MFA及密钥恢复/撤销未验，不创建/保存真实Owner密码/TOTP/私钥于CI或仓库。
- V02原授权Android debug APK已有持久资产，ARM64实体手机与16KiB运行及完整交互未验；未新增SDK许可接受或签名。
- V03完整五层与自主经验治理未验；已有历史真实工程经验加密恢复、R40独立经验回答成功。
- V04八中心统一产品入口及78项完整功能未验。
- V05历史三核心联合测试及R40/R41独立安全与进化专项通过，所有核心/工具/生产密钥、网络、文件完整隔离仍未验。
- V06原七项npm异常已闭合，combine-errors新完整候选、Chroma完整适配、buffers历史notice阶段尚待终态；所有依赖实际许可证、分发义务、漏洞审查与全系统离线仍未验。
- V07历史合成加密恢复及独立restic成功；正式密钥、真实数据和物理设备灾难恢复及Owner独立备份未验。私有草稿资产不等于不可删除或Owner独立备份。
- V08原生Gitea历史升级回滚有实证；完整跨组件升级、回滚、回归未验。
完整功能验收仍0/78、完整端到端验收0/8、阶段性实证覆盖8/8；最终一次性完整源码未交付。

本轮最后查询152次：100成功、45历史失败、4条件跳过、3运行中。R41新增12次实际工作流，5成功、4历史失败（3次同一无效workflow生成问题已修复启动真实验证，1次Chroma初始化已实际复测闭合）、3运行中。新增9份工作流、1次修复提交及本台账共11次实际提交。自主选择精确单一lock块变更、原生Chroma接口迁移候选、默认embed上游包、私有安全/进化资产、历史版权归属复核。未修改规划、未新增原创应用业务逻辑、未部署生产、未购买额外资源，但消耗现有CI及存储额度。正式Owner与Android实机须有可信实体设备接入，目前缺少。所有失败保留，尚未终结工作流不登记成功。

## R41 最新查询追加
- run48633263919 / audit149462617536 completed/success，6步骤全部通过。原实际安装scan中1个buffers0.1.1实体；重新核验原始发布包六个文件，四个与Debian历史版本逐字节相同（含唯一运行文件index.js），两个不同，未把全部原包认定等同；原历史版权及MIT全文已作为明确来源的notice候选保存。未独立证明原发布者直接授权、未完整分发合规。artifact16450681524，3101 bytes，sha256:eb496a5c1e3055345412f04e4222a2e20d1cbf8ca3aa7e2df6d62a37dbc96a35。
- run48632004352 latest install20步骤成功，原镜像独立解包中；run48633085845 latest hydrate4步骤成功、install4步骤成功，正在接收原源码与模型。尚未取得完整依赖及实际应用适配终态。
- 最新累计152次：101成功、45历史失败、4条件跳过、2运行中。R41新增12次实际工作流，6成功、4历史失败、2运行中；新增9份工作流、1次修复及台账创建、追加，共12次实际提交。完整V01—V08及78项正式验收不变。
