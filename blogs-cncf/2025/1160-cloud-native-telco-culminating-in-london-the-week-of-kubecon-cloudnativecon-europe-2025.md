# 云原生电信在伦敦交汇：KubeCon + CloudNativeCon Europe 2025 那一周

> 原文标题：Cloud Native Telco Culminating in London the Week of KubeCon + CloudNativeCon Europe 2025
> 原文链接：https://www.cncf.io/blog/2025/03/20/cloud-native-telco-culminating-in-london-the-week-of-kubecon-cloudnativecon-europe-2025/
> 发布日期：2025-03-20
> 原文作者：Philippe Ensarguet（Orange）、Faseela K.（CNCF TOC / Ericsson）、Tom Kivlin（Vodafone）、Joel Studler（Swisscom）

---

## 核心要点

- 2025 年 3 月 31 日至 4 月 4 日，电信与云原生两条会议线在伦敦同一周叠加：Open Networking & Edge Summit、Sylva Dev Day（3 月 31 日）、Cloud Native Telco Day Europe（4 月 1 日）、KubeCon + CloudNativeCon Europe 2025（4 月 1–4 日）。
- Project Sylva 已生产级运行一年，约 30 家公司贡献、60 名活跃开发者，刚发布 **v1.4**，并有 **16 个网络功能**完成验证。
- 4 月 4 日闭幕 keynote「Cloud Native Evolution in Telecom – 5G, 6G and Beyond!」由 Faseela K 主持，Vodafone、Orange、Swisscom 三家运营商同台，讲各自在网络转型中使用 CNCF 项目的实践。
- 文章列出的关联项目覆盖四个方向：Sylva（工业级云原生电信栈）、LF Networking CNTi（最佳实践与验证/认证）、OpenSSF（尤其是 SLSA 框架）、Camara（电信网络能力 API）与 Nephio（云原生网络功能自动化）。
- 结论不是「云原生改变电信」，而是两者的边界正在消失：网络服务商在把基础设施改造成敏捷形态的同时，也在制造云与网之间的协同机会。

## 导读

这是一篇 KubeCon + CloudNativeCon Europe 2025 的会前预告，但它的价值不在日程表，而在它把「电信为什么要来云原生的会」讲清楚了：网络功能从核心网到 RAN 的生命周期正在被 Kubernetes 与容器化重构，解耦、自动化、弹性伸缩不再是口号而是运维现实。文章按时间顺序串起那一周的四场活动，并说明每场活动对应的社区与项目。读完你能拿到一张「谁在哪天讲什么」的地图，以及一组可以直接点进去的电信开源社区入口。

---

下图是那一周的时间线，四场活动前后咬合，电信侧议题从会前一直延续到闭幕 keynote：

{{< figure src="/images/posts/cncf/1160-cloud-native-telco-culminating-in-london-the-week-of-kubecon-cloudnativecon-europe-2025/01-week-timeline.svg"
    caption="3 月 31 日 Sylva Dev Day 与 Open Networking & Edge Summit 开场，4 月 1 日 Cloud Native Telco Day 与主会同期，4 月 4 日由运营商同台的闭幕 keynote 收尾。" >}}

四月的第一周，也就是 3 月 31 日到 4 月 4 日，对伦敦的云原生与电信而言是极其重要的一周，也是展示电信与开源生态联系之紧密的绝佳机会。

