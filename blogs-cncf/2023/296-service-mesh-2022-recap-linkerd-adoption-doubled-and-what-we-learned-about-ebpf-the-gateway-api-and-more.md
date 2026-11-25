# 服务网格 2022 回顾：Linkerd 采用量翻倍，以及我们对 eBPF 与 Gateway API 的新认识

> 原文标题：Service mesh 2022 recap: Linkerd adoption doubled, and what we learned about eBPF, the Gateway API, and more
> 原文链接：https://www.cncf.io/blog/2023/01/20/service-mesh-2022-recap-linkerd-adoption-doubled-and-what-we-learned-about-ebpf-the-gateway-api-and-more/
> 发布日期：2023-01-20

---

## 核心要点

- 日志指标显示，2022 年运行 Linkerd 的稳定 Kubernetes 集群数量**翻了一倍**，Linkerd 增长出现在整体经济下行、行业普遍收缩的背景之下。
- Gateway API 在 2022 年年中进入 beta，Linkerd 因此中途推翻原计划、改用 Gateway API 作为授权策略的核心配置机制，2.12 版本为此推迟了几个月。
- 作者结论：eBPF 能优化 L4 转发，但无法在没有用户态组件的情况下处理 HTTP/2、mTLS 等 L7 任务，因此不构成「无 sidecar 服务网格」的充分条件。
- 「无 sidecar」的代价被低估：把网络关切与整机 TLS 密钥材料塞进每节点代理，会同时削弱隔离性、可运维性与性能。
- Kubernetes 对容器启动顺序缺乏控制权，仍是服务网格（尤其 init 与 CNI 初始化）最痛的一类问题，且已废弃的 sidecar KEP 短期内无替代。
- Linkerd 2.13 将把 Gateway API 资源继续用于基于 header 的路由与可配置熔断。

## 导读

2022 年 Linkerd 做了一次罕见的公开复盘：稳定集群数翻倍，但真正值得读的是三个「没想到」和两个「老问题」。作者 William Morgan 讲了他们为什么为了 Gateway API 临时改掉 2.12 的发布计划，为什么在认真研究 eBPF 之后反而更坚定押注 sidecar，以及 ambient mesh 的设计取舍为什么在 Linkerd 这里算不过账。这不是一篇产品发布通告，而是一份关于「数据面该放在哪里」的判断记录，对正在选型或评估无 sidecar 方案的人尤其有用。

---

对 Linkerd 来说这是不错的一年。尽管软件行业的大半都在经济下行中挣扎，Linkerd 的采用量却一直在增长。事实上，日志指标显示，**2022 年运行 Linkerd 的稳定 Kubernetes 集群数量翻了一番**。Linkerd 也许是唯一一个拿到 CNCF 毕业资格的 service mesh，但它显然并没有放慢脚步！

这股增长从哪来，为什么是现在？基于全年与新采用者的交流，我们的推测是这样的：service mesh 早年名声不佳，因为过度的炒作，再加上被炒作最凶的那几个项目本身相对不成熟、也过于复杂。早期尝鲜者决定先按兵不动，等尘埃落定。现在他们回来了——而且看过第一轮的结局之后，他们想要的是一个不会让自己背上运维复杂度包袱的选项。

