# Hiya 如何迁移到 Grafana Cloud：降成本，同时拿回对指标的控制权

> 原文标题：How Hiya migrated to Grafana Cloud to cut costs and gain control over its metrics
> 原文链接：https://grafana.com/blog/how-hiya-migrated-to-grafana-cloud-to-cut-costs-and-gain-control-over-its-metrics/
> 发布日期：2020-06-05

---

## 核心要点

- Hiya 从一家商业监控厂商整体迁到 Grafana Cloud Hosted Prometheus，迁移在一个季度内完成。
- 选择 Cortex 而非 Thanos 的关键理由：Thanos 是加在既有 Prometheus 之上的一层，Cortex 本身就是为大规模设计的写入后端。
- 迁移后活跃 series 从约 56 万降到约 40 万，减少约 29%，靠的就是 remote write 规则过滤与降采样聚合。
- 节省来自「按实际计费的指标做审计」：用 PromQL 或 Prometheus API 找出 cardinality 最高的指标和发布 series 最多的服务，再定点裁剪。
- 两个实施坑：Kubernetes cron job 的指标迁到 Prometheus 体系需要补 Pushgateway；团队从点选式界面转到 PromQL 需要大量培训。
- 告警是新方案早期的短板，Hiya 通过提前拿到 Cortex Ruler 与 Hosted Alertmanager 才复刻出原 Prometheus 告警的能力。

## 导读

这是一篇用户迁移案例，回答的是一个很具体的问题：当一个 Kubernetes 重度用户被商业监控产品的计费和「不能过滤指标」逼到墙角时，换成 Prometheus + Grafana Cloud 到底能解决什么、又要付出什么。结论是成本确实降了，但真正的收益是拿回了控制权——能在指标离开自己集群之前就过滤、聚合、裁剪，而不是把一切都推上去再付钱。读完你能看到一个完整迁移的检查清单：迁什么（面板、告警、历史数据）、哪里会卡（Pushgateway、PromQL 门槛、告警能力对齐）、以及怎么用 cardinality 审计把账单压下来。

---

去年，一家为全球 120 多万用户提供来电识别与骚扰拦截服务、客户包括多家全球顶级运营商、OEM 与企业的公司，需要对自己的监控服务做些改变时，他们找到了 Grafana Labs。

Hiya 成立于 2016 年，从一开始就是一家以容器为中心的 Kubernetes 公司。「拥有一套拥抱容器化的技术栈对我们至关重要，」Hiya 核心技术团队的高级软件工程师 Jake Utley 说。

两年多前，一群工程师开始使用 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-hiya-migrated-to-grafana-cloud-to-cut-costs-and-gain-control-over-its-metrics&plcmt=in-text)，而公司其余部分仍依赖某个厂商产品做监控。这群人最初切换，是因为他们负责 Hiya 很大一部分指标，而用现有厂商产品维持成本一直很吃力。

时间快进到 2019 年。这些工程师对 Prometheus 非常满意，同时对全公司仍在使用的那个服务越来越不满。「我们不断发现，用现有方案无法获得我们想要的对指标的控制权，」Utley 说，「我们想要能过滤或聚合指标的工具，这样就能维持一个更小的指标集合。没有这个能力，我们就只能把所有东西都吞进来，不管用不用得上。」

是时候做一次全公司范围的切换了。

## 找来 Grafana Labs

Hiya 选择 Grafana Labs 的 Grafana Cloud Hosted Prometheus，有几个原因。首先，Utley 说，他们认为 Prometheus 与 Grafana 的组合在监控 Kubernetes 集群与容器这件事上是行业标准。

他们也喜欢 Prometheus 提供的那种控制力和透明度，那是原来那个服务没有的。「我们希望能查看自己的信息，并从上到下地理解它，」高级软件工程师 Dan Sabath 说。

与其他主流指标采集方案相比，Utley 喜欢的一点是可以直接查询本地的 Prometheus。「你可以使用复杂的 remote write 规则，在指标从 Prometheus 发往外部系统时对它们做过滤或改写，」他说，「这种控制力正是我们想要的。没有它，我们就得去找那些已经很忙的工程团队，请他们在自己的应用里做这些琐碎改动。作为组织内的一个中央工程团队，我们希望自己来控制这些改动，而不是去微观管理其他团队。」

