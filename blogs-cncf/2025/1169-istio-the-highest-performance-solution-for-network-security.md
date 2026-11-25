# Istio：网络安全的最高性能方案

> 原文标题：Istio: The Highest-Performance Solution for Network Security
> 原文链接：https://www.cncf.io/blog/2025/03/27/istio-the-highest-performance-solution-for-network-security/
> 发布日期：2025-03-27
> 原文作者：John Howard（Solo.io）

---

## 核心要点

- 用 `iperf` 在 16 核 x86 + Linux 6.13 上测单连接 TCP 吞吐，Istio 1.26 的 ambient 模式在同类方案中领先，且领先幅度随版本持续扩大。
- ztunnel（专门构建的数据面）在过去 4 个版本里性能提升 75%，靠的是迁移 rustls、换用 AWS-LC、减少数据拷贝、动态调 buffer 等季度级累积优化。
- 结论反直觉：用户态实现（Istio、Linkerd）显著快于内核态实现（Cilium、Calico、Kindnet），打破了「eBPF/内核层做网络最快」的直觉。
- 差距主要来自迭代速度而非架构优劣：内核改动要多年才能落到真实环境，用户态实现可以按季度发布持续微优化。
- 两个具体的性能来源：Istio 用 AES-GCM（现代 CPU 有硬件加速），而 WireGuard/Linkerd 用 ChaCha20-Poly1305；TLS 按最大 16KB 的 record 处理，而 WireGuard/IPsec 按单包（受 MTU 限制，通常 1500 字节）处理。
- 测试只覆盖 L4 加解密吞吐，不涉及 HTTP 七层能力；HTTP 相关的对比在 Istio 此前的文章里单独做过。

## 导读

这篇文章回答一个具体问题：在 Kubernetes 里做全链路加密，性能代价能不能更低。作者用 `iperf` 做单连接 TCP 吞吐基准，把 Istio ambient、Linkerd、Cilium（WireGuard 与 IPsec 两种模式）、Calico、Kindnet 放在同一套基准下横向对比，结论是 Istio 的 ambient 模式吞吐最高，并且随着 ztunnel 每个季度迭代，领先幅度还在扩大。文章接着解释了一个反直觉现象——用户态数据面为何能跑赢内核态 eBPF 实现——并列出 ztunnel 近四个版本的关键优化。如果你正在为「要不要为加密牺牲吞吐」纠结，这篇给出了一个可复现的测量方法，以及一组明确的取舍理由。

---

*ambient 模式提供的加密吞吐高于 Kubernetes 生态里的任何其他项目。*

传输加密在今天几乎是所有 Kubernetes 环境的基线要求，也是零信任安全姿态的基础。

然而安全从来不是免费的：它往往意味着在复杂度、用户体验与性能之间做取舍。

