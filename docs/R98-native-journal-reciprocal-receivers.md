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
