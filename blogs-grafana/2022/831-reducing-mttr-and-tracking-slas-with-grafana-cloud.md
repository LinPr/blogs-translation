# 用 Grafana Cloud 降低 MTTR 并追踪 SLA：TomTom 的可观测性文化建设

> 原文标题：Reducing MTTR and tracking SLAs with Grafana Cloud
> 原文链接：https://grafana.com/blog/reducing-mttr-and-tracking-slas-with-grafana-cloud/
> 发布日期：2022-01-11

---

## 核心要点

- TomTom 通过 API 与 SDK 对外开放了 19 万亿条路径与位置数据点，这些接口的运维压力直接落在开发者与 SRE 团队身上。
- 把原本分散在 Prometheus 等多个监控工具里的业务指标收敛到 Grafana Cloud 的单一仪表盘，从问题提出到第一个业务大盘上线只用了 **两周**。
- 该业务大盘同时承担三件事：端到端业务视图、事故处理、SLA 追踪，并成为每周技术运营评审（technical operational review）的讨论起点。
- 团队随后引入 synthetic monitoring，用来覆盖内部 9 套工具「不是所有人都有权限」造成的可见性盲区，并把指标嵌回已有 Grafana 大盘。
- 下一步是把可观测性扩展到事故响应（incident response）与分布式追踪，正在做把数据接入 Grafana Tempo 的 PoC。

## 导读

这是一篇来自 ObservabilityCON 2021 演讲的实践记录：TomTom 的 SRE 团队如何用 Grafana Cloud 把「各团队各有一套互相矛盾的监控视图」变成可共享的统一视图。文章的关键不在工具本身，而在于仪表盘如何被嵌入组织流程——每周技术运营评审、跨团队知识分享、以及用大盘对齐「什么是服务的正常行为」。读完之后，你能拿走一条可复制的路径：先统一数据源做一张端到端业务大盘，再用它驱动协作，最后用 synthetic monitoring 补齐外部视角。

---

