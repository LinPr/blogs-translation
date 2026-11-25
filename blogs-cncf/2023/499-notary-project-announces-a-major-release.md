# Notary Project 发布重大版本！

> 原文标题：Notary Project announces a major release!
> 原文链接：https://www.cncf.io/blog/2023/08/28/notary-project-announces-a-major-release/
> 发布日期：2023-08-28

---

## 核心要点

- Notary Project 一次性发布四个 v1.0.0：specifications、notation CLI、notation-go、notation-core-go，全部达到可用于生产的状态。
- notation 项目始于 2019 年 12 月，2021 年 10 月发布首个 CLI/库版本 v0.7.0-alpha.1，2023 年 5 月走到 v1.0.0-RC.7，历时约 3 年半。
- 签名侧支持密钥托管在 KMS 或签名服务中，支持 COSE 与 JWS 两种签名信封格式，兼容 OCI `image-spec v1.0.2` 与 `distribution-spec v1.0.1`。
- 验证侧靠 trust store + trust policy 驱动，支持 `enforce`、`permissive`、`audit` 三种执行级别，并可用 `notation policy` 命令简化策略的导入与检查。
- 与 Kubernetes 的闭环通过 Ratify 与 Kyverno 两个准入控制器实现：先验证签名，再允许镜像部署。
- 安全方面完成了 2023 年安全审计并接入 CNCF 的持续模糊测试，审计与模糊测试发现的漏洞在发布前已全部修复。

## 导读

这是 Notary Project 的 v1.0.0 发布公告，但它的价值不止于版本号。文章把「签名与验证」这条供应链安全链路第一次以规范的形式固定下来：签名信封长什么样、信任策略怎么表达、执行级别怎么选、和 Kubernetes 准入控制如何衔接。对工具开发者来说，specifications v1.0.0 是互操作性的契约；对平台工程师来说，notation v1.0.0 + Ratify/Kyverno 是一套可以直接上生产的镜像完整性方案。读完你能判断这条链路该从哪一端接入。

---