但既然要把指标从 Prometheus 发到另一个系统，Hiya 面临的大问题就变成了：「从这儿往哪儿走？」

Utley 说，为了给 Prometheus 做扩展，他们考虑过在内部运行 Cortex 或 Thanos（两个提供水平可扩展、兼容 Prometheus 的监控系统的开源项目），也考虑过其他供应商，但最终认为 Grafana Cloud「最符合我们想达成的目标」。

确实，对 Hiya 来说，关键卖点之一是 Grafana Cloud 由 Cortex 驱动。「我们可以坚持用开源工具，需要时能做深入的代码审计，也能依靠社区，」Utley 解释，「而且，」他说，「我们不必操心管理和理解所有的基础设施。」

Hiya 团队还被 Cortex 的几个关键特性吸引：有一个地方存放全部数据；能对冗余副本做去重；能拥有任意长度的时间线。

但真正的改变在于，Cortex「补上了大多数 Prometheus 部署缺失的那一环：跨多个集群和区域的统一操作视图」，Sabath 说。

以前，Hiya 一直以 HA 对（HA pair）的方式运行——这是 Prometheus 的标准做法——这意味着每次查询，结果可能因为命中的是哪一个 Prometheus 而不同。「我们的时间线有限，所有数据都在磁盘上，而且不得不查询多个 Prometheus，这很烦人，」Utley 说。

Thanos 和 Cortex 都对此有解决方案，Utley 觉得 Thanos 跑起来似乎更简单，因此它最初是 Hiya 的首选。但当他深入研究 Cortex 的工作方式后改变了主意：「它是为处理超大规模而构建的，而 Thanos 是构建在既有的一组 Prometheus 之上的一层。如果我们要把数据发到外部供应商，那我们会更愿意用 Cortex。」

下图示意迁移后的数据流向：

{{< figure src="/images/posts/grafana/431-how-hiya-migrated-to-grafana-cloud-to-cut-costs-and-gain-control-over-its-metrics/01-migration-flow.svg" caption="Hiya 迁移后的写入链路：应用暴露 Prometheus 端点、cron job 经 Pushgateway 补齐，指标在 remote write 阶段就被过滤与聚合，再进入 Grafana Cloud 的 Cortex。" >}}

> 💡 **译注**：这里的分歧点不是性能参数，而是「数据主权在哪一侧」。Thanos 的 Sidecar/Receive 模式假定你已经有了一堆 Prometheus，它只是在上面加查询层，历史数据仍在你的对象存储里、写入仍由你的 Prometheus 承担；Cortex 假定客户端只负责 remote write，存储、去重、分片、长保留全在服务端。Hiya 的诉求是「把数据发出去之后不再管基础设施」，所以只能选后者。代价也很直接：查询延迟与可用性从此绑在供应商身上，本地 Prometheus 只保留很短的数据窗口。

## 实施细节

Hiya 在实施阶段遇到两个大挑战：最大的一个，是把多年积累的面板、告警、指标、遗留服务和遗留面板从原厂商迁到 Prometheus。为迁移初期的面板编写自动化脚本，是 Hiya 能在一个季度内完成向 Grafana Cloud 迁移的主要原因。

另一个问题出在 cron job 指标上。此前存在一个非常直接的集成，让 Hiya 所有 Kubernetes cron job 都能以某种方式实现，直接把任务结束时的指标发给服务提供商。对于大多数非 cron job 的服务，Hiya 使用 Prometheus 端点，让原来那家公司来抓取。

要在 Prometheus 的范式里顺利跑起来，还需要做一些工作。「我们通过 Prometheus Pushgateway 解决，把这些指标接回标准工具链，」Utley 解释。

Hiya 的一些团队在从基于 Web 的点选式服务转向使用 PromQL 时也很挣扎。「Grafana 有很多小功能可以让写 Prometheus 查询更容易，」Utley 说，但在各团队学习理解 PromQL 的差异、弄清自己为什么看到这些数据的过程中，仍然需要大量培训、手把手调试、帮带和 Slack 沟通。

此外，Hiya 最初在告警选项上也遇到了问题。他们用旧的 Prometheus 告警建立了一套基准，而新的 Grafana 告警达不到他们的要求。

