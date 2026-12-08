# R3 云端工程接入

- 源码获取工作流：`.github/workflows/r3-source-acquisition.yml`；首次运行 ID 48123373977 已观察为 in_progress。
- 采用上游 actions/checkout 与 actions/upload-artifact 的文档配置组合，固定完整 SHA；不新增可执行脚本、无生产凭证、无外部部署。四个候选仓库仅获取工作树；不含 Git 历史、子模块或 LFS 实体；产物保留 7 天，未核实成功前不得记为已获取。
- R2 的 AnythingLLM 配置裁剪补丁迁移至 patches；仅静态验证，不能直接启用，不能代替真实权限隔离。
- 新增 restic 上游源码和根许可证，两项 Git blob SHA 比对一致；不是完整可构建源码。
- 此前 3 项原始文件，加本批 2 项，共 5 项；仍无完整系统实测证据。
