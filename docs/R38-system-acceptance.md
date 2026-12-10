# R38 工程复核与验收

严格继承 V1.8.0 总体建设规划、唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录 A—V、78项初始需求、V01—V08 及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R37 全部终态与原始日志复核
- 48594050358 completed/success：七项原npm异常同一实际依赖图闭合，原生npm exit0，artifact16428531709。
- 48594518030 completed/success：原Qwen3 0.6B固定模型两条精确经验问答、真实引用与空库对照通过，artifact16429611408。
- 48594936723 completed/success：原授权Android debug APK及成功工程证据持久私有归档，未重新构建、签名或接受SDK许可。
- 48595859756 completed/success：成功的精确manifest/lock/适配源码与经验实证持久保存，release476983754资产861296385等。
- 48595687113 / hydrate149327542396 success，verify149328043515 failure：第42步实际从归档源码、成功manifest与lock原生冻结重建后五文件SHA256一致，原生npm exit0且七项异常全无；第43步原生Astra双版本通过；本地推理、第37步授权健康路由/拒绝/授权器故障、第45–50步独立项目进程、Node-RED、项目任务与治理、第57–59步模型/运行网络隔离、第61–65步Authelia、mTLS Envoy/OPA及业务代理建立均实际通过。第68步独立Evolution实际原生Renovate提取完成（7文件65依赖引用、进程exit0、NoNewPrivs=1）；随后工程断言退出1。第69–79步TOTP业务授权、语义/经验、加密恢复及最终门禁跳过，不登记通过。原artifact16433015364，533255 bytes，sha256:ecfd69d466b57e29f19559f35873fd2cf9dc5153d454e2399c1fdac9912a4d3d。原生提取不是失败原因；R37工作流预先修改两个原生测试Compose配置，旧末尾断言要求整个工程Git工作树为空，最有证据支持的原因是已知预先差异冲突。原始Git状态未输出，不能断言唯一根因。R38独立审查已实际复验Evolution输入前后摘要一致、原始配置diff只涉及两个预期配置文件（1/1与2/2行改动）。
R37最终121次：82成功、37历史失败、2条件跳过，全部结束。

