# GrafanaCONline 第六天回顾：Loki 日志新进展、用 Grafana 监控高性能计算、Grafana Labs 的商业版图，以及更多

> 原文标题：GrafanaCONline Day 6 recap: The latest on Loki for logs, Grafana for monitoring high performance computing, the business of Grafana Labs, and more!
> 原文链接：https://grafana.com/blog/grafanaconline-day-6-recap-the-latest-on-loki-for-logs-grafana-for-monitoring-high-performance-computing-the-business-of-grafana-labs-and-more/
> 发布日期：2021-06-22

---

## 核心要点

- Loki 自 v2.0 起补齐了自定义保留与删除、用 promtail 抓取 Windows Event log、多行日志三项能力；recording rules 仍是实验特性，但已能把日志查询结果写成真正的 Prometheus 指标。
- NCSA 用 Grafana 提供项目存储、队列利用率、作业、作业规模分析四类 dashboard，让科学家与后端工程师在同一处看到全部指标，并借此用上趋势告警，替代了「开多个标签页看不同厂商面板」的做法。
- Salesforce 只用一个 dashboard 承载 5000+ 条表达式与阈值配置，由各服务 owner 自行维护，支撑服务健康分析、自动修复与自动扩缩容。
- Jenkins X 团队用 Prometheus + Loki + Tempo 采集持续交付指标（CD Indicators），并用 Helm 在 Kubernetes 上部署 Grafana，其中一块面板同时混用多个数据源。
- Grafana Labs 员工数从「2020 年底 200 人」的预测提前达标到约 400 人，CEO Raj Dutt 在本届大会闭幕演讲中宣布收购负载测试初创公司 k6。

## 导读

这是 GrafanaCONline 2021 第六天（周四场）的议程回顾，回答的是「这四场分享各自讲了什么、值不值得回看」。四场内容跨度很大：Loki 的日志能力补课与 LogQL 的用法、Jenkins X 上的持续交付指标、NCSA 用 Grafana 监控高性能计算设施、Salesforce 用一个 dashboard 覆盖全公司服务健康，最后以 CEO 的公司进展和 k6 收购消息收尾。读完你能快速判断哪一场与自己的场景相关，也能拿到 2021 年年中 Grafana 生态的关键事实：Loki 2.x 的能力边界、recording rules 的实验状态、以及 Grafana Labs 的规模与产品组合走向。

---

[GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text) 已经落幕！感谢每一位收看直播的观众，也感谢所有登台的演讲嘉宾。如果你想重温某个瞬间，[视频回放现已上线](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text)。

如果你错过了周四的几场演讲，下面是大会第六天你漏掉的内容：

## [用 Grafana Loki 处理日志：花得更少，得到更多](https://grafana.com/go/grafanaconline/2021/loki/?pg=blog&plcmt=in-text)

软件工程师 Danny Kopping 开场先解释了 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 的几项优势：成本低；查询语言对用过 PromQL 的人来说毫不陌生；与 Grafana 深度集成。自去年 Loki v2.0 发布以来，新增的能力包括自定义保留与删除、用 promtail 抓取 Windows Event log 并送入 Loki，以及对多行日志的支持。Kopping 演示了 recording rules——这是一个实验性特性，可以把针对日志的指标查询跑出来，产出真正的 Prometheus 指标。随后资深软件工程师 Cyril Tovena 接棒，讲 LogQL（Loki 的查询语言）以及如何用它从日志里挖出更多东西。他列举了几个有意思的用例，最后展望了 LogQL 的未来。如果你所在的是大公司，产品经理 Jen Villa 讲了要把 Loki 体验交付到最终用户手里需要哪些工作——无论是自建，还是走 [Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=blog&plcmt=in-text)。软件工程师 Levente Balogh 做了现场演示。

