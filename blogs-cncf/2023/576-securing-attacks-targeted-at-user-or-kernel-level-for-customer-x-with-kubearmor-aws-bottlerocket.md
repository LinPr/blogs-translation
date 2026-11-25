# 用 KubeArmor 与 AWS Bottlerocket，为 Customer X 挡住用户态与内核级的攻击

> 原文标题：Securing attacks targeted at user or kernel level for customer X with KubeArmor & AWS Bottlerocket
> 原文链接：https://www.cncf.io/blog/2023/10/26/securing-attacks-targeted-at-user-or-kernel-level-for-customer-x-with-kubearmor-aws-bottlerocket/
> 发布日期：2023-10-26
> 原文作者：AccuKnox

---

## 核心要点

- Kubernetes 部署量年增速超过 55%，防护不能止步于容器边界，必须同时覆盖宿主内核与 Pod 内进程。
- AWS Bottlerocket 通过只读根文件系统 + 启动时 dm-verity 校验、默认无 SSH、SELinux 与 kernel integrity 特性，把节点上的可写面收到极小。
- KubeArmor 是 CNCF Sandbox 项目，用 eBPF 观测应用行为、用 LSM（含 BPF-LSM）在内核层以内联方式阻断，而非事后告警。
- 二者互补且策略粒度不同：Bottlerocket 管「节点上能装什么、能改什么」，KubeArmor 管「容器里能做什么」，甚至能只约束同一 Pod 中的某一个容器。
- 演示验证了三条边界：禁止读取 service account token、禁止执行 `apt` / `apt-get`、只放行 Apache 与 Ping 使用 UDP/TCP/RAW。

## 导读

这是一篇由 AccuKnox 撰写的会员投稿，回答的是「Kubernetes 集群已经按最佳实践加固过，为什么还会被打穿、补丁应该打在哪一层」。文章的做法是把运行时防护拆成两层：节点层交给容器专用 Linux 发行版 AWS Bottlerocket，Pod 层交给运行时安全引擎 KubeArmor，然后用一个真实客户的 PR 审查流程说明两层各自拦住了什么。读者能拿到的东西很具体——一套可复用的分层模型、三类可以直接照抄的策略场景，以及一个关于「策略为什么要按容器而不是按 Pod 生效」的判断依据。

---

## 引言

