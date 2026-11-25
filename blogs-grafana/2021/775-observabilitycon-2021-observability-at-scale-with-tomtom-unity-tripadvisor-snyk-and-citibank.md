# ObservabilityCON 2021：TomTom、Unity、TripAdvisor、Snyk 与 Citibank 的规模化可观测性实践

> 原文标题：ObservabilityCON 2021: Observability at scale with TomTom, Unity, TripAdvisor, Snyk, and Citibank
> 原文链接：https://grafana.com/blog/observabilitycon-2021-observability-at-scale-with-tomtom-unity-tripadvisor-snyk-and-citibank/
> 发布日期：2021-10-26

---

## 核心要点

- Grafana ObservabilityCON 2021 于 11 月 8–10 日举办，这是第二届年度大会，本届新增 4 场围绕「规模化可观测性」的议程。
- Unity 的分享给出具体规模：一套集中式 Prometheus 服务支撑 1,000 多个实例、超过 1.6 亿条 active series，且不依赖私有网络连通性。
- TomTom 的重点不是工具而是文化：让 SRE 团队在 Grafana Cloud 上自建端到端的服务状态视图，从而改善开发者体验。
- 圆桌环节由 TripAdvisor、Snyk、Citibank 的工程负责人讲各自的落地路径，以及从「接入」到「演进」过程中关注的技术趋势。
- Ocrolus 用 Grafana Cloud 与 Prometheus 从 1,000 多台用户工作站采集数据，解决远程办公场景下「工作站不在受控网络内」的监控难题。
- 四场分享的共同前提是：规模化的瓶颈往往在网络边界、租户隔离与元数据一致性，而不在单个组件的性能。

## 导读

这场大会的议程从「产品发布」转向了「别人怎么用」，原因很直接：当可观测性从一个团队的看板变成全公司的共享设施，难点就从装软件变成了组织、网络与成本。本篇是四场新增议程的介绍，每场都带着一个可复核的数字——1.6 亿条 active series、1,000 多台工作站、跨云的一致性体验。读者可以据此判断哪一场与自己当前的瓶颈最接近，也能从这些数字反推自己架构的量级位置。

---

