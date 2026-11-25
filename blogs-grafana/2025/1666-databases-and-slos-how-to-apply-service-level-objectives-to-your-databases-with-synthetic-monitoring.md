# 数据库与 SLO：如何用合成监控为数据库落地 service level objective

> 原文标题：Databases and SLOs: How to apply service level objectives to your databases with synthetic monitoring
> 原文链接：https://grafana.com/blog/databases-and-slos-how-to-apply-service-level-objectives-to-your-databases-with-synthetic-monitoring/
> 发布日期：2025-01-25

---


## 核心要点

- 例如，你可能会决定业务方最多接受在四周滚动窗口内 0.01% 的查询失败；或者，在同样的观察窗口内，最简单的查询有 75% 的时间必须在 8ms 内响应
- 例如，一个服务在一个月内的 uptime SLO 是 99.5%，那么运维团队就拥有 3.5 小时允许停机的 error budget
- 那次正是如此：一条故障的光纤通道导致流量被改道，进而带来 4ms 的延迟增加
- 想象一下：在你的监控（例如 icinga、nagios、Prometheus……）里数据库 100% 健康，但最简单的查询要花 5ms
- 另一种情况是：最关键的查询有 0.001% 的概率失败

## 导读

*Wilfried Roset 是一位带领 SRE 团队的工程经理，也是 Grafana Champion。Wilfried 专注于把可持续性、韧性与工业化作为优先事项，以保证客户满意度。*（全文分 5 个小节展开。）

---

如今数据库被广泛用于构建信息系统。无论是关系型还是 NoSQL、自建还是托管服务，这些数据库往往在应用整体健康度中扮演关键角色。毫不意外，运维团队都会部署监控，确保这些宝贵数据库处于正确状态，并在需要时作出响应。

