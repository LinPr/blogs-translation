# 机密计算能为 Kubernetes 社区做什么？

> 原文标题：What can Confidential Computing do for the Kubernetes community?
> 原文链接：https://www.cncf.io/blog/2022/08/31/what-can-confidential-computing-do-for-the-kubernetes-community/
> 发布日期：2022-08-31

---

## 核心要点

- 机密计算的目标是缩小可信计算基（TCB）：用内存隔离（加密 + 完整性保护）加远程证明，把 TCB 从「硬件 + Hypervisor + 云厂商管理面」收窄到「CPU + 固件 + 你自己的负载」。
- 它补齐了加密的三块拼图——静态加密、传输中加密，以及此前缺失的「使用中加密」，并额外提供可验证性。
- 机密虚拟机（CVM）由 Intel TDX 与 AMD SEV 提供，在 Azure、Google Cloud 上只是「选个不同机型或打开一个开关」，编程体验与普通 VM 相同。
- Enclave（Intel SGX）更安全但更难编程：它连操作系统厂商也一起移出 TCB，可用 EGo 这类 SDK 降低开发成本。
- 用 CVM 搭建 Kubernetes 集群，云厂商既无法访问节点内存，也无法借其网络或云管理软件的恶意代码横向进入。
- 作者的结论很直接：今天就应该把机密虚拟机当作默认选项，敏感与非敏感负载都适用。

## 导读

这是作者在 Kubernetes Community Days（KCD）Berlin 2022 演讲的整理稿，回答的是「机密计算到底能解决 Kubernetes 上的哪些实际问题」。文章先把机密计算的两个新原语——机密虚拟机（CVM）与 Enclave——讲清楚，再分别落到两个具体场景：用 CVM 做 Kubernetes 节点的远程证明，以及用 Enclave 构建既安全又可验证的构建系统。最后给出一个相当激进但理由充分的判断：CVM 应当成为默认选择。读完你能拿到一张「什么场景该用哪个原语」的地图，以及一条判断供应链安全的思路。

---

