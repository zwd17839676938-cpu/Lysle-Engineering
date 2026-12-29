# R98 功能关闭台账（纠偏执行索引，非正式验收证书）

基线 83d2370692e0cd16b176788c6666080959cff1ec；原 V1.8.0 DOCX SHA256 ea188a697d3573d75267465e703325ee97b97de51df9fb6ea308d9acc46b1697；R1 SHA256 467079642c9637f6c2d6a1206cd77457333eed888e5999524b9c4b43a13af770；R2 SHA256 4abcb1af63c403a90cc5bda05f524ef52d21e5e03bd1c261c281b4bef1ee05a4。按 R1 原始 78 ID 逐项索引，需求目标以 R1 01 原件为准，不替换原目标。P=存在相关阶段性证据，不等于满足全条要求；N=本轮未识别足够专项证据，不等于证明功能不存在。全部 78 条正式门禁未通过，正式0/78、V01-V08正式0/8，保留阶段证据8/8。P 60 条，N 18 条；这是索引分类而非完成率。历史 run 指向原台账所述相关证据，部分仅复核远程终态，本轮不声称重新执行全部历史任务。新增项目关联 run 50648831780 9/9，独立原件另记正式台账。

## V1.9.0 规划修订（不改变历史证据）

现行治理见 [V1.9.0治理规范](R98-v1.9.0-governance.md)，新增A01—A08追踪见 [专项验收](R98-v1.9.0-advanced-acceptance.md)，新增正式0/8；原78条原文、P/N状态及V01—V08均不变。历史E4部署语义映射新E6，旧批准不自动扩权。当前R98仍保持原P13严格来源门禁；交付后满足独立门禁及真实Owner具体授权才可适用原创轨。R01-03、R06-02、R08-03、R11-03衔接A05；R05-05、R07-05衔接A01/A07；R07-06衔接A06。历史行不改写为新等级已验收。

## 执行规则

* R30 仅阻塞依赖该模型的运行和候选51正式晋级，不阻塞原生项目、工作流、进化候选审查、源码清查、权限和部署配置。正式50/484/150/2280；候选51/495/139/2278。
* P13 每项功能、脚本、策略、测试和适配必须有可追溯上游仓库、固定提交、路径、原始/适配摘要、许可及差异；未证明者不可晋级。不得用已存在的项目原创测试编排证明上游合规。
* 禁止重复已验局部故障；新增工程必须绑定原要求、实际端到端功能或明确未闭合条件。区分测试终态、正式门禁及生产发布。
* 真实Owner/设备/生产环境和外部可信锚点需要实际设备、独立控制面及授权；不使用合成证书代替。外部扫描支持请求已发送，当前未观察到回复。公开 API 已返回文件级状态，但扫描覆盖尚未满足准入要求。见本台账的候选分支回读记录。无需购买资源。
* 保留旧稳定源和273份既有档案，新增成果另行归档；最终源码包不得混入运行数据/凭证/历史台账。

## 逐项证据与剩余验收条件

