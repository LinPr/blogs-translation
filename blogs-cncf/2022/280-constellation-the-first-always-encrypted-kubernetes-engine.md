# Constellation：首个始终加密的 Kubernetes 引擎

> 原文标题：Constellation – The first always-encrypted Kubernetes engine
> 原文链接：https://www.cncf.io/blog/2022/11/30/constellation-the-first-always-encrypted-kubernetes-engine/
> 发布日期：2022-11-30
> 原文作者：Edgeless Systems

---

## 核心要点

- Constellation 是 2022 年 9 月开源的 Kubernetes 发行版，把**整个节点**（含 control plane）放进基于 AMD SEV 的 Confidential VM，内存运行时保持加密，因此连云厂商的特权运维也读不到集群里的数据。
- 信任链靠「先验证、后入群」的传递式 attestation：CLI 直接验证第一个节点，其余节点由集群内已有节点验证；节点镜像与 CLI 的签名发布在 Sigstore 的公共透明日志，任何人都能对照。
- 节点验证通过后才会拿到密钥，用于 Cilium 提供的节点间加密通信，以及写入云存储前的加密；需要更强密钥控制时可经 KMIP 接外部 KMS。
- 三层加密叠加——CVM 内存加密、网络加密、存储加密——让数据在静止、传输、使用三种形态下都是密文。
- 集群内部它就是一套 CNCF 认证的标准 Kubernetes，用法与普通 K8s 无异；当前支持 Azure 与 GCP 的 CVM，Intel 与 Arm 的同类特性待可用后跟进。

## 导读

这篇文章回答一个问题：如果把「不信任云厂商」当作前提，Kubernetes 还能不能用？Constellation 的答案是能——把节点整机塞进 Confidential VM，再用 attestation 把「谁能进集群」变成可验证的问题。作者是项目方 Edgeless Systems，文章偏架构说明而非评测，重点在三个地方：CVM 如何覆盖 control plane、节点验证的传递性、以及网络与存储密钥从哪来。读完能判断这套机制的安全边界在哪，以及它适合什么场景。

---

