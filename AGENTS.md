# Iron COLA Rust 协作规则

1. 先固定 Git 提交与工作区状态，再读 README、docs/engineering.md、平台 B0 设计和批准范围。保护用户分支和改动；不得自动合并或推送主分支。
2. 当前仅 B0；不创建 B5 接口、空 crate、不占用正式制品坐标。两个探针保持私有且 `publish=false`。产品许可证、签名、制品仓和部署需要单独授权。
3. 修改依赖/公开符号时，核对真实 Cargo package ID，明确 normal/build/dev、target、features 与 re-export 的类型来源。新增公共面须有真实下游消费者验收和负例。
4. 运行门禁并记录 head 与实际测试 SHA、工具链、非零用例、失败原因和未覆盖范围。不以图、源码 grep、零用例或不匹配的既往 CI 宣布通过。
5. 保留第三方来源与许可声明，不复制 COLA 上游的代码/脚手架，也不擅自贴开放许可证。无公网服务、生产凭据或业务发布操作。