| ID | R1需求 | 阶段证据 | 相关实际运行（非正式通过） | 未闭合条件 |
|---|---|---|---|---|
| R01-01 | 统一私有交互入口 | P | 49902670768 | 历史本地聊天；当前模型重新准入、真实Owner及统一入口未验 |
| R01-02 | 项目与数据统一登记 | P | 50300418607,50374936065,50648831780 | 项目任务、文档、版本关联；全系统统一资产ID未验 |
| R01-03 | 模型可替换 | N | - | 同一项目记忆身份下的模型切换待实测 |
| R02-01 | 唯一 Owner 身份和 MFA | P | 50178036521 | 合成MFA及设备链；真实Owner和实机待授权 |
| R02-02 | Ed25519 信任根及轮换 | P | 50640118030 | 测试见证签名；真实根登记、轮换、独立锚点未验 |
| R02-03 | 身份与凭证独立恢复 | P | 50178036521 | 合成身份恢复；真实Owner独立恢复待验 |
| R02-04 | 安全核心独立 | P | 50178036521,49902670768 | 测试UID和边界；生产/dev/test全隔离未验 |
| R02-05 | 提示注入与越权拒绝 | P | 50178036521,50537774751 | 权限否定案例；模型提示注入到真实工具链未验 |
| R03-01 | P01—P13 强制执行 | P | 49914864679 | 局部门禁；逐规约运行闭环及P13未完成 |
| R03-02 | 资源预算与停止条件 | P | 50640118030 | 固定任务停止与超时；资源/费用完整预算未验 |
| R03-03 | 来源及差异管理 | P | 49914864679,50643580816,50647432012 | 固定源码证据；全项目路径、许可及差异映射未完成 |
| R04-01 | 九层职责与八中心映射 | P | 49902670768,50648831780 | 已有组件职责；完整九层接口合同及八中心链未验 |
| R04-02 | 三核心及三环境隔离 | P | 49902670768,50178036521 | 历史联合测试；三套真实环境未验 |
| R04-03 | 五控制平面与八状态 | P | 50640118030 | 部分故障状态转换；五平面/八状态全覆盖缺失 |
| R05-01 | L1/L2 范围约束 | P | 50178036521,50648831780 | 部分读写范围；完整权限与期限绑定未验 |
| R05-02 | L3 重要操作确认 | P | 50308673907,50554325451 | 合成批准与签名任务；真实Owner及业务副作用绑定未验 |
| R05-03 | L4 最高权限保护 | P | 50178036521 | 合成否定路径；真实最高权力根未验 |
| R05-04 | 撤销、重放及故障拒绝 | P | 50554325451,50640118030 | 测试撤销及故障链；全业务路径待验 |
| R05-05 | E1—E4 进化权限分离 | P | 50306197301,50308673907,50648831780 | 审查、合成回滚、登记；真实分级批准与生产发布未验 |
| R06-01 | 断网本地推理 | P | 49902670768 | 历史真实推理；当前R30准入及目标设备资源时延待验 |
| R06-02 | 模型注册与路由降级 | N | - | 注册及受控替代/停止路径待实测 |
| R06-03 | 会话上下文管理 | P | 49902670768 | 历史聊天记忆恢复；当前会话隔离与重启联合验收未完成 |
| R06-04 | 云端脱敏与外发约束 | N | - | 保持禁用云端；无完整脱敏外发验收证据 |
| R06-05 | NPU/GPU 热控与容量 | N | - | 真实设备性能测试待Owner设备 |
| R07-01 | 开源技术资源登记 | P | 49914864679,50643580816 | 已登记部分固定源；全部用途和替代关系未闭合 |
| R07-02 | 候选发现与依赖更新 | P | 49914864679,50306197301 | 历史真实扫描与审查；完整自主候选生命周期未验 |
| R07-03 | 开源重组与隔离构建 | P | 49902670768,50643580816 | 实际构建和复用；全项目P13及隔离晋级未验 |
| R07-04 | 质量评价及退化检测 | P | 49914864679 | 同快照扫描及比较；附录T全指标未验 |
| R07-05 | E4 受控发布与回滚 | P | 50308673907,50648831780 | 合成批准、配置回滚及review-only标签；未发布 |
| R07-06 | 模型训练与微调 | N | - | 合法模型数据、PEFT复现及回滚缺失 |
| R08-01 | 八类记忆与五层存储 | P | 50498727537 | 合成M1-M5和分类；生产记忆服务未验 |
| R08-02 | 持久化与重启恢复 | P | 49902670768,50498727537 | 历史聊天恢复与数据库备份；同一真实应用生命周期未验 |
| R08-03 | 向量检索与索引重建 | P | 50525464040 | sqlite-vec合成向量及权限；原始文本真实嵌入重建未验 |
| R08-04 | 图谱及关系检索 | P | 50515549293 | 合成关系递归查询；完整图谱应用未验 |
| R08-05 | 来源、冲突及删除历史 | P | 50498727537,50515549293 | 合成来源与历史；真实业务治理接入未验 |
| R08-06 | 双库一致恢复 | P | 50517540425,50640118030 | 合成配对快照与授权恢复；真实双库生产恢复未验 |
| R09-01 | 项目、Issue、成果登记 | P | 50300418607,50648831780 | 原生项目、任务、提交、版本标签及重启一致性；保留P13、真实Owner及正式环境门禁 |
| R09-02 | 任务分解与状态追踪 | P | 50300418607,50648831780 | 项目任务状态和恢复；目标自动分解未验 |
| R09-03 | 副作用幂等与中断恢复 | P | 50554325451,50640118030 | 合成固定任务一次性准入；外部副作用幂等未验 |
| R09-04 | 实验复现及追溯 | P | 49914864679,50648831780 | 历史构建与审查成果关联；完整代码数据参数环境审计链未验 |
| R10-01 | 工具登记与生命周期 | P | 49902670768 | 原生工作流；完整工具登记审批启停未验 |
| R10-02 | 确定性工作流 | P | 49902670768,50537774751 | 历史Node-RED与固定任务；全节点白名单与业务授权未验 |
| R10-03 | 四类专业 Agent | N | - | 四类Agent完整职责与调用隔离缺证 |
| R10-04 | 冲突仲裁及最小权限 | P | 50537774751 | 合成权限裁定；真实多Agent冲突未验 |
| R11-01 | 十类资产及六逻辑区域 | P | 50178036521,50648831780 | 部分资产与项目范围；全十类六区登记未验 |
| R11-02 | 一致快照与存储 | P | 50517540425,50647432012 | 合成原生备份与快照；真实应用一致性待验 |
| R11-03 | 数据出口和组件替换 | P | 50647432012 | 原生数据库独立恢复；组件替换与语义兼容未验 |
| R11-04 | 工作空间与真实数据分离 | P | 50178036521,49902670768 | 隔离测试与只读原件；生产源码交付包清查未验 |
| R12-01 | 受控应急密钥撤销 | P | 50178036521,50570150795 | 合成撤销；真实应急Owner与误触保护未验 |
| R12-02 | 链式审计与可信锚点 | P | 50640118030 | 同宿主机签名见证；独立外部锚点缺失 |
| R12-03 | 费用与资源熔断 | N | - | 真实预算及模拟超预算外部调用熔断未验 |
| R13-01 | 九类资产一致备份 | P | 50178036521,50517540425 | 部分原生加密/配对备份；九类资产范围未闭合 |
| R13-02 | 独立恢复与完整性核验 | P | 50647432012,50178036521 | 合成数据库及身份恢复；完整索引、配置及生产权限待验 |
| R13-03 | 增量备份与跨端迁移 | P | 50647432012 | 原生增量备份；跨端兼容/回滚待验 |
| R13-04 | 端到端加密局域网同步 | N | - | 实机设备认证、同步冲突待验 |
| R14-01 | 统一私有 Web 入口 | P | 50178036521,49902670768 | 历史私有入口；真实物理可信设备及完整后端绕过验证待验 |
| R14-02 | Android/Termux 轻量配置 | N | - | 历史Android证据未在本轮核实到实机通过；实机待验 |
| R14-03 | iOS 原生后台与生物识别 | N | - | 实机和原生接口待验 |
| R14-04 | 桌面 Windows/macOS/Linux | P | 49902670768 | Linux测试；三平台正式安装恢复待验 |
| R14-05 | P2P 算力及双棘轮 | N | - | 协议互操作及设备调度待验 |
| R15-01 | 统一工程与固定上游版本 | P | 49914864679,50643580816 | 部分固定版本和构建记录；完整来源与许可清单待验 |
| R15-02 | 平台安装与生命周期 | P | 49902670768,50648831780 | 测试安装重启；最终完整独立部署待验 |
| R15-03 | 统一源码交付与发布 | N | - | 无最终可部署源码包；不得提前交付 |
| R16-01 | 标准 PQC 与混合握手 | N | - | 专项算法互操作待验 |
| R16-02 | TEE / Secure Enclave | N | - | 真实硬件能力及不可导出密钥待验 |
| R16-03 | DID及可验证凭证 | N | - | 来源与互操作待验 |
| R17-01 | 核心策略独立与完整性 | P | 50178036521,50640118030 | 测试策略保护及见证；生产隔离待验 |
| R17-02 | LoRA 对齐与防漂移 | N | - | 固定评估基线与训练待验 |
| R17-03 | 隔离模拟与风险拦截 | P | 50178036521,50537774751 | 合成权限拒绝；完整风险集待验 |
| R18-01 | DBN-MDP 意图预测 | N | - | 研究能力尚无合格证据 |
| R18-02 | 合成安全测试与GAN研究 | P | 50643580816 | 合成故障测试；GAN专用实现及攻防矩阵缺失 |
| R18-03 | KL散度防漂移 | N | - | 固定分布与评估缺失 |
| R19-01 | 隔离影子环境 | P | 49902670768,50648831780 | 隔离合成环境；独立生产影子系统待验 |
| R19-02 | 数字孪生及故障注入 | P | 50643580816,50647432012 | 原生故障注入；完整数字孪生与生产恢复待验 |
| R19-03 | 一次性沙箱清理 | P | 50648831780 | 临时状态目录清理；完整退出及残留审计未验 |
| R20-01 | 三元公理执行保护 | P | 50178036521,50554325451 | 合成拒绝链；真实Owner与不可逆风险路径未验 |
| R20-02 | 恢复与硬件熔断 | P | 50640118030,50647432012 | 软件恢复；硬件熔断未验 |
| R20-03 | 签名链与独立审计 | P | 50640118030 | 签名链证据；外部锚点、防整链重写未验 |

