# Cortex：多租户、可水平扩展的 Prometheus-as-a-Service

> 原文标题：Cortex: a multi-tenant, horizontally scalable Prometheus-as-a-Service
> 原文链接：https://www.cncf.io/blog/2018/12/18/cortex-a-multi-tenant-horizontally-scalable-prometheus-as-a-service/
> 发布日期：2018-12-18
> 原文作者：Luc Perkins

---

## 核心要点

- Prometheus 是「有意保持精简」的：它不提供多租户、认证授权、内置长期存储，也不提供跨节点的数据全局视图，这三点都不是缺陷而是设计取舍。
- Cortex 于 2018 年 9 月以 sandbox 项目进入 CNCF，定位是把上面三个缺口补齐，做法是复用 Prometheus 的 remote write API 把数据推给它。
- Cortex 开箱支持四种长期存储：AWS DynamoDB、AWS S3、Apache Cassandra、Google Cloud Bigtable。
- 架构是四个可独立扩缩的组件：Distributor（接收并分片复制）、Ingester（写入长期存储，压成 Prometheus chunks）、Ruler（跑规则、产生告警）、Querier（统一执行 PromQL）。
- 多租户是一等能力而非插件：所有进入 Cortex 的时序数据在请求元数据里被标记所属 tenant，查询侧只能看到自己租户的数据。
- 两类典型用户：做托管平台的服务提供商（Weave Cloud、Grafana Cloud）与内部客户众多的大企业（EA、StorageOS）。

## 导读

这篇要回答的是一个很实际的问题：Prometheus 已经足够好用，为什么还需要 Cortex？作者的拆解方式是先把 Prometheus 的「不做清单」列清楚——长期存储、全局视图、多租户——再说明 Cortex 用哪几个组件分别补上。由此得到的判断标准也很明确：如果你只有一个团队、一套环境、数据保留期不长，原生 Prometheus 完全够；一旦你要对多个团队提供「监控即服务」，或者需要跨集群的单一查询入口，那么 remote write + Cortex 这类外挂才是合理路径。读完你会知道 Cortex 的四个组件各自负责什么、扩容时该动哪个、以及为什么多租户必须落在写入路径上而不能事后打补丁。

---

