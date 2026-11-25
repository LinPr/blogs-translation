# Notary Project 发布 Notation v1.3.0 与 tspclient-go v1.0.0

> 原文标题：Notary Project announces Notation v1.3.0 and tspclient-go v1.0.0!
> 原文链接：https://www.cncf.io/blog/2025/02/10/notary-project-announces-notation-v1-3-0-and-tspclient-go-v1-0-0/
> 发布日期：2025-02-10
> 原文作者：Notary Project Release Team

---

## 核心要点

- 本次同时发布四个版本：notation v1.3.0、notation-go v1.3.0、notation-core-go v1.2.0 与 tspclient-go v1.0.0，全部为生产可用。
- **tspclient-go v1.0.0** 是首个大版本，实现了 RFC 3161 时间戳协议客户端，测试覆盖率最高 95%，只依赖 Go 标准库。
- Notation v1.3.0 新增**基于 CRL 的证书吊销检查**（带缓存），与原有的 OCSP 并存：**OCSP 优先，不可用时回退到 CRL**。
- 这些版本已通过一次完整的安全审计且**无安全通告（no advisories）**，审计由 CNCF 出资、OSTIF 协调、Quarkslab 执行。
- 吊销检查在 Notary Project 的信任策略里**默认启用**，用户无需额外配置即可生效。
- 下一步计划包括签署/验证任意 blob 以及 attestation。

## 导读

签名工具真正难的部分，往往不是「怎么签」，而是「怎么证明签的时候证书是有效的、之后没被吊销」。Notary Project 这次的两个新版本正好补齐这两块：tspclient-go 提供 RFC 3161 时间戳客户端，让签名时间可以被第三方可信地证明；Notation 增加 CRL 吊销检查，与 OCSP 形成主备关系。四个版本都是生产可用状态，并且刚通过一次没有安全通告的审计。本篇是官方发布公告，列出了各项能力与后续路线，适合正在为镜像签名做选型或需要升级验签链路的团队速览。

---

Notary Project 的维护者很高兴地宣布最新一批版本发布，包括 [notation v1.3.0](https://github.com/notaryproject/notation/releases/tag/v1.3.0)、[notation-go v1.3.0](https://github.com/notaryproject/notation-go/releases/tag/v1.3.0)、[notation-core-go v1.2.0](https://github.com/notaryproject/notation-core-go/releases/tag/v1.2.0) 以及 [tspclient-go v1.0.0](https://github.com/notaryproject/tspclient-go/releases/tag/v1.0.0)！

这些新版本均已生产可用，并成功完成了一次全面的[安全审计](https://www.cncf.io/blog/2025/01/21/notary-project-completes-its-second-audit/)。更多细节请查看[安全审计报告](https://github.com/notaryproject/specifications/tree/main/security/reports/audit/Quarkslab-notation-security-audit-25.pdf)。我们为用户提供安全、高质量签名与验证工具的承诺从未如此坚定！

## 本次发布的主要能力

以下是这批版本包含的主要能力与特性。

### tspclient-go 库的首个大版本

在找一个健壮的 Go 语言 [RFC 3161](https://datatracker.ietf.org/doc/html/rfc3161) 时间戳协议客户端实现？[tspclient-go](https://github.com/notaryproject/tspclient-go) 这个库就是答案。理由如下：

- **符合 RFC 3161**：遵循 RFC 3161 时间戳客户端规范，支持使用 DigiCert、GlobalSign 等主流公共 TSA 打时间戳。
- **安全**：实现了安全通信协议，保证时间戳的完整性与真实性。
- **依赖极少**：只使用 Go 标准库。依赖更少，就更安全。
- **测试覆盖率高**：最高可达 95% 的测试覆盖率。
- **通过安全审计**：完成了一次全面的安全审计，无安全通告，质量水位有保证。
- **易于使用**：API 直观，可无缝集成进 Go 应用。

Notary Project 的[时间戳特性](https://notaryproject.dev/docs/user-guides/how-to/timestamping/)就构建在这个库之上。

### 使用证书吊销列表（CRL）做证书吊销检查

证书吊销检查通过确保已被泄露或过期的证书不会被使用来提升安全性，从而维护数字签名的完整性与可信度。它也能帮助组织满足安全标准与合规要求。在这个版本中，Notation 实现了 [Notary Project 的 CRL 规范](https://github.com/notaryproject/specifications/blob/v1.1.0/specs/trust-store-trust-policy.md#crls)，并支持 CRL 缓存。Notation 现在支持两种证书吊销检查方式：在线证书状态协议（OCSP）与 CRL。**优先使用 OCSP，不可用时回退到 CRL**。关于 CRL 缓存目录的更多细节，请访问[这个链接](https://notaryproject.dev/docs/user-guides/how-to/directory-structure)。

默认情况下，Notary Project 的信任策略会强制执行吊销检查，因此用户无需自行配置。关于如何细调吊销相关设置的更多细节，请访问[这个链接](https://github.com/notaryproject/specifications/blob/v1.1.0/specs/trust-store-trust-policy.md#trust-policy-properties)。

> 💡 **译注**：为什么要有 OCSP 还需要 CRL？因为两者失灵的方式不一样。OCSP 是实时查询，结果新鲜、响应小，但依赖 CA 的在线服务和网络可达性——一旦 CA 的 OCSP responder 挂了，或者验签环境是离线/受限网络，验签就会失败。CRL 是 CA 定期发布的完整吊销列表，可以缓存、可以离线校验，代价是列表可能很大且存在「发布窗口」内的时间差。所以工业界的通用做法就是这次实现的顺序：先问 OCSP，问不到再查 CRL。注意这两个机制都不能单独解决「签名过期后被签发」的问题——那要靠 RFC 3161 时间戳把「签名发生时刻」变成可验证的第三方证据，这也正是上文 tspclient-go 存在的意义。

## 开始使用 Notation v1.3.0

你可以按照[快速上手文档](https://notaryproject.dev/docs/quickstart-guides/quickstart-sign-image-artifact/)试用 Notation v1.3.0，跑一遍基本的签名与验证流程。

## 下一步

Notary Project 的维护者正在考虑以下后续里程碑特性。欢迎通过 [Slack 频道](https://app.slack.com/client/T08PSQ7BQ/CQUH8U287/)或 [GitHub issues](https://github.com/notaryproject/notation/issues) 提问、反馈或分享想法。

- 签署与验证任意 blob
- Attestation

以及更多。

## 致谢

Notary Project 发布团队想感谢整个 Notary Project 社区的活跃与参与——这些对项目的成长和达成这个里程碑至关重要。

我们尤其感谢 CNCF 出资支持这次安全审计，感谢 OSTIF 协调安排，感谢 Quarkslab 执行审计并公开报告。

---

## 总结

- **四个版本齐发**：`notation`、`notation-go` 各自到 v1.3.0，`notation-core-go` 到 v1.2.0，`tspclient-go` 首次到 v1.0.0，全部标记为生产可用。
- **时间戳与吊销检查是这次的两个实质增量**：前者让「签名何时发生」可被第三方验证，后者让「证书是否已失效」有第二条查询路径。
- **OCSP 优先、CRL 回退** 是刻意设计的主备关系，而不是两个并列开关；默认策略已强制执行吊销检查，不需要额外配置。
- **零安全通告** 比版本号更能说明质量：这批代码刚通过一次完整审计，在引入签名验证链路的场景里值得优先选择。
- **注意路线图的边界**：任意 blob 的签名与 attestation 仍在计划中，当前版本的定位仍是镜像与 OCI 制品。