## R30 原生模型迁移专项源码发现（V1.9.0 A05）

新增 [固定上游源码审查](R98-r30-native-model-migration-review.md)：原 R2 APP 固定提交的原生模型配置存在未识别ID回落默认、设置变更触发删除文档关联和向量空间的重置行为；不得直接对活动记忆库执行。发现原生支持的额外 MintplexLabs E5 研究候选。尚未证明实际部署补丁等价、候选准入、真实模型切换或记忆迁移，原 R01-03/R06-02/R08-03/R11-03 证据状态不改变，A05 仍未执行。

## 方案D（主建设路线）

[独立模型安全准入专项](R98-model-security-center-plan-d.md) 映射原R03/R06/R08/R17及A02/A03/A05/A07/A08。D01—D07不另计正式功能完成率；当前原官方安全门禁保留、独立证据尚不能替代，不阻塞其他工作线。

## 独立工作线及下一验收目标

| 工作线 | 当前处置 | 关闭条件 |
|---|---|---|
| A R30/第51项 | 官方恢复请求已发送，等待回应和完整文件级扫描。禁止重复无变化全链运行 | 固定修订完整文件级扫描、原28文件历史身份门禁、严格联合与独立正式51验收 |
| B P13/资产 | 先对实际交付路径做原件与差异台账，不扩大来源不明的测试适配 | 每项功能及所有交付文件闭合来源/许可/构建依赖；原53许可义务、60凭证记录、43缺失历史ZIP、ELF0/2逐项处理 |
| C 项目/任务/进化 | 50648831780 实际私有Gitea project/issue/commit/tag/重启；只审查、非批准 | 同一业务链内原生工作流受控执行、成果/状态关联、候选审批及回滚；R09-01、R09-04、R10-02、R07-02/05 |
| D 智能/记忆 | 历史49902670768真实聊天/恢复，现有M1-M5专项证据 | 当前合格模型准入，实际模型入口、会话与记忆/项目统一，R06-01/03、R08-01/02/03/06 |
| E Owner/三环境 | 合成身份测试继续保留，不声称实际Owner | Owner设备独立登记及MFA/撤销/恢复，生产、开发、测试独立身份、目录、网络、凭证；R02、R04-02、R05 |
| F 发布 | 不发布，不采购 | 附录V逐项端到端与所有硬门禁；最终一次性完整可部署源码 |

