# Iron COLA Rust

私有产品工程。当前仅 **B0 工程基座**：真实 Cargo workspace、解析依赖与公开 API 的正/负门禁、从本地候选注册表的冷消费、可复算的候选摘要和最小权限 CI。**没有任何 B5 组件，也没有可面向用户的产品制品**。两个 `fixtures/` crate 都是工程探针、`publish=false`，不允许作为产品依赖。

- [开发与验收](docs/engineering.md)：命令、实际验证口径和制品限制。
- [发布安全候选（未启用）](docs/release-gate.md)：后续批准和制品摘要要求。
- [本仓协作约束](AGENTS.md)：修改、许可与阶段边界。
- [权威平台设计（固定审阅版本）](https://github.com/pbxjtumse/iron-quant-architecture/blob/810e16226ad8f8470f51a1188b949e5f1858e1db/docs/technology-ecosystem/b0-engineering-baseline.md)：跨仓目标；本仓不复制未来产品契约。

首次开工不注册 crates.io 坐标、不启用签名或部署，不从 Foundation、Components 或另一个 COLA 语言仓继承运行依赖。
