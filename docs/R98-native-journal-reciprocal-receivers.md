# R98 双接收器原生验证

固定构建使用 GitHub Actions 产物 `18028966066` 内的三份 ELF，SHA-256 及运行时依赖仍使用既有门禁。候选工作流执行原生 systemd-journal-remote 和 journalctl。两个接收器各自使用固定输出文件、不同系统 UID、独立网络及挂载命名空间和独立 FSS 状态目录。客户端证书来自同一临时签发者，DN 相同且指纹不同。两个接收器各自只接受配置的叶证书。

测试分别记录本接收器叶证书的两次 HTTP 202、对侧叶证书的一次 HTTP 401、持久化事件、正确验证密钥的退出码，以及交叉验证密钥与对侧状态访问的拒绝。FSS 和 TLS 私钥及其日志留在一次性运行器内，候选产物只收集状态、退出码、合成事件和公开来源证据。

## P13 继承与改动

- 原生测试来自 [systemd-stable v255.4](https://github.com/systemd/systemd-stable/tree/387a14a7b67b8b76adaed4175e14bb7e39b2f738/test/units) 的 `test/units/testsuite-04.journal-remote.sh` 和 `test/units/testsuite-04.fss.sh`，许可为 LGPL-2.1-or-later，源码归档 `17956447493`。前者的 SHA-256 为 `228aac52020a855548b3c10a37cbe3295aecdec71477399286d197c0a1ef80ef`，后者为 `047bd74ad7e03dade6ca590c3b8a34d3c3b32812c7a56cea347016610589d942`，根许可证文件为 `LICENSE.LGPL2.1`。继承原生 TLS、固定输出和 FSS 运行接口，严格要求正确密钥的原生验证成功。
- 项目适配源为 `db20a4fea11c807edc74f58e6d5e2c937d24351b` 中的 `.github/workflows/r98-native-journal-exact-leaf-trust-fss.yml`，blob `f15805e7cb211cac41cd0ec0ca32bc49e8b4794e`。保留三份二进制、签名 APT 和动态依赖的门禁。新增脚本将既有单接收器用例扩展到两个独立权限域，交换许可叶证书和验证密钥，并检查对侧持久化状态目录的读写边界。原工作流和历史证据保留。
- 候选入口为 `.github/workflows/r98-native-journal-reciprocal-receivers.yml`，执行 `scripts/r98-native-journal-reciprocal-receivers.sh`。执行时记录工具包身份、ELF 哈希及观察到的动态依赖。验收时应核对原始运行日志与 ZIP 内部摘要。此前的存在性和溯源检查不能替代本工作流的结果。

此测试范围为单台 GitHub 托管运行器内的两次隔离验证。独立物理主机、独立验证器信任根、逐事件证书绑定、生产密钥托管及历史 split-by-host 故障仍需单独验证。完整 P13 和正式验收保持待完成。

## 实际运行结果

最终运行 [52357933846](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52357933846) 的 9 个步骤均通过。两个接收器分别接受本方叶证书两次（HTTP 202），分别拒绝对侧叶证书一次（HTTP 401）。每个输出只持久化各自接受的两个事件，正确验证密钥均退出 0，交叉验证密钥均退出 1。两个 FSS 状态目录的 inode 不同，跨目录读写合计拒绝四次。

保留了两次失败。运行 [52357459678](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52357459678) 因净化后的 PATH 缺少 useradd 退出 127。运行 [52357643170](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52357643170) 的接收器验证完成，外层用普通权限读取仅 root 可读的汇总时退出 1。修复保留了汇总权限，改用受控 root 读取。三个公开产物均下载并验证内部摘要，私有归档另行读回长度和 SHA-256。完整记录见[运行回执](../manifests/r98-native-journal-reciprocal-receivers-receipts.json)。

## 受限账号核验与发布者来源

候选运行 [52361448530](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52361448530) 的 9 个步骤通过。可信测试配置在接收器进程启动前为两个不同 UID 分发只读验证密钥。接收完成后，各核验账号在隔离的 PID、网络及挂载命名空间内读取与原始封存日志逐字节一致的只读副本。本方输入均产生原生 `PASS` 并退出 0，对侧输入均产生 `FAIL` 并退出 1。两个作用域共验证 18 项权限拒绝，覆盖接收器、发送者及对侧核验账号的密钥读取和副本写入，以及核验账号自身的写入和生产者状态读取。密钥和原生日志私有输出留在一次性运行器内。此前运行 [52360840891](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52360840891) 的第一个本方验证退出 0，测试因缺少所需原生状态标记而失败。复验显式启用了控制台日志，仍要求正确的退出码和标记同时成立。

Ubuntu 受签名索引确认的 GnuTLS `3.8.3-1.1ubuntu3.6` 和 Libgcrypt `1.10.3-2ubuntu0.2` 源码各保留四份原件及实际许可证。首次 GnuTLS 作业已核对四份源码，但通知路径断言失败。修复后复用其原件并验证 `LICENSE`、`doc/COPYING`、`doc/COPYING.LESSER` 和 `doc/fdl-1.3.texi`。本地附加签名观察发现 GnuTLS 随 Ubuntu 包提供的签名密钥现已过期，其历史签名有效性标记不用于关闭当前签名者信任；Libgcrypt 的两枚签名均产生有效性标记。Ubuntu 索引签名链、原始归档和本次证据各自登记。

候选运行 [52361937877](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52361937877) 提取两个经签名索引核准的 Ubuntu 发布者二进制包。两份 ELF 的 SHA-256 分别与审计运行实际所测 `libgnutls.so.30`、`libgcrypt.so.20` 完全一致。完整记录见[本轮回执](../manifests/r98-journal-verifier-and-library-provenance-receipts.json)。

## 运行依赖覆盖与 HTTP 传输源码

[运行 52365837527](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52365837527) 的 8 步通过。首次 [运行 52365320615](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52365320615) 的三个索引签名通过，运行记录中的 `libc6 2.39-0ubuntu8.12` 缺失于所选单一快照。复验复用原始索引归档，并为 libc、curl 和 libmicrohttpd 选择实际含有精确版本的已签名索引。新增 11 个 Ubuntu 发布者包的 15 个 ELF 与运行测得摘要一致，11 份包内许可证已保留。合并上轮 GnuTLS 和 Libgcrypt 的证据后，实际记录的 44 个系统 ELF 中已有 17 个取得发布者字节比对证据。

[运行 52366701309](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52366701309) 三个作业均通过，分别验证 curl 构建版 `8.5.0-2ubuntu10.17`、运行版 `8.5.0-2ubuntu10.18` 以及 libmicrohttpd `1.0.0-2.1ubuntu2`。各保留 3 份签名索引覆盖的源码原件及实际版权和许可证。测试调用原生包提取工具，复用历史构建，未执行新的源码构建。

GnuTLS 官方发布密钥环的独立观察仍返回历史签名有效性标记与密钥过期标记。当前签名者准入继续阻塞。该观察已拆为独立工作流，后续包索引修复无需重复跑签名观察。三轮 Actions 的 6 个原始 ZIP 经本地外层与内部摘要校验，并完成私有归档的独立流式长度及服务端 SHA-256 回读。见[本轮回执](../manifests/r98-journal-runtime-publisher-set-receipts.json)。

## 传递运行库与直属运行包源码

运行 [52406089423](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52406089423) 从新托管运行器确认 26 项包归属及相同的实测摘要。新运行器的 libblkid1 为 `2.39.3-9ubuntu6.6`，与原始测量不同，严格盘点如实失败。首轮独立发布者包验证已从签名索引核对 `.7` 包，但原生提取的父目录缺失。修复后沿用该原件，在 [52407016597](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52407016597) 验证全部 27 个传递 ELF，覆盖 25 个发布者包及各自版权声明。`.7` 包的 ELF 与历史 libblkid 摘要一致。结合前轮 17 项，本次归档测量所列的 44 个系统 ELF 均与 Ubuntu 发布者字节摘要匹配。

[平台源码作业](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52406873041/job/162108937182) 与[库源码复验](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52407171534) 从 Ubuntu 签名索引验证 libcap2、libxcrypt、libgpg-error、lz4、xz-utils、util-linux、OpenSSL 的 7 个精确版本及共 22 份原件，执行原生源码提取并留存许可证。libxcrypt 的首轮源码原件验证通过，后续版权读取失败。其发布者实际使用 `debian/copyright.in` 与 `LICENSING` 生成版权文件。复验执行原始打包规则，并与已验证二进制包内的版权逐字节核对。已有 glibc、libzstd、curl、libmicrohttpd、GnuTLS 和 Libgcrypt 的来源记录继续复用。

本轮六份 Actions 原始归档均已重新读取，核验外层及内部摘要。私人副本完成独立流式长度与服务端 SHA-256 回读。发布者字节覆盖仅适用于已测的 44 个系统 ELF。传递依赖源码、完整许可义务、整包可重现构建及正式验收继续单独追踪。见[本轮回执](../manifests/r98-journal-runtime-elf-and-direct-sources-receipts.json)。

## 实测传递依赖的源码与许可原件

候选运行 52410774319 的 4 个作业均通过。使用固定的 Ubuntu 归档密钥环验证两个发布者索引，保留 18 个精确版本的 61 份源码原件，并用原生 Debian 工具提取。22 个发布者二进制包的版权文件与源码版权文件逐字节一致。复核并复用已有 util-linux、GMP、zlib 证据后，实测传递依赖覆盖 21 个源码版本和 25 个二进制包版权文件。[Actions 原始运行](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52410774319)

4 份原始 ZIP 的外层与内部摘要已单独校验。私人归档均复核了访问范围、服务端 SHA-256 和流式字节数，传输组 ZIP 另从私人归档获取完整内容并独立计算 SHA-256。适用范围为留存测量中的 Ubuntu 传递依赖。维护者独立签名、完整许可义务和可重现构建继续追踪。[传递源码回执](../manifests/r98-journal-transitive-sources-receipts.json)

## libffi 原生构建与发布包复现

首轮 Actions 运行 52412170124 在下载签名快照的构建依赖时达到 480 秒上限。复验从已核验的 `.dsc` 读取依赖，以二进制索引和单次 APT 求解安装。运行 52413889531 的 8 步通过，原生上游测试通过 2,426 项。42 个导出符号名称及类型和版权文件与发布包一致。该快照工具链生成的 ELF 和 DEB 摘要仍有差异。[复验原始运行](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52413889531)

以 Ubuntu 发布者的 amd64 构建 28037639 为依据，从经过签名校验的历史索引恢复 167 个精确构建依赖和 9 个额外打包工具原件。离线安装预检发现当前容器自带的两个非必要包冲突，核对移除范围后仅在一次性容器内调整。独立验证了 libffi 维护者的 `.dsc` 签名，并按发布者记录的构建路径、选项和时间戳执行本地离线原生构建。[Ubuntu 发布者构建](https://launchpad.net/ubuntu/+source/libffi/3.4.6-1build1/+build/28037639)

本地原生测试通过 2,426 项。首次打包达到时限后，续跑前校验了原测试摘要。第一次续跑的调试包只有 `Installed-Size` 差异。保留被中断打包遗留的临时目录后，使用原生打包重新生成数据和元数据。最终 `libffi8`、`libffi-dev`、`libffi8-dbgsym` 及 `libffi.so.8` 均与对应 Ubuntu 发布原件逐字节一致。适用范围为该 Noble amd64 版本的三个二进制包和实测运行 ELF。完整项目 P13、正式验收和生产准入仍待完成。[构建与归档回执](../manifests/r98-journal-libffi-native-package-receipts.json)

## libmicrohttpd 原生构建与精确复现

候选运行 52451738627 从留存源码构建 `libmicrohttpd 1.0.0-2.1ubuntu2`，上游三个测试套件共通过 173 项。81 个导出符号的名称及类型和发布包版权文件一致。使用近期 Ubuntu 快照的候选 CI 生成了摘要不同的 ELF 和 DEB。 [候选 Actions](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52451738627)

对照 Ubuntu Launchpad 构建 27981224，在本地受限离线容器内恢复 203 个精确依赖版本与 9 个原始辅助打包工具。203 个依赖中复用 125 个已核验原件。第一次历史执行有 172 项通过及 1 项失败。SNI 用例使用的回环服务名被继承的代理环境干扰，在保持断网和原生测试用例的前提下，用清洁进程环境复验并通过全部 173 项。最终 `libmicrohttpd12t64` 运行包、开发包、调试符号包和 `libmicrohttpd.so.12` 均与 Ubuntu 发布原件逐字节一致。 [Ubuntu 发布者构建](https://launchpad.net/ubuntu/+source/libmicrohttpd/1.0.0-2.1ubuntu2/+build/27981224) · [源码到二进制回执](../manifests/r98-journal-libmicrohttpd-native-package-receipts.json)

## 同时运行及重启后的封存文件

历史运行 `52242797063` 的正确密钥退出 1。重新读取原件 `18029086770` 后核对了外层摘要与 68 项内部摘要。v255.4 源码中，HTTP 请求完成时由 `request_meta_free` 调用 `source_free` 释放写入器引用。按主机分流时，最后一个引用释放后可关闭输出文件。固定输出模式还持有服务级引用。历史日志保留了两次请求清理记录，无法单独证明故障的唯一原因。旧配置继续禁用。

[运行 52580140789](https://github.com/zwd17839676938-cpu/Lysle-Engineering/actions/runs/52580140789) 复用留存构建 `18028966066`，以 systemd 的启动标识生成各接收器的独立固定文件。每次启动的原生日志均为打开一次、处理两个授权请求、正常关闭一次。两个服务同一时间使用独立的网络和挂载命名空间，非特权进程的能力集合均为空。每个发送方都报告相同的测试主机名。输出归属由接收端配置和准入叶证书确定。首次启动的封存副本在第二次服务停止后仍与原件相同。

每个作业的四份封存文件均由两个独立受限账号完成本方与对侧核验。另有 16 次锚点读取拒绝和 16 次快照写入拒绝。临时密钥和日志正文保留于一次性运行器，原始 Actions 归档只含非敏感诊断、合成事件、源码与摘要。[上游来源、原件和独立回读](../manifests/r98-native-journal-invocation-recovery-receipts.json)。该结果不关闭历史故障、跨物理主机、逐事件证明及生产门禁。