本索引不宣布 R99，不替代原始 R1/R2 及 V1.8.0 历史原件；现行专项修订按V1.9.0治理规范执行，不降低任何正式门禁。


## Plan D scoped evidence update (no formal status change)
D02 known-signature scan [50676444039](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/50676444039), D03 strict graph [50675842972](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/50675842972), D04 scoped live advisory [50676625626](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/50676625626) are new research evidence for R03/R06/R17 and A02/A03/A05, no change to original 78 row text or P/N counts. No complete source closure, production or model admission. See Plan D detailed reports. Other workstreams continue independently.


## Plan D D05–D07 and scoped OPA provenance evidence (no formal status changes)
Native research run50678030259: D05 isolated synthetic reference inference6/6 (not target runtime), D06 native default-deny policy fixture6/6 (not real Owner or production execution), D07 native distinct-dimension synthetic vector generation rollback8/8 (not semantic migration). D04 actual OPA source/module evidence50678580752 9/9 (84 actual h1/source root notice matches). Related original R03/R04/R05/R06/R08/R11/R17 and A02/A03/A05/A07/A08 stage evidence only. Original 78 rows, P/N status and all formal counts unchanged; real Owner, full P13, model admission and complete business acceptance remain open. No R99.


## Plan D joint evidence, retained rules and scoped target runtime (no formal status changes)
Actual rule restoration50683087978 8/8 (three exact CVD bytes), corrected joint50683402897 7/7 (nine archived inputs and native signed test-only deny), actual target Node50684156798 8/8 (publisher root Node1.14.0 no-trained-weight fixture). Related R03/R04/R05/R06/R08/R17 and A02/A03/A05/A07/A08 stage evidence only. Original 78 requirement rows unchanged; production approval, actual model execution/semantic migration, real Owner and final P13 open. No R99.


