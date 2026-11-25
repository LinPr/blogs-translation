# Prometheus 用户档案：Compose 讲述从 Graphite + InfluxDB 到 Prometheus 的监控演进之路

> 原文标题：Prometheus user profile: Compose explains their monitoring journey from Graphite + InfluxDB to Prometheus
> 原文链接：https://www.cncf.io/blog/2017/05/26/prometheus-user-profile-compose-explains-monitoring-journey-graphite-influxdb-prometheus/
> 发布日期：2017-05-26
> 原文作者：Kristen Evans（访谈，2016-09-21 首发于 prometheus.io，采访者 Brian Brazil）

---

## 核心要点

- Compose 用一个 `m4.xlarge` 单机 Prometheus（1TB gp2 EBS）承载了 450 台主机、约 4 万个容器、每 15 秒采集 40 万条不同指标，资源占用依然很低，远未触及需要分片的程度。
- 关键手法是「聚合抓取点」：把 Telegraf 放在每台主机上，替该主机上所有容器导出一份指标，于是几百个容器只对应一个 Prometheus target，而不是几百个。
- Graphite 的死因是 Whisper 文件在磁盘上的存取方式撑不住指标数量与种类，横向扩展虽然是可行的，但集群成本太高；InfluxDB 的死因是早期版本偶发数据损坏，定期被迫清空全部指标，以及「承诺了却始终没兑现」的特性。
- 迁移路径很轻：Chef cookbook 起服务 + 一个 Ruby 脚本通过 Chef API 生成 target 配置，再用 `file_sd_config` 让主机注册 Chef 后立刻被纳管。
- 高可用没有靠 Prometheus 集群，而是「两个完全相同的节点各自抓同一批 target + keepalived 与 DNS 更新做切换」——比之前的 InfluxDB 集群更可靠。
- 未来方向是「按集群分片」：客户部署本就分布在大批小集群里，所以合理做法是每个集群一对 Prometheus，另留一个长保留期的全局小集群，用 Recording Rules 只收降采样聚合指标。

## 导读

这是一篇用户访谈，回答的问题是「一套单机 Prometheus 到底能撑多大，以及为什么一个团队会放弃 Graphite 和 InfluxDB」。结论的份量在数字上：40 万指标 / 4 万容器 / 450 主机 / 15 秒间隔，全部压在一个 m4.xlarge 上，而这台机器原本只是被「扔上去测试、等着它挂掉」的。读完你能拿到两条明确的失败教训（Graphite 的存储结构、InfluxDB 的可靠性与路线承诺）、一个可复用的 Telegraf 聚合抓取模式、以及一套不依赖 Prometheus 集群的高可用做法。文中所有数字与规划都是 2016 年 9 月的口径，请按当时的版本语境阅读。

---

