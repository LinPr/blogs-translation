# Ratify v1.4.0 发布：支持 CRL 的吊销检查、更顺滑的开箱体验与新增云厂商支持

> 原文标题：Announcing Ratify v1.4.0 – Revocation Checking with CRL Support, Enhanced Out-of-box Experience, and New Cloud Provider Support
> 原文链接：https://www.cncf.io/blog/2025/02/12/announcing-ratify-v1-4-0-revocation-checking-with-crl-support-enhanced-out-of-box-experience-and-new-cloud-provider-support/
> 发布日期：2025-02-12
> 原文作者：Ratify maintainers

---

## 核心要点

- Ratify v1.4.0 加入**证书吊销检查**：用 CRL 校验签名者身份（证书与证书链）是否已被吊销，让镜像签名的验证覆盖到「签名之后证书失效」这一段。
- CRL 实现基于 Notation 库并遵循 Notary Project 规范；从 Notation v1.3.0 起 **CRL 缓存默认开启**，减少对 CRL 服务器的请求，避免被限流并降低验证延迟。
- Helm Chart 的 `values.yaml` 新增更多 Notary Project 信任策略属性，覆盖**公共仓库、私有仓库 + AKV 证书、公私混合仓库**三种开箱场景。
- 新增**阿里云 RRSA Store** 认证提供者，并配套基于 ACK + ACR 的接入指南。
- Ratify 官方镜像现在同时由 **Notation 与 Cosign** 签名；验证响应新增 `timestamp` 与 `traceID`，便于定位失败的请求。
- 本版本迎来 **5 位新贡献者**。

## 导读

供应链安全里最容易被忽略的一环，不是「签名验不过」，而是「签名当年有效、如今证书已经作废」——很多校验流程只验签名链是否可信，却不问签名者此刻是否仍有资格。Ratify v1.4.0 补上的正是这一环：引入基于 CRL 的吊销检查，并借 Notation 的默认缓存把网络开销压下去。除此之外，这版把 Notary Project 的信任策略配置搬进了 Helm Chart，让三种最常见的镜像存储形态可以少改 YAML、直接跑通；同时新增阿里云 RRSA 认证，官方镜像自身也补上了 Notation 与 Cosign 双签名。读完你能判断自己的准入链路是否该打开 CRL 检查，以及升级时哪些配置需要留意。

---