## P13 exact OPA module original retention (no formal status changes)
Actual run50702558308 10/10: 84/84 exact previously observed Go module source ZIPs plus native mod/info files and two indexes, 92 notice references, private archive and independent readback. Related R03-03, R07-03, R15-01, R15-03 and D04 partial evidence; closes this scoped original-byte retention gap, not P13 or final delivery. Original78 requirement rows unchanged. Main OPA source, toolchain, build equivalence, full licenses and other delivery sources remain open. No R99.


## Native protected candidate review and OPA/Go source original retention (no formal status changes)
Actual run50709539988 9/9: project/issue/candidate PR, separate collaborator, protected stable branch write and policy-change denial403, merge denial405 before and after synthetic review caused by required status absence; source/review and stable commit persistent. Related R09-01/R09-04/R07-02/R07-05/R05-05. Actual run50710028475 7/7: fixed OPA and Go source snapshots,23756 native blobs matched and privately retained, inherits84 exact module originals; related R03-03/R07-03/R15-01/R15-03 and D04. Original78 requirement rows unchanged. Real Owner, independent status producer authority, actual workflow chain, complete build equivalence, licensing/P13 and final delivery remain open. No R99.

## R98 候选分支接续证据

[可校验回执](../manifests/r98-codex-continuation-receipts.json) 记录固定提交、原始工作流、运行、作业、公开产物和独立校验。归档库经单独读取验证文件长度及 SHA-256，公开 Actions 原件另做下载及内部校验。私有副本尚未完成本地逐字节比对。

- **P13 / 原生审计。** 候选溯源门禁运行 52355679131，7 步成功。10 个构建输入与固定 systemd-stable v255.4 源码树及留存构建副本逐项一致，4 处发布者记录一致，3 个留存 ELF 的字节身份及 GnuTLS、GCRYPT 动态依赖得到核验。证据涵盖指定源码、许可证和历史包版本，尚缺完整依赖源码、许可义务与独立可重现构建。运行时隔离和历史 split-by-host 正确密钥拒绝仍待单独处理。
- **R30。** 运行 52356124513 复查两个固定修订，4 个公开响应均为 HTTP 200，独立请求的 4 个原始响应摘要一致。12 个 ONNX 文件均返回状态字段，jFrog 均为 `unscanned`，Protect AI 有 4 个 `unscanned`，两个仓库状态均为 `scansDone=false`。邮件线程回读确认请求已发送，未发现回复。严格准入仍阻塞，未执行完整 R30 验收。