[Constellation](https://github.com/edgelesssys/constellation) 是首个始终加密的 Kubernetes，9 月以开源形式发布。它是一套 K8s 发行版，和 SUSE Rancher、RedHat OpenShift 属于同一类东西。

Constellation 的特殊之处在于它借助 confidential computing 技术，把整个集群和全部工作负载与云基础设施隔离开。从内部看，它是一套功能完整、[通过 CNCF 认证](https://www.cncf.io/certification/software-conformance/?utm_campaign=No%20campaign&utm_source=hs_email&utm_medium=email&_hsenc=p2ANqtz-8ysig_c9ggHsHH08pOjoxZRevgSkS0nCCqjEB7839CAbVngqw_hPFQAXcPUeWf0GsvpVOH)的 K8s 引擎；从外部看，它是 100% 保密的。

设计 Constellation 时我们有两个目标：

1. 提供尽可能强的安全性，基本上允许人们在**可能已被攻陷**的基础设施上安全地运行 K8s 集群。即便是云厂商拥有特权的员工，也不应该能访问集群内的数据。
2. 从使用体验看，它应该像普通 K8s 一样工作。

> 💡 **译注**：为什么「始终加密」必须落在 CPU 层面？磁盘加密和 TLS 只解决了静止与传输两种状态，数据一旦进入内存就是明文，而云上的 host、hypervisor 恰好都在信任边界之内——DBA 的一条 `gdb`、运维的一次内存转储都能拿到明文。Confidential VM 把 host 移出信任边界（内存由 CPU 加密，host 只看到密文页），但随之而来一个新问题：既然读不到内存，你怎么知道对方给你的确实是你签过名的那份镜像？这正是 attestation 存在的原因——CPU 在启动时计算镜像的度量值并签名上报，让「我跑的是什么」变成可远程验证的事实。没有 attestation，CVM 只解决了「看不见」，解决不了「换了个假的」。

## 它如何工作

关键原料是基于 AMD SEV 的 Confidential VM（CVM），Azure 与 GCP 都已提供该能力（Azure 见[这里](https://learn.microsoft.com/en-us/azure/confidential-computing/confidential-vm-overview)，GCP 见[这里](https://cloud.google.com/compute/confidential-vm/docs/about-cvm)）。CVM 保护工作负载免受已失陷的 host 和恶意管理员的侵害：内存运行时保持加密、强隔离，并具备高级的远程 attestation 能力。Intel 与 Arm 也已宣布服务器 CPU 上的同类特性，等它们可用后我们计划跟进支持。

我们没有去逐个保护工作负载，而是把整个 K8s 节点放进 CVM，这样跑在这些 VM 里的任何工作负载都会自动获得运行时加密——control plane 节点同样如此。由此，集群控制面、状态以及工作负载配置的机密性与完整性都得到了保护。

## 架构与特性

Constellation 由三个主要组件构成：一个 CLI、一个定制的节点镜像，以及一组服务。

CLI 让搭建 Constellation 集群变得简单。CLI 会用 Constellation 的节点镜像自动创建基于 CVM 的节点。节点镜像基于 systemd 的 [mkosi](https://github.com/systemd/mkosi) 构建，用于生成定制 OS 镜像，并针对 CVM 远程 attestation 与容器化工作负载做了优化。

在内部，CLI 用 terraform 完成基础设施的创建，我们正在开发一个 terraform provider，以便在与 IaC 和 GitOps 流水线集成时完全取代 CLI。

下图是这套结构的信任边界：

{{< figure src="/images/posts/cncf/280-constellation-the-first-always-encrypted-kubernetes-engine/01-trust-boundary.svg"
    caption="Constellation 的信任边界：整个节点（含 control plane）运行在 CVM 内，镜像签名发布到公共透明日志，节点通过 attestation 后才获得网络与存储加密所需的密钥。" >}}

### 集群 attestation / 验证

集群里的第一个节点由 CLI 直接验证。此后，其余所有节点都由集群中已有的节点来验证。于是传递下去，用户就能知道：只有运行「可信」镜像的「可信」节点才在集群里。

怎么知道什么样的节点镜像是「可信」的？很简单。我们为所有节点镜像（以及 CLI）签名，并把对应的签名发布到 [Sigstore 的公共透明日志](https://docs.sigstore.dev/rekor/public-instance)。

### 网络与云存储加密

节点通过验证之后，会收到密钥，用于与其他节点安全地通信，以及对写入云存储的数据加密。这些密钥全部由 Constellation 管理。为了获得最大程度的密钥控制权，Constellation 可以通过 KMIP 使用外部 KMS。网络加密方面，Constellation 依赖 Cilium。

CVM 运行时加密、网络加密、存储加密三者叠加，确保所有数据始终处于加密状态。

关于更完整的功能列表与基准对比，请查看 [README](https://github.com/edgelesssys/constellation)。

> 💡 **译注**：为什么密钥是「验证通过之后才发」？这是整条信任链的收口。attestation 证明的是「这个节点跑的镜像可信」，而密钥决定了节点此后能读到什么。如果密钥在验证之前就下发，攻击者只要启动一个度量值对不上的节点，就能先拿到网络与存储密钥、再慢慢伪造身份，attestation 就退化成了一条日志。把密钥发放绑在验证结果上，等于用密钥的可用性来强制这条链路不可绕过。同理，Cilium 在这里承担的不只是网络策略，它让节点间流量本身成为密文，避免数据在「已经加密的内存」和「已经加密的磁盘」之间出现一段明文。

## 它适合什么场景

始终加密、强隔离的 K8s 集群有不少有意思的用法，这里举几个：

- 提升集群安全性，防止数据泄露
- 增强 SaaS 产品的竞争力——向客户提供可证明的保证：他们的数据可以在哪里被访问、能被谁访问
- 满足合规要求（GDPR、HIPAA）
- 把敏感工作负载从本地迁移到云上

## 结语

各家公司正在激进地转向「cloud first」乃至「cloud only」的应用部署策略。与此同时，监管机构与立法者对组织保护其所管理数据的要求也在不断提高。Constellation 是首个始终加密的 Kubernetes 发行版。它为你提供了最简单、最安全的方式，保护数据在所有形态下的安全：静止时、传输中、使用中；无论威胁来自基础设施的运营方、恶意软件，还是跑在同一套基础设施上的其他客户。加入我们，一起去创造一个企业与个人无论数据在哪里、在哪个应用里都能保有控制权的未来。[免费试用](https://docs.edgeless.systems/constellation/category/getting-started) Constellation。它是开源的，代码在 [GitHub](https://github.com/edgelesssys/constellation) 上，欢迎给我们点个 star，或者到 [Discord](https://discord.com/invite/rH8QTH56JN) 找我们聊聊。

## 总结

- **威胁模型换了**：Constellation 不假设基础设施可信，而是假设 host 可能失陷。安全边界从「云厂商的运维流程」收缩到「CPU 的加密与 attestation」，这也是它能对外声称「连特权管理员都读不到」的原因。
- **保护粒度是节点而非 Pod**：把整机放进 CVM，control plane、etcd、kubelet 配置一并受到保护。好处是任何工作负载自动继承，不需要改应用；代价是必须使用支持 SEV 的机型，且目前只有 Azure 与 GCP 可选。
- **可信的定义是可公开核对的**：节点镜像与 CLI 的签名进了 Sigstore 的公共透明日志，任何人都能验证「这一版镜像到底是谁签的」，而不是只能相信厂商的声明。
- **三层加密缺一不可**：内存、网络、存储任一环留明文，前面所有的隔离都会被打回原形；密钥在 attestation 之后才发放，是保证这条链路不能被绕过的手法。
- **容易被忽略的边界**：它保护的是集群**内部**的数据机密性与完整性，不改变 Kubernetes 自身的 RBAC、网络策略语义，也不替代应用层的鉴权——把它当成「基础设施层的兜底」，而不是「安全问题的全部答案」。