[Compose](https://www.compose.com/) 是一个全托管平台，开发者用它来部署、托管和扩展数据库。该平台把 MongoDB、Elasticsearch、Redis、RethinkDB、PostgreSQL、MySQL、RabbitMQ 和 etcd 的创建与管理流程化——无论是单打独斗的开发者随手写个应用，还是运行数百万次查询的大型项目，都能用。

在拥抱 Prometheus 之前，这家公司试过好几种不同的指标系统。如今，团队用一台 `m4.xlarge` 的 Prometheus 实例、1TB 存储，每 15 秒为 450 台主机上约 4 万个容器监控超过 40 万条不同的指标。

以下内容最初由 [Prometheus](https://prometheus.io/blog/2016/09/21/interview-with-compose/) 发布，Compose 在其中讲述了自己的监控演进，以及从 Graphite 与 InfluxDB 迁移到 Prometheus 的过程。

## 访谈：Compose

*继续我们的 Prometheus 用户访谈系列。本期由 Compose 讲述他们从 Graphite 和 InfluxDB 走向 Prometheus 的监控演进之路。*

### 能先介绍一下你自己，以及 Compose 做什么吗？

[Compose](https://www.compose.com/) 为全球开发者提供生产可用的数据库集群即服务。一个应用开发者找到我们，点几下，几分钟内就能得到一个多主机、高可用、自动备份且安全的数据库。这些数据库部署随后会随需求增长而自动扩容，于是开发者可以把时间花在打造出色的应用上，而不是花在运维数据库上。

我们在 AWS、Google Cloud Platform 和 SoftLayer 上各有至少两个区域的几十个主机集群。每个集群跨越可用区（在支持的区域），各自运行在私有网络中，容纳约 1000 个高可用数据库部署。更多区域与云厂商正在筹备中。

### 用 Prometheus 之前，你们的监控是什么样的？

在 Prometheus 之前，我们试过好几种不同的指标系统。最先试的是 [Graphite](https://graphiteapp.org/)，起初运行得相当不错，但我们需要存储的指标种类与数量实在庞大，再加上 Whisper 文件在磁盘上的存储与访问方式，很快就让系统过载了。我们清楚 Graphite 横向扩展相对容易，但那会是一个昂贵的集群。[InfluxDB](https://www.influxdata.com/) 看起来更有前途，于是我们开始试用它比较早期的版本，在相当长一段时间里似乎运转良好。于是告别 Graphite。

早期版本的 InfluxDB 偶尔会有数据损坏的问题。我们差不多得定期清空所有指标。这对我们通常不算毁灭性损失，但确实令人恼火。而那些一再承诺却从未落地的特性，坦白说让我们很疲惫。

> 💡 **译注**：Graphite 的瓶颈不在「存不下」，而在「取不快」。Whisper 是固定步长的环形文件，每个 metric 一个文件，查询时要按路径打开大量小文件再逐点读取；指标数量一多，磁盘 IOPS 和元数据开销就变成主要成本，这也是文中「集群能扩但太贵」的真实含义。InfluxDB 早期版本的问题则属于另一类——写入路径与 compaction 在异常时的数据安全问题，一旦发生就只能靠清空重来，这在监控系统里是致命的：你恰恰最需要事故期间的历史数据。这两条教训共同解释了为什么 Compose 后来对「单机能撑住 + 简单可靠」的评价如此看重。

### 为什么决定考虑 Prometheus？

它看起来比其他选项兼具更好的效率与更简单的运维。

拉取式的指标采集一开始让我们困惑，但很快就意识到了它的好处。最初看来，在我们这种每台主机上常有几百个各自带指标的容器的环境里，这种模式可能重得难以扩展；但把它和 Telegraf 结合起来之后，我们可以安排每台主机通过一个 Prometheus 抓取目标，导出它所有容器（以及主机整体资源）的指标。

### 迁移是怎么做的？

我们是个 Chef 环境，所以先起了一台较大的实例配一个大 EBS 卷，然后直接找了个[社区 Chef cookbook](https://github.com/rayrod2030/chef-prometheus) 来装 Prometheus。

Prometheus 在主机上跑起来之后，我们写了一个小 Ruby 脚本，通过 Chef API 查询我们所有主机，并生成一个 Prometheus target 配置文件。我们把这份文件配在 `file_sd_config` 上，以确保所有主机在向 Chef 注册后立刻被发现并抓取。得益于 Prometheus 开放的生态，我们开箱即用地用上了 Telegraf，一份简单配置就把它用来直接导出主机级指标。

下图示意这套「聚合抓取点」的结构——大量容器并不是各自成为一个 target：

{{< figure src="/images/posts/cncf/010-prometheus-user-profile-compose-explains-monitoring-journey-graphite-influxdb-prometheus/01-flow.svg" caption="Compose 的采集链路：每台主机上的 Telegraf 汇总本机所有容器与主机自身的指标，暴露成单个 target；Prometheus 通过 file_sd_config 读 Chef 派生的 target 清单，两个相同节点各抓一遍同一批 target，再由 keepalived + DNS 决定 Grafana 指向哪一台。" >}}

我们在测试单台 Prometheus 能扩到多远，其实是在等它撑不住。它没有！事实上，它处理我们较新基础设施中约 450 台主机、每 15 秒抓取一次的主机级指标，资源占用极小。

每台主机上都有大量容器，所以我们本以为一旦把容器的内存使用指标也全部加上，就得开始对 Prometheus 分片；但 Prometheus 就这么一路跑下去，毫无戏剧性，而且离资源饱和还差得远。目前我们用一台 `m4.xlarge` 的 Prometheus 实例、1TB 存储，每 15 秒为 450 台主机上约 4 万个容器监控超过 40 万条不同的指标。你可以在下面看到这台主机的主机看板（原文此处为一张 Grafana 看板截图）。1TB gp2 SSD EBS 卷上的磁盘 IO 最终可能会成为限制因素。按我们最初的估算，目前的配置是严重超配的，但无论是指标采集量还是待监控的主机/容器数，我们都在快速增长。

到这一步，我们当初扔上去做测试的那台 Prometheus 服务器，已经远比此前承担同样工作的 InfluxDB 集群可靠，于是我们做了一些基础工作，让它不至于成为单点故障。我们加了另一个完全相同的节点去抓所有相同的 target，再用 keepalived 加 DNS 更新实现一个简单的故障切换方案。这套东西现在比我们之前的系统可用性更高，于是我们把面向客户的图表切到 Prometheus，并拆掉了旧系统。

### 切换之后看到了哪些改善？

我们此前的监控部署既不可靠也难以管理。有了 Prometheus，我们有了一个在「为大量指标作图」这件事上运转良好的系统，而且团队成员突然开始兴奋地琢磨新的用法，而不是对碰旧指标系统心存畏惧。

集群也更简单了，只有两个完全相同的节点。随着规模增长，我们知道终将把工作分片到更多 Prometheus 主机上，也已经考虑过几种做法。

### 你认为 Compose 与 Prometheus 的未来会怎样？

目前我们只是复现了此前系统里已经采集的那些指标——客户容器的基础内存使用，以及我们自己运维所需的主机级资源使用。下一个合乎逻辑的步骤，是让数据库团队从 DB 容器内部把指标推给本地的 Telegraf 实例，这样我们就能记录数据库层面的统计，同时不增加需要抓取的 target 数量。

我们还有好几个系统想接入 Prometheus，以获得更好的可见性。我们的应用跑在 Mesos 上，已经集成了基础的 Docker 容器指标，这比之前好，但我们还想把 Mesos 集群里更多基础设施组件接入中央 Prometheus，从而拥有集中式看板，展示支撑系统健康的全部环节——从负载均衡器一直到应用指标。

最终我们需要对 Prometheus 分片。出于多种原因，我们已经把客户部署拆散在许多较小的集群里，所以唯一合乎逻辑的选择是：转向「每个集群一台较小的 Prometheus 服务器（或一对做冗余）」，而不是一个全局的单一实例。

对大多数报表需求来说这不算大问题，因为我们通常不需要在同一张看板里混合来自不同集群的主机/容器；但我们可能会保留一个小的全局集群，用长得多的保留期，通过 Recording Rules 只收集来自各集群 Prometheus 的少量降采样、聚合后的指标。

## 总结

- 判断「要不要分片」的依据是资源曲线而不是指标总量：450 主机 / 40 万指标仍有余量，真正的第一个瓶颈预计是 EBS 的磁盘 IO，而不是 CPU 或内存。
- Telegraf 在这里扮演的是「指标聚合器」而非「采集器」：把一台上百个容器的抓取基数压成 1，这是 pull 模型在高密度容器环境里能落地的关键。
- target 发现的自动化要与既有配置管理打通：用 Chef API 生成 target 文件配 `file_sd_config`，比手工维护 static_configs 更能保证「新主机一注册就被监控」。
- 高可用可以先用「双节点各自抓取 + keepalived/DNS 切换」顶上，代价是两倍存储、查询结果可能略有偏差；这不是 Prometheus 原生的集群方案，但胜在简单、可预期。
- 分片方向要顺着业务边界切：客户部署本来就按集群隔离，所以「每集群一对 Prometheus + 全局降采样聚合」比按指标哈希分片更自然，也更容易保住单集群内的查询完整性。
