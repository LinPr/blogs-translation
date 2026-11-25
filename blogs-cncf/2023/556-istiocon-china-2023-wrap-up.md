# IstioCon China 2023 回顾：上海站讲了什么

> 原文标题：IstioCon China 2023 wrap-up
> 原文链接：https://www.cncf.io/blog/2023/10/06/istiocon-china-2023-wrap-up/
> 发布日期：2023-10-06

---

## 核心要点

- IstioCon China 2023 于 2023 年 9 月 26 日在上海举办，作为 KubeCon + CloudNativeCon + Open Source Summit China 的同场活动，由 Istio maintainer 团队与 CNCF 共同策划主持。
- 议程主线是新的 ambient mesh：Google Cloud 的赞助主题演讲把 ambient 定位为「受管基础设施」，另有一场演讲专门讨论 Ambient 与 Sidecar 的共存配置。
- 第二条主线是 eBPF 数据面：Huawei 把 L4/L7 能力下沉到内核以避免内核态与用户态切换，Intel 用它做 ambient 模式下的流量重定向，DaoCloud 的 Merbridge 与 MirageDebug 也在同一方向。
- 所有场次的幻灯片都在 IstioCon China 2023 的日程页上，录像随后会发布到 CNCF YouTube 频道。
- 2023 年 Istio 的线下日程是排满的：4 月 Istio Day Europe、9 月 IstioCon China、11 月 Istio Day North America（芝加哥）。

## 导读

这是 IstioCon China 2023 的官方回顾，重点是「这场会上大家在关心什么」，而不是逐场摘要。答案很集中：ambient mesh 是绝对主角，围绕它的讨论已经从「是什么」推进到「怎么和现有 sidecar 共存」；另一个反复出现的关键词是 eBPF，Huawei、Intel、DaoCloud 三家从内核下沉、流量重定向、服务治理三个角度切进去。文中还记录了一件容易被忽略的事：Istio 指导委员会的两位成员、也是两本 Istio 书的作者，在展台与用户面对面交流。读者读完可以拿到一份讲者名单与议题清单，用来决定要不要去翻录像。

---