你呢？你有[基于探针的监控](https://github.com/bucardo/check_postgres)吗？也许还有基于日志的监控系统，或者[基于指标的监控](https://monitoring.mixins.dev/postgres-exporter/)？事实上，你很可能几者兼有，而这已经是一个很好的起点。这足以成功支撑数据库基础设施多年。

但如果还有改进空间呢？如果我们既能提升用户体验，又能改善运维团队的工作负担呢？

[Service Level Objective](https://sre.google/sre-book/service-level-objectives/) 可以同时满足这两个需求。

## 什么是 SLO？

Service Level Objective（SLO）是组织为衡量其 IT 服务性能与可靠性而设定的可量化目标。SLO 最初由 [Google 在 SRE 书中提出](https://sre.google/sre-book/part-I-introduction/)，其主要目的是确保 IT 服务达到预定的质量、可用性与响应水平。通过设定具体的 SLO，组织可以在"服务应当达到什么水平"上建立共识，并确保服务满足所需标准。SLO 通常覆盖 uptime、响应时间与错误率等指标，往往以百分比或其他可量化方式表述。使用 SLO 的组织可以持续聚焦于交付高质量服务，并确保服务提供方达到所需标准，从而降低服务中断风险、提升客户满意度。

> 💡 **译注**：SLI（Indicator）是实际测量值，SLO（Objective）是针对 SLI 设定的目标，SLA（Agreement）则是带违约后果的对外承诺。三者常被混用，工程实践中真正驱动改进的是 SLO。

不仅如此：借助 SLO，组织还可以使用 error budget 概念。例如，一个服务在一个月内的 uptime SLO 是 99.5%，那么运维团队就拥有 3.5 小时允许停机的 error budget。这个 error budget 可以用来调节发布节奏：如果预算还没烧完，你可以走得更快、承担风险；如果剩余预算很低或已经为负，你就知道自己必须谨慎。

## 如何为数据库使用 SLO

SLO 常常是围绕 HTTP API 来讲述的。然而，没有什么能阻止我们把同样的原则套用到关系型数据库上。事实上，一旦你意识到数据库和 Web 服务器一样也是一个 API，SLO 框架就变得非常契合。如果你还没被说服，下面是 HTTP 与 SQL API 的对照：

| HTTP Verb | SQL DML |
| --- | --- |
| GET | select |
| POST | insert |
| PUT | update |
| DELETE | delete |

既然我们已经确认 SQL 和 HTTP 一样是一个 API，那就试着套用 SLO 框架的其余部分。在生产环境中，**uptime** 能提供额外信息，但它并不是最具可操作性的指标，尤其是在你已经做了高可用的情况下。相比之下，**错误率**与**响应时间**对运维团队更有可操作性：

- **error rate**：失败或返回错误的查询所占百分比。
- **response time**：响应一次查询所花的时间。

想象一下：在你的监控（例如 icinga、nagios、Prometheus……）里数据库 100% 健康，但最简单的查询要花 5ms。你的客户满意吗？如果是 50ms 呢？500ms 呢？另一种情况是：最关键的查询有 0.001% 的概率失败。你的客户满意吗？如果这些查询有 0.01% 的概率失败呢？

这就是这两个 SLO 派上用场的地方。遵循该框架，运维团队可以与依赖数据库的业务方一起定义有意义的目标。例如，你可能会决定业务方最多接受在四周滚动窗口内 0.01% 的查询失败；或者，在同样的观察窗口内，最简单的查询有 75% 的时间必须在 8ms 内响应。

## 如何为数据库实现 SLO

一旦你与业务方就 SLO 目标达成一致，运维团队就需要选择实现方式，可以是：

1. 采样真实流量，并基于这些数据计算服务质量
2. 依赖合成监控（synthetic monitoring）

两种方法都有用，都能提供有价值的信息，但两者之间存在权衡。

### 1. 真实流量采样

真实流量能反映生产环境的性能状况，但这要求先产生用于计算服务质量的信号。这些信号可以是 metrics，也可以是 logs。**关键在于确保这些信号来自应用侧。**

的确，运维团队可能会想用数据库自身的信号，但那样得到的是"从数据库视角看"的服务质量。使用数据库信号无法反映*客户端视角*，从而可能漏掉关键信息。

例如，数据库的信号不包含客户端与服务之间的网络延迟。只依赖这类信号容易出错，还可能导致理解上的偏差——一个团队觉得数据库很慢，而运维团队觉得数据库运行符合预期。更糟的是，这意味着你的运维团队要依赖数据库的客户端来度量自己所提供服务的质量 🙃。

### 2. 合成监控

另一端的做法是合成监控，它通过主动制造流量并从中提取信号来工作。它落地直接，而且最重要的是不依赖数据库的客户端；运维团队对这类合成监控拥有完全控制权。他们可以让它更复杂或更简单，并在过程中持续调整，确保产生的信号确实有用、可操作。

基于这些原因，从合成监控起步更容易。你只需要一个 agent。这个 agent 会模拟应用对数据库的操作：建立连接、select、insert、update、delete。就这样。

这个 agent 应部署在离你信息系统中应用所处位置足够近的地方——例如在 Kubernetes 里。这是关键因素。如果 agent 的部署方式与应用不同，产生的信号就不会像你期望的那样准确。

假设你的运维团队从 Kubernetes 集群 A 提供数据库，而这个数据库被部署在 Kubernetes 集群 B 上的应用使用。数据库提供方很容易想把合成监控 agent 部署在数据库所在处，即集群 A。可是，如果集群 A 的 ingress 出了问题呢？你部署在数据库宿主处的合成监控 agent 不会察觉到这个问题，但从应用视角看，数据库就是不可达的。

下图对比两种部署位置的可见性差异：

```
   正确：agent 与应用同侧                      错误：agent 与数据库同侧
  ┌──────────────┐                            ┌──────────────┐
  │ cluster B    │                            │ cluster B    │
  │ ┌──────────┐ │                            │ ┌──────────┐ │
  │ │ app      │ │                            │ │ app      │ │
  │ └────┬─────┘ │                            │ └────┬─────┘ │
  │ ┌────▼─────┐ │                            │      │       │
  │ │ agent    │ │  ← 能看到 ingress 问题      │      │       │
  │ └────┬─────┘ │                            │      │       │
  └──────┼───────┘                            └──────┼───────┘
         │ ingress                                   │ ingress ✗
         ▼                                           ▼
  ┌──────────────┐                            ┌──────────────┐
  │ cluster A    │                            │ cluster A    │
  │ ┌──────────┐ │                            │ ┌──────────┐ │
  │ │ database │ │                            │ │ database │ │
  │ └──────────┘ │                            │ └────▲─────┘ │
  └──────────────┘                            │ ┌────┴─────┐ │
                                              │ │ agent    │ │  ← 看不到
                                              │ └──────────┘ │
                                              └──────────────┘
```

只有把 agent 放在与应用相同的位置，才能测出用户真正经历的路径。

[justwatch/sql_exporter](https://github.com/justwatchcom/sql_exporter) 是一个开源 Prometheus exporter，我把它配置为合成监控 agent ——它让我们可以模拟应用，从外部视角监控数据库。它可配置为查询数据库并暴露指标，例如成功执行的查询数量与[延迟直方图](https://github.com/justwatchcom/sql_exporter/pull/121)。此外，它可以通过 [helm chart](https://github.com/prometheus-community/helm-charts/pull/4525) 部署到 Kubernetes。为了长期跟踪 SLO，你需要一个 Prometheus 远程存储。[Grafana Mimir](https://grafana.com/oss/mimir/?pg=databases-and-slos-how-to-apply-service-level-objectives-to-your-databases-with-synthetic-monitoring&plcmt=in-text) 可以说是开源社区里最好的选择之一。

## 关于聚合的注意事项

好吧，走到这一步，你已经有了运维团队及其干系人共同明确定义的 SLO，以及一个配置得当、与生产应用分开部署的合成监控 agent。现在只需要几条 Prometheus 查询就能得到指标。sql_exporter 暴露四个有用的指标：

- **sql_exporter_query_failures_total**：exporter 发出的失败查询总数
- **sql_exporter_queries_total**：exporter 发出的查询总数
- **sql_exporter_query_duration_seconds_bucket**：按 bucket 划分的查询数据库耗时
- **sql_exporter_query_duration_seconds_count**：直方图中的观测次数

像 [pyrra](https://github.com/pyrra-dev/pyrra) 这样的开源工具会用这些指标来计算你的服务质量。

## 第一次收获

这套设置强大得惊人。在我自己的一个用例中，它成功检测到了 Grafana Mimir 的 [Alertmanager](https://grafana.com/docs/mimir/latest/references/architecture/components/alertmanager/?pg=databases-and-slos-how-to-apply-service-level-objectives-to-your-databases-with-synthetic-monitoring&plcmt=in-text) 上的网络问题，并用我们的 Grafana 运维 Dashboard 做了确认。当时我们有一个团队反映应用变慢。从我们的视角看，一切运行符合预期。从数据库视角看，所有查询的速度都和往常一样快——这意味着问题出在应用与数据库之间。的确，网络设备与线缆故障即使在云上也会发生。那次正是如此：一条故障的光纤通道导致流量被改道，进而带来 4ms 的延迟增加。哇，4ms 的影响也能被合成监控检测出来。

这第一次收获让我们确信自己走在正确的方向上。

SLO 对任何人都可用，并且在表达服务质量方面极其高效。而正如我们所看到的，SLO 可以、也应该被应用到数据库上。它让运维团队既能回应客户需求，又能把注意力恰当地放在服务质量上。你还可以进一步研究如何准确地使用 error budget 来为运维工作与 [toil](https://sre.google/sre-book/eliminating-toil/) 排优先级，或者定义一个与数据新鲜度（data freshness）相关的 SLO。

---

## 总结

**关键结论**

- 例如，你可能会决定业务方最多接受在四周滚动窗口内 0.01% 的查询失败；或者，在同样的观察窗口内，最简单的查询有 75% 的时间必须在 8ms 内响应
- 例如，一个服务在一个月内的 uptime SLO 是 99.5%，那么运维团队就拥有 3.5 小时允许停机的 error budget
- 那次正是如此：一条故障的光纤通道导致流量被改道，进而带来 4ms 的延迟增加

**行文脉络**

- 什么是 SLO？
- 如何为数据库使用 SLO
- 如何为数据库实现 SLO
- 关于聚合的注意事项
- 第一次收获

*（本段由正文结构与核心要点自动整理。）*