距离 11 月 8 日 [Grafana ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 开幕只剩两周，实在让人难以相信！我们非常高兴能举办第二届年度大会，一起庆祝 Grafana 可观测性生态里的最新创新和社区成功故事。

从[去年的 ObservabilityCON](https://grafana.com/blog/2020/10/26/observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs/?pg=observabilitycon-2021-observability-at-scale-with-tomtom-unity-tripadvisor-snyk-and-citibank&plcmt=in-text) 我们收到的一条反馈是：社区希望听到更多来自其他 [Grafana stack](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text) 用户的声音，了解他们是如何在规模化场景下应对可观测性挑战的。除了我们在[初次公告](https://grafana.com/blog/2021/10/06/the-observabilitycon-2021-agenda-is-live/?pg=observabilitycon-2021-observability-at-scale-with-tomtom-unity-tripadvisor-snyk-and-citibank&plcmt=in-text) 里已经列出的精彩内容，我们也很高兴地宣布，今年的议程新增了四场分享，讲者来自 Unity、TomTom、TripAdvisor、Snyk、Citibank 和 Ocrolus。下面是这几场新增议程的详细介绍：

## [TomTom 如何借助 Grafana Cloud 打造以可观测性为中心的文化，从而改善开发者体验](https://grafana.com/go/observabilitycon/2021/observability-centric-culture-tomtom/?pg=blog&plcmt=in-text)

**11 月 9 日（周二）9:25 PT，17:25 UTC**

对于 TomTom 这样定位技术的全球领导者而言，开发者体验是使命级的事情：必须让工程团队用上可以信赖的工具。高级项目经理兼 SRE Carl Meert 将讲述 TomTom 采取了哪些步骤来建立以可观测性为中心的文化，让各团队能够在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 上自建服务状态的端到端视图。

## [圆桌讨论：规模化可观测性的一线故事](https://grafana.com/go/observabilitycon/2021/scaling-observability-panel/?pg=blog&plcmt=in-text)

**11 月 10 日（周三）8:00 PT，16:00 UTC**

想知道企业是如何在整个组织范围内有效扩展可观测性的吗？来听生态里的几位负责人聊聊：Tripadvisor 首席软件工程师 Nathan Berkley、Snyk 工程总监 Crystal Hirschorn，以及 Citibank 工程全球负责人兼 TTS Payments Support 负责人 Mike Johnson。他们将讨论各自的可观测性历程——从接入到演进——以及正在关注的技术趋势。本场圆桌由 Grafana Labs 解决方案工程副总裁 Steve Mayzak 主持。

## [部署集中式、与网络无关的 Prometheus 体验](https://grafana.com/go/observabilitycon/2021/network-agnostic-centralized-prometheus-unity/?pg=blog&plcmt=in-text)

**11 月 10 日（周三）11:10 PT，19:10 UTC**

Unity 是实时 3D 内容的领先平台。本场将揭秘 Unity 的可观测性专家如何构建一套集中式 [Prometheus](https://grafana.com/oss/prometheus/?pg=observabilitycon-2021-observability-at-scale-with-tomtom-unity-tripadvisor-snyk-and-citibank&plcmt=in-text) 服务，支撑 1,000 多个实例、超过 1.6 亿条 active series。高级产品经理 Ted Cordery 与高级软件工程师 Taylor Mutch 将分享 Unity 的生产可靠性与工程团队如何在不依赖私有网络连通性的前提下，用 Prometheus 大规模采集来自不同环境的指标。

> 💡 **译注**：这里说的「不依赖私有网络连通性」是整场分享最关键的约束。Prometheus 是拉取（pull）模型，采集端必须能主动访问目标；而 Unity 的 1,000 多个实例分散在不同环境、不同网段，很多环境根本不对外开放入站连接。于是问题从「Prometheus 能抓多少指标」变成了「怎么让跨环境的指标单向流出来」——通常要在每个环境内部署一个采集侧组件，由它主动向外推送（remote_write），而不是让中央 Prometheus 反向穿透网络。1.6 亿条 active series 这个数字之所以值得关注，是因为它直接决定了内存与索引规模：active series 是「最近一段时间内有新样本的时间序列」总数，它才是 Prometheus 真正的容量水位线，而不是实例数或采集点数。

## [用 Grafana Cloud 与 Prometheus 监控用户工作站](https://grafana.com/go/observabilitycon/2021/monitoring-workstations-prometheus-grafana-cloud/?pg=blog&plcmt=in-text)

**11 月 10 日（周三）12:35 PT，20:35 UTC**

疫情期间，越来越多组织选择[远程办公](https://grafana.com/blog/2020/03/12/how-to-work-from-home-effectively-tips-from-the-remote-first-grafana-labs-team/?pg=observabilitycon-2021-observability-at-scale-with-tomtom-unity-tripadvisor-snyk-and-citibank&plcmt=in-text)，而那些承担生产业务职能、需要满足严格 SLA 的工作站，一旦运行在受控网络之外，监控起来就相当棘手。在这场分享中，Ocrolus 的 TechOps 经理 Travis Johnson 将介绍这家金融科技平台如何借助 Grafana Cloud 与 Prometheus，从 1,000 多台用户工作站采集有价值的数据，并由此着手落地远程配置、访问控制与审计系统。

*想知道今年还有哪些内容？查看完整的 [ObservabilityCON 2021 日程](https://grafana.com/about/events/observabilitycon/2021/sessions/?pg=blog&plcmt=body-txt)！如果还没注册，[现在就免费报名](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=body-txt)，也别忘了报名我们关于 Prometheus 和 Loki 的[工作坊](https://grafana.com/about/events/observabilitycon/2021/workshops/?pg=observabilitycon-2021-observability-at-scale-with-tomtom-unity-tripadvisor-snyk-and-citibank&plcmt=in-text)。*

---

## 总结

- **看点在于「规模约束」而非「功能罗列」**：四场分享各自对应一个真实瓶颈——Unity 对应网络隔离下的集中采集，Ocrolus 对应终端不在受控网络内的监控，TomTom 对应团队自助与文化，圆桌对应组织级推广。
- **1.6 亿条 active series 是可以对照的标尺**。若你的 Prometheus 规模还停在百万级，Unity 遇到的选型问题（远程写、分片、租户边界）暂时不会成为你的瓶颈；反之则应优先解决写入路径。
- **拉取模型在跨网络时会失效**，这是 Unity 那场的关键前提。设计集中式采集时先决定「谁向外发起连接」，再谈存储与查询。
- **工作站监控与服务器监控不是同一类问题**：终端会离线、会换网络、由非运维人员使用，因此远程配置与审计能力比起指标种类更重要。
- **公告本身不含技术细节**，四场分享的实际内容需要看录像；本文的价值是给出选题地图与量级参照。
