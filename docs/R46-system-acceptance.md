# R46 工程复核与验收

严格继承 V1.8.0 总体建设规划、唯一最高 Owner、三元主权公理、二十大体系、九层架构、21阶段、三独立核心、八逻辑管理中心、十项智能能力、五层记忆、五级开源复用、五工程控制平面、五设备运行配置、八系统运行状态、十二进化活动、附录 A—V、78项初始需求、V01—V08及最终一次性完整源码交付。原规划不变，不新增原创应用业务逻辑、不降级验收、不追加逐阶段审批门槛。

## R45 全部实际终态
累计190次：130成功、56历史失败、4条件跳过，全部结束。R45共9次：7成功、2历史失败，两次均有实际成功修复复测。
- run48682248866 completed/success，verify149635832974 13步骤。实际load budget required19617986602 available36785467392，精确R44两镜像、7冻结文件；原Chroma0.6.3→1.0.6合成持久库迁移、native AnythingLLM真实适配器 migratedRead/ranking/namespaceIsolation/write/delete/invalidEndpointRejected均true、productionMigration=false；增删后原始记录一致、原SQLite/索引摘要不变、旧版独立rollback成功。artifact16472627059 8283 bytes sha256:a387cfac1d51c30028ebd00336025d3385da0923fd8d57c8e20d286e44347a3c。是原生应用适配器迁移实证，不是全web API、生产真实用户数据迁移或真实授权验收。
- run48683060053 completed/success，hydrate149638649378 4步骤、audit149638738322 8步骤；4个原实际image停态容器数据库读取成功，未执行目标代码。AnythingLLM Ubuntu24.04 noble 434包记录/272源身份，llama.cpp Ubuntu26.04 resolute 377/250，Envoy Ubuntu22.04 jammy104/72，OPA Wolfi3/3；总918记录、597不同distro/version/source/version身份，4/4识别数据库。artifact16472323754 256664 bytes sha256:41e5495117b6ef997da28d75478f9616e818955fa7c51db7ffd1f66f51f200aa。不是漏洞清关。
- R45原2299个实际npm/Go身份同数据库83受影响、252公告、343匹配；原始组件归属及修复事件、36许可缺口、35原publisher包验证等仍继承详见R45台账。R44新合并图及70步完整联合安全链/合成经验restic恢复成功实证仍保留。

## R46实际工程
1. 8395bbaca6293fe8cee60724b80a8e1031dba728 / .github/workflows/r46-repair-candidate-screen.yml / run48685189571 completed/success，audit149645971919 7步。原R45公共npm/Go DB snapshot artifact16473215176完全相同，原83版本、343公告匹配逐项复现；实际370不同候选与原身份全覆盖，74个原受影响版本存在公告修复事件版本的同DB零匹配候选，9个无；runtime_repairs_applied=0。artifact16474770012 2637362 bytes sha256:ab8c7a7e17d4e191fac612e82d30ff1ef846ef6dc9d26f6c5e87aacd8450ad49。零匹配版本尚非实际发布可得、父依赖兼容、完整图或运行修复。
2. 系统层审查 .github/workflows/r46-os-vulnerability-review.yml：
   - c14e03a76645722f7203480fbe5a20c44442361b / run48685114634 completed/failure，database149645716742 原scanner+Ubuntu22.04/24.04 DB完整性成功，Ubuntu26.04独立OSV export HTTP404，audit条件跳过。
   - eecf24d6a508a072c79897e3de1a81c0ddd85196 / run48685280998 completed/failure，database149646286807 下载22.04/24.04/Wolfi三库成功、26.04保留unavailable，上传artifact实际拒绝含冒号路径；audit跳过。
   - 4c51f7b0e7067cd67836ae899537e9efdbfe94fe / run48685717017 completed/failure，工作流生成JS字符串替换的特殊插值导致YAML重复jobs和语法错误，没有job，属于本轮工程错误，不隐去。
   - 69e30735a9bdccb79f74cb8a9cd1651391d886ba / run48685801629 completed/failure；重建单jobs工作流，安全文件名传输成功。database149648097722 5步骤，原Ubuntu泛生态all.zip实际提取22428条含精确Ubuntu:26.04:LTS affected记录，4个数据库均可获取；public DB artifact16472973766 2107236680 bytes sha256:30506cb58cb5107bd401477b8119d502ec62f410abb30e4e8f48e75d50ad40a1；audit149649646964 6步success，实际597输入、0无库身份；native scanner错误映射GIT，no offline GIT database，失败artifact16474213911 15236 bytes sha256:4f4f07ae322f9f4d2761dc1a685f51a5ca653b05e49c802d0c6ec2f608563766。不能把库读取成功认定扫描成功。
   - 63ee06569dbd1693b1c47934b80642025196514e / run48686629526：精确上游OSV-Scanner v2.7.1的internal/scalibrextract/language/osv/osvscannerjson/extractor.go ecosystemToPURLType不支持suffix及OS生态；其依赖osv-scalibr c80efcc25cd9 purl/ecosystem/ecosystem.go实际支持Ubuntu22/24/26.04及Wolfi PURL，matcher.go加载base生态Ubuntu/Wolfi而非suffix目录。修复为597个带真实source version及distro限定的CycloneDX PURL，复用原已校验泛Ubuntu/Wolfi数据，要求返回精确身份全覆盖、明确发现；audit149650976430最新3步成功、扫描中，未登记最终成功。官方Ubuntu OSV/OVAL资料 https://documentation.ubuntu.com/security/security-updates/osv/ 及 https://documentation.ubuntu.com/security/security-updates/oval/ 。未把缺失库视为零漏洞。