Notary Project 维护者很自豪地宣布一次重大版本发布，包括 [Notary Project specifications v1.0.0](https://github.com/notaryproject/specifications/releases/tag/v1.0.0)、[notation v1.0.0](https://github.com/notaryproject/notation/releases/tag/v1.0.0)、[notation-go v1.0.0](https://github.com/notaryproject/notation-go/releases/tag/v1.0.0) 与 [notation-core-go v1.0.0](https://github.com/notaryproject/notation-core-go/releases/tag/v1.0.0)，它们都已可用于生产环境！

## 什么是 Notary Project 和 Notation？

随着容器与云原生制品成为常见的部署单元，用户希望确认它们在自己的环境中是真实可信的。Notary Project 是一组规范与工具，旨在通过签名与验证、签名可移植性以及密钥/证书管理，为保护软件供应链提供跨行业标准。

Notation 是 Notary Project 的子项目，由 `notation` CLI 与两个实现了最新 [Notary Project 规范](https://github.com/notaryproject/specifications/releases/tag/v1.0.0)的 Golang 库组成。Notation 于 [2019 年 12 月](https://github.com/notaryproject/meeting-notes/blob/main/meeting-notes-2019.md#notary-v2-kickoff-meeting)启动，代码在过去几年中经过一系列小版本与 RC 版本逐步成熟；CLI 与库的第一个版本 [v0.7.0-alpha.1](https://notaryproject.dev/blog/2021/announcing-notation-alpha1/) 于 2021 年 10 月发布。又经过若干 alpha、beta 与 RC 版本，二进制在 2023 年 5 月走到了最终的 [v1.0.0-RC.7](https://notaryproject.dev/blog/2023/announcing-notation-rc6/) 版本。

想进一步了解 Notary Project，请看 [Notary Project 概览](https://github.com/notaryproject/.github#notary-project-overview)与 [FAQ](https://notaryproject.dev/docs/faq/#notary-project-terms)。

## 本次发布的重要能力

以下是本次发布包含的主要能力与特性。

### 规范

[Notary Project 规范](https://github.com/notaryproject/specifications/releases/tag/v1.0.0)迎来了大版本发布。所有规范、需求、场景、威胁模型与安全审计报告都在本次发布中可用。希望与 Notary Project 签名和工具链互操作的 ISV 与工具开发者应使用这些规范来确保兼容性。

- [Notary Project OCI 签名规范](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/signature-specification.md)
- [Notary Project OCI COSE 签名信封](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/signature-envelope-cose.md)
- [Notary Project OCI JWS 签名信封](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/signature-envelope-jws.md)
- [Notary Project OCI 签名与验证工作流](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/signing-and-verification-workflow.md)
- [Notary Project 签名方案](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/signing-scheme.md)
- [Notary Project 信任存储与信任策略](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/trust-store-trust-policy.md)
- [Notation 插件规范](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/plugin-extensibility.md)

### 签名与验证功能

从软件生产者的角度看，对制品签名能让其消费者检测篡改并确认制品的真实性。对软件签名也能在向消费者分发制品时提升信任。Notary Project 为签名体验提供了以下核心能力：

- 使用安全存放在密钥管理系统（KMS）或签名服务中的签名密钥对制品签名。可用的插件见 [可扩展性：Notation 的插件支持](https://notaryproject.dev/blog/2023/announcing-major-release/#extensibility-plugin-support-for-notation)一节。
- 对制品签名，并列出与检查存放在符合 OCI 规范的镜像仓库中的签名
  - 符合 [`image-spec v1.0.2`](https://github.com/opencontainers/image-spec/tree/v1.0.2)
  - 符合 [`distribution-spec v1.0.1`](https://github.com/opencontainers/distribution-spec/tree/v1.0.1)
  - 兼容 [`image-spec v1.1.0-rc4`](https://github.com/opencontainers/image-spec/tree/v1.1.0-rc4)
  - 兼容 [`distribution-spec v1.1.0-rc3`](https://github.com/opencontainers/distribution-spec/tree/v1.1.0-rc3)（限于 [referrers tag schema](https://github.com/opencontainers/distribution-spec/blob/v1.1.0-rc3/spec.md#referrers-tag-schema)）
- 支持两种签名信封格式
  - [COSE](https://github.com/notaryproject/notaryproject/blob/v1.0.0/specs/signature-envelope-cose.md)：COSE 是一种高效的二进制信封格式，可用于从传统软件签名到运行在低功耗设备上的 IoT 工作负载等多种场景。
  - [JWS](https://github.com/notaryproject/notaryproject/blob/v1.0.0/specs/signature-envelope-jws.md)：JWS 是一种被广泛使用的基于 JSON 的信封格式，可用于与现有应用以及包括 OIDC 在内的各类认证方案互操作。

从软件消费者的角度看，验证已签名制品的签名能确保其完整性与真实性。Notary Project 为验证体验提供了以下核心能力：

- 使用[信任存储与信任策略](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/trust-store-trust-policy.md)验证签名。这还包括可细调的、针对特定 OCI 仓库的信任策略，以及对多种执行级别（例如 `enforce`、`permissive`、`audit`）的支持，从而覆盖广泛场景。
- `notation policy` 命令可用于简化信任策略的导入与检查体验。

下图把一次完整的签名与验证链路画出来，包括仓库中的签名如何被 `notation` 取回并按信任策略裁决：

```
   软件生产者                                 OCI Registry               软件消费者
  ┌──────────────┐                       ┌──────────────────┐        ┌──────────────┐
  │ notation     │  1. sign              │  image manifest  │        │ notation     │
  │  CLI / 库    │──────────────────────▶│  + signature     │        │  verify      │
  │              │  (COSE / JWS 信封)    │  artifact        │        │              │
  └──────┬───────┘                       └────────┬─────────┘        └──────┬───────┘
         │                                        │                        │
         │ 从 KMS / 签名服务取密钥                 │  2. 按 referrers       │ 3. 取 trust store
         ▼                                        │     拉取签名            │    与 trust policy
  ┌──────────────┐                                ▼                        ▼
  │ KMS / 签名   │                        （签名随制品同仓存放）    ┌──────────────┐
  │ 服务 / 插件  │                                                 │ 判定：       │
  └──────────────┘                                                 │ enforce /    │
                                                                   │ permissive / │
                                                                   │ audit        │
                                                                   └──────────────┘
```

关键设计点是签名与制品**同仓存放**、以 OCI artifact 形式存在，而不是另建一套签名数据库；这样镜像搬到哪里，签名跟到哪里，跨仓库、跨云的签名可移植性就成立了。

### 实验性特性

实验性特性仅用于测试与评估，不应在生产环境中使用。用户可以通过如下方式把环境变量 `NOTATION_EXPERIMENTAL` 设为 1，从而在 Notation CLI 中启用实验性特性。

```
export NOTATION_EXPERIMENTAL=1
```

有两个主要特性被标记为实验性。

- 在制品被推送到仓库**之前**，使用 OCI image layout 对其签名、列出签名并验证。这让用户可以对存放在本地文件系统上的制品签名并验证。
- [OCI distribution referrers API](https://github.com/opencontainers/distribution-spec/blob/v1.1.0-rc2/spec.md#enabling-the-referrers-api)。它让 Notation CLI 能以高效、干净的方式获取签名列表。

### 可扩展性：Notation 的插件支持

Notation 具有[基于插件框架的可扩展设计](https://github.com/notaryproject/specifications/blob/v1.0.0/specs/plugin-extensibility.md)。该框架为用户与厂商提供插件接口，以便把自有的密钥/证书管理方案或签名服务集成进来。目前 Notation 已有以下插件可用。

- [AWS Signer plugin for Notation](https://docs.aws.amazon.com/signer/latest/developerguide/Welcome.html)
- [Azure Key Vault for Notation](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-tutorial-sign-build-push)

### 与准入控制器集成，服务 Kubernetes 场景

为了让用户能在 Kubernetes 上验证并保护镜像部署，Notary Project 维护者与 [Ratify](https://github.com/deislabs/ratify) 和 [Kyverno](https://kyverno.io/) 团队合作，提供了在把镜像部署到 Kubernetes 之前验证其是否由 Notation 签名的方案。用户有两种不同选择来为自己的环境构建端到端的镜像完整性工作流。更多细节见：

- [Sign and verify an image with Notation, Ratify, and OPA Gatekeeper](https://ratify.dev/blog/sign-and-verify-image-with-notation-ratify)
- [Verify CNCF Notary Project signatures with Kyverno](https://kyverno.io/docs/writing-policies/verify-images/notary/)

> 💡 **译注**：为什么签名工具和准入控制器是两个独立项目？因为「谁来签、怎么签」是供应链上游的问题，而「部署时拦不拦」是集群侧的策略问题，两者的发布节奏和使用者完全不同。Notary Project 只定义签名与验证的规范（可互操作的契约），把「在准入阶段强制」这一层交给 Ratify、Kyverno、OPA Gatekeeper 等策略引擎，避免把策略逻辑硬编码进签名工具。

## 内建的安全性

作为对安全的承诺之一，Notary Project 维护者与 CNCF 合作建立了源代码的持续模糊测试，并在 2023 年完成了一次安全审计。测试与审计期间发现的所有漏洞，都在库与 CLI 发布之前修复完毕。以下是安全报告的链接：

- [Notation Security Audit Report 2023](https://github.com/notaryproject/notaryproject/blob/main/security/reports/audit/ADA-notation-security-audit-23.pdf)
- [Notary Project fuzzing audit report 22-23](https://github.com/notaryproject/notaryproject/tree/main/security/reports/fuzzing/ADA-fuzzing-audit-22-23.pdf)

## 下一步

Notary Project 维护者正在考虑把以下特性列入未来的里程碑。欢迎通过 [Slack 频道](https://app.slack.com/client/T08PSQ7BQ/CQUH8U287/)或 [GitHub issues](https://github.com/notaryproject/.github/issues) 提问、反馈或分享想法。

- 对任意 blob 签名与验证
- [GitHub Actions](https://github.com/notaryproject/notation-action) 及其他 CI/CD 集成，用于签名与验证
- [HashiCorp Vault 插件](https://github.com/notaryproject/notation-hashicorp-vault)（实验性）
- 插件生命周期管理
- 时间戳支持
- 通过 CLI 命令管理信任策略

## 致谢

Notary Project 发布团队想感谢整个 Notary Project 社区——所有的活动与参与对项目成长并抵达这一重大里程碑至关重要。

## 立即体验

你可以按照这份[交互式教程](https://killercoda.com/notaryproject/scenario/notation)，在在线云 playground 中试用 Notation CLI v1.0.0，或者在自己的电脑上跟着[快速入门](https://notaryproject.dev/docs/quickstart/)操作。

---

## 总结

- **这次发布的实质**：不是又来一个 1.0 的软件版本，而是「签名格式 + 信任策略 + 验证工作流」三件事同时被规范固定下来，v1.0.0 是互操作性的时间点。
- **两种信封怎么选**：COSE 偏二进制与资源受限设备（IoT），JWS 偏 JSON 生态与 OIDC 等既有认证体系；选择依据是消费端的验证能力，而不是签名端的偏好。
- **信任策略是核心**：`enforce` / `permissive` / `audit` 三档决定了「验证失败时到底拦不拦」，先在 `audit` 档观察一段时间再切到 `enforce`，是生产落地的常规路径。
- **与 Kubernetes 的接法**：Ratify（配合 OPA Gatekeeper）或 Kyverno 做准入校验，Notation 只负责生成与验证签名，职责边界清晰。
- **尚缺的部分**：任意 blob 签名、时间戳支持、插件生命周期管理都还在路线图上；如果你需要证明「某个签名是在证书有效期内产生的」，时间戳这一项目前还是空白。