*本文是作者在 Kubernetes Community Days（KCD）Berlin 2022 演讲的摘要，[幻灯片](https://t.co/2wrEFMeAN7)与录像都可以获取。*

在汽车企业安全领域用云原生技术做了 5 年的密钥与证书管理之后，我很惊讶地发现，如今已经有这么多机密计算（Confidential Computing，CC）的用例可以实现。加入 [Edgeless Systems](https://www.edgeless.systems/) 之后我才知道，过去遇到的很多问题其实都能用 CC 技术解决，只是当时并不知道有现成的方案。

这篇文章会给你一个概览，让你知道有哪些工具可以用来解决 Kubernetes 的安全与数据隐私难题。

## 什么是机密计算？

机密计算的目标是通过构建可信执行环境（Trusted Execution Environment，**TEE**）来缩小可信计算基（Trusted Compute Base，**TCB**）。实现方式是**内存隔离**（加密与完整性保护）与**远程证明**的组合，并由 CPU 及其在最新几代硬件上提供的特殊指令强制执行。这些新特性补齐了加密的三块拼图：**静态加密**、**传输中加密**，以及现在的**使用中加密**。

CC 带来了使用中加密与可验证性。

过去我们用过 HSM（Hardware Security Module）、TPM（Trusted Platform Module）或智能卡这类 TEE，但它们要么昂贵，要么硬件资源受限，要么难以编程，或者兼而有之。

**机密计算给我们提供了两个新原语：机密虚拟机（Confidential Virtual Machines，CVMs）与 Enclave。**

CVM 的编程体验与经典虚拟机一样简单，但它与云服务提供商（Cloud Service Provider，**CSP**）完全隔离，并且允许我们远程验证其状态。

Enclave 比 CVM 更安全，但编程也更难。Enclave 是无需操作系统的隔离进程，因此也能把操作系统厂商移出可信计算基。这增加了为 Enclave 开发应用的复杂度，但已经有对开发者友好的 SDK 可用，例如 [EGo](https://github.com/edgelesssys/ego)。

这些新技术该怎么用？

## 远程 Kubernetes 节点证明

[Intel TDX](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-trust-domain-extensions.html) 与 [AMD SEV](https://developer.amd.com/sev/) 都提供了创建机密虚拟机的手段。[Azure](https://azure.microsoft.com/en-us/solutions/confidential-compute/#overview) 与 [Google Cloud](https://cloud.google.com/confidential-computing) 上的相关产品把门槛降到「选一个不同的机型」或者「打开一个开关」，就能开始使用机密机器。

用了它们，我们就可以把 Hypervisor 与云服务提供商一并移出可信计算基。

下图对比了传统虚拟机与机密虚拟机的信任边界差异：

{{< figure src="/images/posts/cncf/248-what-can-confidential-computing-do-for-the-kubernetes-community/01-tcb-compare.svg"
    caption="传统云 VM 的 TCB 包含 Hypervisor 与云厂商管理面；AMD SEV-SNP 这类 CVM 把这两层移出 TCB，只剩下 CPU 与固件，并由远程证明来证实这一点。" >}}

用 CVM 搭建的 Kubernetes 集群可以防止云厂商访问我们的 K8s 节点。除此之外，它还能防护影响云厂商网络或云管理软件的任何恶意代码。

> 💡 **译注**：为什么「把 Hypervisor 移出 TCB」比听起来重要得多？在传统云 VM 里，你加密了磁盘（静态）、加密了网络（传输），但内存中的明文对 Hypervisor 与云厂商的管理面始终可见——它们本来就需要能看到才能做快照、迁移、内存去重。CVM 把内存加密密钥交给 CPU 内存控制器掌管，Hypervisor 只能看到密文，于是「云厂商运维人员被收买」或「管理面被攻破」这类威胁从「无法防御」变成「可被证明的排除」。远程证明则是配套的必需品：光有加密还不够，你得能向对方证明「我运行的确实是这份代码、而且确实在 TEE 里」，否则加密只是自说自话。

## 用 Enclave 构建安全且可验证的构建系统

[Intel SGX](https://www.intel.com/content/www/us/en/developer/tools/software-guard-extensions/overview.html) 让我们的应用可以直接向硬件请求创建一个 Enclave。数据与代码都可以加密，并且只在受保护的 Enclave 内解密。这让我们能够在一个完全隔离的环境中执行安全计算。

[供应链攻击](https://en.wikipedia.org/wiki/Supply_chain_attack)在过去几年里不断增加。最著名的一次是针对 [SolarWinds 构建系统](https://choice.npr.org/index.html?origin=https://www.npr.org/2021/04/16/985439655/a-worst-nightmare-cyberattack-the-untold-story-of-the-solarwinds-hack)的攻击，而 [NPM 包里的挖矿程序](https://blog.sonatype.com/newly-found-npm-malware-mines-cryptocurrency-on-windows-linux-macos-devices)也获得了与之相称的报道量。

Wired 2021 年的一篇文章详细描述了业界在采用安全构建系统时面临的问题：「对专有系统保持关注 […] 之所以困难，是因为安全工具必须在**不暴露商业机密或知识产权**的前提下促进透明度与验证。」

为了促进**透明度**，云原生社区已经采用了[软件物料清单（SBOM）](https://www.cisa.gov/sbom)；为了实现**验证**，[Sigstore](https://www.sigstore.dev/) 与 [SLSA](https://slsa.dev/) 这类项目正在提升制品的完整性。

但即便如此，使用 SaaS 形式的安全构建系统仍然受限于一个事实：知识产权（IP）会暴露给 SaaS 厂商以及基础设施提供商。基于 Enclave 的构建系统则可以让用户验证构建系统本身，并确信任何服务提供商都无法获取代码或数据。

> 💡 **译注**：这里说的「验证构建系统」与验证构建产物是两件事。SBOM 与 Sigstore 解决的是「产物有没有被篡改、用了哪些依赖」，但它们默认构建过程本身是可信的——而 SolarWinds 事件恰恰是构建过程被入侵。Enclave 把构建过程本身装进 TEE，用户通过远程证明确认「跑的是没被改过的构建逻辑」，于是「信任构建方」被替换成「验证构建环境」，这是把信任从组织转移到密码学证明的关键一步。

## 结论

CVM 与 Enclave 给了我们选择权：可以用更安全的环境执行计算并保护数据。今天就应该把机密虚拟机当作默认选项——对敏感负载如此，对非敏感负载同样如此。

如果想进一步了解机密计算，可以在 [LinkedIn](https://www.linkedin.com/company/edgeless-systems) 与 [Twitter](https://twitter.com/EdgelessSystems) 上关注 Edgeless Systems，并给我们的 [GitHub 开源项目](https://github.com/edgelesssys)点个 star。

---

## 总结

- **先分清两个原语再选型**：CVM 是「换一种 VM」，几乎零改造成本，保护范围覆盖整个节点；Enclave 是「换一种进程模型」，需要改造应用，但连 OS 厂商都能移出 TCB。前者适合绝大多数工作负载，后者适合构建系统、密钥管理这类高价值小体量计算。
- **机密计算的收益不只是加密**：远程证明带来的可验证性，让「信任某个组织」变成「验证某个环境」，这是它在供应链安全上的真正价值。
- **Kubernetes 侧最直接的落地方式是节点级**：用 CVM 建集群，整个节点（含 kubelet、容器运行时、业务 Pod）都在 TEE 内，不需要逐个应用改造。
- **注意代价与边界**：TEE 会带来性能开销与硬件可用性约束，且并非所有云区域、所有机型都支持；同时 Enclave 的生态（SDK、调试工具）成熟度仍不如普通容器。
- 一句话概括：机密计算把「使用中」这块长期空白补上了，而 CVM 的低门槛意味着它没有理由不作为默认选项。
