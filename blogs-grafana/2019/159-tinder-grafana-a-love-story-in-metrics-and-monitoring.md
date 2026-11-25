# Tinder 与 Grafana：一段关于指标与监控的爱情故事

> 原文标题：Tinder & Grafana: A Love Story in Metrics and Monitoring
> 原文链接：https://grafana.com/blog/tinder-grafana-a-love-story-in-metrics-and-monitoring/
> 发布日期：2019-03-27

---

## 核心要点

- 2017 年 Tinder 约有 50 个微服务跑在 Amazon EC2 上，先把 CloudWatch 接成 Grafana 数据源，把分散的指标收拢到一个实时查看入口。
- 只起一台 Prometheus 拉全部服务指标，几个月后就开始零星丢点；改成「每个服务一套 Prometheus + 一套独立 dashboard」才跟上业务增速。
- 长周期指标没有靠调大 retention，而是单起一台归档 Prometheus 只拉关键指标，靠 auto-discovery 自动跟随服务增删。
- 迁到 Kubernetes 后用 Prometheus Operator 在 monitoring namespace 里管理实例，归档链路变成 sidecar → MySQL → EC2 上的归档服务器，再作为一个数据源暴露给 Grafana。
- 多集群、多环境的 dashboard 复制靠 Grafana HTTP API + Python（GrafanaLib）做自动化，不再人工点。

## 导读

这篇是 Tinder 可观测性团队在 GrafanaCon 2019 上的分享实录，回答的是一个很实际的问题：一个从 EC2 时代长起来、微服务从 50 个涨到几百个的团队，监控栈是怎么一步步改的。结论不是「换掉 Prometheus」，而是三次结构调整——单实例拆成每服务一实例、长周期数据独立归档、实例管理交给 Operator。读完你能拿到一条可复用的演进路径，也能看清每一步是被什么问题逼出来的：丢点、存储成本、环境复制。

---

Tinder 是全球最受欢迎的约会应用，每天产生超过 2600 万次匹配。但两年前，这家总部位于洛杉矶的公司要为自己寻找并落地一个完美的指标监控伙伴时，整个过程更像一场慢热的恋爱，而不是一场旋风式的浪漫。

