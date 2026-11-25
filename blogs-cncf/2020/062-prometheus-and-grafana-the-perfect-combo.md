# Prometheus 与 Grafana：完美组合

> 原文标题：Prometheus and Grafana: the perfect combo
> 原文链接：https://www.cncf.io/blog/2020/04/24/prometheus-and-grafana-the-perfect-combo/
> 发布日期：2020-04-24
> 原文作者：Ran Ribenzaft（Epsagon 联合创始人兼 CTO）

---

## 核心要点

- 两者的分工是「存查」与「展示」：Prometheus 是实时时序数据库加 PromQL，Grafana 是把查询结果画成看板的前端，二者通过数据源配置连接，而不是同一套组件。
- Prometheus 是拉取模型：由服务端主动去被监控系统抓指标，只有拉不动的场景（短命的 serverless 进程）才需要 push gateway 这个中间层。
- TSDB 只存时间戳和数值，因此能做很激进的压缩——先记首值再对后续值算 delta，进一步再对 delta 相对前值做编码。
- 告警能力上两者不对等：Prometheus 的告警可以写成模板文件、按主机规模复制，Grafana 的告警 UI 更好用、通知渠道更多，但没有模板，批量创建相似告警很麻烦。
- 选型的实际分界线是「要不要为监控系统本身配人」：自建要每月跟安全修复与版本升级，托管方案把这份维护成本拿走了，但也把数据交给了第三方。

## 导读

这篇回答的是「Prometheus 和 Grafana 各自到底负责什么、为什么它们总被放在一起、以及什么情况下该换别的方案」。作者先分别介绍两者的定位与关键机制（拉取模型、PromQL、存储压缩、Alertmanager），再用微服务与 Kubernetes 两个场景说明它们组合起来解决了什么问题——动态发现不断生灭的服务实例。之后横向对比 InfluxDB、Graphite、ELK 三个替代品，最后落到运维成本上，比较自建与 SaaS。读完你能讲清「为什么监控系统要成对出现」，也能判断自己的场景是不是真的需要自建。

---

本文讨论当今最流行的两个开源监控方案：Prometheus 与 Grafana。

对任何在竞争激烈的市场中取得成功的公司来说，监控都是一项关键能力。它让公司能快速理解应用与用户行为、定位缺陷，并按使用量对应用做扩缩容。随着分布式运行的服务越来越多，系统已经复杂到无法靠人工监控，可观测性工具对开发（以及 DevOps）团队就变得重要起来。

## 完美组合：Prometheus 与 Grafana