从 3 月 31 日那一周开始，**Linux Foundation Networking** 将举办 [Open Networking & Edge Summit 2025](https://events.linuxfoundation.org/open-networking-edge-summit-europe/)，与云原生生态同场，共同塑造 Domain Specific AI、Cloud Native、5G/6G 与 Edge/IoT 的未来。把 Open Networking & Edge Summit 安排在 [KubeCon + CloudNativeCon Europe 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 的开幕周，本身就反映了电信行业向云原生基础设施的重大转向。Kubernetes 与容器化等技术的创新，正在推动更灵活、更高效的模型，并重塑网络功能从核心网到 RAN 的整个生命周期。这些渐进的变革促成了解耦、自动化与动态伸缩，也改变了网络的设计与管理方式。关于 Linux Foundation Networking 的 Open Networking & Edge Summit，可以[了解更多](https://events.linuxfoundation.org/open-networking-edge-summit-europe/)，并[在此注册](https://events.linuxfoundation.org/open-networking-edge-summit-europe/register/)。

这一周的开局相当密集：3 月 31 日还有一场 **Sylva Dev Day**，整整一天专注于 **Linux Foundation Europe** 托管的 **Sylva 项目**。该项目的目标是提供一套工业级云原生电信栈，用配套的框架、参考实现与网络功能验证中心，来管理核心网、RAN 与边缘三处的网络功能。Project Sylva 已生产级运行一年，约 30 家公司参与贡献，60 名活跃开发者，刚刚发布 Sylva v1.4，并已有 16 个网络功能通过验证。Sylva Dev Day 为来自不同领域的电信从业者与技术专家提供了一个难得的机会，去了解 Project Sylva 能如何惠及自己的行业。活动的目的是把大家聚在一起，共同讨论关键问题、欢迎新伙伴加入，并进行轻松的交流。目前已有来自 14 家不同公司的 50 多人确认出席，其中既有电信运营商也有工业企业。可以了解 [Sylva 项目](https://sylvaproject.org/)与 [Sylva Dev Day](https://sylvaproject.org/event/sylva-dev-day-2025/) 的更多信息。

在 4 月 1 日 [KubeCon + CloudNativeCon Europe 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 的同址活动期间，[Cloud Native Telco Day Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/cloud-native-telco-day/) 将把网络与云原生两个开源社区聚到一起，让电信运营商、厂商与云服务提供商协作，分享可同时适用于两个世界的经验与新概念。（Cloud Native Telco Day Europe 包含在 KubeCon + CloudNativeCon Europe 2025 的 All Access Pass 中，[在此注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/)！）这场活动将展示网络服务提供商与电信运营商正在多快地采纳最新的 CNCF 技术、改造自身基础设施以变得敏捷并回应最终用户的需求。在此过程中，它们也在模糊网络与云之间的界线，为 CNCF 生态与网络行业垂直领域创造协同机会。

> 💡 **译注**：这里说的「模糊网络与云的界线」有具体所指。传统电信网络功能是专用硬件上的黑盒，扩容以月计；上了 Kubernetes 之后，一个 5G 用户面功能（UPF）或 RAN 的 CU/DU 变成了可以被调度、被滚动升级、被水平扩缩的 Pod。代价是电信级 SLA（五九个九、确定性时延）要由 CNI、CPU 绑核、SR-IOV、时间同步这些底层能力来兜底——这也正是 Sylva、Nephio 这类项目存在的理由：它们不是再造一个 Kubernetes，而是把电信对可靠性与性能的要求固化成一套可交付的参考栈。

在 [KubeCon + CloudNativeCon Europe 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 的闭幕日，也就是 4 月 4 日，Faseela K 将与 Tom Kivlin、Philippe Ensarguet 和 Joel Studler 一起带来一场专场 keynote「Cloud Native Evolution in Telecom – 5G, 6G and Beyond!」，探讨 Vodafone、Orange 与 Swisscom 如何在各自的网络转型旅程中利用 **CNCF** 项目。这也是一个展示电信与云原生开源生态如何相连的机会——除了前面提到的 **Sylva**，还有专注于最佳实践与验证/认证的 **Linux Foundation Networking CNTi**（Cloud Native Telco initiative）、**OpenSSF**（尤其是其中的 SLSA 安全框架）、旨在定义、开发与测试 API 以便无缝访问电信网络能力（尤其是 4G 与 5G 网络）的 **Linux Foundation Project Camara**，以及专注云原生网络功能自动化与管理的 **Linux Foundation Project Nephio**。关于 [keynote 的具体时间](https://sched.co/1vUeb)有更详细的说明。

最后，在把电信生态与云原生连接起来的这篇文章结尾，不能不提 **Cloud Native Computing Foundation**（CNCF）所代表的核心基础——我们正依赖于此：它的大型项目覆盖编排与管理、运行时、可观测性与分析、供应与安全、持续集成与持续交付以及应用定义，正是这些让电信的云原生网络功能（CNF）得以成功运行。

倒计时已经开始，伦敦见！

以下是电信开源社区、倡议与项目的参考链接：

- [Contribute to the CNCF Ecosystem | CNCF Contributors](https://contribute.cncf.io/contributors/)
- Cloud Native Telecom Initiative [https://lfnetworking.org/cloud-native-telecom-initiative/](https://lfnetworking.org/cloud-native-telecom-initiative/)
- Nephio [https://nephio.org/](https://nephio.org/)
- Sylva Project [https://sylvaproject.org/](https://sylvaproject.org/)
- Open SSF [https://openssf.org/](https://openssf.org/)
- Camara Project [https://camaraproject.org/](https://camaraproject.org/)
- Anuket [https://anuket.io](https://anuket.io/)
- Cloud Native Telco Forum <https://github.com/swisscom/cloud-native-telco/blob/main/cntf/README.md>

还可以查看[一份精选且持续更新的云原生电信社区、倡议与项目清单](https://linktr.ee/cloudnativetelco)。

---

## 总结

- **这是一份日程整合，不是技术论证。** 文章真正的信息量在于「谁在哪天出场」：Sylva Dev Day 讲工业级电信栈的实现，Cloud Native Telco Day 讲运营商与厂商的落地经验，闭幕 keynote 由三家运营商同台收口。
- **Sylva 的数字值得记住：** 约 30 家公司贡献、60 名活跃开发者、v1.4、16 个已验证网络功能、生产级运行一年。对一个想替代「厂商私有电信云」的开源栈来说，验证过的网络功能数量才是真正的进度条。
- **CNTi 与 Sylva 分工不同。** Sylva 交付的是一套参考实现，CNTi 管的是最佳实践与验证/认证——前者回答「怎么搭」，后者回答「搭得对不对、算不算合规」。
- **Camara 与 Nephio 面向不同层次。** Camara 把网络能力做成 API（4G/5G 能力开放），Nephio 把网络功能的部署与生命周期自动化；一个对外暴露能力，一个对内管理实例。
- **参会者的实际收获是社区入口。** 文末那串链接（CNTi、Nephio、Sylva、OpenSSF、Camara、Anuket、Cloud Native Telco Forum）比日程更耐久，是进入电信云原生讨论的起点。