3. c38d8f8ca76deeaf89247dc31b13eb49def66e6b / .github/workflows/r46-first-repair-joint.yml / run48685608061。第一批选定补丁级候选范围 @protobufjs/utf8 1.1.0→1.1.1、bn.js4.12.2→4.12.3、path-to-regexp0.1.12→0.1.13、ws7.5.10→7.5.14、nanoid5.1.7→5.1.16、fast-uri3.1.0→3.1.9；必须同DB零匹配、全部原锁selector/root范围/resolution兼容、精确publisher包sha512/sha1、许可不变并有根notice、dependencies/platform声明完全相等，拒绝不符合候选而不是强行override。仅精确锁块version/resolved/integrity可改，原manifest及6其他冻结文件不变。实际原2,128路径结构严格相等且只允许selected版本变化、npm native exit0、原生SPDX、同R45全2299身份（按实际新图替换且包含其它组件）复扫必须减少匹配且无新增匹配。新镜像独立导出，复用R44全部联合安全、独立离线加载、实际加密恢复门禁。hydrate149647425438 4步success，package149647425789最新9步成功（原镜像加载及精确锁候选组合步骤通过），原生镜像构建中；具体选中版本/实际新图/复扫及联合终态尚未取得，不登记修复数。原R44图/运行资产未覆盖。
4. 3fba3ecc02d10168e39814984ca94004571fdc0d / .github/workflows/r46-go-repair-batch.yml / run48686050116 completed/success。hydrate149648973080 4步success；三独立矩阵原生组件均成功。实际原源archive固定身份和原工具链；GOSUMDB standard、exact module lock与原native build info；x/net v0.64.0原编译h1:53ifrhEzp+ONK30skBCpjs0ucZyn/eIpWUhqQQjrFNM=，仅下列预期模块变化，原图及实际二进制其他身份完全一致。原R45数据库snapshot同摘要，三个实际Go新候选分别全覆盖、native scanner exit0、remaining_matches=0：
   - restic149649057185 15步骤，x/net v0.62.0→v0.64.0，x/crypto v0.59.0→v0.60.0（原上游新x/net明确依赖要求），88/88新编译版本，原2条公告匹配降为0；实际非特权断网restic init/backup/check/restore、snapshot60198db8，8 files/dirs 46B，合成文件字节一致。artifact16474366437 13946531 bytes sha256:3fd297da8fbc37694adc4cc83e0118ae3fcf8cbdef383119b9b9ff54f22f1ed7。
   - Authelia149649057524 14步骤，x/net v0.63.0→v0.64.0，87/87，原2匹配降0，原生dev API binary及version通过；artifact16475170036 40769734 bytes sha256:6d37cbe74ca58aa96669fcd0897d8b828660d933bb3fe201b0e59cfedc0513ba。
   - Gitea149649057621 14步骤，x/net v0.63.0→v0.64.0，202/202，原2匹配降0，原生backend/version通过；artifact16474359402 42444252 bytes sha256:fd5d212793851aa9209c0f0d0bf7e49ab2a9922a62e19730dbbb4204da14e496。
   三个组件原受影响x/net只有2个不同版本身份，组件间匹配重复；原全系统83/343不能简单减去各组件和。新候选已证实原生编译及同DB复扫成功，restic额外真实加密恢复；Gitea、Authelia完整业务及授权仍需联合回归，不直接替换稳定资产。