在网络安全领域，保证虚拟化或云基础设施的安全是第一要务。其中一个关键环节，是保护那些承载「皇冠资产」、又时刻在变的应用。在现代基础设施中，Kubernetes 部署正以超过 55% 的年增速普及（[参考](https://www.dynatrace.com/news/blog/kubernetes-in-the-wild-2023/#:~:text=Starting%20from%20a%20low%20baseline,growth%20rate%20of%20%2B55%25.)）。因此，保护 Kubernetes 部署（应用）、并更进一步保护其下的宿主系统，就变得至关重要。这篇技术博客探讨的是：把 AWS Bottlerocket 与 KubeArmor（一个运行时安全引擎）组合使用，用户能获得哪些额外的安全性。两者都是强力的工具，协同工作时可以为 Kubernetes 环境提供端到端的运行时防护。AWS Bottlerocket 最初由 Amazon Web Services（AWS）开发、目前仍由其维护，针对 Amazon Elastic Kubernetes Service（EKS）做了很好的优化，但也可以配合 Kubernetes 等其他容器编排平台使用。

## 什么是 AWS Bottlerocket？

AWS Bottlerocket 是一个面向安全的 Linux 发行版，专为在云环境中安全运行容器化工作负载而裁剪。它的设计初衷，是提供一个以安全为核心的开源 Linux 操作系统，专门用于在各种云环境中运行任意类型的容器化工作负载。AWS Bottlerocket 不允许在宿主系统上安装任何包管理工具或运维二进制，用户只能通过「control pod」或管理端口来使用这些工具，从而对所辖的操作系统基础设施保持严格控制。

## AWS Bottlerocket 的意义何在？

**增强的安全性**：Bottlerocket 之所以重要，首要原因之一是它对安全的高度强调。它是为运行容器而专门构建的安全、最小化环境。通过缩小攻击面、移除不必要的组件，Bottlerocket 帮助缓解潜在漏洞，并提升容器化工作负载的整体安全态势。

- 拥有**只读文件系统**，并在启动时通过 dm-verity 校验
- **没有 SSH** 服务，默认启用 **control container**；可以启用 AWS SSM agent 来运行 shell 会话
- **admin container** 默认关闭
- 配置了 **Security-Enhanced Linux**（SELinux）策略做隔离

Bottlerocket 可用于——

- Amazon EKS
- Amazon ECS
- VMware，或
- 裸金属

**用 The Update Framework（TUF）做安全更新**

AWS Bottlerocket 安全性的另一个关键方面，是对操作系统镜像与根文件系统实施安全更新。这一点通过 The Update Framework（TUF）实现——TUF 是 CNCF 毕业项目，专为安全的系统更新而设计。借助 TUF，可以确保更新是防篡改的、且来自可信来源。

**用内核完整性特性锁定系统**

为防止未授权访问与篡改，AWS Bottlerocket 使用了名为「integrity」的内核特性，禁止进程写内核内存、或加载/卸载内核模块。此外，该发行版还使用「dm-verity」（device mapper verity）——一个通过密码学摘要为根文件系统提供完整性校验的内核模块特性。任何试图写入根文件系统中敏感路径的操作都会被拒绝并上报。

> 💡 **译注**：为什么「只读根文件系统 + dm-verity」在节点安全里权重这么高？因为容器逃逸类攻击的最终目标，几乎都是在宿主上持久化：写一个 systemd unit、改一份 `/etc/ld.so.preload`、或者往 `/usr/bin` 里塞一个被替换过的二进制。如果根文件系统在运行期就不可写、而且每个块都能用哈希链验证来源，这类持久化手段就从「一次写入」变成「必须重刷镜像」。它挡不住提权本身，但能让提权成果无法落地。

## 什么是 KubeArmor？

KubeArmor 是一个运行时安全引擎，目前是 CNCF Sandbox 项目。它的目标是落地零信任安全：自动发现应用行为，并基于观测到的应用行为自动生成细粒度策略。这些策略通常以护栏（guardrails）的形式，借助 Linux Security Modules（LSM）强制执行，阻止任何未知的二进制执行或应用行为。

## 发挥 KubeArmor 的不对称优势

KubeArmor 的内核在于：通过 eBPF 支持对应用行为的可观测性，并在内核层强制执行细粒度策略，以主动、内联的方式缓解零日攻击。

零信任安全要求「永不信任、始终验证」与「假定已被入侵」，因此现代工作负载必须具备多层防御。以下是 KubeArmor 帮助客户走向零信任的路径：

- 应用层安全
  - 对皇冠资产的最小权限访问
  - 用于应用加固的细粒度控制
  - 应用隔离与爆炸半径收敛
- 传输层安全
  - 使用安全端点
  - 确保 TLS 与证书配置安全
- 网络安全
  - 通过入/出向控制实现微隔离
  - 基于进程的网络访问白名单
- 系统安全
  - 进程白名单
  - 文件完整性、卷挂载访问白名单
  - 内核安全敏感访问原语的白名单

## 问题陈述

在一个「已经加固过」的集群与代码仓库中，仍然检测到了远程代码执行（RCE）以及其他攻击向量。Customer X 帮助其用户识别某个 PR（pull request）会给主仓库带来哪些增量改动，并标出 GitHub action 中的安全隐患。

在 PR 等任意触发条件下，Customer X 的 Atlas 模块（如下图所示）会拉起一个包含 2 个容器的 Pod：

- `init-dependencies` 容器

`init-dependencies` 容器的功能是**把目标用户的仓库及其关联依赖克隆到本地**，然后退出。这些仓库与依赖会被下载到一个**卷挂载点**中。

- `analyzer` 容器

该卷挂载点的位置随后由 `analyzer` 容器读取分析。

{{< figure src="/images/posts/cncf/576-securing-attacks-targeted-at-user-or-kernel-level-for-customer-x-with-kubearmor-aws-bottlerocket/02-atlas-pod.svg"
    caption="Atlas 检测 Pod 的结构：init-dependencies 把待审查的仓库与依赖落到共享卷后退出，analyzer 再读取该卷；风险发生在下载阶段，此时 postscript 可能已经被执行。" >}}

**关注点：**

依赖下载完成后，存在这样的情况：其中可能有会被调用的「postscript」，攻击者可以利用它发起潜在的（RCE）攻击。

他们为缓解此类攻击提出的需求表述得很清楚、也经过思考，具体如下——

- 如何阻止未知二进制与反弹 shell 被执行
- 如何把访问仓库与依赖目录的权限，只白名单放行给 `init-dependencies` 容器中的特定二进制
- 如何在同一个 Pod 里，把这些细粒度控制只施加到 `init-dependencies` 容器上，而不影响 `analyzer` 容器

## 解决方案

- 如何阻止未知二进制与反弹 shell 被执行
- **KubeArmor 可以阻止 `*.binaries` 被执行**
- 如何把访问仓库与依赖目录的权限，只白名单放行给 `init-dependencies` 容器中的特定二进制
- **KubeArmor 可以只把特定二进制列入可访问特定目录的白名单**
- 如何在同一个 Pod 里，把这些细粒度控制只施加到 `init-dependencies` 容器上，而不影响 `analyzer` 容器
- **KubeArmor 还能以单容器为粒度施加这些细粒度控制 [参考——[基于容器的策略](https://github.com/kubearmor/KubeArmor/wiki/v0.7-Release-Blog#container-based-policy-support)]。**

> 💡 **译注**：为什么「按容器生效」这一点值得单列一条需求？因为同一个 Pod 里的多个容器共享网络命名空间和卷，很多安全机制（例如网络策略、Pod 级 PSA、卷权限）天然只能落在 Pod 粒度上——结果就是「为了防住下载阶段的 RCE，不得不连分析容器一起锁死」。KubeArmor 把策略挂到容器的 cgroup/命名空间上下文上，才让「只锁一个容器」成为可表达的策略。

AWS Bottlerocket 保护宿主与工作节点，KubeArmor 则介入保护 Kubernetes 的 Pod 及其应用。许多由厂商或用户安装的应用缺乏足够的安全认知，因而存在漏洞。KubeArmor 通过只允许特定进程执行、访问特定敏感文件路径、使用特定网络原语，来最小化这类 Pod 的攻击面。

### 保护 Kubernetes Secret 与 service account token

KubeArmor 通过严格控制对 service account token 和 secret 这些关键资源的访问来保护它们。安全策略可以把访问限制到特定的一组进程，确保只有授权实体才能接触敏感数据。

### 施加最小权限策略

KubeArmor 支持最小权限策略的实施，遵循零信任安全的原则：对预先确定的二进制与操作显式放行，同时拒绝其他一切活动，从而最小化潜在漏洞。

### 借助 eBPF 增强可见性与可观测性

KubeArmor 利用 eBPF（extended Berkeley Packet Filter）增强可观测性与可见性。eBPF 是一种强大的技术，能提供实时的遥测与告警，取代 kernel audit 这类较老的机制。这样可以在不牺牲系统性能的前提下实现全面监控。

## 演示：把 AWS Bottlerocket 与 KubeArmor 组合起来

为了演示 AWS Bottlerocket 与 KubeArmor 之间的协同效应，我们给出一个在 Bottlerocket 节点的 EKS 集群上进行的动手演示。

**场景 1：阻断对 Kubernetes service account token 的访问**

在这个场景中，我们用 KubeArmor 实施一条拒绝访问 Kubernetes service account token 的策略。该 token 挂载在一个预定义的卷挂载点上，是与 Kubernetes API server 交互的关键。这条策略有效地阻断了任何对该关键 token 的未授权访问。

**场景 2：拒绝执行特定进程**

我们用 KubeArmor 阻止 `apt` 和 `apt-get` 这类进程在 Pod 内执行。这些包管理工具并非必需，而且会扩大攻击面，不适合生产环境。策略限制它们的执行，从而最小化潜在风险。

**场景 3：只放行特定的网络原语**

在最后一个场景中，我们展示 KubeArmor 如何只允许特定进程（例如 Apache 与 Ping）使用特定网络原语（UDP、TCP 与 RAW）。这样既实现了对网络操作的细粒度控制，又拒绝其他协议，从而提升安全性。

{{< figure src="/images/posts/cncf/576-securing-attacks-targeted-at-user-or-kernel-level-for-customer-x-with-kubearmor-aws-bottlerocket/01-defense-layers.svg"
    caption="双层防护的分工：Bottlerocket 在宿主层收敛可写面与模块加载，KubeArmor 在容器层用 LSM 拦截进程执行、文件访问与网络原语。" >}}

## 结论

通过组合 AWS Bottlerocket 与 KubeArmor，Kubernetes 部署可以获得健壮的运行时防护。Bottlerocket 为宿主与工作节点提供安全基座，KubeArmor 为 Pod 与应用提供细粒度控制，二者共同提升了云上生态的整体安全。这两款工具的强力特性彼此互补，在 Kubernetes 环境中构成了一道难以突破的防线。KubeArmor 通过 BPF-LSM 从容器内部保护 Bottlerocket 容器——限制进程、文件等维度的系统行为，从而提升安全性。举例来说，挂载在 Pod 内的 k8s 安全访问 token 默认对所有容器可读，而 KubeArmor 可以把它限制为只对特定进程可访问；同理，KubeArmor 也可以用来保护容器内的其他敏感信息，比如 k8s secret 与 x509 证书。

---

## 总结

- 分层是这类方案的核心：节点层的目标是「让攻击者无法在宿主上持久化」，容器层的目标是「让被投毒的依赖即使被执行也无法落地」——两者解决的不是同一个问题。
- Bottlerocket 的设计选择都很激进（只读根文件系统、无 SSH、无包管理器、TUF 更新），代价是排障必须走 control container / admin container 这类受控通道，运维流程要相应调整。
- KubeArmor 的价值不在「发现异常」，而在「内联阻断」：eBPF 提供观测，LSM / BPF-LSM 提供执行点，两者结合才谈得上对零日攻击的主动缓解。
- 策略粒度是选型时的分水岭。如果安全机制只能按 Pod 生效，那么像「下载依赖的容器」和「分析代码的容器」共存这种结构就没法做最小权限；按容器生效才能真正把权限压到具体进程。
- 这类组合方案有明确边界：它假设节点镜像本身可信、策略由可信方下发；如果攻击者已经拿到 kubelet 或容器运行时的权限，LSM 层的护栏同样会被绕过。
- 一句话概括：先把宿主做成不可写，再把容器做成不可乱动，剩下的才轮到检测与响应。
