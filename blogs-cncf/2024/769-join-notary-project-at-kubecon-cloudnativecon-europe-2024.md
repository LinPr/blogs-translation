# 在 KubeCon + CloudNativeCon Europe 2024 加入 Notary Project！

> 原文标题：Join Notary Project at KubeCon + CloudNativeCon Europe 2024!
> 原文链接：https://www.cncf.io/blog/2024/03/19/join-notary-project-at-kubecon-cloudnativecon-europe-2024/
> 发布日期：2024-03-19

---

## 核心要点

- Notary Project 是 CNCF 的 **Incubating** 项目，提供一套跨行业的软件供应链安全标准，用于保证容器镜像与其他 OCI artifact 的真实性。
- 项目启用新品牌名 **Notary Project** 与新 logo，原品牌名「Notary」不再使用。
- **Notation v1.1.0** 于 2024-02-08 发布，支持插件生命周期管理，已扩展出 4 个插件：AWS Signer、Azure Key Vault、Hashicorp Vault（实验）、Venafi CodeSign Protect。
- 下一版本将带来**任意文件签名**（不再局限于 OCI artifact）与**时间戳签名（RFC 3161）**，让签名在证书过期后仍然可信。
- 支持在本地文件系统签名与验签，因此可在**离线 / 气隙环境**中完成镜像签名再推送到远端仓库。
- 与 **Ratify** 和 **Kyverno** 两条准入控制路径集成，可在镜像部署到 Kubernetes 之前完成验签。

## 导读

这篇是 KubeCon + CloudNativeCon Europe 2024 的会前预告，讲的是 Notary Project 这个 CNCF Incubating 项目最近一年长出了哪些东西。它要解决的问题很朴素：当容器镜像和 OCI artifact 成为默认的部署单元之后，怎么在运行时确认拿到的东西确实是某个生产者签过名的。文章把进展拆成几块——插件体系让私钥留在企业既有的 KMS 里，时间戳让签名不被证书有效期卡住，气隙环境下的签名解决了受监管场景的落地问题，准入控制器集成则把验证放到了部署链路上。读完你会知道这个项目当前能做什么、还差什么。

---