5. 80e8a69d50617548559dc98351ae05b7ecf7bcea / .github/workflows/r46-license-source-provenance.yml / run48686240450：当前R44精确镜像、实际buffers0.1.1运行文件与原作者commit及Debian notice逐字节复核；对5个实际待证据包（两个Chroma缺声明包、原生绑定、两libvips）锁完整性与publisher gitHead/原上游固定源码、同文件及根/祖先notice候选核查，不自动认定祖先license覆盖或native对应源码义务完成。audit149649661365最新6步成功、实际镜像加载及buffers字节验证中，终态尚未取得。
6. 352d92a47e50b3cbd248c101bfeadf2666cd542e / .github/workflows/r46-go-module-license-inventory.yml / run48686392932 completed/success，audit149650205445。377实际Go模块出现记录、309不同版本全部与原二进制h1 checksum一致；308份模块版本有原root notice，1份非标准名称未识别；216份原始notice按内容去重。artifact16474821838 394006 bytes sha256:e72ac2f7d71d4717f90f80906a8fc3bf0d6a47cca0f1ba451d2e539a72a7db48。不执行module源码，不等于完整Go分发义务。
7. 5cf2314648c1eb7cbf5c957e559f8180ab63bf11 / .github/workflows/r46-go-oauth-license.yml / run48686801404 completed/success，audit149651583474 7步。唯一github.com/mrjones/oauth@v0.0.0-20190623134757-126b35219450原固定commit126b3521945043926caf026a3b969659b6a38d23有MIT-LICENSE.txt，原分类器文件名漏识别；实际精确module h1、zip sha256、notice字节及Git blob6c9461e6c67816f50a890ccaab5e2da7629bbe2f全匹配。原309/309实际Go module版本取得root notice证据；artifact16474875860 2236 bytes sha256:a3de3fd14492350ca1a9cb1d7ab76f04a98bc49535737005dbb5b6588b7f1024。完整license obligation、source offer、C/C++、工具链、其他组件未验。
8. 8f0e3a08a6f97d5783802c607754cfbb43a71b52 / .github/workflows/r46-go-joint-recovery.yml / run48686929847：使用R44原已经通过的智能图及原固定其他资产；独立下载三成功候选、内部sha/actual Go build info/same snapshot zero/原许可身份；原native manifest完整验后，仅bin/restic、bin/gitea、bin/authelia三条身份替换，其余原始manifest全文件摘要必须不变；三候选实际字节及原工具/模型/镜像身份在完整70步联合安全、MFA项目、独立进化、经验restic恢复后重新验证。hydrate149652026012最新1步成功、固定资产读取中；未取得独立联合终态，不更新稳定部署。

## 403及正式验收边界
- 只读重新检查9份既有release，无r43-merged-source-host-archive新草稿。R43实际403未获新授权，不重试被拒绝写入、不扩大权限、不更换凭证、不规避。原重建源及host artifact16453444511 19841174 bytes SHA256 0b55ab33683ba0a12ea8492500a08e90b532114ff1db62950178c88d029587af，2027-01-09T20:45:56Z到期。原R44 2.882GB merged image artifact16461975549 2027-01-09T21:56:59Z到期；新R46候选均临时artifact；未声称永久或不可删除。
- 三核心R44新合并图70步完整联合实证；R46修复候选联合验证未取得终态。正式Owner、全生产部署与全工具/密钥隔离仍待验。八中心独立安全、自主智能、长期记忆、项目管理、任务执行、工具扩展、自主进化、数据资产均有阶段实证；完整统一入口及全部业务交互仍未验。
- M1即时、M2项目任务、M3语义检索排序与恢复、M4实际经验来源问答加密恢复及原始CI来源候选门禁成功、M5独立治理ACL版本及撤销均有阶段实证；模型负控实际错误被独立门禁拒绝，完整自主经验提取、可信度、期限、冲突、版本、删除恢复、提示注入防护、受控利用仍待验。
- V01正式Owner可信实体设备本地登记、实际MFA及密钥恢复/撤销未验；不创建或保存真实Owner密码/TOTP/私钥于CI或仓库。
- V02原授权Android debug APK已有持久资产，ARM64实体手机与16KiB运行及完整交互未验；未新增SDK许可接受或签名。
- V03完整五层与自主经验治理未验。
- V04八中心统一产品入口及78项完整功能未验。
- V05 R44新合并图联合安全链成功；R46三Go候选及npm候选各自全联合待终态；全工具、生产密钥、网络、文件完整隔离仍未验。
- V06 R44原生SPDX904/904、独立离线镜像，R45 2299/2299 npm/Go审查，R46原83/343同DB复现、74候选/9无，三Go原生候选实际同DB0匹配，309/309原Go root notice；全系统83原基线未被新全图正式替换，npm修复、系统层实际漏洞扫描、完整分发义务、全部OS及完整自包含离线系统仍未验。
- V07 R44合成加密恢复、R45真实应用adapter合成数据库迁移及rollback、R46新restic原生独立合成恢复成功；真实密钥、数据及物理设备灾难恢复待验。
- V08原生Gitea历史升级回滚与R45完整镜像原生Chroma适配器迁移回归成功；R46真实候选锁、原生编译和同DB复扫具备阶段实证，完整跨组件自主进化、回滚、回归未验。
完整功能验收仍0/78、完整端到端验收0/8、阶段实证覆盖8/8；最终一次性完整源码未交付。

本次最后查询202次：134成功、60历史失败、4条件跳过、4运行中。R46新增12次实际工作流，4成功、4历史失败（系统层4次，最终修复复测待终态）、4运行中。新增8份workflow、4次修复提交、本台账共13次实际提交。自主选择同R45数据库全部候选复核、保守npm补丁批次、x/net新Go候选及restic所需x/crypto版本、原Go模块checksum/许可及MIT非标准文件名补查、系统PURL审查、仅三二进制联合回归。未修改总体规划、未新增原创应用业务逻辑、未生产部署或购买额外资源，但使用既有CI与存储额度。未终结工作流不登记成功，实际安全发现不隐去。