## R38 新增实际工程
1. eedf55b4e09c3effd0073a4f5c90c050b3ea3895 / .github/workflows/r38-seven-edge-unified-retry.yml / run48605572756。hydrate149363420041 success（4步骤）；verify149363826633 in_progress（最新13步骤通过，原生API开发二进制构建中）。从已验证持久source/model/combined proof三ZIP恢复，独立hydrate写scope仅读取草稿，verify只读；取消对即将过期R37成功依赖原Actions产物的依赖。配置修改后立即记录完整Git status、HEAD、全量binary diff，精确仅允许两个文件，暂存区无变化；Evolution后重新比对原HEAD、暂存区、全部status/diff及独立输入前后SHA256。保留所有UID、私有网络、只读输入、无凭证、跨账户拒绝、原生npm、MFA/mTLS/OPA、真实恢复和精确模型回答门禁；不删除完整性检查。尚未取得联合运行终态。
2. f5356556d88f172241c248bbd38bcca0c2d9144e / .github/workflows/r38-dependency-license-inventory.yml / run48605947446，hydrate success，audit149364982237 failure。实际失败：cat prior/r26-source-evidence/r31-anythingllm-npm-exit.txt: No such file or directory；原Actions跨目录归档公共祖先不同，预期路径不成立。保留原失败artifact16433736919。
3. efee2c9998328790fd5047d9851902c5ca896be6 / .github/workflows/r38-dependency-license-inventory-retry.yml / run48606629115 completed/success。hydrate149367253396 4步骤、audit149367582553 8步骤通过。查找唯一真实原生证据目录并保留实际路径及文件索引；复验R37 npm exit0、原生冻结五文件摘要、Evolution输入前后摘要、两个配置diff。实际1,611个npm名称/版本组合（含安装别名，不能一概视为不同发布包），发布方有声明1,587、缺声明21、未取元数据3；191条未解析树记录；10份源码归档根部许可/版权等文本索引，原始Go构建信息、Debian包和版权摘要、两套npm图保留；AnythingLLM及Node-RED原生npm exit均0。artifact16435080014，567416 bytes，sha256:ed8ce157f5d8418a994e3aaaab02e1f26645a94e8895918c69390961e17f1def，到期2027-01-09T17:39:25Z。路径实际失败已闭合。发布方声明取得比例不是合规率；非完整分发义务、漏洞审查或全部构建依赖闭合。
4. 03f5b380fdfe74688610415bae002935ed83cf2a / .github/workflows/r38-frozen-intelligence-offline-package.yml / run48606452121 in_progress。hydrate149366613676 success（5步骤）；package149367897930 in_progress（5步骤通过）。固定已验证R32原始镜像与R37成功combined proof，校验原始镜像身份及原始源文件、精确成功manifest/lock/三个原生适配；实际原生Yarn冻结安装、五项SHA256及原生npm exit0无异常步骤成功，实际安装的server package根部许可证文本与native npm SPDX SBOM状态采集步骤成功（SBOM命令的实际退出码仍待读取，不以采集步骤成功等同SBOM成功）。当前导出修复版双镜像，以900MiB分卷保存，独立install job须校验镜像、源码、模型摘要，禁止重新构建/拉取，验证运行时网络限制、实际npm、记忆、两条经验问答及空库负对照。候选基于已验证原镜像和冻结依赖重建，不是R37完整源码构建产生的同一个镜像，不代表全部系统离线或物理离线。
5. 3e59dd846ebcad88fd558c5701f2047b3a0d8635 / .github/workflows/r38-preserve-frozen-intelligence-runtime.yml，实际配置已提交；仅指定同仓main push run48606452121 completed/success触发，校验源锁/实际镜像、两条精确回答、负对照、归档SHA后将分卷和证据作为未发布私有中间资产保存，不替换原档。尚未触发，不计入实际运行。
6. 9a7f6be4ee93e2bfc0c05d20de753a6d219439a5 / .github/workflows/r38-license-gap-review.yml / run48607235261 completed/success。audit149369449057、archive149369668747各8步骤通过。191条记录全部取得可选依赖或可选peer声明支持，并非191项原生安装错误。24项元数据缺口专项：15项实际发布包摘要验证且取根部许可/版权文本，4项实际包无根部许可文本，5项发布包证据未完成。五项包含busboy/streamsearch及三个npm别名string-width-cjs、strip-ansi-cjs、wrap-ansi-cjs；初次包解析只接受package根、未充分处理传递别名，不能直接断定无许可证。gap artifact16435740076，46052 bytes，sha256:4537c6b5af59c425e0ae212e01a6b5278bd5a2443f06e06d0827895c87571296。私有未发布draft release477058382，4文件均远程digest匹配；inventory.zip id861522833，2611782 bytes，sha256:244dfdb7d484ccf0bac46ef85dda80cddd640e2a8327502a706bf83f99ade5a9；review.zip id861522838，1420238 bytes，sha256:a41fdbf26f09cd81a8c83c2526cbc3428d6bf76e8206339c5dab76df7cbc3e13；README与SHA256SUMS。artifact16434441250，818 bytes，sha256:6c045e51ab56c41cffe45b56b36c08bf6c4a887d2e28e9b75c0671b9bce5e1f6。非正式合规签收或最终交付。
7. 712ee6551d8ff2fa8b97468751592338c8d2c7f6 / .github/workflows/r38-license-alias-notice-followup.yml / run48607796593 in_progress。针对剩余9项原缺口，固定原Node-RED package-lock、实际成功Yarn lock，对每个安装别名要求真实应用中实际锁身份及发布包integrity证明；接受唯一匹配名称版本的合法非标准tar根，检索包内实际许可文件及README许可/版权段落，保留先前错误与剩余人工核查。只读审查成功后独立archive作业追加2份私有证据，不覆盖先前4份资产。当前审查正在取得固定源码与成功锁。
当前最后查询127次：84成功、38历史失败、2条件跳过、3运行中。R38新增6次实际工作流，2成功、1历史失败已复测闭合、3运行中，另1条件工作流尚未触发。新增7份工作流及本台账。