随着容器与云原生 artifact 成为常见的部署单元，用户希望确认它们在自身环境中的真实性。[Notary Project](https://notaryproject.dev/) 是一组工具与规范，旨在通过使用可验证真实性的容器镜像与其他 OCI artifact，为软件供应链安全提供一套跨行业标准。

Notary Project 的[规范](https://github.com/notaryproject/specifications/)与工具链，为 OCI artifact 提供签名与验证工作流、跨 OCI 兼容仓库的签名可移植性，以及通过可扩展的插件模型与第三方密钥管理方案集成。[Notation](https://github.com/notaryproject/notation) 是 Notary Project 的子项目，由 notation CLI 与两个实现最新 Notary Project 规范的 Golang 库组成。

Notary Project 是 CNCF 的 Incubating 项目。我们很高兴在 KubeCon + CloudNativeCon Europe 上分享 Notary Project 及其生态伙伴的一些激动人心的进展并做现场演示，同时在巴黎设立项目展位，方便面对面交流。

想第一眼看到 Notary Project 在 2024 年的这些进展？这篇博文就是会前预览。

## 即将到来的 KubeCon 上的进展

Notary Project 现在启用了新品牌名「Notary Project」，新 logo 也已发布！原品牌名「Notary」将不再使用，参见[术语表](https://notaryproject.dev/docs/glossary/)。

同时，最近的几个版本也带来了一些新功能。

### Notation v1.1.0：更简单的插件管理

Notary Project 于 [2024 年 2 月 8 日](https://notaryproject.dev/blog/2024/announcing-notation-v1-1/)宣布 Notation v1.1.0。Notation 支持插件生命周期管理并扩展了插件生态，目前有 4 个 Notation 插件可用：

- [AWS Signer plugin for Notation](https://docs.aws.amazon.com/signer/latest/developerguide/Welcome.html)
- [Azure Key Vault for Notation](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-tutorial-sign-build-push)
- [Venafi CodeSign Protect Signing Plugin for Notation](https://github.com/Venafi/notation-venafi-csp)
- [HashiCorp Vault plugin（实验性）](https://github.com/notaryproject/notation-hashicorp-vault)

你可以跟着这个[交互式教程](https://killercoda.com/notaryproject/scenario/notation)在在线云 playground 里试用 Notation CLI v1.1.0，或者在自己机器上按[快速开始](https://notaryproject.dev/docs/quickstart/)操作。

下图是签名与验证在整条交付链路上的位置：

{{< figure src="/images/posts/cncf/769-join-notary-project-at-kubecon-cloudnativecon-europe-2024/01-sign-verify-chain.svg"
    caption="Notary Project 的签名与验证链路：签名随 artifact 一起存进 OCI 仓库，验签发生在 artifact 被准入到 Kubernetes 之前，因此信任是被部署链路真正检查的。" >}}

插件化的密钥管理让签名私钥不必离开企业既有的密钥基础设施：

{{< figure src="/images/posts/cncf/769-join-notary-project-at-kubecon-cloudnativecon-europe-2024/02-key-plugins.svg"
    caption="notation 通过插件调用外部 KMS/HSM：私钥留在 AWS Signer、Azure Key Vault 等既有系统里，notation 只负责发起签名请求，这解释了为什么 v1.1.0 的插件生命周期管理是关键一步。" >}}

### 与 CI/CD 集成

Notation 已经与若干主流 CI/CD 系统集成，包括 GitHub Actions 和 Azure DevOps。这些集成帮助用户在流水线中安装 Notation，并把签名与验证工作流自动化。

### 签名与验证任意文件

另一个激动人心的进展是任意 blob 签名，它将在下一个版本中提供。这把签名对象从 OCI artifact 扩展到任意文件。一个典型场景是：开源项目维护者可以为自己在 GitHub 上发布的 release 资产签名。

### 支持带时间戳的签名

Notation 还将在下一个版本中支持[时间戳](https://www.rfc-editor.org/rfc/rfc3161)，让用户能够信任那些在证书过期之前签出的镜像。支持时间戳（RFC 3161）把签名的信任期延长到证书有效期之外，因此签名者不必在证书到期前定期重新签名镜像。

### 在气隙环境中签名与验证 artifact

此外，Notation 支持在本地文件系统上签名与验证 artifact。用户可以在把镜像推送到远端仓库之前，先在本地磁盘上签名。这让用户能够在气隙（air-gapped）环境中完成 artifact 的签名与验证，从而有助于改善安全态势。

### 与准入控制器集成以支持 Kubernetes 场景

为了让用户能够验证并保障 Kubernetes 上的镜像部署，Notary Project 的维护者与 [Ratify](https://github.com/deislabs/ratify) 和 [Kyverno](https://kyverno.io/) 团队合作，提供了在使用 Notation 签名的镜像部署到 Kubernetes 之前进行验证的方案。用户有两种不同的选择来为自己的环境搭建完整的端到端镜像完整性工作流。更多细节参见：

- [Sign and verify an image with Notation, Ratify, and OPA Gatekeeper](https://ratify.dev/blog/sign-and-verify-image-with-notation-ratify)
- [Verify CNCF Notary Project signatures with Kyverno](https://kyverno.io/docs/writing-policies/verify-images/notary/)

> 💡 **译注**：这里把「签名」和「验证」分成两个独立问题，是理解整篇的关键。签名发生在构建侧，成本低、频率低；验证发生在部署侧，每个集群、每次发布都要跑，所以必须能塞进准入控制器这种同步、低延迟的路径里。这也是为什么项目要同时做 Ratify（独立的验证器）和 Kyverno（策略引擎内的验签）两条路——不同组织的准入链路形态不同，只有一条路就等于排除了另一半用户。反过来，时间戳支持之所以重要，也是因为它把「验证」从「证书必须还没过期」这个脆弱前提里解放出来：镜像可能在生产里放三年，签名用的证书不可能一直有效。

### 在 KubeCon 与我们交流

想了解更多 Notary Project 的相关公告与现场演示，欢迎参加 [Notary Project 维护者专场（2024 年 3 月 20 日 14:30–15:05 CET）](https://kccnceu2024.sched.com/event/1Yhfr/enabling-the-software-supply-chain-ecosystem-with-notary-project-toddy-mladenov-microsoft-ivan-wallis-venafi-shuting-zhao-nirmata)，也欢迎到项目展位找我们。我们准备了一堆 Notary Project 周边！祝你的 KubeCon 之旅愉快！

---

## 总结

- **信任要落在部署链路上才算数**。签名只是原料，真正拦住未签名镜像的是准入控制器里的验证；Ratify 和 Kyverno 两条路径覆盖了两种不同的准入架构。
- **插件体系决定了能不能进企业**。私钥不允许搬出 KMS/HSM，所以「notation 通过插件调用既有密钥系统」不是锦上添花，而是能否被采纳的前提。
- **时间戳解决的是长期性问题**。镜像的生命周期远长于签名证书，RFC 3161 时间戳让「签的时候证书有效」这个事实在证书过期后依然可证。
- **气隙支持扩大了适用面**。能先落盘签名再推送，意味着受监管、隔离网络环境也能纳入同一套工作流。
- **下一步的两个扩展方向是对象与场景**：任意 blob 签名把范围从 OCI artifact 扩到 release 资产，CI/CD 与准入集成把场景从手工操作扩到自动化流水线。