- **原生审计双接收器。** 候选运行 52357933846 的 9 个步骤通过。两套 FSS 状态目录在独立权限域内工作，同签发者同 DN 的不同叶证书双向拒绝，双方各持久化两个已接受事件，正确验证密钥退出 0、交叉验证密钥退出 1。范围为单台托管运行器内的两次隔离试验。历史 split-by-host、真实跨主机传输、独立验证器及逐事件绑定仍待处理。见[双接收器结果](R98-native-journal-reciprocal-receivers.md)。

- **受限核验账号和 P13 运行库来源。** 候选运行 52361448530 验证两个独立 UID 的原生核验、正确和对侧日志退出以及 18 项权限拒绝。运行 52361050753、52361448563、52361937877 保留两套 Ubuntu 发布者源码及许可证，并将两个发布者 ELF 与实际运行测量关联。真实外部信任根、逐事件签名绑定、历史 split-by-host、独立源码复建和完整许可审查仍待闭合。[本轮回执](../manifests/r98-journal-verifier-and-library-provenance-receipts.json)

- **P13 原生审计运行依赖。** 运行 52365837527 将新增 11 个签名索引中的 Ubuntu 发布者包与 15 个实际测量 ELF 逐项关联。运行 52366701309 分别归档 curl 构建版、运行版及 libmicrohttpd 的原始源码与许可证。GnuTLS 官方上游签名密钥仍过期，历史 split-by-host 正确密钥拒绝仍未关闭。完整依赖及可重现构建证明保留待完成。见[依赖与源码回执](../manifests/r98-journal-runtime-publisher-set-receipts.json)。

- **P13 原生审计传递依赖及直属源码。** 运行 52407016597 补齐 27 个传递 ELF 的发布者字节比对。实测中的 44 个系统 ELF 均已对应精确 Ubuntu 发布者二进制。运行 52406873041 与 52407171534 补充 7 个直属运行包的精确源码和许可证。保留了盘点字节漂移、提取目录缺失及 libxcrypt 生成式版权的三份实际失败原件。传递源码及整体 P13 门禁仍待闭合。见[运行依赖回执](../manifests/r98-journal-runtime-elf-and-direct-sources-receipts.json)。

- **P13 原生审计传递源码。** 运行 52410774319 验证 18 个精确源码版本和 61 份原件，22 个发布包版权文件比对一致。复用 3 个历史源码版本后，已测的 25 个传递二进制包均有版本对应的发布者源码和版权证据。相关 R03-01、R03-03 和 R07-03 补充阶段证据，完整许可义务及项目 P13 仍待验收。[传递源码回执](../manifests/r98-journal-transitive-sources-receipts.json)

- **P13 libffi 源码到二进制。** 复验运行 52413889531 修复依赖准备超时并通过 2,426 项上游测试。在独立离线历史工具链中，另完成 2,426 项上游测试并逐字节复现 Ubuntu amd64 构建 28037639 的三个二进制包和实测运行 ELF。保留了首次超时、离线依赖求解拒绝和调试包打包差异的原始证据。R03-01、R03-03、R07-03 补充该精确版本的可复验结果，项目级 P13、系统验收和生产准入仍开放。[构建与归档回执](../manifests/r98-journal-libffi-native-package-receipts.json)

- **P13 libmicrohttpd。** 候选 Actions 通过 173 项上游测试。恢复 203 个精确依赖和 9 个原始打包工具后，本地隔离复建再次通过全部 173 项，运行包、开发包、调试包与运行 ELF 均与固定 Ubuntu 发布原件逐字节一致。证据涵盖指定版本的 R03-01、R03-03 和 R07-03，整体交付路径来源、许可义务与正式验收仍需逐项完成。 [原始构建与归档回执](../manifests/r98-journal-libmicrohttpd-native-package-receipts.json)

- **模拟设备接入。** 运行 52452985459 的软件 TPM 作业验证独立状态、断开拒绝及重连恢复。运行 52454205820 的 Android API 33 作业验证 ADB 断开拒绝、重新接入和合成标记回读。R02、R12、R14、R20 增加接入阶段证据，物理 TPM、实体手机、真实 Owner 与系统正式验收继续按各自门禁追踪。 [模拟接入原始回执](../manifests/r98-simulated-device-attachment-receipts.json)