"他们说罗马不是一天建成的。Tinder 的 Grafana 基础设施也一样，"Tinder 可观测性软件工程师 [Wenting Gong 在洛杉矶 GrafanaCon 2019 上对听众说](https://www.youtube.com/watch?v=BdgT4cTjpjQ&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=3)。（译注：同场会议的整体回顾见 [GrafanaCon L.A. recap: Grafana 6.0, LGTM and more](/blog/2019/03/19/grafanacon-l.a.-recap-grafana-6.0-lgtm-and-more/)。）

[Tinder](https://tinder.com/) 成立于 2012 年，如今已发展到 320 多名员工，并用 Grafana 监控数百个微服务，以及 Kubernetes 环境里的容器。

下面是 Tinder 与 Grafana 这段关系是怎么演进的。

## 第一印象：向右滑，选中 Grafana

2017 年，Tinder 约有 50 个微服务跑在 [Amazon EC2](https://aws.amazon.com/ec2/) 实例上，配套的是 CloudWatch 监控和 Elastic Load Balancer。云基础设施团队与可观测性团队坐到一起，开始搭建一套内部基础设施，用来监控 Tinder 所有服务的整体健康状况。

"因为一切都跑在 AWS 上，所以 AWS CloudWatch 能提供那些有用的指标，"Gong 说。"Grafana 是一个非常流行的开源工具，用来做应用与基础设施的数据分析和可视化，所以他们决定在这些实例、Elastic Load Balancer 以及 auto-scaling group 上启用 CloudWatch。"

通过从 CloudWatch 数据源（Grafana 原生支持）拉取指标，Grafana 让工程师可以直接查看和检查自己的服务指标，并把实时指标集中到一个地方。简单说，Tinder 看中了 Grafana 的"个人资料"，向右滑了一下，也很享受与这套监控系统早期的相处。

## 见家长：引入 Prometheus

没过多久，Tinder 的后端工程师就决定要更深入地了解 Grafana。他们想用它来监控服务的效能，建 dashboard 来追踪 P95 延迟或请求状态的变化。

在评估时序数据库的选项时，云基础设施团队考察了 OpenTSDB（"它需要 Hadoop，不适合我们的场景"，Gong 说）、Graphite（"作为开源方案很难扩展"）、InfluxDB（"它的集群功能是付费版本才有的"）以及 Nagios（"它落后了一代"）。

"Prometheus 没有上述任何一项明显的短板，而且它提供了很好的客户端库，开发者可以直接在代码里暴露应用指标，"Gong 说。"所以 Prometheus 对我们来说是最佳选择。"

他们启动了单台 [Prometheus](https://grafana.com/oss/prometheus/) 服务器来拉取 Tinder 所有服务的指标，并用 Grafana 监控服务级的市场指标以及 CloudWatch 的基础设施指标。但蜜月期没持续多久。

几个月之内，随着 Tinder 业务继续保持高速增长，后端工程师开始发现数据时不时会被丢弃。一台 Prometheus 服务器已经扛不住这个约会应用猛涨的服务量了。

解决办法是搭建一套更具扩展性的基础设施：给 Tinder 服务套件里的每个服务分配各自的 Prometheus 服务器，并在 Grafana 上为各个服务建立单独的 dashboard。这个方案不只让每个 Prometheus 服务器能根据对应服务的负载单独扩容，"而且因为启用了不同的 Prometheus 服务器和 recording rule，这套基础设施还提升了那些高频表达式和计算开销大的表达式的现有性能"，Gong 说。

## 认真起来：为长期数据做出承诺

当监控对 Tinder 的业务被证明有价值之后，后端团队希望能访问更长时间跨度的指标。

"我们之前每个服务只保留几天的指标，"Gong 解释道。"但（工程师）仍然想查看一些重要数据的历史指标。"

解决这个问题有两个选项。"一是延长 Tinder 所有 Prometheus 服务器的保留期（retention），这非常简单，"Gong 说。但由于并非所有数据都需要长期保留，"钱和资源会浪费在那些不必要的指标上"。

可观测性团队于是建议：单独启动一台 Prometheus 服务器，专门用于归档关键指标，工程师可以按需随时访问。

这台新建的服务器会从所有单独的 Prometheus 服务器拉取指标，并把自己作为单独的数据源暴露在 Grafana 上。"另外，我们在这台归档服务器里运行了数据自动发现（auto-discovery）服务，所以每当有新服务上线或某个服务被移除，数据源、target 和 endpoint 都会同步更新，归档服务器侧和 Grafana 侧都是如此，"Gong 说。

"虽然这种方式需要额外的配置，模块负责人也得理解并更新现有配置，"Gong 补充道，"但它帮我们更高效地使用资源和预算。"

> 💡 **译注**：为什么 Tinder 不干脆把 retention 调大？因为 Prometheus 的存储是本地 TSDB，保留期直接换算成磁盘和高 IO，而且是**全量**保留——为了看重数据的长期趋势，得把所有服务的所有指标一起多存几个月。把"长期"单独拆成一台归档实例，等于把保留策略从"一刀切"变成"按需挑选"：只有被归档实例拉走的那部分指标才付长期存储的钱，其余照旧只留几天。代价是两套配置、两套 target 发现要维护，所以 Gong 才强调模块负责人需要理解配置——这是用运维复杂度换成本效率。

## 同居：迁移到 Kubernetes

随着 Tinder 的微服务数量开始逼近数百，云基础设施团队决定是时候迁移到 Kubernetes 环境了，这能帮助工程师大规模地部署和管理应用。"这样一来，能给我们的开发者更高的交付速度、效率和敏捷度，也能帮我们省一些钱，"Gong 说。

结果就是，可观测性团队必须弄清楚如何在 Kubernetes 内部执行并支撑现有监控基础设施——这涉及不同集群、不同 namespace 里运行着不同服务。

因为开发者已经熟悉用 Prometheus 暴露应用指标，重新实现一套新系统并不合理。于是 Tinder 在监控 namespace 里部署了 [Prometheus Operator](https://coreos.com/blog/the-prometheus-operator.html)，由它在 Kubernetes 环境中管理、创建和配置 Prometheus 实例。"service monitor 会帮我们选出想要监控的 target，Prometheus 服务本身则从这些 service monitor 拉取指标，"Gong 说。"这个 Prometheus 服务的 endpoint 同样作为单独的 Prometheus 数据源暴露给 Grafana。"

在这个监控 namespace 里，还专门为归档指标搭了一个独立的 sidecar 服务，用来收集 Prometheus 数据并写入一个单独的 MySQL 数据库。"归档服务器跑在传统的 EC2 实例上，它会去查这些数据库结果、把目标指标拉进来，并把自己作为一个单独的 Prometheus 归档数据源暴露出去，"Gong 说。

那如果 Kubernetes 环境里出现紧急问题呢？可观测性团队为 Kube 集群本身也搭了一套监控系统。"我们在那个监控 namespace 里启动了若干 node exporter、一个 kube-state-metric exporter，并用一个独立的 Prometheus 节奏（cadence）去拉这些 Kube 相关指标，"Gong 说。"这个 Kube 相关的节奏同样是一个单独的 Grafana 数据源，用来画与 Kube 状态相关的图。"

Tinder 还用 Prometheus exporter 来监控 Elasticsearch、Kafka 等其他基础设施组件。

下图是这段演进最终落成的数据链路：指标源分散在 EC2 与 Kubernetes 两侧，各自被拉取，归档实例只挑关键指标长期留存，最后统一作为多个数据源接到 Grafana 上。

{{< figure src="/images/posts/grafana/159-tinder-grafana-a-love-story-in-metrics-and-monitoring/01-flow.svg" caption="Tinder 的监控链路：每个服务一套 Prometheus 负责短期指标，归档 Prometheus 只拉关键指标做长期留存，Grafana 侧看到的则是并列的多个数据源。" >}}

随着 Tinder 的基础设施在 Kubernetes 环境里稳定下来，工程师现在可以轻松地监控测试环境。"但对于相似模块的不同环境，要复制那些 dashboard，对我们的工程师来说很头疼，"Gong 说。

为了减少手工创建的工作量，Tinder 用上了 Grafana 支持的许多 API。Gong 说："我们借助 GrafanaLib，用 Python 开发了定制的 dashboard 自动化工具，基于一个 HTTP client wrapper，在需要为不同集群、不同环境复制相似 dashboard 时提供帮助。"

简单说，这是一段注定长久的关系。

[在 YouTube 上查看更多 GrafanaCon 2019 的演讲。](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr)

## 总结

- 演进的驱动力始终是"容量"而不是"功能"：单台 Prometheus 能撑起 50 个服务，撑不起几百个；扩到每服务一台之后，recording rule 反而顺带把高频表达式的性能拉了上来。
- 长周期存储的取舍值得抄：不要为了少数关键指标把全局 retention 调大，把"长期"做成一台只拉关键指标的归档实例，让存储成本跟着数据价值走。
- 归档方案不是没有代价：多一套 Prometheus、多一套 auto-discovery、多一份要同步的配置，模块负责人得配合改。省下的钱要用运维复杂度换。
- 迁到 Kubernetes 时不要换掉已有的指标体系：Tinder 保留 Prometheus，只把实例生命周期交给 Prometheus Operator，开发者的使用习惯被完整保留下来。
- 真正卡住日常效率的最后一个瓶颈往往是"复制"：多集群、多环境的 dashboard 手点不动，用 Grafana HTTP API 做成工具才是终局。