[Prometheus](https://prometheus.io/)与 [Grafana](https://grafana.com/)可以作为互补的服务一起使用，共同提供一套健壮的时序数据库与出色的数据可视化能力。我们先分别看看两者。

### Prometheus

Prometheus 由 [SoundCloud](https://soundcloud.com/)设计，定位是开源的监控与告警系统。它是一个实时的时序数据库，配有强大的查询语言，目的是在数据序列被采集的过程中就从中提取聚合洞察。

Prometheus 服务端是数据存放的地方，通过多个节点来横向支撑「收到」的数据洪流。应用并不向 Prometheus 发送数据；是 Prometheus 主动从被监控系统拉取数据。当然，并非所有应用都适合拉取模式，因此可以搭一个 *push gateway* 作为中间服务。推送服务也可以用于像 serverless 应用这样的短生命周期进程——它们创建和销毁得太快，服务端还来不及发现它们，只能让它们把数据推上来。

每个 Prometheus 服务端都是独立的，不依赖网络存储或远程服务等其他组件。它被设计成「当其他一切都在燃烧时，最后一个还站得住的可靠工具」。

{{< figure src="/images/posts/cncf/062-prometheus-and-grafana-the-perfect-combo/01-pull-flow.svg" caption="拉取模型下，Prometheus 主动向被监控目标的 /metrics 端点发起抓取并把结果写入本地 TSDB，Grafana 只通过 PromQL 查询它；数据流方向与「应用向服务端上报」的推送模型正好相反。" >}}

Prometheus 还有一个独立模块 [Alertmanager](https://github.com/prometheus/alertmanager)，用于自定义并在应用内触发告警。

最后，Prometheus 提供了一门强大的声明式查询语言 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/)。下面用它查出所有返回 4 开头状态码的 HTTP 请求（[来源](https://prometheus.io/docs/prometheus/latest/querying/examples/)）：

```
http_requests_total{status!~"4.."}
```

而下面这条可以返回过去 30 分钟内、分辨率为 1 分钟的 5 分钟速率：

```
rate(http_requests_total[5m])[30m:1m]
```

作为时序数据库，Prometheus 只存时间和数值，因此能把存储优化到极致。举个例子，设想下面这样一串数字：

未经优化时，时序会为每个测量时刻存下完整数值。第一层优化是标注第一个值，并基于第一个值计算 delta；第二层优化则基于前一个值来解释 delta。在 [Prometheus](https://github.com/prometheus/prometheus/blob/master/tsdb/docs/format/README.md)上还有很多优化存储的策略。

Prometheus 还有一套健壮的告警系统叫 [alert manager](https://github.com/prometheus/alertmanager)，通过命令行参数或配置文件来配置。它是一个简单的基于文本的方案，可以通过邮件、Slack 以及[其他服务](https://prometheus.io/docs/alerting/configuration/#receiver)集成。

> 💡 **译注**：`rate(...)[30m:1m]` 里的方括号是「子查询（subquery）」，不是普通区间选择器。`http_requests_total[5m]` 表示取每条序列最近 5 分钟内的原始样本，而 `[30m:1m]` 表示在这 30 分钟的时间窗上、按 1 分钟一步反复求值——也就是把内层 `rate()` 的结果当成一条新序列再做一次区间计算。它之所以重要，是因为「先聚合再算速率」和「先算速率再聚合」在跨实例场景下结果不同：前者会把不同时间点的样本混在一起，后者才符合每秒请求数的定义。另外，Prometheus 不存储「事件发生时刻」这种语义，它只存「抓取时刻的值」，所以 `rate()` 会自动处理计数器重置，但不会替你补上两次抓取之间发生过的抖动。

### Grafana

Prometheus 关心的是「怎么存、怎么查」，Grafana 关心的是「怎么把这些数据画出来，从而快速识别问题」。Grafana 自称是一套[「开源指标分析与可视化套件」](https://grafana.com/docs/v4.3/)。它不只支持 Prometheus，还支持 Elasticsearch、InfluxDB 以及很多其他数据源。

Grafana 相当于图形可视化的沙盒：你可以从不同数据源和指标收集数据，做出带多个图表的主题化看板。每个看板的定义随数据源而异；在 Prometheus 的场景下，需要用 PromQL 来描述数据要如何在 Grafana 上呈现。更多信息可以看[官方文档](https://grafana.com/docs/features/datasources/prometheus/)里的大量示例。

与 Prometheus 相比，Grafana 的告警支持能对接更多现成方案（包括 Kafka Topics、Google Hangouts、Telegram 以及[其他](https://grafana.com/docs/alerting/notifications/#all-supported-notifiers)）。两者各有优势：

- 用 Prometheus，你可以把告警放在模板文件里共享，因此有多少台主机就能多容易地批量复制告警。
- Grafana 有出色的告警创建界面和更多通知服务。但由于没有模板，创建多个相似告警会比较麻烦。

## Prometheus 与 Grafana 的使用场景

这一节我们给出把 Prometheus 和 Grafana 一起使用的两个最常见场景。相关场景还有很多，我们选择用来示例的是两项正在流行的技术。

### 微服务

[微服务](https://martinfowler.com/articles/microservices.html)是一种架构设计，它规定应用逻辑应如何分布在众多自部署单元中。通常人们按业务逻辑来切分（微）服务：Payment Service、Chart Service、User Service 等。微服务是均匀分布的，并且根据服务用量，每个服务可能有不止一个实例。由于每个服务都是自部署的，它们各自可以有自己的版本，也可以由不同团队部署。

这些特性让监控系统很难发现它们。服务按需自动创建和销毁，一天之内可能被升级很多次，而且为了 A/B 测试或滚动更新，同一个服务的多个版本可能同时*在线*。监控平台应当能自动定位所有服务——服务会反复创建和销毁，靠人工分类和发现是不可能的。

Prometheus 在配置文件里内置了解决方案：可以从主流云厂商和服务发现应用（例如 [Consul](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#consul_sd_config)）动态发现新的服务与虚拟机。

### Kubernetes

[Kubernetes](https://kubernetes.io/)是一个容器编排器，意思是它管理运行在不同机器上的多个应用，并在它们之间共享网络、存储等资源。很多微服务平台是用 Kubernetes 部署的，可以用多种方式监控。就 Prometheus 而言，有一个[配置项](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#kubernetes_sd_config)可以动态检测服务的上下线，以及运行期间被开启和关闭的节点（机器）。

## Prometheus 与 Grafana 的替代方案

Prometheus 加 Grafana 的组合有很多替代方案。我们选了三个易获取的开源监控方案。

### InfluxDB

[InfluxDB](https://www.influxdata.com/)同样是一个时序数据库，并且有 Grafana 集成。它与 Prometheus 的主要区别在于工作方式：它由应用主动把数据推给服务（而 Prometheus 从每个服务拉数据）。InfluxDB 还允许把数据回填到历史区间，因此用途不止于监控；而 Prometheus 只允许在时序末尾追加数据。此外，InfluxDB 支持很多不同的数据类型，而 Prometheus 只支持浮点数据和功能有限的字符串。

如果你要做事件日志，InfluxDB 可能更合适（它允许在时序中间插入数据，也支持不同数据类型）。Prometheus 更适合指标监控，因为它的性能与可靠性更好。

### Graphite

[Graphite](https://graphiteapp.org/)是另一个时序数据库，与 Prometheus 相比有一些根本性的差异。

Graphite 也自带图形能力，因此不必与第三方方案集成（而 Prometheus 依赖 Grafana）。在数据存储方式上两者非常对等，差别在存储格式：Graphite 数据库期望数据按固定间隔输入，而 Prometheus 更灵活，允许不同的时间间隔。

### ELK

[ELK Stack](https://www.elastic.co/what-is/elk-stack)不是时序数据库。实际上它是 ElasticSearch、LogStash 和 Kibana 的组合。它让你把许多应用产生的日志数据存入一个集中、高度索引化的仓库，并且可以近实时地查询它。它提供的可靠性不如 Prometheus，但可以看作一种互补服务。它允许对日志做分析以发现问题，也能帮助比对 A/B 测试的差异，或看清一次滚动更新的进展。

## 部署与使用 Prometheus 和 Grafana

Prometheus 和 Grafana 都是可以装在任何地方的开源方案，但都没有附带支持服务。

Prometheus 提供 Docker 镜像以及配置管理系统（Ansible、Chef、Puppet 或 SaltStack）插件，所以搭一个简单实例应该很容易。如果你需要更高可靠性、要部署不止一个实例，并且要用远程存储，事情就会变难（更多细节见[*federation*](https://prometheus.io/docs/prometheus/latest/federation/)）。

还有维护成本。安全和缺陷修复每月都会发布，应当尽快部署到你的环境中（见 [Prometheus changelog](https://github.com/prometheus/prometheus/blob/master/CHANGELOG.md)）。

Grafana 也有一些手工安装步骤，尤其是当你选择不用[官方 Docker](https://grafana.com/docs/grafana/latest/installation/docker/)镜像的时候。安装完成后，需要把你的 Prometheus 实例配置成 [Grafana 数据源](https://grafana.com/docs/grafana/latest/features/datasources/prometheus/)。另外还有一步手工操作：在 Grafana 看板里填上正确的 Prometheus 地址和端口。

[Grafana 的 changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)显示每月发布次数很多，这意味着你得留意任何版本变更，并升级你的自建服务。

让这些服务持续运行并保持安全的成本很高：你必须安排专人保持 Prometheus 和 Grafana 的稳定、查找已被应用修复的安全问题，当然还要维护备份与 CPU 容量，让所有使用系统的人都不至于变慢。

不过，你的首要目标是什么？是让监控系统时时刻刻在线吗？你不该把自己的资源花在维护非核心业务的东西上。除了自建方案，也有一些托管方案会保持一切最新，并提供质量保证，确保系统几乎始终可用。

Epsagon 利用了 Prometheus 的能力，但不需要你自己把它撑起来。它负责管理并保持一切更新，让你专注于核心业务。它还提供了 Prometheus/Grafana 组合之外的东西，比如分布式追踪，以及与从 serverless 函数到高价值数据库等众多平台的无缝集成。它也能在没有复杂配置的情况下管理云厂商的服务。

## 结论

在本文中，我们概述了 Prometheus 和 Grafana 是什么、以及它们为什么如此强大。我们还讨论了若干替代方案，最后比较了自建与 SaaS 两种方案。

Prometheus 与 Grafana 这个软件组合正在获得越来越多的关注，主要因为它们用起来简单、效果又很好。还有别的开源替代品，但其中多数有着不同的主要目标。例如 ELK stack 很出色，但它聚焦于存储日志、为所有存储的数据建索引，并从中提取信息。而 Prometheus 聚焦于非常简单的数值型时序，这换来了更快的响应时间与可靠性。

由于 Prometheus 和 Grafana 越来越流行，市面上也有很好的 SaaS 方案，例如 Epsagon，可以帮你把这一切管起来。

## 总结

- 记住这条分工线，就不会把两者搞混：Prometheus 负责采集、存储、查询（PromQL），Grafana 负责查询结果的可视化与告警分发；Grafana 不存储指标，它挂掉不影响数据采集。
- 拉取模型不是风格选择而是设计取舍：它让「谁在监控谁」一目了然、便于做服务发现，代价是短命进程必须靠 push gateway 兜底，而这个中间层本身就是可用性上的一块新增依赖。
- 「只存时间和数值」是 Prometheus 所有性能优势的根源，也是它的边界：需要存文本、事件或做区间插入时，应该选 InfluxDB 或 ELK，而不是硬把日志塞进标签。
- 告警模板的差异常常被低估：Prometheus 的模板化在主机数量大时优势明显，Grafana 的 UI 在告警种类少但通知渠道多时更省事，混用时容易出现两套告警口径不一致。
- 最后要算的是人力账而不是软件账：自建意味着每月跟进安全修复与版本升级、维护备份和容量，监控系统的运维成本往往和它监控的业务成本同量级。