- **Restic 流式备份中断恢复。** 运行 52456356995 和独立离线复验均验证了输入程序异常退出、备份进程被终止、存活锁保留及残留锁清理。两次故障保留原快照，重试只新增一个快照，两代 M3/M5 配对库均按字节恢复并通过 SQLite 完整性及 FTS5 核验。R08-02、R08-06、R11-02、R13-02 和 V07 增加阶段证据。物理掉电持久性、生产写入隔离和正式验收仍开放。两份原件均已从私人归档完整下载并核对 SHA-256。[构建与归档回执](../manifests/r98-memory-restic-interrupted-stream-receipts.json)

- **Gitea 在线任务写入与中断恢复。** 运行 52517597652 保留了 Restic 误解析生产程序参数的两个失败原件。修复后，运行 52517853224 的两台隔离运行器均验证：SQLite 在线复制期间提交的任务可从重试快照恢复，Restic 中断期间稍后提交的任务仍可从原实例读取。两份恢复库与各自快照输入逐字节一致，恢复实例分别读回 1 条和 2 条任务，原实例读回 3 条。R09-02、R11-02、R13-02 和 V07 补充阶段证据。完整 Gitea 实例、Git 对象及附件一致备份、实时 M3/M5 联动和正式验收仍待验证。四份作业产物和一份原始日志 ZIP 已从私人归档完整回读并逐字节比对。[原始证据回执](../manifests/r98-gitea-online-restic-recovery-receipts.json)

- **Gitea 数据库、Git 和附件一致恢复。** 运行 52520340753 在两台独立隔离运行器上通过。Gitea 每次正常停机后将 SQLite、Git 仓库和附件封入同一 Restic 快照，两代分别验证 39 和 43 个文件的字节摘要。恢复实例分别读回 1 和 2 条任务及其 Git 内容和附件。原生 SQLite 完整性及外键检查、Git fsck 和提交祖先检查全部通过。混入旧附件的独立副本中，新附件元数据仍返回 HTTP 200，缺失文件的下载返回 HTTP 500。R09-02、R11-02、R13-02 和 V07 补充停机一致恢复的阶段证据。在线跨存储原子快照、完整实例、实时 M3/M5 联动和正式验收仍待验证。两份作业产物和一份原始日志 ZIP 已从私人归档完整回读并逐字节比对。[原始证据回执](../manifests/r98-gitea-coherent-restic-recovery-receipts.json)

- **Gitea 在线单仓库一致恢复。** 运行 52543944202 的两个隔离作业各通过 9 步。SQLite 在线复制期间，业务查询继续可用，任务、Git 文件和附件写入均返回 HTTP 423，第二个 SQLite 连接返回 SQLITE_BUSY。注入捕获中断后，两个写入限制均释放，快照数为 0。成功捕获后源实例继续接收任务，再由 Restic 封存已复制的数据。恢复实例校验 43 个文件，读回前两条任务及 Git 内容和附件，验证恢复出的归档状态可显式解除。R09-02、R11-02、R13-02 和 V07 补充阶段证据。在途写入、非协作写入、完整实例、实时 M3/M5 联动和正式验收仍待验证。两份作业产物和原始日志 ZIP 已完成私人归档和逐字节回读。[原始证据回执](../manifests/r98-gitea-online-fenced-recovery-receipts.json)

- **Gitea 冻结前的在途写入。** 运行 52578315285 的两个隔离作业各通过 10 步。接收中的两笔附件上传跨越 NGINX 平滑重载。旧进程仍在处理时，等待超时未生成副本和快照。断开的上传返回 HTTP 400，另一笔返回 201。旧进程退出后捕获，恢复 43 个文件，两个任务的附件均完整，没有截断文件。R09-02、R09-03、R11-02、R13-02 和 V07 补充阶段证据。直连、其他写入入口和跨仓库一致性仍待验。[执行与归档回执](../manifests/r98-gitea-inflight-restic-recovery-receipts.json)