大多数云原生用户知道 Istio 是一个 service mesh，提供高级的 HTTP 能力；但它同样可以承担基础网络安全层的角色。当我们着手构建 [Istio 的 ambient 模式](https://istio.io/latest/docs/overview/dataplane-modes/#ambient-mode)时，这两层被显式地拆开了。我们的主要目标之一，就是在不打折扣的前提下提供安全能力（以及[一长串其他特性](https://istio.io/latest/docs/concepts/)）。

借助 ambient 模式，**Istio 现在是 Kubernetes 中实现零信任安全网络带宽最高的方式**。

在深入讲「怎么做」和「为什么」之前，先看结果。

## 实测

为了测性能，我们使用标准网络基准工具 [iperf](https://iperf.fr/)，测量 TCP 流量穿过各种主流 Kubernetes 网络安全方案时的带宽。

结果本身已经说明问题：Istio 明显领先，是性能最高的网络安全方案。更值得注意的是，这个差距随着每个 Istio 版本发布还在继续拉大：

Istio 的性能来自 [ztunnel](https://github.com/istio/ztunnel)，这是一个专门构建的数据面，轻量、快速且安全。在过去 4 个版本中，ztunnel 的性能提升了 75%！

### 测试细节

被测实现：

- Istio：1.26 版本（预发布），默认配置
- [Linkerd](https://linkerd.io/)：edge-25.2.2 版本，默认配置
- [Cilium](https://cilium.io/)：v1.16.6，`kubeProxyReplacement=true`
  - WireGuard 模式使用 `encryption.type=wireguard`
  - IPsec 模式使用 `encryption.type=ipsec`，算法为 GCM-128-AES
  - 此外，两种模式都按 [Cilium 调优指南](https://docs.cilium.io/en/stable/operations/performance/tuning/)里的全部建议试过一遍（包括 netkit、native routing 模式、BIGTCP（仅 WireGuard 可用；IPsec 不兼容）、BPF masquerade、BBR bandwidth manager）。但应用这些设置与否结果相同，因此只报告一组数据。
- [Calico](https://www.tigera.io/project-calico/)：v3.29.2，`calicoNetwork.linuxDataplane=BPF`、`wireguardEnabled=true`
- [Kindnet](https://kindnet.es/)：v1.8.5，`–ipsec-overlay=true`

有些实现只对跨节点流量加密，因此被排除在同节点测试之外。

测试使用单条 iperf 连接（`iperf3 -c iperf-server`），取连续 3 次运行的平均值。测试机为 16 核 x86，运行 Linux 6.13。出于各种原因，处理单条连接时没有任何实现会用到超过 1–2 个核，所以核数不是瓶颈。

注意：这些实现中不少支持 HTTP 控制能力。本测试没有在任何实现上启用该功能。[此前的文章](https://istio.io/latest/blog/2024/ambient-vs-cilium/)已经专门讨论过 Istio 在这方面的表现。

## 跑赢内核

网络性能领域有一个很常见的认知：把一切都做进内核里——无论是内核原生能力还是 eBPF 扩展——才是达到高性能的最优路径。但这些结果呈现出相反的效应：用户态实现（Linkerd 与 Istio）大幅优于内核态实现。这是为什么？

一个重要因素是创新速度。性能不是静态的，微优化、创新以及对硬件进步的适配在持续演进。内核要服务大量用例，因此必须谨慎演进；即使做了改进，也可能要很多年才能渗透到真实环境中。

相比之下，用户态实现可以快速变化、针对自己的特定用例做适配，并且在任何内核版本上都能跑。ztunnel 就是这个效应的绝佳例子，每个季度发布都带来可观的性能提升。其中影响最大的几项改动：

- 迁移到 rustls——一个专注安全性的高性能 TLS 库（[#820](https://github.com/istio/ztunnel/pull/820)）。
- 减少出站流量的数据拷贝（[#1012](https://github.com/istio/ztunnel/pull/1012)）。
- 动态调整活跃连接的 buffer 大小（[#1024](https://github.com/istio/ztunnel/pull/1024)）。
- 优化内存拷贝（[#1169](https://github.com/istio/ztunnel/pull/1169)）。
- 把密码学库换成 AWS-LC——一个针对现代硬件优化的高性能密码学库（[#1466](https://github.com/istio/ztunnel/pull/1466)）。

另外还有几个因素：

- WireGuard 与 Linkerd 使用 ChaCha20-Poly1305 加密算法，Istio 使用 AES-GCM。后者在现代硬件上高度优化。
- WireGuard 与 IPsec 作用于单个数据包（受网络 MTU 限制，通常最大 1500 字节），而 TLS 作用于最大 16KB 的 record。

两条路径的差别可以这样理解：加密发生在协议栈的哪一层，决定了一次加密调用能覆盖多少字节。

{{< figure src="/images/posts/cncf/1169-istio-the-highest-performance-solution-for-network-security/01-encrypt-path.svg"
    caption="差异不在算法强度而在批处理粒度：内核态方案逐包加解密，一包一次调用；ztunnel 在用户态把数据攒成最大 16KB 的 TLS record，同样字节数下调用次数少一个量级。" >}}

## 今天就试 ambient 模式

如果你想在不牺牲复杂度与性能的前提下提升集群安全性，现在正是试用 Istio ambient 模式的最佳时机！

跟着[入门指南](https://istio.io/latest/docs/ambient/getting-started/)走一遍，你会看到安装与启用有多简单。

有问题可以在 [Istio Slack](https://slack.istio.io/) 的 `#ambient` 频道与开发者交流，或使用 [GitHub 上的讨论区](https://github.com/istio/istio/discussions)。

> 💡 **译注**：这篇文章最有价值的部分不是「Istio 更快」，而是它给出的解释框架——为什么用户态能跑赢内核态。理解这一点对选型很关键：内核态方案（Cilium 的 eBPF 数据面、WireGuard、IPsec）的优势在于协议栈位置低、没有上下文切换，但它们被「必须向后兼容所有用例」和「内核发布周期以年计」两件事锁死；用户态方案则可以把「加密记录大小 16KB vs 单包 1500 字节」这类结构性优势直接兑现成吞吐。所以这个对比结论有适用边界：它测的是 L4 加解密吞吐，一旦叠加七层策略、重试、熔断这些需要解析 HTTP 的能力，两者的位置就会变化——原文也明确说了没有测 HTTP 功能。

## 总结

- **测量方法可复现**：单条 `iperf3` 连接、连续 3 次取均值、16 核 x86、Linux 6.13，被测版本与参数全部列出，这是这个结论可信的前提。
- **领先来自迭代节奏，不是一次性设计**：ztunnel 四个版本提升 75%，靠的是 rustls、AWS-LC、减少拷贝、动态 buffer 这些季度级的累积优化。
- **「内核态更快」是错觉**：在单连接 TCP 加密吞吐这一维度上，用户态实现反而领先，原因是内核的兼容性负担拖慢了优化落地。
- **结构性优势有两处**：AES-GCM 在现代 CPU 上有硬件加速，TLS 的 16KB record 比按包处理的 WireGuard/IPsec 有更高的批处理效率。
- **结论有边界**：只覆盖跨节点与同节点的 L4 加密吞吐，不覆盖 HTTP 七层策略能力；选型时要把这两块分开评估。
- **实测替代口碑**：Cilium 即使套上调优指南的全套建议，结果也没变化，说明这类对比必须自己跑，不能照抄别人的结论。