## 三核心、八中心与五层记忆
Security Core：R37完整冻结环境已通过授权健康路由、故障拒绝、模型隔离、真实项目UID与治理、双路Envoy/OPA及业务代理建立；最终TOTP授权与恢复因第68步失败跳过，继承R34双路历史成功证据不等于R38终态通过。正式Owner、全核心工具隔离待验。
Intelligence Core：R37真实七项冻结源构建通过，R38候选双镜像冻结包构建步骤通过；精确经验独立预试通过，最新联合加密恢复仍待终态。
Evolution Core：R37实际独立7文件65依赖引用、exit0，原始输入摘要一致；R38精确工作树完整性修复运行中；完整自主进化、受控变更和回滚仍未完成。
独立安全中心、自主智能中心、长期记忆中心、项目管理中心、任务执行中心、工具扩展中心、自主进化中心、数据资产中心均继承历史实证；依赖及许可证审查新增实际证据，八中心统一产品入口和完整交互未完成。
M1会话、M2项目任务与成果、M3语义检索排序与历史恢复、M4独立真实经验精确问答、M5独立治理ACL版本及撤销均有阶段实证；R37最新完整加密恢复被跳过，R38待复测。完整来源、可信度、期限、冲突、版本、删除恢复、恶意指令防护、自主经验提取和受控利用尚未闭合。

## V01—V08 完整验收边界
V01：正式Owner须在Owner控制可信设备本地登记、MFA、恢复密钥与撤销，不在仓库、对话或CI生成正式密码/TOTP种子/私钥，不将合成账户认定为正式Owner。
V02：Android原授权debug APK已持久保存，物理ARM64、16KiB运行及完整产品交互待验。
V03：五层、经验生成恢复及自主抽取利用待验。
V04：八中心统一交互及78项逐项完整功能未验。
V05：三核心全部进程、网络、密钥、文件、工具隔离与故障阻断/恢复未验；R38联合复测运行中。
V06：七项同一应用及源构建实际npm zero通过；R38发布方许可证清单和缺口审查及持久归档成功，但全依赖实际许可证文本、源码供应链、漏洞与分发义务未验；修复版双镜像离线候选打包执行中，全系统离线仍未完成。
V07：合成数据库及向量、跨Runner恢复历史有实证；最新统一恢复待结果，正式Owner密钥/真实数据/物理设备灾难恢复待验。私有仓库归档不等于不可删除或Owner独立备份。
V08：Gitea原生升级回滚历史实证，完整跨组件升级、回滚及回归未验。
完整功能验收仍0/78、完整端到端验收0/8、阶段性实证覆盖8/8；最终一次性完整源码未交付。

本轮自主选择：精确已知配置差异门禁、持久成功依赖输入、实际树和发布方许可证清单、缺口分类及包摘要、候选双镜像分卷与成功条件归档。未修改规划，未新增原创应用业务逻辑、未部署生产、未购买额外资源；消耗现有CI及私有存储额度。正式Owner与Android实机须有可信实体设备接入，当前不具备。所有原始失败保留，尚未终结工作流不登记成功。


## R38 最后查询追加
- run48607796593 / audit149371473918、archive149372492509 completed/success，8和5步骤全部通过。9项追加审查中5项取得实际精确包notice文本（busboy 1.6.0、streamsearch 1.1.0及三个npm别名），三个别名均由实际应用锁文件中精确canonical name/version及发布包integrity证明；两个非标准tar根的原manifest身份比较失败已通过正确根定位复验。此前24项元数据缺口共20项取得实际精确notice文本，4项取得精确软件包但尚无明确notice文件，需进一步人工许可核查：buffers 0.1.1、combine-errors 3.0.3、pause 0.0.1、voyageai 0.0.3。不能认定为无许可或全部合规。artifact16434461824，6832 bytes，sha256:d0862278d7dd83995ee75e1c98babfcfcf709b7853b69e47075bc9f433d8ed9d。私有未发布draft release477058382保留原4项并追加2项远程摘要匹配；alias-notice-followup.zip id861538695，22459 bytes，sha256:c7d6caf2e91e298d247ec94a55ea598b8ea32229eb10109767c88e070f30cfb4；alias-notice-followup-SHA256SUMS id861538681，92 bytes。验证artifact16435666303，889 bytes，sha256:266aa23f26fa4bff44e8c66259e0c42ff9c0002ed688340f7909d9a44a45457b。
- run48605572756 最新verify31步骤成功，两个原生镜像顺序构建中；未取得实际联合运行及恢复终态。run48606452121 package已完成精确冻结安装与安装许可文本/SBOM状态采集，双镜像导出中；独立安装及后续持久归档尚未执行，未宣称成功。
- 最新累计127次：85成功、38历史失败、2条件跳过、2运行中。R38新增6次实际工作流，3成功、1历史失败已实际复测闭合、2运行中；另1条件工作流尚未触发。新增7份工作流及台账创建、追加，共9次实际提交。R37源构建七项闭合，R38完整联合与经验恢复仍待终态；完整V01—V08及78项正式验收不变。