[Prometheus](https://prometheus.io/) 是监控与可观测性领域里标杆级的开源方案之一。它 2012 年从 [SoundCloud](https://developers.soundcloud.com/blog) 起步，很快被广泛采用，之后成为 CNCF 最早的一批项目，也是第二个毕业的项目（仅次于 [Kubernetes](https://kubernetes.io/)）。大量有前瞻性的公司在生产环境使用它，包括 [DigitalOcean](https://digitalocean.com/)、[Fastly](https://fastly.com/)、[Weaveworks](https://www.weave.works/) 这样的重量级用户；它还有自己的年度会议 [PromCon](https://promcon.io/)。

## Prometheus：强大，但有意受限

Prometheus 之所以成功，部分原因是核心的 [Prometheus server](https://prometheus.io/docs/prometheus/latest/getting_started/) 加上它的各种配套件——[Alertmanager](https://prometheus.io/docs/alerting/alertmanager/)、[Grafana](https://grafana.com/)、以及 [exporter](https://prometheus.io/docs/instrumenting/exporters/) 生态——针对一个关键但困难的问题，构成了一套有说服力的端到端方案。但 Prometheus *并不* 提供你会期望从一个完整的「as-a-Service」平台得到的一些能力，比如多租户、认证与授权、以及内置的长期存储。

[Cortex](https://github.com/cortexproject/cortex) 于 9 月[加入 CNCF](https://www.cncf.io/blog/2018/09/20/cncf-to-host-cortex-in-the-sandbox/)（sandbox 项目），它是一个开源的 Prometheus-as-a-Service 平台，试图填上这些缺口，从而提供完整、安全、多租户的 Prometheus 体验。关于 Cortex 后面我会讲很多；先让我们回到更熟悉的 Prometheus 世界，找一下坐标。

## 为什么是 Prometheus？

作为 CNCF 的开发者布道师（developer advocate），我有机会深入了解 Prometheus 社区，也深入使用过 Prometheus 这个工具本身（主要是在做[文档](https://prometheus.io/docs/introduction/overview)和 [Prometheus Playground](https://github.com/prometheus-community/prometheus-playground)）。它的巨大成功在我看来毫不意外，原因有几点：

- Prometheus 实例[部署](https://prometheus.io/docs/prometheus/latest/installation/)和管理都很简单。我尤其喜欢近乎即时的[配置热加载](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)，以及所有 Prometheus 组件都以[静态二进制](https://prometheus.io/download/)形式提供这一点。
- Prometheus 提供了一套简单、易于采纳的[指标暴露格式](https://prometheus.io/docs/instrumenting/writing_exporters/)，让你很容易写自己的指标 exporter。这套格式甚至正在通过 [OpenMetrics](https://openmetrics.io/) 项目变成开放标准（该项目最近也加入了 [CNCF sandbox](https://landscape.cncf.io/?cncf=sandbox)）。
- Prometheus 提供了一门简单但强大的、基于标签的查询语言 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/)，用来处理时序数据。我觉得 PromQL 非常直观。

## 为什么要 Prometheus-as-a-Service？

早期，Prometheus 的核心工程师做了一个明智的决定：让 Prometheus 保持精简、可组合。从一开始，Prometheus 就被设计成把一小批事情做到极好，并与其他可选组件无缝配合（而不是用一个不断膨胀、硬编码的特性与集成列表把它压垮）。下面这些是 Prometheus *不* 打算提供的东西：

- **长期存储** —— 单个 Prometheus 实例提供时序数据的持久化存储，但它*并不*充当一个具备跨节点复制、自动修复等能力的分布式数据存储系统。这意味着持久性保证仅限于单机。幸运的是，Prometheus 提供了 [remote write API](https://prometheus.io/docs/prometheus/latest/storage/#remote-storage-integrations)，可以把时序数据管道式地送到其他系统。
- **数据的全局视图** —— 如上一条所述，Prometheus 实例是彼此隔离的数据存储单元。Prometheus 实例*可以*被[联邦（federate）](https://prometheus.io/docs/prometheus/latest/federation/)，但那会给 Prometheus 的部署增加大量复杂度，而且说到底，Prometheus 并不是作为分布式数据库构建的。这意味着没有一条简单的路径能让你的时序数据获得单一、一致的「全局」视图。
- **多租户** —— Prometheus 本身没有租户这个概念。这意味着它无法对按租户的数据访问、资源使用配额之类的东西提供任何细粒度控制。

> 💡 **译注**：这三条要连起来读才能理解为什么 Cortex 的架构长成那样。「没有长期存储」决定了必须有 Ingester 把 chunks 落盘到对象存储或宽表；「没有全局视图」决定了必须有 Querier 同时查热数据（Ingester 内存）与冷数据（长期存储），并把结果合并成一次 PromQL 求值；「没有租户概念」决定了租户标识必须在写入路径的最前端被打上（Distributor），否则后续每一层都要额外维护映射。换句话说，Cortex 的四个组件不是随意拆的，而是这三条限制的直接投影。反过来说，如果你只需要长期存储而对多租户无需求，Thanos 这类只做查询聚合与对象存储的方案可能更轻——它不改变写入路径。

## 为什么是 Cortex？

作为 Prometheus-as-a-Service 平台，Cortex 把上面*所有*这些关键缺口都干净利落地补上了，从而为哪怕最苛刻的监控与可观测性场景提供开箱即用的完整方案。

- 开箱支持四种长期存储系统：[AWS DynamoDB](https://aws.amazon.com/dynamodb)、[AWS S3](https://aws.amazon.com/s3)、[Apache Cassandra](https://cassandra.apache.org)、[Google Cloud Bigtable](https://cloud.google.com/bigtable/)。
- 它提供 Prometheus 时序数据的全局视图，其中包括长期存储中的数据，从而极大扩展了 PromQL 在分析场景中的用处。
- 多租户内建在它的核心之中。所有经过 Cortex 的 Prometheus 指标都与某个特定租户关联。

## Cortex 的架构

Cortex 的设计从根本上就是面向服务的：它的关键功能被拆成单一职责的组件，每个都可以独立扩缩：

- **Distributor** —— 处理 Prometheus 实例通过 Prometheus 的 [remote write API](https://prometheus.io/docs/prometheus/latest/storage/#remote-storage-integrations) 写入 Cortex 的时序数据。进来的数据会被自动复制与分片，并并行发送到多个 Cortex ingester。
- **Ingester** —— 从 distributor 节点接收时序数据，然后把数据写入长期存储后端，为效率考虑会把数据压缩成 Prometheus chunks。
- **Ruler** —— 执行规则并产生告警，把它们发送给 [Alertmanager](https://prometheus.io/docs/alerting/alertmanager/)（Cortex 的安装包含 Alertmanager）。
- **Querier** —— 处理来自客户端（包括 [Grafana](https://grafana.com/) 仪表盘）的 PromQL 查询，在临时性的时序数据与长期存储中的样本之上做了一层抽象。

这些组件每一个都能被独立管理，这是 Cortex 可扩展性与运维故事的关键。下图是 Cortex 及其交互系统的一个基本示意：

{{< figure src="/images/posts/cncf/037-cortex-a-multi-tenant-horizontally-scalable-prometheus-as-a-service/01-flow.svg" caption="写入路径上没有中心数据库：Distributor 先按 tenant 打标、再按 series 哈希分片并把副本并行推给多个 Ingester，Ingester 攒够 chunk 后 flush 到四种支持的长期存储之一。" >}}

{{< figure src="/images/posts/cncf/037-cortex-a-multi-tenant-horizontally-scalable-prometheus-as-a-service/02-fanout.svg" caption="Querier 是唯一对客户端暴露 PromQL 的组件，它必须同时读 Ingester 里还没落盘的热样本和长期存储里的历史 chunks，再把两段结果拼成一次完整求值——这就是「全局视图」在实现层面的含义。" >}}

正如这张图所示，Cortex「补完」了 Prometheus 监控系统。要把它适配到已有的 Prometheus 部署，你只需要把 Prometheus 实例重新配置成 remote write 到你的 Cortex 集群，剩下的由 Cortex 处理。

> 💡 **译注**：为什么远端存储方案必须走 remote write，而不是让 Prometheus 直接写共享存储？因为 Prometheus 的本地 TSDB 是按单机 WAL + block 设计的，没有分布式锁、没有跨节点一致性协议，两个实例同时写同一份 block 会直接损坏数据。remote write 把「写」变成一次无状态 HTTP 推送，接收端才有机会做分片、复制、去重——代价是 Prometheus 端多了一个队列（`remote_write` 的 `queue_config`），队列积压时会出现数据延迟甚至丢弃。所以生产上推进 Cortex 之前，先要确认 Prometheus 侧的 `max_shards`、`max_samples_per_send` 与后端接收能力匹配，否则「扩容后端」并不会自动解决写入滞后。

## 多租户

单租户系统在小规模场景和非生产环境通常够用，但对于拥有大量团队、场景和环境的组织，这类系统就变得难以为继了（这里不是双关）。为满足这类大型组织的苛刻要求，Cortex 提供多租户的方式不是附加件或插件，而是一项一等能力。

多租户织入了 Cortex 的每一层肌理。所有从 Prometheus 实例到达 Cortex 的时序数据，都会在请求元数据中被标记为属于某个特定租户。从那时起，这些数据只能被同一个租户查询。告警同样支持多租户，每个租户可以用 [Alertmanager 配置](https://prometheus.io/docs/alerting/configuration/)配置自己的告警规则。

本质上，每个租户都拥有自己的一套系统「视图」，一个以 Prometheus 为中心的、完全属于自己的世界。而如果你*确实*以单租户方式使用 Cortex，你也可以随时扩展到任意数量的租户池。

## 使用场景

经过几年发展，Cortex 的用户大体聚成两大类：

1. **服务提供商** —— 构建托管、代管平台，并把监控与可观测性作为其中一个能力模块。比如你要做一个类似 Heroku 或 Google App Engine 的 Platform-as-a-Service，Cortex 能让你给平台上运行的每个应用提供 Prometheus 的全套能力，并把每个应用（或者每个账号、每个客户）当作系统的独立租户。[Weave Cloud](https://www.weave.works/product/cloud/) 和 [Grafana Labs](https://grafana.com/) 就是使用 Cortex 让客户充分发挥 Prometheus 能力的综合云平台例子。
2. **大企业** —— 内部有大量客户团队各自运行自己的应用、服务和「技术栈」。[EA](https://www.ea.com) 和 StorageOS 就是从 Cortex 受益的大型企业例子。

## Cortex、Prometheus 生态与 CNCF

Cortex 在技术上有些非常有说服力的资质，但在当下的行业氛围里，我认为同样重要的是指出它在开源上的资质：

- Cortex 采用 [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) 许可证，并由 CNCF 背书。
- 它只与其他 Apache 2.0 的 CNCF 项目紧密耦合，与闭源、专有或厂商特定技术没有强绑定。
- 项目协作者包括 Prometheus 核心维护者如 [Goutham Veeramachaneni](https://github.com/gouthamve) 与 [Tom Wilkie](https://github.com/tomwilkie)，以及来自 [Weaveworks](https://www.weave.works/)、[Grafana Labs](https://grafana.com/)、[Platform9](https://platform9.com/) 等公司在监控与可观测性领域投入很深的工程师。
- Cortex 已经在生产环境支撑 [Weave Cloud](https://www.weave.works/product/cloud/) 与 [Grafana Cloud](https://grafana.com/cloud) 两个云产品（同时也是核心贡献者），它们的成功高度依赖 Cortex 的未来走向。

随着 Cortex 加入 CNCF sandbox，CNCF 伞下现在有三个与 Prometheus 相关的项目（包括 [Prometheus](https://prometheus.io) 本身与 [OpenMetrics](https://openmetrics.io)）。我们知道监控与可观测性是云原生范式的关键组成部分，也很高兴看到围绕 Prometheus 社区自然涌现的一些核心原语持续收敛。Cortex 项目正有力地推进这项工作，我很期待 Prometheus 生态的这个 Prometheus-as-a-Service 分支逐渐成形。

## 总结

- 判断是否需要 Cortex 的标准很清晰：单团队、单套环境、保留期短 → 原生 Prometheus 就够；需要对多团队提供「监控即服务」或需要跨集群单一查询入口 → 才值得引入 remote write + Cortex。
- 四个组件的扩缩边界不同：写入压力大就加 Distributor 与 Ingester，查询压力大就加 Querier，规则多就加 Ruler——这也是它比「整体扩一个 Prometheus」更省资源的根本原因。
- 多租户的关键在写入路径最前端打标，事后再补是补不上的；租户 ID 一旦进入请求元数据，后续所有读写与告警都自然被隔离。
- 容易踩的坑是「只扩后端」：Prometheus 侧的 remote write 队列如果配置不当，后端再宽也会出现写入滞后与丢样本，容量规划必须两端一起做。
- 长期存储四选一看的是现有基础设施而不是性能：已经重度使用 AWS 就选 DynamoDB + S3，GCP 上就选 Bigtable，自建机房则倾向 Cassandra。
