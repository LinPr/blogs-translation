# VictoriaMetrics Enterprise 组件推出 FIPS 140-3 兼容构建

> 原文标题：FIPS 140-3 Compatible Builds for VictoriaMetrics Enterprise Components
> 原文链接：https://victoriametrics.com/blog/fips-140-3-compatible-builds-for-victoriametrics-enterprise-components/
> 发布日期：2025-06-24

---


## 核心要点

- 架构支持：提供 arm64 与 amd64 版本
- VictoriaMetrics 为其组件推出了 FIPS 140-3 兼容构建，从 1.117.0 版本开始提供
- 这些构建使用 Google 的 FIPS 140-3 认证 BoringCrypto 模块
- 对于处于受监管环境（联邦政府、金融、医疗）的客户来说，这是满足数据加密、TLS 和安全通信的 FIPS 140-3 加密要求的关键
- 这些 VictoriaMetrics 构建使用经 FIPS 140-3 验证的加密模块（BoringCrypto）

## 导读

VictoriaMetrics 为其组件推出了 FIPS 140-3 兼容构建，从 `1.117.0` 版本开始提供。这些构建使用 Google 的 [FIPS 140-3](https://go.dev/doc/security/fips140) 认证 BoringCrypto 模块。（全文分 4 个小节展开。）

---

对于处于受监管环境（联邦政府、金融、医疗）的客户来说，这是满足数据加密、TLS 和安全通信的 FIPS 140-3 加密要求的关键。

虽然 VictoriaMetrics 本身不是 FIPS 认证的加密模块，但这些构建确保所有加密操作都由经过认证的 BoringCrypto 模块处理。这简化了系统集成商以及正在接受 FedRAMP、HIPAA 或类似审计的客户的合规工作。

## 可用性

FIPS 兼容的二进制文件在我们的 GitHub 仓库中；镜像位于 DockerHub 或 Quay registry。

- *二进制文件*：附带在企业版资产中，与常规版本并列。例如：`victoria-metrics-darwin-amd64-v1.117.0-enterprise.tar.gz`（压缩包内含 `victoriametrics-prod-fips` 二进制）。
- *容器镜像*：基于 `scratch`，tag 带 `-fips` 后缀。例如：`v1.117.1-enterprise-cluster-fips`。
- *架构支持*：提供 `arm64` 与 `amd64` 版本。

> 💡 **译注**：FIPS 140-3 是美国 NIST 制定的密码模块安全标准。它并不要求「整个软件被认证」，而是要求软件使用的**密码学实现**来自经过 CMVP 验证的模块。Go 官方从 1.24 起提供 `GOFIPS140` 构建模式，把标准库的 crypto 实现替换为 Google 验证过的 BoringCrypto 分支，因此应用只需重新编译即可获得合规的加密底座，业务代码无需改动。

下图示意普通构建与 FIPS 构建在密码学实现上的差异：

```
        普通构建                               FIPS 构建
  ┌──────────────────────┐              ┌──────────────────────┐
  │ VictoriaMetrics 代码 │              │ VictoriaMetrics 代码 │
  ├──────────────────────┤              ├──────────────────────┤
  │ Go 标准库 crypto     │              │ Go 标准库 crypto API │
  │ (纯 Go 实现)         │              │         │            │
  │                      │              │         ▼            │
  │                      │              │ ┌──────────────────┐ │
  │                      │              │ │ BoringCrypto     │ │
  │                      │              │ │ (FIPS 140-3 验证)│ │
  │                      │              │ └──────────────────┘ │
  └──────────────────────┘              └──────────────────────┘
         API 相同，仅底层密码学实现被替换，业务代码零改动
```

## 性能

我们的内部测试表明，FIPS 兼容构建对资源消耗或读写请求效率没有可测量的影响。

为简化实现，`vmagent` 的 Kafka 集成已禁用 CGO 支持。这只影响底层库的选择（Go 原生实现 vs. C 库），不影响功能。

## 请注意

这些 VictoriaMetrics 构建使用经 FIPS 140-3 验证的加密模块（BoringCrypto）。

但是，VictoriaMetrics 作为一个完整的软件解决方案，并未在 CMVP 下经过正式的 FIPS 140-3 认证。

## 开始使用并试用 VictoriaMetrics Enterprise

准备好用 FIPS 140-3 兼容组件增强你的可观测性栈了吗？

申请 VictoriaMetrics Enterprise [试用许可证](https://victoriametrics.com/products/enterprise/trial/)，或联系我们的[销售团队](https://victoriametrics.com/products/enterprise/)获取更多信息。

---

## 总结

**关键结论**

- 架构支持：提供 arm64 与 amd64 版本
- VictoriaMetrics 为其组件推出了 FIPS 140-3 兼容构建，从 1.117.0 版本开始提供
- 这些构建使用 Google 的 FIPS 140-3 认证 BoringCrypto 模块

**行文脉络**

- 可用性
- 性能
- 请注意
- 开始使用并试用 VictoriaMetrics Enterprise

*（本段由正文结构与核心要点自动整理。）*