本场回放见[这里](https://grafana.com/go/grafanaconline/2021/loki/?pg=blog&plcmt=in-text)。

> 💡 **译注**：recording rules 之所以值得单独拿出来讲，是因为它改变了 Loki 的成本结构。Loki 的设计前提是「只索引标签、不索引正文」，所以每次 LogQL 聚合查询都要真的把时间范围内的日志块扫一遍——日志量越大，仪表盘越慢，而且每次刷新都要重扫。recording rules 让这类聚合按固定周期预先算好、以 Prometheus 指标的形式存下来，面板改成查询这些指标，于是重复查询的代价从「扫日志」降到「读时序」，还能直接被原有的 Prometheus 告警规则复用。它当时仍是实验特性，意味着规则语法和存储格式都可能变，不宜直接压在生产的关键路径上。

## [在开源云原生 CI/CD 项目 Jenkins X 中用 Grafana 可视化持续交付指标](https://grafana.com/go/grafanaconline/2021/jenkinsx-grafana/?pg=blog&plcmt=in-text)

Dailymotion 首席工程师、[Jenkins X](https://jenkins-x.io/) 项目贡献者 Vincent Behar 分享了他们公司如何把 Jenkins X——一个构建在 Kubernetes 之上的开源云原生持续交付平台——和 Grafana 一起使用。他解释了团队怎样使用 Prometheus、Loki 和 Tempo，并展示了几块 dashboard，其中一块同时混用多个数据源。Behar 讲了持续交付指标（Continuous Delivery Indicators）的重要性、它们到底度量什么，然后分享了自己团队如何采集、存储和可视化这些指标。他还拆解了 Dailymotion 用 Helm 和 Kubernetes 部署 Grafana 的方式。

本场回放见[这里](https://grafana.com/go/grafanaconline/2021/jenkinsx-grafana/?pg=blog&plcmt=in-text)。

## [用 Grafana 增强高性能计算基础设施的可观测性](https://grafana.com/go/grafanaconline/2021/hpc-grafana/?pg=blog&plcmt=in-text)

来自美国国家超级计算应用中心（NCSA，原文写作 NSCA）的资深 HPC 存储工程师 J.D. Maloney 讲了高性能计算（HPC），以及疫情初期该中心如何让科学家和研究人员使用他们的系统去模拟药物有效性、建模 COVID-19 的传播。他介绍了这套复杂的 HPC 基础设施长什么样，以及 Grafana 如何同时帮到 NCSA 的用户和中心自己的工程师。比如，科学家们使用项目存储 dashboard，让研究团队看到自己在 NCSA 文件系统上的存储占用，从而有效地管理配额；他们还依赖队列利用率 dashboard、作业 dashboard 和作业规模分析——他提到这些反馈非常正面。他解释了 Grafana 如何帮助后端工程师集中指标、提升系统可见性，以及如何让他们用上基于趋势的告警。他强调的关键收益之一是：所有数据都能在一个地方看到，而不必在多个标签页之间切换、逐个查看不同厂商的 dashboard。

本场回放见[这里](https://grafana.com/go/grafanaconline/2021/hpc-grafana/?pg=blog&plcmt=in-text)。

> 💡 **译注**：HPC 集群的可观测性和互联网服务差别很大。这里的「作业」不是几毫秒的 HTTP 请求，而是可能跑几天、占满几千个核的 MPI 任务；「队列利用率」决定了下一次能排进多少活；「项目存储占用」直接对应经费和配额。也正因为作业生命周期长，静态阈值告警几乎没用（CPU 打满是常态），必须看趋势——这就是 Maloney 强调 trend-based alerting 的原因；而把多家厂商的监控面板收敛到一个视图，本质上是让科学家不必为了看一眼队列去学四套界面。

## [用 Grafana Stack 可视化并管理整体服务健康与告警](https://grafana.com/go/grafanaconline/2021/salesforce-grafana-stack/?pg=blog&plcmt=in-text)

云软件公司 Salesforce 借助 Grafana 的 dashboard、Prometheus、Loki 和各类插件来监控服务健康，并在全公司范围内产出产品可用性洞察。产品管理高级总监 Frances Zhao-Perez 开场介绍了 Salesforce 的可观测性产品组合，其中包括用 Grafana Labs 的云原生方案来支撑低延迟告警，并服务于自动修复和自动扩缩容。首席软件工程师 Pavan Rangavajhala 接着讲 Salesforce 如何用 Grafana 得出服务健康洞察。他走了一遍服务健康分析的生命周期，并指出 Salesforce 有**一块** dashboard，跑在约 5000+ 条彼此不同的表达式和阈值配置之上，这些配置由各服务的 owner 自己维护。他还解释了 Grafana 如何帮助公司构建能在大规模下工作的动态、复杂 dashboard。

首席软件工程师 Sanjana Chandrashekar 随后讲了 Salesforce 的「超本地可观测性」（hyperlocal observability）——一套后端侧的开源与云原生可观测性工具集合。Chandrashekar 谈了团队为什么要自研自动化工具，以及这些工具在不同 dashboard 场景下带来的收益：模板化、版本化、可扩展性和集成能力。

接下来是软件架构师 John O'Brien，他专注性能领域。他梳理了三个 Grafana dashboard 用例：趋势、健康检查、性能监控。

演讲最后出场的是负责 Salesforce Commerce Cloud 的软件工程经理 Joe Pallotta。他演示了团队用来有效监控平台上客户性能的一块主要 dashboard，并解释了他们是**刻意**这样设计 dashboard 的：让关键洞察尽可能快地渲染出来。

本场回放见[这里](https://grafana.com/go/grafanaconline/2021/salesforce-grafana-stack/?pg=blog&plcmt=in-text)。

## [Grafana Labs 的商业版图](https://grafana.com/go/grafanaconline/2021/business-of-grafana-labs/?pg=blog&plcmt=in-text)

Grafana Labs CEO 兼联合创始人 Raj Dutt 用一场公司进展汇报为 GrafanaCONline 2021 收官。他说这是「丰收的一年」：团队在扩张，Grafana Labs 开源项目的采用在加速，营收走势良好，商业产品也在增长。他提到上一届 GrafanaCONline 上曾预测公司到 2020 年底会有 200 名员工——这个数字不仅提前达成，如今全球已经有约 400 名 Grafanista。（[而且我们还在招人！](https://grafana.com/about/careers/?pg=blog&plcmt=in-text)）Dutt 介绍了 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=in-text)、[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 和 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 的采用情况，并强调公司营收增长超出了预期。他谈到不断演进的 Grafana Stack、Grafana 对「可组合」与「选择权」的坚持，也提到团队在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 和 [Free Forever 免费套餐](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)上的投入。

最后，他放出一个大消息：Grafana Labs 收购了负载测试初创公司 k6。多年来，Grafana Labs 一直是 k6 开源工具的拥趸——它让用户在软件进入生产之前就能做测试。Dutt 表示，借这次收购，Grafana 社区和客户可以期待这套栈上会加入一些有意思的能力。

本场回放见[这里](https://grafana.com/go/grafanaconline/2021/business-of-grafana-labs/?pg=blog&plcmt=in-text)。

完整的 GrafanaCONline 2021 日程可以[在这里](https://grafana.com/about/events/grafanacon/2021/sessions/?pg=blog&plcmt=in-text)重温。

另外别忘了，你随时可以在 Slack 上与 Grafana 社区交流、获取 Grafana Labs 团队的最新动态。注册入口在[这里](https://slack.grafana.com/?pg=blog&plcmt=in-text)。

---

## 总结

- **Loki 的定位是「便宜的日志」而不是「全功能日志分析」**：标签索引 + 预计算 recording rules 的组合，是为「日志很多、预算有限」的场景设计的；要临时深挖正文，仍然要接受一次全量扫描的延迟。
- **Grafana 的价值在「收敛」而不在「多画几张图」**：NCSA 和 Salesforce 的案例都在讲同一件事——把分散在不同厂商、不同标签页里的信号放进一个视图，人才可能做出判断。
- **单块 dashboard 的规模上限很现实**：Salesforce 的 5000+ 表达式是靠「服务 owner 自己维护配置 + 自研模板化/版本化工具」撑住的，没有这套治理机制，大面板会退化成没人敢改的黑盒。
- **HPC 场景要看趋势，不能只看阈值**：作业周期以天计，资源打满是常态，静态阈值会持续误报。
- **收购 k6 补的是「生产之前」这一段**：Grafana 原有的栈覆盖运行时的 metrics/logs/traces，k6 把负载测试拉进同一个生态，形成从压测到观测的闭环。
