# R37 工程复核与验收

严格继承 V1.8.0 总体建设规划、唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录 A—V、78项初始需求、V01—V08 及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R36 七项实际终态
- 48561416949 completed/success：原始失败证据独立诊断。
- 48561862896 completed/success：完整应用 form-data、三项 Smithy 修复，原生 npm 仅剩 request；artifact16413184956。R35 Telegram 另一路修复通过，不能将两个依赖图当作最终同一图。
- 48561583505 completed/success：三类私有持久归档，原 release id476751174，三个主要 ZIP及三个清单/说明文件远程摘要匹配。
- 48562778296 completed/failure：只读令牌读草稿403，保留历史失败。
- 48563334934 completed/success：hydrate job149211279614 和 install job149212219466 均成功（4、26步骤）。固定源/模型/智能镜像 ZIP 远程摘要、本地及内部清单复验，隔离读取作业转移至只读安装作业，原生无构建/拉取安装、实际本地推理、语义检索、工作区隔离、重启及删除均通过；artifact16414152277，实际13350 bytes，sha256:21db9e177e0d23908784fd9cbf20dac2a15b8cf4c89c3bb4c50d3bc0bf0115ec。原403及清理故障通过完整复测闭合。不代表全系统物理离线安装。
- 48563073550 / job149210345974 completed/failure：第21步组合适配时 service-import.patch differ: byte 135, line 2；没有执行后续最终 npm 图、安装、推理、SDK与验收。现有 diff -u 包含运行间时间戳；判断为可能的头部元数据比较问题，需实际原始字节、全部 hunk 与零模糊度重放验证，不预判成功。
- 48562094636 / job149206896311 completed/failure：第70步，原生经验检索排名通过，但实际恢复前 textResponse="28947320920"，error=null，source_count=1；正确48373208920，后续恢复步骤未执行。R35恢复后返回不完整48373208；R36温度0与提示调整不足以解决，具体生成原因未确认。不可把检索通过认定为问答通过或将失败归因于已证实的数据库损坏。
R36最终116次累计：78成功、36历史失败、2条件跳过，全部结束。

## R37 实际工程
1. 480841e82b2773d30d27ec33f762e9be75c7b243 / .github/workflows/r37-seven-edge-combined-retry.yml / run48594050358 job149321575309 in_progress。固定成功SDK候选48561862896及独立Telegram候选48553452960。比对实际原始源文件字节，记录原始patch header差异，比较除前两行统一diff头之外的所有hunk字节，零fuzz应用此前已成功的补丁到原始源文件，比较重放结果与当前适配完整字节及摘要。保留完整真实 SDK、Telegram loopback、智能回归与原生 npm ls --all --omit=dev exit0，七原问题名及任何新增问题均须消失。未取得最终结果。
2. 5f1d78d7578b43a3987fe4b0e98385f137ba033a / .github/workflows/r37-native-experience-preflight.yml / run48594518030。hydrate job149323284028 completed/success；install job149323923659 in_progress。复用原R36持久归档独立读取与只读安装路径；固定原源码/模型镜像与SHA256、禁止重建和拉取。依据固定AnythingLLM GenericOpenAiLLM 上游配置 GENERIC_OPEN_AI_MODEL_TOKEN_LIMIT，原生测试上下文1024→4096，单并行slot，输出预算128→256；工作区 native topN=1、similarityThreshold=0、temperature=0、明确只复制来源字段的提示，两个独立真实历史CI记录、问题不含答案、精确结果和引用验证、空库负对照。保持原始权重，属于候选修复而非已确定的截断根因；不宣称提示语提供生产级防注入保证。两项真实答案均须完整正确；未取得终态。
3. 5d829cd73ea9cf260b0df88c1ff4f881bb8cd6c9 / .github/workflows/r37-seven-edge-frozen-unified.yml。仅同仓 main push run48594050358 completed/success 时触发，精确成功候选 manifest/lock、原Astra适配前后字节、两个Telegram重放源文件；检查原源码字节、清单仅预期变更、安全resolution及7项无异常证据。冻结原生Yarn构建；构建前后 package.json、yarn.lock、Astra与两个Telegram源文件五项SHA256必须一致，实际安装的npm原生exit0且无任何问题。继承六组件原生、独立项目进程、独立Evolution、项目与Chat双路MFA/mTLS/OPA、网络/账户交叉拒绝、数据库及向量加密恢复和其它运行组检查。原生上下文候选纳入统一运行；精确经验问答恢复前后分别记录实际bool，独立恢复验证后最终严格要求两者均true，不把失败隐藏、不降低旧门禁。当前条件任务尚未触发，未实际完成源码冻结构建。
4. bb166735d4a95bd41f2ed8d7bc9732a404347456 / .github/workflows/r37-private-android-evidence-archive.yml / run48594936723 job149324814847 completed/success，10步骤通过。此前一次性授权构建APK artifact16229659841 原字节 SHA256 0373ac6b940fd5f2829352fb9576f2feefb3c1a35a6a0be1732c7fc8bd63a791，原Android manifest禁止备份且无INTERNET声明，原许可证保留，未重新构建、签名或接受SDK许可证。R36 SDK、R35 Telegram与R36独立安装实证一并保存；私有未发布draft release id476983754，tag r37-android-evidence-archive，八文件上传并远程摘要与本地全部一致。android.zip id861279878，133667475 bytes，sha256:8bde0531db725fb05cda2a3cfd57e3fdc291ca437cb0059b815c5eb001c98fdf；sdk.zip id861279885，1597956 bytes；telegram.zip id861279875，1427710 bytes；installation.zip id861279882，29566 bytes；原APK摘要、来源ID、README、SHA256SUMS。证据artifact16427717189。不是正式产品APK或最终交付。现有两套私有draft可脱离Actions自动过期，不等于不可删除或Owner独立备份。
当前查询119次：79成功、36历史失败、2条件跳过、2运行中。R37新增3次实际运行，1成功、2运行中，另1条件工作流尚未触发。新增4份工作流及本台账。

