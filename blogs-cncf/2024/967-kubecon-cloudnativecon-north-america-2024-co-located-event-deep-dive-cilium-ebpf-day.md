# KubeCon + CloudNativeCon North America 2024 同场活动深度解读：Cilium + eBPF Day

> 原文标题：KubeCon + CloudNativeCon North America 2024 co-located event deep dive: Cilium + eBPF Day
> 原文链接：https://www.cncf.io/blog/2024/10/11/kubecon-cloudnativecon-north-america-2024-co-located-event-deep-dive-cilium-ebpf-day/
> 发布日期：2024-10-11
> 原文作者：Bill Mulligan、Vlad Ungureanu

---

## 核心要点

- Cilium + eBPF Day 于 2024 年 11 月 12 日在犹他州盐湖城举办，与 KubeCon + CloudNativeCon North America 2024 同场。
- 这个活动最早是 2023 年阿姆斯特丹的 CiliumCon，本届是第四次举办，场次与真实用例逐年增加，北美与欧洲都办过。
- 目标听众是平台工程师、Kubernetes 运维、云架构师与安全专家，即真正动手构建与加固云原生基础设施的人。
- 今年更偏实战：包含 SamsungAds 把生产集群从 Calico 在线迁移、eBay 用 Cilium 做网络可观测性等真实案例。
- 技术深度向内核延伸，涵盖 eBPF 内部机制、用 XDP 提升吞吐，以及 Liz Rice 对 eBPF 原理的拆解。
- 官方建议的前置知识是 Kubernetes、Linux 网络或 eBPF；完全新手可以先看 eBPF 纪录片和儿童科普书《Buzzing Across Space》。

## 导读

这是一篇活动预告，作者是本届 Cilium + eBPF Day 的两位联合主席，介绍这一天讲什么、适合谁来、与往届有什么不同。它给出的信号比议程本身更有价值：eBPF 相关议题已经从「原理介绍」转向「生产环境怎么迁、怎么观测、怎么提性能」，并且开始出现大规模在线迁移这类高难度案例。如果你在评估是否要把网络数据面交给 Cilium，这篇可以当作判断「社区当前关心什么问题」的窗口。

---

*联合主席：Bill Mulligan 与 Vlad Ungureanu
2024 年 11 月 12 日
犹他州盐湖城*

[Cilium + eBPF Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/cilium-ebpf-day/) 将深入探讨 Cilium 与 eBPF 如何革新云原生环境中的网络、安全与可观测性。从 SamsungAds 把生产集群从 Calico 在线迁移（live migrate）这样的真实案例研究，到 eBay 如何用 Cilium 做网络可观测性，这一天的内容塞满了实战洞察。我们请来了一批出色的专家，你离开时会对「为什么 eBPF 处在云原生创新的中心」有清晰的理解。

Cilium + eBPF Day 最初是 2023 年阿姆斯特丹的 CiliumCon，这次是我们第四次举办。此后它稳步成长，每一届都带来更多来自终端用户的真实用例和更深的技术探讨。我们在北美和欧洲都办过成功的活动，目标是展示 eBPF 与 Cilium 如何驱动云原生网络、可观测性与安全领域的创新。

> 💡 **译注**：为什么这个活动要单独办一天，而不是塞进 KubeCon 主议程？因为 Cilium + eBPF 的讨论有一个很高的「上下文门槛」：讲清楚一次从 Calico 到 Cilium 的在线迁移，需要先说明数据面是怎么从 iptables 换成 eBPF 程序的、原有 NetworkPolicy 语义怎么对齐、以及迁移期间两侧如何共存。这些内容放进 35 分钟的通用 track 里只能讲个开头，所以社区把它拆成整天的专场——这也解释了为什么这类同场活动（co-located event）的议题往往比主会更深、更偏实现细节。

## **哪些人参加这个活动收获最大？**

如果你是平台工程师、Kubernetes 运维、云架构师或安全专家，这个活动就是为你准备的。如果你平时亲手构建并加固云原生基础设施，收益会最大。你会带着可落地的知识离开，覆盖从「把网络策略扩展到集群之外」到「用 eBPF 加速 IPSec」这样的话题。说真的，如果你正在考虑或已经在使用 Cilium、eBPF 或现代云原生平台，这里就是该来的地方。

## **今年有什么新的、不一样的地方？**

你会看到更多 Cilium 与 eBPF 在生产环境中的实战用例，包括在线迁移与多云的落地实现。我们还会更深地进入内核，有关于 eBPF 内部机制以及用 XDP 提升吞吐的演讲。哦，当然也别忘了关于 eBPF 云原生安全用例的圆桌讨论——今年的重点是可以带回团队、动手就用的真实应用。

## **这一天会是什么样子？**

我们把这一天组织成了几个关键部分。开场是用户故事，深入 Confluent 在多云环境中走向 Cilium 的历程，以及 eBay 用 Cilium 做网络可观测性的实践。你还会听到关于内核编程与安全策略的技术深潜，Liz Rice 这样的专家会拆解 eBPF 的魔力。午餐之后是圆桌讨论、SamsungAds 使用 Cilium 的动手案例研究，以及闪电演讲，内容覆盖从避开配置陷阱到 Cilium 在边缘的各种话题。最后我们会以致辞收尾，但对话会在结束之后继续很久！

## **我需要先做点功课吗？**

如果你对 Kubernetes、Linux 网络或 eBPF 已有一些了解，跟着这些演讲走会很顺畅。话虽如此，如果你刚接触 eBPF，可以看看我们制作的 [eBPF 纪录片](https://www.youtube.com/watch?v=Wb_vD3XZYOA)，了解这项技术为什么是游戏规则改变者的完整来龙去脉。另外，我承认自己有偏见，但我那本给孩子看的 eBPF 指南——[*Buzzing Across Space*](https://ebpf.io/books/buzzing-across-space-illustrated-childrens-guide-to-ebpf.pdf)——也是一个轻松的入门方式。

## **找到你的社区！**

我很期待看到社区再次聚在一起。Cilium + eBPF Day 总是挤满了推动云原生基础设施边界的人。无论你是来学习、来分享你所知道的，还是来和这个领域最聪明的一批人交流，它都会是 KubeCon 之前一次极好的热身。我迫不及待想看到大家如何把这些技术用到真实世界里。

*本文由 Bill Mulligan 提交，他期待见到 KubeCon 的人们，因为每次离开时他都会被云原生社区的能量、创新与协作所启发。*
[别忘了注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/) KubeCon + CloudNativeCon North America 2024。

---

## 总结

- **这是一篇活动预告，不是技术文章**：它的价值在于反映社区的关注点从「eBPF 是什么」转向「生产环境怎么迁、怎么观测、怎么提速」。
- **最值得关注的是迁移类议题**：把生产集群从 Calico 在线迁到 Cilium 且不中断业务，涉及数据面替换与策略语义对齐，是 eBPF 落地中最难的一类工程问题。
- **议程结构折射出成熟度**：从用户故事到内核深潜再到动手案例与闪电演讲，说明听众已经分化成「决策者」和「实现者」两层。
- **前置知识门槛明确**：Kubernetes、Linux 网络、eBPF 三者任一有基础都能跟上；完全新手先看 eBPF 纪录片是官方建议的路径。
- **注意时效**：文中的时间地点是 2024 年 11 月 12 日盐湖城，注册与议程信息早已过期，只适合当作社区动向的参考。
- 一句话概括：这一天讲的是 eBPF 从「有趣的底层技术」变成「生产网络数据面」之后，大家真正在踩的那些坑。
