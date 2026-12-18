# 合成监控入门——以及 Grafana Labs 对 worldPing 的全新迭代

> 原文标题：Intro to synthetic monitoring - and Grafana Labs’ new iteration on worldPing
> 原文链接：https://grafana.com/blog/intro-to-synthetic-monitoring-and-grafana-labs-new-iteration-on-worldping/
> 发布日期：2020-10-06

---

## 核心要点

- 合成监控（synthetic monitoring）从「外部视角」模拟用户访问，持续测试并告警应用的全球性能与可用性，补上白盒监控看不到的那一段。
- 白盒监控靠插桩（metrics/logs/traces）看系统内部，可见性上限完全由插桩程度决定；黑盒监控发请求、看响应，不需要改动应用。
- Grafana 的价值在于把黑盒与白盒数据放进同一张面板，拼出端到端的服务视图。
- worldPing 的继任者 **Synthetic Monitoring** 已在 Grafana Cloud 上线，相对 worldPing 有四项关键增强：每次检查同时采集 metrics 与 logs、数据直接写入用户自己的 Grafana Cloud 实例、扩展的黑盒 exporter 能力、原生告警。
- 数据落点是最大的行为差异：worldPing 写进专用时序库（数据隔离），Synthetic Monitoring 写进用户的 Grafana Cloud Prometheus 与 Loki，可与业务指标联查。

## 导读

这篇短文回答两个问题：合成监控到底在监控什么，以及 worldPing 换成 Synthetic Monitoring 之后有什么实质变化。前半部分是概念课——白盒看内部、黑盒看外部、两者结合才有端到端视图；后半部分是产品公告。真正值得记住的不是功能列表，而是一个架构决策：把探测结果从隔离的专用库搬进用户自己的 Prometheus 与 Loki，从此探测指标和业务指标可以在同一条 PromQL 里 join。读完你能判断自己该用哪种监控，以及迁移时最容易踩的坑在哪。

---

很多时候，我们关注的是「从组织视角看，一个服务跑得怎么样」。但如果换到用户视角，服务健康度监控又是什么样子？

今天，理解终端用户的体验，已经成为确保网站或应用正常工作的关键一环。一个无论在位置、负载还是连接类型下都表现良好的网站，不再是「锦上添花」，而是硬性要求。

这就是合成监控的用武之地。它持续地测试、存储应用的全球性能与可用性数据并据此告警，让你能定位问题、立即修复，并改善用户体验。