## 八大管理中心、五层记忆和完整验收
独立安全中心：R34合成Owner、MFA/mTLS/OPA项目与Chat双路与交叉隔离历史通过；正式Owner可信设备本地登记、全工具/进程/网络/密钥隔离待验。
自主智能中心：本地推理、Android模拟器原生推理、七项依赖分别通过；最终组合未闭合；R37精确经验候选待验。
长期记忆中心：M1会话、M2项目任务、M3语义检索排序、M4历史来源及经验、M5独立治理ACL及版本撤销已有阶段实证；最新经验生成失败尚待复测，完整来源、可信度、期限、冲突、版本、删除恢复、恶意指令防护、自主经验提取和受控利用未完成。
项目管理中心与任务执行中心：继承实际项目、任务、成果、原生Node-RED，统一用户交互仍待验。
工具扩展中心：原生只读及权限撤销局部实证，全部工具不可绕过待验。
自主进化中心：继承Renovate独立提取、依赖发现、原生版本回滚；本轮实际失败分析、修复和自动条件门禁不等于系统自主完成进化。
数据资产中心：三类持久归档已独立取回安装通过；新增Android及证据持久保存通过。完整全组件源码、依赖、镜像、正式密钥和真实数据灾难恢复待验。

V01 正式Owner本地可信设备登记未完成；不在对话、CI或仓库生成或保存真实密码/TOTP种子/私钥，不将合成账户认定为正式Owner。
V02 ARM64实体Android真实安装与完整产品、16KiB运行等验收未完成；原样APK归档不等于实机。
V03 全五层、经验生成正确性及自主抽取利用未闭合。
V04 全八中心统一交互与完整功能映射未完成。
V05 全核心与工具进程、网络、密钥、文件完整隔离及故障阻断/恢复未完成。
V06 七项组合与源码冻结待实际成功；完整SBOM、许可证、依赖与全组件离线包仍需补齐，不能以npm exit0替代全部供应链合规。智能组件持久归档独立安装通过，宿主仍联网取回私有ZIP，不是全物理离线安装。
V07 合成数据恢复有历史实证，正式密钥/真实数据/物理设备灾难恢复未验，私有仓库不能替代Owner独立备份。
V08 历史Gitea原生升级回滚有实证，完整跨组件回滚与回归未完成。
完整功能验收仍0/78、完整端到端验收0/8、阶段性实证覆盖8/8；最终一次性完整源码未交付。

本轮自主选择：精确补丁重放、扩大原生上下文及明确来源字段提示、独立前置验证、成功依赖条件触发冻结、私有未发布Android与证据归档。未修改总体规划、未购买额外资源、未新增原创业务逻辑、未部署生产；使用现有CI及存储额度。正式Owner与Android实机须在Owner控制可信设备完成，当前没有该设备接入条件。


