# B0 工程、依赖和验收

## 当前 workspace 与将来制品不是一回事

| 单元 | 默认依赖 | 显式启用 | 作用 |
| --- | --- | --- | --- |
| iron-cola-b0-leaf-probe | 标准库 | 无 | 冷消费和类型身份探针 |
| iron-cola-b0-facade-probe | 标准库、无 leaf | leaf：同一版本的 leaf package ID，非默认 | re-export 与 feature 隔离探针 |

约束源为 `contracts/probe-graph.json`，真实判据为 `cargo metadata --offline --locked --format-version 1` 的声明、resolve node 和 kind/target/feature/source。三个目标的**解析图**和默认/no-default/显式 leaf 共 9 项，不把图解析当成三个操作系统的运行测试。架构测试在独立工作区注入 alias、build、Windows 条件边、默认 Feature 渗漏，及公开路径移除/新增、证据 ID 删除或误提升。Rustdoc 只核准当前工程探针公开 item/固有方法，旧消费者编译固定签名并检查直接和 facade 类型身份，不宣称涵盖任意未来 Rust 泛型/语义兼容。

## 复跑

需要 CPython 3.11+（tomllib）、Git、Rust/Cargo 与 rustfmt/Clippy；不依赖 Docker、数据库或业务服务。Linux CI 精确工具链见 [workflow](../.github/workflows/b0.yml)。需要新增工具链时用 rustup，不占用用户全局默认。

```sh
bash scripts/check.sh
python3 scripts/cold_candidate.py --out target/b0-evidence
(cd target/b0-evidence && shasum -a 256 -c SHA256SUMS)
```

`check.sh` 校验格式、Clippy、Cargo 单测（默认与显式 Feature）、Rustdoc、9 个解析图、2 个公开面及可运行负例。冷消费另产两份候选 `.crate`，逐项验证实际打包文件不含工具脚本或 workspace path，建立离线 Cargo local registry（Cargo index + exact archive/checksum）。用两个仓外消费者、各自新 Cargo home/target，默认 profile 只出现 facade，启用 leaf 的 profile 同时从该注册表解析 facade/leaf 并检查 re-export 类型身份；都实跑一个测试，并检查实际 manifest 位于新 Cargo home。默认 profile 另以编译失败断言 Probe 未导出。没有 checkout path、默认 crates.io fallback、Git 依赖或源码路径替代。这是工程制品验证，不代表某一未来组件已构建和发布。

候选回执记录实际 Git head、tested SHA、是否脏树、Rust/Cargo 工具链、锁及包哈希、包清单和消费者状态；CycloneDX SBOM 列出两个探针制品、依赖与各自摘要。不同 Cargo 版本/源码 Git 状态可能影响打包字节，比较前固定源码、锁、构建器和工具链；工作流将对同一输入重建两次并比对摘要。未经审批不对外共享任何 B0 制品；所有夹具无正式产品许可证。不将哈希当签名；供应链签名、公开许可证与候选/正式注册表发布尚未启用。不得给 PR token 添加 OIDC/签名/registry 写权限。未来正式发布必须单独审批、从同一已验证 blob 取摘要和证明、检查许可证并保护环境。

## 测试边界

B0 控制项在 `contracts/B0-evidence.json`。`contracts/capability-baseline.json` 只保存固定平台提交、原目录文件 SHA-256 与 92 个 ID，不复制规范正文；`capability-status.json` 保持产品未开工，CI 拒绝删号及自报证据。后续只有明确批准的能力阶段才能接入真实 crate/API、测试、候选制品与 CI 证据。解析矩阵不代表实际在 Windows/macOS 运行了远端 CI；本地与 Linux Actions 证据分别记录。CLIs、真实后端和各未来 adapter 独立 MSRV 仍需各自验收。在审阅还未完成及没有实际 Actions 回执时，不标远端通过。