吸引并留住顶尖开发者，是当下很多公司的头号优先级，位置技术公司 [TomTom](https://www.tomtom.com/en_us/) 也不例外。TomTom 既是全球最大开发者社区的构建者，也是数千名开发者的雇主，因此它始终在寻找对开发者友好的工具，让员工感到高效、专注、有成就感。

在最近的 [ObservabilityCon 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 演讲[《TomTom 如何用 Grafana Cloud 构建以可观测性为中心的文化来改善开发者体验》](https://grafana.com/go/observabilitycon/2021/observability-centric-culture-tomtom/?pg=blog&plcmt=in-text)中，站点可靠性工程师（SRE）Carl Meert 分享了 TomTom 的开发者团队如何因落地 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 而受益：从[降低 MTTR](https://grafana.com/go/webinar/opinionated-observability-stack-prometheus-loki-tempo/?pg=blog&plcmt=in-text)，到通过基于 Grafana 仪表盘的知识分享会培养同袍情谊。

> 💡 **译注**：MTTR（Mean Time To Recovery / Repair，平均恢复时间）衡量的是「从故障发生到服务恢复」的平均耗时。它之所以常被当作可观测性投入的 ROI 指标，是因为它把所有环节——发现、定位、协作、修复——压缩成一个可感知的数字；单看监控覆盖率很难向业务方证明价值，而 MTTR 下降可以直接对应到故障窗口变短、SLA 违约风险变低。

## 用 Grafana Cloud 降低 MTTR

TomTom 通过 API 与 SDK 对外开放了 19 万亿条路径（routing）与位置数据点，正是这些数据撑起了它庞大的开发者社区。开发、维护并部署这些 API 端点，对 TomTom 的开发者来说是巨大的工作量；而支撑他们的是 Meert 所在的 SRE 团队，其使命是为这些开发者提供可观测性与可靠性方面的专业能力。

几年前，这个团队开始寻找降低 MTTR 的办法。当时他们并没有跨服务、跨团队的全局可见性。「不同的工程团队对自己负责的服务各自有一些视图，但这些视图没法共享，」Meert 说，「有的团队用 [Prometheus](https://prometheus.io/)，有的用别的监控工具，而且常常互相矛盾。这其实是个大问题。」

他们提升可见性的第一步是什么？引入 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，把各类业务指标统一管理与可视化。「把这么多不同的数据源接到同一张仪表盘上，没花多少时间和精力，」Meert 说，「从提出命题到第一个业务大盘跑起来，总共两周。」这张大盘提供了业务服务的端到端视图，并直接用于事故处理与 SLA 追踪。

*上图：TomTom 的业务大盘，追踪 SLA、blackbox 监控指标与服务状态。*

下图概括了这次整合前后，各团队数据源与 Grafana Cloud 之间的关系变化：

![整合前每个团队各自持有互不相通的监控视图；整合后 Prometheus 等数据源与 blackbox 探针统一汇入 Grafana Cloud，由同一张业务大盘承载 SLA 追踪、事故处理与周会评审。](/images/posts/grafana/831-reducing-mttr-and-tracking-slas-with-grafana-cloud/01-stack.svg)

## 用仪表盘促进协作

业务大盘就位之后，TomTom 团队决定引入每周的技术运营评审（technical operational review）。这类会议定期把各团队聚在一起，讨论各类客户体验指标，并以 Grafana 作为分析性能表现的起点。

*上图：TomTom 的技术运营评审仪表盘，可视化客户体验指标，并把服务的正常行为映射出来，以便识别异常。*

Meert 说，这对 TomTom 的工程师是极大的收益。「他们能了解自己服务的正常行为是什么样；一旦出现异常，就可以顺着往下深挖并展开讨论。」工程师们互相帮忙，这也是知识分享的机会。而且由于所有仪表盘都构建在 Grafana Cloud 上，它们天然可共享。

## 落地 synthetic monitoring，实现完整可见性

引入 Grafana Cloud 后不久，Meert 的团队就开始研究 [synthetic monitoring](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=blog&plcmt=in-text)。「在 TomTom，我们有九套不同的工具，但不是每个人都能访问这些工具，所以我们在那部分还有可见性缺口，」Meert 说。如今开发者团队已经在用 Grafana Cloud 的 synthetic monitoring 能力，从把指标嵌入已有的 Grafana 仪表盘，到用 [Grafana as code](https://grafana.com/blog/2020/02/26/how-to-configure-grafana-as-code/?pg=reducing-mttr-and-tracking-slas-with-grafana-cloud&plcmt=in-text) 管理配置。

> 💡 **译注**：synthetic monitoring（合成监控）是从外部主动「探针式」发起请求，验证服务是否可达、响应是否正常，与只能观察真实流量的应用监控互补。它之所以重要，是因为它站在用户视角：即使内部指标一切正常，只要 DNS、证书、负载均衡或边缘网络出问题，真实用户已经受影响，而合成探针会先一步发现。

靠 Grafana Cloud 追踪 SLA、降低 MTTR，并在 TomTom 培育出以可观测性为中心的文化之后，Meert 已经在看下一步了。除了把用例扩展到事故响应之外，「我们还在分布式追踪上做了很多事，正在做一个把数据接入 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 的概念验证，」Meert 说。

他毫不怀疑还有更多能力值得纳入：「我们总能看到新功能不断出现，这对我们来说既是惊喜，也是很好的体验。」

*想进一步了解 TomTom 每周的技术运营评审、看到更多仪表盘，可以[观看完整演讲](https://grafana.com/go/observabilitycon/2021/observability-centric-culture-tomtom/?pg=reducing-mttr-and-tracking-slas-with-grafana-cloud&plcmt=in-text)。ObservabilityCON 2021 的全部场次现已[支持点播](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text)。*

*想了解更多 Grafana Cloud？我们提供慷慨的永久免费额度，以及适配各种用例的方案——[立即注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)！*

---

## 总结

- **先统一数据源，再谈可视化**：TomTom 真正的瓶颈不是「缺监控」，而是每个团队各自一套、彼此矛盾且不可共享的视图；把数据汇聚到 Grafana Cloud 之后，两周就产出了第一张端到端业务大盘。
- **仪表盘要嵌进流程才会产生价值**：每周技术运营评审以 Grafana 为讨论起点，工程师借机学习「自己服务的正常行为基线」，异常才有参照物；共享大盘同时承担了事故处理与 SLA 追踪。
- **内部工具的权限边界就是可见性盲区**：TomTom 内部有九套工具，但并非人人可访问，这正是他们引入 synthetic monitoring 的直接动因——用外部探针视角补齐「谁都能看」的观测入口。
- **合成监控与 SLA 追踪是两条互补的线**：前者从用户视角验证可达性与体验，后者用契约数字约束服务质量；两者共用同一套大盘，避免结论互相打架。
- **可观测性的推进是有顺序的**：指标统一 → 流程嵌入 → 外部探针 → 分布式追踪（Tempo PoC），每一步都建立在上一步已经产生组织共识的基础上。

一句话概括：降低 MTTR 的关键不是换一个更强的后端，而是让所有人看同一块屏幕，并让这块屏幕进入每周的例会日程。