## R37 最新实际终态与追加工程
- run48594050358 / job149321575309 completed/success。实际原始字节及补丁hunk比较、service/job两次零fuzz重放、真实组合镜像构建、原生Telegram Fetch、实际SDK与本地智能/语义记忆回归全部通过；原始日志明确 All seven native problem names absent; npm exit 0。原七异常已在同一真实应用依赖图完全闭合、无新增问题。artifact16428531709，487406 bytes，sha256:549fa7c6f6ac16bf7542e0c51b4b2a3e313341a7de3fcae08fa0e680604efbee。独立镜像组合通过并不等于统一源码冻结构建或全部供应链合规通过。
- run48594518030 / jobs149323284028、149323923659 completed/success。实际 model=qwen-test、provider=GenericOpenAiLLM、原Qwen3 0.6B固定权重。两条真实经验精确回答分别48373208920与48362670819，每条source_count=1、error=null；分别249/240 prompt tokens、16 completion tokens；空库负对照通过。artifact16429611408，17974 bytes，sha256:555c5d7a99b6ea94b2533ff701364ff01fffd3595cad9d0c02a99bda6fe3b367。配置候选本次有效，不能确定此前错误仅因上下文大小；未完成三核心同环境加密恢复后复测。
- f417d98995304d13de7a64bdb1dee8c357fbb8bf 更新 .github/workflows/r37-seven-edge-frozen-unified.yml：从持久私有draft release id476751174固定source.zip/model.zip远程摘要读取，复用R36隔离hydrate作业，不执行源码；只读verify作业重新核对ZIP与内部清单，不依赖即将过期R25/R30原始Actions归档。此前七项组合成功触发 run48595687113，实际使用最新配置提交；hydrate job149327542396 completed/success（4步骤）；verify job149328043515 in_progress（3步骤通过，接收持久归档）。实际成功依赖清单锁及适配已进入条件冻结工程，统一源码构建及经验恢复尚未取得终态。
- 06c83cdc40e9c56c929a52c832cbbf87704d30c7 / .github/workflows/r37-preserve-combined-proof.yml / run48595859756 in_progress。将已成功的完整组合图、精确manifest/lock/适配源码与两条实际经验响应证据追加到现有私有草稿，不覆盖原8文件，校验native npm exit0、两个回答与引用、五项追加远程摘要。尚未取得终态。
- 最后查询累计121次：81成功、36历史失败、2条件跳过、2运行中。R37新增5次实际运行，3成功、2运行中；无新增已终结失败。实际工程新增5份工作流，统一冻结配置一次更新，台账创建与本追加更新。上文较早快照保留。
- 七项联合异常已闭合，R36实际生成失败已通过独立专项复测（恢复后统一运行仍待终态）。R36所有历史失败记录保留。Android原始APK与验证证据归档已成功；仍没有正式Owner真实身份、本地可信设备或ARM64实体手机验收、完整全系统离线包、全依赖合规、完整自主进化或最终源码交付。完整功能验收0/78、完整端到端验收0/8、阶段性实证覆盖8/8。


## R37 最终查询追加
- run48595859756 / job149328183934 completed/success，8步骤全部通过。现有私有未发布草稿 release476983754 保留原8项资产并成功追加5项，远程13项均 uploaded；追加文件均实际远程摘要匹配。r37-combined.zip id861296385，1548031 bytes，sha256:fe7879a33467d539d0fa7b81c640c2b3fd8b9eef68a0eddeae270de2bc7f32ce；r37-experience.zip id861296388，37140 bytes，sha256:21ca6900e92a2cbe5b395b9e0c41bb7110103985229b2b1be784fd99d2b49fe0；r37-frozen-inputs.sha256 id861296394，及来源编号与追加SHA256SUMS。完整验证 artifact16427782849，2115 bytes，sha256:3b9f1bdd2f886d05e44d4c6f53b44165f8f6faea0b12513e6fa020ec56b00f06。实际成功组合依赖manifest/lock与原生适配及两条精确经验实证均已脱离临时Actions自动过期。仍非完整最终交付。
- run48595687113：独立hydrate已成功，verify最新7步骤通过，restic原生编译中，尚未确认联合源码冻结和恢复终态。
- 最终查询累计121次：82成功、36历史失败、2条件跳过、1运行中。R37新增5次实际运行，4成功、1运行中，尚无新增已终结失败。实际新增5份工作流、1次冻结配置更新、台账创建与2次追加更新，共9次实际提交。原七异常同一应用联合通过；原经验生成准确性独立专项通过；剩余统一源码及恢复必须以实际终态判断。完整78项与V01—V08验收标准不变。