他们自然会转向 Linkerd，因为它在 service mesh 这个领域里以简单著称。Linkerd 的优势很大程度上来自它的数据面。Linkerd 是唯一一个放弃 Envoy、转而专注自研 sidecar「micro-proxy」的 service mesh。2018 年，这个决定颇有争议；到了 2022 年，这条路继续带来丰厚回报。当其他项目花时间为自己数据面的复杂度和资源消耗打补丁时，Linkerd 把精力放在交付更强大的特性上，例如[多集群故障转移](https://linkerd.io/2022/03/09/announcing-automated-multi-cluster-failover-for-kubernetes/)，以及[基于 Gateway API 的完整 L7 授权策略](https://buoyant.io/blog/announcing-linkerd-2-12)。

但 2022 年也并没有完全按我们预想的样子发展。即便我们这些久经沙场的 service mesh 老手，也还是能学到一些教训，这一年里我们确实遇到了几个真正的意外。以下是 2022 年让我们感到意外的几件事。

下图对比了两种数据面模型，也是这篇文章三个「没想到」的共同背景：

{{< figure src="/images/posts/cncf/296-service-mesh-2022-recap-linkerd-adoption-doubled-and-what-we-learned-about-ebpf-the-gateway-api-and-more/01-sidecar-vs-ambient.svg"
    caption="sidecar 模型把 L7 解析、mTLS、授权都放在每 Pod 的用户态进程里；sidecar-free 模型把转发下沉到每节点代理或内核，代价是新增控制面组件与生命周期管理复杂度。" >}}

## 意外之一：Kubernetes 的 Gateway API 与服务网格意外契合

这一年最大的意外毫无疑问是 Gateway API，它实际上让我们中途改变了计划。Gateway API 在年中进入 Kubernetes beta，正好赶上我们在给 Linkerd 的 L7 授权特性收尾。当我们更深入地看这个项目时，意识到几件事：

1. 它已经解决了我们在 Linkerd 2.12 里正在攻克的重大问题：如何以一种全面、可组合、又足够「Kubernetes 味」的方式来描述一类 HTTP 流量（比如「所有以 /foo/ 开头的」或「所有带这个 header 的」）？
2. 与我们原本不情愿地为 Linkerd 新增的自定义 CRD 不同，Gateway API 的资源本来就是 Kubernetes 的一部分。
3. 它的设计很好，是真的很好。虽然它最初是为 ingress 配置设计的，但核心原语足够灵活、足够可组合，以至于它在 service mesh 场景下同样成立。

于是我们砍掉了原计划，转向[把 Gateway API 采纳为 Linkerd 授权策略的核心配置机制](https://buoyant.io/blog/linkerd-and-the-gateway-api)。即便这让 2.12 的发布推迟了几个月，我们也知道这对 Linkerd 的采用者来说是正确的事。

这个决定已经在产生回报。在即将到来的 2.13 版本中，我们正借助 Gateway API 的资源类型来实现基于 header 的路由与可配置的熔断。Linkerd 也在参与 [GAMMA 倡议](https://gateway-api.sigs.k8s.io/contributing/gamma/)，那是 Gateway API 下为更好地覆盖 service mesh 用例而设的项目。

延伸阅读：[Linkerd and the Gateway API](https://buoyant.io/blog/linkerd-and-the-gateway-api)。

## 意外之二：eBPF 是优化项，不是规则改变者

年初 eBPF 用于 service mesh 的热度到达顶点时，我们决定深入看一下。结果没有我们期望的那么有说服力。eBPF 确实能简化一些基础的 service mesh 任务，例如转发原始 TCP 连接；但它本质上无法在没有用户态组件的情况下处理 HTTP/2、mTLS 或其他 L7 任务，这意味着它带不来根本性变化——即便用了 eBPF，service mesh 在集群里依然需要某个地方的 L7 代理。

尤其是被大力宣传的「无 sidecar 的 eBPF 服务网格」模式，在我们看来是[可运维性与安全性上的一次明显倒退](https://buoyant.io/blog/ebpf-sidecars-and-the-future-of-the-service-mesh)。它们把那部分逻辑搬进了每主机的 Envoy 代理，让这个代理同时承担网络职责和节点上所有东西的 TLS 密钥材料，这恰恰抵消了我们当初为什么要做容器化的很大一部分理由。eBPF 本身并不要求「每主机」的做法，我们看到营销材料把这两件事混为一谈时是失望的。

未来我们确实计划研究用 eBPF 来简化 Linkerd 的 L4 特性集，不过把关键代码搬进内核——那里调试、观测和推理都明显更难——这个前景让我们很不安。（更不用说 [eBPF 引入的那些崭新而刺激的攻击面](https://pentera.io/blog/the-good-bad-and-compromisable-aspects-of-linux-ebpf/)。）

总的来说，我们结束 eBPF 调研时，并没有被 eBPF 说服，反而比以往更确信：从运维和安全两方面看，*sidecar* 仍然是 service mesh 的最佳模型。

延伸阅读：[eBPF, sidecars, and the future of the service mesh](https://buoyant.io/blog/ebpf-sidecars-and-the-future-of-the-service-mesh)。

> 💡 **译注**：为什么 eBPF 顶不掉 sidecar？关键在于「能不能看见明文」。HTTP/2 是多路复用的二进制协议，mTLS 则意味着流量在到达对端之前一直是密文；要在内核里做 L7 路由或按身份授权，就得在正确的进程里持有解密后的数据流和对应的证书私钥。把这份能力放到每节点一个代理上，等于让一个进程同时握着整个节点上所有工作负载的身份——隔离边界从「每 Pod」退化成「每节点」，这正是作者说「倒退」的含义。所以 eBPF 的合理位置是 L4：连接跟踪、转发、丢包与延迟观测，这些不需要看 payload。

## 意外之三：ambient mesh

无 sidecar 的 eBPF 服务网格之后不久，Istio 的无 sidecar「ambient mesh」模式也出现了，它组合使用每主机代理与每服务代理。深入研究这条路对我们也是一次学习，而且我们欣慰地看到至少在这里安全故事更好一些：例如，不同身份对应的 TLS 密钥材料维护在彼此独立的进程里。

不过，去掉 sidecar 的代价很陡：需要大量新机制，结果带有[并非无关紧要的限制](https://github.com/istio/istio/tree/experimental-ambient#limitations)，对性能也有显著影响。

总的来说，结论是：生命周期管理与资源消耗上的改进，在 Linkerd 这个案例里加起来并不划算。我们的感觉是，ambient mesh 更像是在解决「大规模运行 Envoy」这个问题，而不是别的什么。

## 意料之中之一：容器启动顺序仍然是 Kubernetes 的软肋

除了意外，2022 年我们也看到了一些「不出所料」。和前几年一样，Linkerd 的采用者继续被 Kubernetes 那个老毛病折磨——对容器启动顺序缺乏控制。它表现在很多方面：

- 需要网络访问的 sidecar 容器，得有办法在 linkerd-init 容器之后启动
- 会终止的 Job，得有办法把这个终止信号告诉它的代理组件
- 重启的节点或被加入既有集群的节点，得有办法把 Linkerd 的网络初始化暂停，等 CNI 层初始化完成之后再继续
- 诸如此类。

每一个都能在特定场景下解决，但这类问题的总体仍然是 service mesh 采用者的麻烦，也是对我们「service mesh 应当对应用透明」这一原则最严重的违背。不过，随着那个声名在外的 [sidecar KEP](https://github.com/kubernetes/enhancements/issues/753) 已经走进历史，我们可能还得再忍一段时间。

不过，有传闻说还有另一个 KEP……

> 就是那个，但在大量讨论之后，我想我们现在对如何做出一版大家都能接受的形式已经有了不错的构想。🙂
>
> — Tim Hockin (thockin.yaml) (@thockin) [2022 年 11 月 11 日](https://twitter.com/thockin/status/1591198130049257473?ref_src=twsrc%5Etfw)

延伸阅读：[What really happens at startup: Linkerd, init containers, the CNI, and more](https://linkerd.io/2022/12/01/what-really-happens-at-startup-linkerd-init-containers-the-cni-and-more/)。

## 意料之中之二：安全仍然是 Linkerd 采用的首要驱动力

和前几年一样，Linkerd 采用的首要驱动力仍然是安全。Linkerd 的[零配置双向 TLS](https://linkerd.io/2.12/features/automatic-mtls/) 一直是这个项目的主要吸引力，而今年引入的 [L7 授权策略](https://buoyant.io/blog/announcing-linkerd-2-12)补齐了 Linkerd 的零信任特性集。

同样让我们欣慰的是市场成熟度的迹象。几年前，采用 mTLS 的主要理由还是「我们需要传输加密」。到了 2022 年，我们听到很多采用者改口说：「是的我们需要传输加密，但还需要基于真实工作负载身份的身份认证，以及在每个 Pod 上做零信任授权。」零信任正在获得真正的牵引力，这已不是秘密；而[基于 sidecar 的 service mesh 简直就是零信任原则的直接实现](https://buoyant.io/resources/zero-trust-in-kubernetes-with-linkerd)。再给 sidecar 模型记一分！

和往常一样，我们也尽量把自己的房子打扫干净，Linkerd [以优异成绩完成了年度安全审计](https://linkerd.io/2022/06/27/announcing-the-completion-of-linkerds-2022-security-audit/)。

### 2023 年服务网格会带来什么？

对 Linkerd 而言，明年有望又是一个丰收年。我们规划了一些非常令人兴奋的东西，从即将发布的、带基于 header 的路由与熔断的 2.13，到几个暂时保密的大招。和以往一样，我们会全神贯注地让 Linkerd 保持简单、轻量、安全。

想参与 CNCF 第一个也是唯一一个毕业级别的 service mesh 吗？现在正是加入项目的好时机。

## Linkerd 属于所有人

Linkerd 是 [Cloud Native Computing Foundation](https://cncf.io/) 的[毕业项目](https://linkerd.io/2021/07/28/announcing-cncf-graduation/)。Linkerd [承诺开放治理](https://linkerd.io/2019/10/03/linkerds-commitment-to-open-governance/)。如果你有功能需求、问题或意见，我们非常欢迎你加入这个快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/)，我们在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 和[邮件列表](https://linkerd.io/2/get-involved/)上有一个活跃的社区。来一起玩吧！

---

## 总结

- **增长来自「简单」被重新定价**：早期 hype 透支了信任，等第一批人踩过坑，后来者更看重数据面的资源开销与运维负担，这正好落在 Linkerd 用自研 micro-proxy 换来的位置上。
- **Gateway API 的教训是「别急着造 CRD」**：一个已进入 Kubernetes 的标准资源能同时满足 ingress 与 service mesh，代价是版本延期，收益是配置面不必再自建一套。
- **eBPF 的边界在 L4**：连接跟踪、转发、丢包观测是它的舒适区；L7 与 mTLS 需要在用户态持有明文与密钥，这决定了它无法替代 sidecar。
- **ambient mesh 解决的是另一个问题**：它优化的是「大规模跑 Envoy」的成本，而不是 Linkerd 面对的小集群易用性；去掉 sidecar 需要用新的控制面组件与性能折损来换。
- **容器启动顺序是长期欠账**：init 容器、CNI 初始化、Job 终止通知都卡在同一个 KEP 上，这是「service mesh 应对应用透明」原则被违反得最明显的地方。
- **一句话**：2022 年的结论不是「谁更快」，而是「数据面放在哪里」这个选择，会同时决定安全边界、运维成本和性能预算。