我们非常高兴地宣布 [Ratify v1.4.0](https://github.com/ratify-project/ratify/releases/tag/v1.4.0) 正式发布！这个里程碑版本带来了若干重要新特性，进一步强化了 Ratify 作为可信供应链安全工具的能力。一如既往，我们由衷感谢社区的贡献——正是这些贡献让上述进展成为可能。

## 新特性

### 基于证书吊销列表（CRL）的吊销检查

供应链验证中的安全性至关重要，本次发布通过引入吊销检查迈出了重要一步。证书吊销检查通过确保已被泄露或已过期的证书不再被使用来提升安全性，从而维护数字签名的完整性与可信度。Ratify 支持校验签名身份（证书与证书链）的吊销状态。

CRL 的实现使用了 Notation 库，并遵循 [Notary Project 规范](https://github.com/notaryproject/specifications/blob/v1.1.0/specs/trust-store-trust-policy.md#crls)。自 [Notation v1.3.0](https://notaryproject.dev/blog/2025/announcing-notation-v1-3/) 起，如果你的镜像由 [Notation](https://notaryproject.dev/docs/user-guides/how-to/directory-structure/#caches) 签名，Ratify 用户现在可以默认启用吊销检查，因为 CRL 缓存默认开启以提升性能。它为镜像签名验证提供了端到端的吊销检查能力：发往 CRL 服务器的网络流量减少，从而最大限度降低服务器限流的可能，并以更低的延迟带来更好的性能。详见[证书吊销检查（CRL）指南](https://ratify.dev/docs/plugins/verifier/notation#certificate-revocation-check-crl)。

> 💡 **译注**：为什么是 CRL 而不是 OCSP？OCSP 需要为每一次验证向签发机构实时发一个查询，把可用性和延迟都押在第三方服务上；CRL 是一份可下载、可缓存的吊销名单，验签方本地比对即可。对部署在集群里的准入控制器来说，后者才可能做到「每次 Pod 创建都验一遍」而不把 apiserver 拖慢。代价是 CRL 有发布周期，吊销信息存在窗口期延迟——所以缓存 TTL 与刷新策略本身就是安全性与性能之间的取舍参数。

### Helm Chart 中更简洁的 Notary Project 信任策略属性

为了给用户提供开箱即用的体验，本次发布在 Ratify Helm Chart 的 `values.yaml` 中加入了更多 Notary Project 信任策略属性。这一改进针对[该 issue](https://github.com/ratify-project/ratify/issues/1965) 中列出的三大场景，简化了配置并理顺了这些常见用例的部署流程：

- 已签名镜像存放在公共仓库
- 已签名镜像存放在私有仓库，证书存放在 AKV
- 已签名镜像同时存放在公共仓库与私有仓库

### 阿里云 RRSA Store 认证提供者

Ratify 社区通过为阿里云 RRSA Store 引入新的认证提供者，持续扩大对云原生生态的支持。使用阿里云 RRSA 的用户现在可以无缝集成 Ratify，在其工作流中实现安全的制品签名与验证。这一特性体现了我们支持云原生版图中日益多样化、不断增长的各种平台的承诺。作为 Ratify 的新合作伙伴，阿里云还编写了一份[指南](https://ratify.dev/docs/quickstarts/ratify-on-alibabacloud)，介绍如何在阿里云上使用阿里云容器服务 Kubernetes 版（ACK）与阿里云容器镜像服务（ACR）来运行 Ratify。

## 其他改进

### 镜像签名

Ratify 官方镜像现在由 Notation 与 Cosign 同时签名，以确保其完整性与真实性。这有助于防御供应链攻击，阻止被篡改或不受信任的镜像被部署到生产环境。更多信息参见[签名验证文档](https://ratify.dev/docs/troubleshoot/security/#signature-validation)。

### 诊断体验增强

本次发布还在验证响应中加入了 `timestamp` 与 `traceID`，帮助用户更轻松地识别失败的请求。默认约束模板已更新，在验证失败时会报告 `timestamp` 与 `traceID`。

## 衷心感谢我们的贡献者

开源项目靠贡献者的热情与投入而生长。我们很高兴地欢迎 5 位新贡献者加入本次发布的建设。他们在打磨代码库、新增特性与处理 issue 上的努力极其宝贵。致新贡献者：感谢你们的辛勤付出，以及让 Ratify 变得更好的热情！

## 如何开始

开始探索 Ratify v1.4.0：

- 查看 [release notes](https://github.com/ratify-project/ratify/releases/tag/v1.4.0)，了解变更与改进的详细概览。
- 按[安装指南](https://ratify.dev/docs/quick-start)升级到最新版本。
- 在我们的 [GitHub 仓库](https://github.com/ratify-project/ratify/issues)提 issue 或发起 discussion 来反馈。

## 加入 Ratify 社区

Ratify 的成长由积极协作的社区驱动。无论你是开发者、安全从业者，还是刚刚接触供应链安全，我们都欢迎你的意见与参与。可以在 GitHub Discussions、Slack 频道、社区会议上加入我们，或者分享你改进 Ratify 的想法。

感谢你一直以来的支持，我们期待听到你对这个令人兴奋的版本的反馈！

---

## 总结

- **这次发布补的是验证链的最后一环**：此前 Ratify 回答「签名是否来自可信身份」，v1.4.0 开始还能回答「该身份在验证这一刻是否仍然有效」。
- **CRL 缓存是能用起来的前提**。默认开启的缓存把吊销检查从「每次询问 CA」变成「本地比对 + 定期刷新」，否则在高频准入场景下延迟与限流都不可接受。
- **开箱体验的改进集中在配置层**：三种镜像存储形态被固化进 `values.yaml`，减少的是「照文档拼信任策略」这类最容易出错的步骤，而不是验证逻辑本身。
- **边界要清楚**：CRL 有发布周期，吊销存在窗口期；要让吊销立刻生效，仍需配合更短的缓存刷新周期或额外的策略约束。
- **升级动作很轻**：换 Chart 版本、按需打开吊销检查、确认 Notation 版本不低于 v1.3.0 即可；验证响应新增的 `timestamp` 与 `traceID` 建议直接接进日志，排障时省一大截时间。