下面我们过一遍合成监控的基础，以及如何用 Grafana 主动监控终端用户体验。我们也邀请你在 10 月 7 日周三参加[一场关于合成监控的 webinar](https://grafana.com/go/webinar/introducing-synthetic-monitoring/?pg=blog&plcmt=body-txt)。

## 合成监控 101

一句话概括：合成监控通过主动监控你的服务，帮你理解用户体验、改善网站性能。它是观察系统与应用表现的最佳方式——方式是模拟用户体验。当你具备「由外向内」审视服务与应用的能力时，管理 SLA 与 SLO、确保整个环境的可用性都会更容易。借助合成监控，你能回答这类问题：

- 我的网站还活着吗？
- 此刻我的站点有多快？
- 关键事务能走通吗？
- 我的性能有多划算（cost-effective）？
- 如果出现变慢或失败，问题出在哪一段？

这类监控有很多实现方式，我们拆解其中最主流的几种思路——白盒监控与黑盒监控——以及它们为什么都重要。

### 白盒监控

从最高层面看，白盒监控让你洞察应用内部正在发生什么。它通过给应用插桩（metrics、logs、traces）来工作，因此你既能从高层了解系统表现，也能深入钻取应用内部、理解各个内部组件之间的交互。

白盒监控在监控运维指标时尤其有用。举例来说，如果你发现数据库集群的某个节点掉线或存储快满了，可以钻进去判断是不是这个数据库在拖慢整个系统。

不过在这种思路下，得由开发者自己给应用插桩，确保它吐出想要的 metrics、logs 和/或 traces，并且细节足够刻画应用行为。可见性的上限，只取决于应用里加了多少插桩。

> 💡 **译注**：这就是白盒监控的根本约束——它是一份「自证」。应用没上报的东西，你永远看不到；而决定上报什么的是写代码的人，不是运维的人。实践中这会带来两个典型后果：一是新增依赖（比如换了个消息队列客户端）默认是黑盒，不补插桩就没有它的指标；二是插桩本身有成本（CPU、内存、网络、基数），于是「可见性」和「开销」变成必须一起权衡的一对，这也是后来 OpenTelemetry 采样与基数治理存在的理由。

### 黑盒监控

白盒监控很擅长让你看清应用内部，却给不了用户实际体验的完整图景——黑盒监控由此登场。黑盒监控提供的是应用行为的「外部视图」：通过发送请求并分析返回的响应来监控服务。

黑盒监控很适合做简单的 A/B 测试，你可以持续探测服务是否在线，并比较不同用户之间的体验差异。

黑盒监控另一个特别有用的场景是网络请求，因为一次请求的过程里有好几个阶段都可能出错或变慢。黑盒监控提供的可见性，让事情出问题时你能快速排查一大类故障模式、更快定位原因。

这种思路的主要好处之一，是不需要对应用做任何改动、也不需要额外搭建。这一点很重要：总有些系统你控制不了，或者加不了更多插桩，但仍然需要观察它在发生什么。黑盒监控能轻松做到——需要的只是一个能发请求、记录结果的监控软件。

### 在 Grafana 里结合黑盒与白盒监控

把白盒与黑盒监控结合起来，效果最好。这正是 Grafana 真正出彩的地方：它允许用户把黑盒数据与其他监控数据放进同一张面板，从而获得服务表现的完整端到端视图。

![黑盒监控从外部发探测请求、只看到响应；白盒监控从内部插桩上报 metrics/logs/traces。两者汇进同一张 Grafana 面板，才拼出端到端视图。](/images/posts/grafana/514-intro-to-synthetic-monitoring-and-grafana-labs-new-iteration-on-worldping/01-blackbox-whitebox.svg)

## Grafana Labs 的合成监控

如果你在用 Grafana，或者五月份参加过 GrafanaCONline，那你大概对 worldPing 不陌生——那是我们那个开源插件，用来监控你的互联网应用的性能与可用性。过去几年我们对 worldPing 做了不少重要改进，最近又推出了最新一代产品 [Synthetic Monitoring](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app?pg=intro-to-synthetic-monitoring-and-grafana-labs-new-iteration-on-worldping&plcmt=in-text)，现已在 Grafana Cloud 中可用。

相比 worldPing，Synthetic Monitoring 的重点是降低复杂度、充分利用 Grafana Cloud 的能力。worldPing 上你喜欢的那些东西在 Synthetic Monitoring 里都有，而且被增强成了更健壮的合成监控体验。其中一些关键增强包括：

**1. 每次检查同时采集 metrics 与 logs：** 用 worldPing 时，我们经常收到客户求助，希望排查他们所监控 endpoint 的问题，好彻底搞清一次检查为什么失败。Synthetic Monitoring 不一样：每次检查运行时会同时采集 metrics 和 logs，并发布到用户自己的 Grafana Cloud 服务里。Metrics 发布到 Grafana Cloud Prometheus，logs 发布到 Grafana Cloud Loki。加上检查日志之后，用户手上的数据更多，排障效率也更高。

**2. 数据存储在 Grafana Cloud 中：** worldPing 把指标存进一个专用时序数据库，意味着这些数据是隔离的，只包含 worldPing 自己的数据。而在 Synthetic Monitoring 里，数据被直接推入用户自己的 Grafana Cloud logs 与 metrics 实例。

**3. 扩展的黑盒监控能力：** 借助新的 blackbox exporter，用户能拿到关键指标，例如 SSL 证书过期时间，以及基于 TCP 与 HTTP 的检查、Ping 与 DNS 检查。

**4. 告警：** Synthetic Monitoring 允许用户按自己定义的阈值创建告警，并利用 Grafana 众多的通知渠道，确保这些告警能送到该看到的人手里。

> 💡 **译注**：第 1 点和第 2 点合起来才是真正的架构变化，不只是「多了日志」。worldPing 时代，探测数据待在一个与业务指标物理隔离的库里，想回答「这次探测失败是否发生在发布之后、是否只影响某个 region 的用户」，得在两个数据源之间手工对时间。数据落进用户自己的 Prometheus / Loki 后，探测指标获得了业务指标的 label（instance、job、region），一条 PromQL 就能把 `probe_success` 和发布相关的指标 join 起来。代价是数据保留期与成本归用户自己管——这也是从 worldPing 迁移时最需要重新算账的一项。

这些只是 Synthetic Monitoring 提供的新能力中的一部分。

## 本周进一步了解 Grafana Labs 的 Synthetic Monitoring

如果你现在在用 worldPing，或者想更多了解 Synthetic Monitoring，我们建议你参加 10 月 7 日周三的 webinar：[Introducing Synthetic Monitoring](https://grafana.com/go/webinar/introducing-synthetic-monitoring/?pg=blog&plcmt=body-txt)。

对现有的 worldPing 用户，你会了解到：

- Synthetic Monitoring 里额外可用、而 worldPing 没有的功能
- 如何把检查从 worldPing 迁移到 Synthetic Monitoring
- worldPing 与 Synthetic Monitoring 在计费上的差异

在这场互动式 webinar 里，我们还会带你走一遍上手流程，并完整演示 Synthetic Monitoring，让你亲眼看到它有多易用、多可定制。

## 总结

- **两种监控是互补而不是替代**：白盒给你「内部为什么慢」，黑盒给你「用户实际感受到什么」，只有合并到同一张面板才构成端到端视图。
- **黑盒监控的杀手锏是零侵入**：不改应用、不加插桩，适合你不拥有的系统；代价是只能看到响应，看不到内部因果。
- **worldPing → Synthetic Monitoring 的核心变化在数据落点**：从隔离的专用时序库改为用户的 Grafana Cloud Prometheus + Loki，换来与业务指标联查的能力，也把保留期与成本的账交回用户。
- **每次检查带日志解决了「检查失败但不知道为什么」**：metrics 说明失败了，logs 说明失败在哪一步（DNS、TLS、TCP、HTTP 响应体），这是排障效率提升的直接来源。
- **迁移时要重点核对两件事**：检查项如何搬过去，以及计费模型从 worldPing 到 Synthetic Monitoring 的差异——这也是 webinar 专门列出的议题。