能再次安全地线下相聚，感觉很好。在连续两年只办线上活动之后，我们把 2023 年的日程排满了：[Istio Day Europe](https://istio.io/latest/blog/2023/istio-at-kubecon-eu/) 已在 4 月举办，[Istio Day North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/istio-day/) 就在这个 11 月。

IstioCon 致力于围绕这个业界领先的服务网格提供一个平台：分享从真实 Istio 部署中得到的洞察、参与动手实践、并与整个 Istio 生态里的 maintainer 建立联系。

除了线上的 [virtual IstioCon 2023](https://events.istio.io/)，[IstioCon China 2023](https://www.lfasiallc.com/kubecon-cloudnativecon-open-source-summit-china/co-located-events/istiocon-cn/) 于 9 月 26 日在中国上海举办。作为 KubeCon + CloudNativeCon + Open Source Summit China 的一部分，这场活动由 Istio maintainer 团队与 CNCF 共同策划和主持。上海站能有一份扎实的议程，我们非常自豪；能把中国 Istio 社区的成员聚在一起，我们也非常高兴。这场活动印证了 Istio 在亚太生态中的巨大人气。

![IstioCon China 2023 现场合影](https://istio.io/latest/blog/2023/istiocon-china/group-pic.jpg)

IstioCon China 由议程委员会成员 Jimmy Song 与 Zhonghu Xu 的开幕主题演讲开场。整场活动内容密集，从新特性到最终用户分享都有，重点落在新的 Istio ambient mesh 上。

![IstioCon China 2023 欢迎致辞](https://istio.io/latest/blog/2023/istiocon-china/opening-keynote.jpg)

欢迎致辞之后，是 Google 的 Justin Pettit 带来的赞助主题演讲《Istio Ambient Mesh as a Managed Infrastructure》，其中强调了 ambient 模式在 Istio 社区里的重要性与优先级——尤其对 Google Cloud 这类顶级支持者而言。

![IstioCon China 2023，Google Cloud 赞助主题演讲](https://istio.io/latest/blog/2023/istiocon-china/sponsored-keynote-google.jpg)

紧随主题演讲、位置恰到好处的，是 Intel 的 Huailong Zhang 与阿里巴巴的 Yuxing Zeng 关于 Ambient 与 Sidecar 共存配置的讨论：对想尝试新 ambient 模式的存量用户来说，这个话题非常切实。

![IstioCon China 2023，深入 Istio 网络流与 Ambient/Sidecar 共存配置](https://istio.io/latest/blog/2023/istiocon-china/ambient-l4.jpg)

Huawei 基于 eBPF 的新 Istio 数据面，打算把 L4 与 L7 的能力实现在内核里，从而避免内核态与用户态之间的切换、降低数据面的延迟。Xie SongYang 与 Zhonghu Xu 的演讲对此做了讲解。Intel 的 Chun Li 和 Iris Ding 也把 eBPF 与 Istio 集成起来，他们的演讲《Harnessing eBPF for Traffic Redirection in Istio ambient mode》引出了更多有意思的讨论。DaoCloud 同样出现在这场活动上：Kebe Liu 分享了 Merbridge 在 eBPF 上的创新，Xiaopeng Han 介绍了用于本地化 Istio 开发的 MirageDebug。

![IstioCon China 2023，与观众互动](https://istio.io/latest/blog/2023/istiocon-china/users-engaging.jpg)

{{< figure src="/images/posts/cncf/556-istiocon-china-2023-wrap-up/01-sidecar-vs-ebpf.svg"
    caption="三条 eBPF 路线共同的动机：sidecar 模式下每个请求都要在内核态与用户态之间往返，把这层处理下沉进内核就是为了省掉这段切换开销。" >}}

> 💡 **译注**：为什么 ambient 与 sidecar 的「共存」会成为一场专门演讲的题目？因为 ambient 把数据面拆成了两层——节点上的 ztunnel 负责 L4，需要 L7 时再起 waypoint proxy，而现实中绝大多数集群已经有大量注入 sidecar 的工作负载。迁移不可能是开关式的，只能按命名空间逐个切换，于是「同一个网格里两种模式并存时，流量怎么走、策略以谁为准」就成了落地时第一个必须回答的问题。

Tetrate 的 Jimmy Song 关于不同 GitOps 与可观测性工具如何「完美结合」的演讲，反响也很好。Huawei 的 Chaomeng Zhang 介绍了 cert-manager 如何帮助提升 Istio 证书管理系统的安全性和灵活性；阿里云的 Xi Ning Wang 与 Zehuan Shi 分享了用 VK（Virtual Kubelet）实现 serverless mesh 的思路。

Shivanshu Raj Shrivastava 通过演讲《Extending and Customizing Istio with Wasm》对 WebAssembly 做了很好的入门介绍；来自印尼 GoTo Financial 的 Zufar Dhiyaulhaq 则分享了用 Coraza Proxy Wasm 扩展 Envoy、快速实现自定义 Web 应用防火墙的实践。Tetrate 的 Huabing Zhao 与 Boss Direct 的 Qin Shilin 一起分享了 Aeraki Mesh 的 Dubbo 服务治理实践。多租户始终是 Istio 的热门话题，HP 的 John Zheng 详细介绍了 HP OneCloud Platform 中的多租户管理。

所有场次的幻灯片都能在 [IstioCon China 2023 日程页](https://istioconchina2023.sched.com/)找到，演讲录像也会很快发布到 CNCF 的 YouTube 频道上，供世界其他地区的观众观看。

## 展区现场

在 KubeCon + CloudNativeCon + Open Source Summit China 2023 的项目展区里，Istio 有一个全程在岗的展台，被问得最多的问题都围绕 ambient mesh。许多社区成员与 maintainer 在展台帮忙，现场发生了很多有意思的讨论。

![KubeCon + CloudNativeCon + Open Source Summit China 2023，Istio 展台](https://istio.io/latest/blog/2023/istiocon-china/istio-support-at-the-booth.jpg)

另一个亮点是：Istio 指导委员会（Steering Committee）成员、也是《Cloud Native Service Mesh Istio》与《Istio: the Definitive Guide》两本书的作者 Zhonghu Xu 和 Chaomeng Zhang，在 Istio 展台与用户、贡献者交流了一段时间。

![与作者见面](https://istio.io/latest/blog/2023/istiocon-china/meet-the-authors.jpg)

衷心感谢我们的钻石赞助商 Google Cloud 对 IstioCon 2023 的支持！

![IstioCon 2023，钻石赞助商](https://istio.io/latest/blog/2023/istiocon-china/diamond-sponsor.jpg)

最后同样重要的是，感谢 IstioCon China 议程委员会的每一位成员所付出的努力与支持！

![IstioCon China 2023，议程委员会成员（图中未出现：Iris Ding）](https://istio.io/latest/blog/2023/istiocon-china/istiocon-program-committee.jpg)

[11 月芝加哥见！](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/istio-day/)

---

## 总结

- **ambient 已经从预览概念走到迁移细节。** 2023 年上海站的议题重心不再是「ambient 是什么」，而是「和 sidecar 共存时配置怎么写」，这通常是一个特性开始被真实采用的信号。
- **eBPF 是服务网格数据面的另一条竞争路线。** Huawei 想把 L4/L7 下沉进内核，Intel 关注 ambient 模式下的流量重定向，DaoCloud 走服务治理与本地调试——目标一致：避开内核态/用户态切换带来的延迟。
- **社区运营的比重不低。** 展台答疑、作者见面、赞助商支持占了回顾的相当篇幅，这类活动的一半价值发生在演讲厅之外。
- **资料是可追的。** 幻灯片在 sched.com 日程页，录像进 CNCF YouTube 频道，两处都能独立于本文使用。
- 一句话：这是一份「谁讲了什么」的清单，用它筛选出值得看录像的几场，比通读摘要更有效。