得益于 Grafana Labs 团队的支持，他们通过提前使用 Grafana 提供的 Cortex Ruler 与 Hosted Alertmanager 服务解决了这个问题。「这让我们能用上 Prometheus Alerting，非常好，」Utley 说。不过，由于该服务当时还很新，并非完美无缺。「因此，我们与一位负责 Cortex 的 Grafana Labs 工程师合作，把产品调到满足我们需求的状态。那是一种非常手把手的合作关系，我们很感激。」

## 等等看结果

Hiya 切换到 Grafana Cloud 在多方面都有了回报。

核心技术团队的工程经理 Jorge Barrios 说，与之前的支出相比，公司「省下了一大笔钱」；Sabath 补充说，他们现在「对自己究竟为什么指标付费有了深入理解」。

Hiya 正在利用 Prometheus 能做的事来获得这种洞察。「我们可以审计数据，看哪些指标的 cardinality 最高，」Utley 说，「或者看哪些服务发布的指标 series 最多。这让我们有机会知道该在哪里裁掉指标以获得最大效果。这些审计既可以用 PromQL 做，也可以用 Prometheus API 把系统里每一个指标完整导出。这种可见性我们想要了很多年，直到现在才拥有。」

结果是，他们过滤掉了一些几乎从不使用的简单指标，Utley 也做了一些审计来寻找未来可能的节省空间。「如果服务用六个不同的分位数发布延迟，我们可能只需要其中三个，」他说，「或者我们可以为高 cardinality 指标写规则，去掉 per-pod 的粒度。这类改动通常会带来可观的节省。」

完全接入 Grafana 后，Hiya 在 Grafana Cloud 里约有 560,000 条活跃 series。此后，他们成功把指标数量降到了约 400,000 条活跃 series。

## 接入面板

Hiya 的各工程团队在使用 Grafana Cloud 面板时体验很好。

「不少工程师很兴奋地分享自己做的面板，」Utley 说。饼图（pie chart）插件是许多团队的最爱；他们也大量使用 text panel。这个功能在原来的服务里也有，但那时很少用。

「这是个简单功能，效果却惊人，」Utley 说。能解释图表是什么、意味着什么、为什么重要，让那些不擅长读图的同事少了很多困惑。

核心技术团队要响应大量运维告警，所以 Barrios 说，当他值班、对另一个团队的系统了解不深时，text 功能也很好用：「看他们的图表判断服务是否正常运行，并且有现成的上下文就在那儿，非常有用。」

## 提前规划

展望未来，Sabath 说他希望把标准化面板加入 Hiya 的基础部署框架。

Utley 也很期待使用 Grafana 即将推出的、支持在表格里嵌套可视化的功能。「我想要一份干净的、列出所有 Kubernetes 集群的清单，展示每个集群健康状况的高层概览，」Utley 说，「能有一个真正的可视化，而不只是一个数字，那会非常令人兴奋。」

最终，选择 Grafana Cloud 对 Hiya 来说是个明智的决定。「长期以来，我们一直对 Prometheus 和 Grafana 作为开源工具印象深刻，」Utley 说，「而现在我们有了一个构建在其之上的托管服务。」

---

## 总结

- **省钱的机制是「在写入前裁剪」，不是「换一家更便宜的存储」**：Hiya 把 56 万活跃 series 降到 40 万，靠的是 remote write 规则做过滤与聚合，以及按 cardinality 审计定点删除，这部分能力必须由客户端侧掌握才成立。
- **Thanos 与 Cortex 的分界是「谁承担存储」**：已有大量 Prometheus、想保留本地数据主权选 Thanos；想彻底不管基础设施、接受数据外发选 Cortex。选错这一层，后面所有运维模型都要重来。
- **cron job 是最容易被漏掉的一类指标**：短生命周期任务没有可被抓取的稳定端点，只能靠 Pushgateway 中转，迁移前先把这类「推」而非「拉」的路径盘出来。
- **告警是迁移的真正验收标准，不是面板**：面板画错一眼能看出来，告警静默失效要等故障那天才知道。Hiya 因为新告警达不到基准，不得不提前要 Cortex Ruler 与 Hosted Alertmanager。
- **PromQL 是隐性迁移成本**：从点选式界面转过来，工具再好也替不掉培训与手把手调试，这部分工时要在计划里留出来。
- 一句话：这次迁移买的不是存储，而是「在指标离开自己集群之前就能决定留什么」的权力。
