# 受保护发布工作流候选（未上线）

当前只有 B0 Rust engineering，未启用 release、push 发布、定时触发、签名、registry upload 或 OIDC。两个工程探针均不可发布；文档不是可上线的工作流。产品仓许可证权属与正式制品审批仍待确认。

| 未来准入 | 证明及阻断条件 |
| --- | --- |
| 候选范围 | 只接受正式批准的实际 crate 及其依赖 DAG；工程探针坐标永不进入候选发布单元。明确每个版本、Feature、正常/构建/test 依赖、MSRV 和独立消费者结果。 |
| 来源/一致性 | 绑定已批准提交的完整 SHA、锁摘要、workflow/job、候选文件和 SBOM；保护环境复验候选摘要，签名及发布直接使用同一 blob，禁止重编后复用旧证据。无真实已接受运行或发生摘要偏差即阻断。 |
| 许可/供应链 | 核查自身许可证、全部直接/传递依赖许可及来源，包含 NOTICE 与版权问题；验证漏洞策略。不存在源码可读即许可分发的推断。无正式发布范围或生产 registry 授权时保持阻断。 |
| 权限 | PR gate 只有 contents:read，无 secrets 与 id-token:write。正式发布在明确授权后另开候选 PR，固定脚本版本、保护 ref 与 environment、强制人工审批。若批准 OIDC 或签名，仅对授权的 release job 赋最小权限，隔离其信任域与 PR/cache。 |
| 对外生效 | 确认注册表所有者、最小声明和版本不可变策略；验证 registry 回读 blob SHA-256 和消费闭包。失败停止，不覆盖已发版本、不泄漏令牌、不自动回滚持久数据。 |

[B0 设计（固定提交）](https://github.com/pbxjtumse/iron-quant-architecture/blob/810e16226ad8f8470f51a1188b949e5f1858e1db/docs/technology-ecosystem/b0-engineering-baseline.md)负责跨产品要求。本文件只描述未来安全操作的先决条件，没有生产配置。
