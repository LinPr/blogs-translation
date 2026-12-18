# Grafana Tempo 2021：年度回顾

> 原文标题：Grafana Tempo 2021: Year in review
> 原文链接：https://grafana.com/blog/grafana-tempo-2021-year-in-review/
> 发布日期：2021-12-31

---

## 核心要点

- Tempo 在 2020 年 10 月 ObservabilityCON 上发布，8 个月后即随 v1.0 进入 GA；至 2021 年底累计摄入 39 万亿个 span，比上一年增长 26 倍。
- 全年三个次版本：1.0（6 月，GA）、1.1（8 月，hedged requests 把延迟降低 45%）、1.2（11 月，让 traces 监控效率提升 2 倍）。
- 11 月推出由 Tempo 驱动的 Grafana Enterprise Traces，补齐 Grafana Enterprise Stack 在追踪侧的空白。
- 4 月 Tempo 与 Grafana、Loki 一同改为 AGPLv3 许可。
- 生态侧的主线是「降低接入门槛」：OpenTelemetry 自动插桩（Java Spring Boot、.NET）、foobar Python demo、AWS Fargate 无 Kubernetes 部署、Istio 联动排障。

## 导读

这是 Tempo 的 2021 年度索引，用一条清晰的主线串起全年：从 2020 年底发布、8 个月走到 GA，到年底累计 39 万亿 span（26 倍增长），再到企业版 GET 落地。文章本身是链接集，价值在于呈现 Tempo 的产品节奏与接入路径——哪些版本解决了延迟与查询效率、哪些文章教你从零接入（OpenTelemetry 自动插桩、Fargate 部署、Istio 联动）。想知道「Tempo 这一年到底成熟到什么程度、该从哪篇上手」，看这一篇即可。

---

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 这一年过得相当充实。就在它于 [ObservabilityCON 2020](https://grafana.com/blog/2020/10/26/observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text) 上发布仅八个月后，这个开源追踪方案就进入了 GA。自 Tempo 团队在 6 月[发布 v1.0](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text) 以来，我们已摄入超过 39 万亿个 span，比去年增长 26 倍。我们还把由 Tempo 驱动的 [Grafana Enterprise Traces](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text) 引入了 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)。

下面回顾塑造了 Tempo 这个忙碌年份的全部消息，以及我们为帮助社区在可观测性方案中拥抱 tracing 而举办的演示与网络研讨会。

如果你想更深入了解 Tempo 与分布式追踪，可以用我们 1 月 27 日即将举办的网络研讨会[「用 Grafana 做分布式追踪：从 Tempo OSS 到 Enterprise」](https://grafana.com/go/webinar/distributed-tracing-with-grafana/?pg=blog&plcmt=in-text)开启 2022。

> 💡 **译注**：39 万亿 span、26 倍增长这两个数字要放在 Tempo 的设计取向下读。Tempo 的取向是「便宜地存下收到的一切 traces」——它会原样接收上游送来的全部 span，索引只保留 trace ID 与少量标签，其余全部落对象存储，因此才能承接这种量级；是否采样由客户端或 Collector 决定，不是 Tempo 在做取舍。这也解释了为什么 1.1 的 hedged requests（对慢查询并行补发到另一个副本，取先返回者）能把延迟降 45%——读取路径的成本结构决定了延迟优化的着力点在「等最慢那个」。用采样换成本是另一条路线，两者取舍不同。

## Tempo 的版本与功能

这一年围绕 Tempo 与分布式追踪发布的文章，按时间排列如下：

[全新的 Grafana Cloud：唯一可组合的可观测性栈，覆盖指标、](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)[日志与 traces，现在提供适配各种场景的免费与付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[如何用 Grafana Cloud 集成快速上手指标、日志与 traces](https://grafana.com/blog/2021/01/13/how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[分布式追踪入门指南：它如何提升应用性能](https://grafana.com/blog/2021/01/25/a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[用 OpenTelemetry 与 Grafana Tempo 为 Java Spring Boot 应用自动插桩 traces 与 logs](https://grafana.com/blog/2021/02/03/auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[如何用 OpenTelemetry Collector 把 traces 发送到 Grafana Cloud 的 Tempo 服务](https://grafana.com/blog/2021/04/13/how-to-send-traces-to-grafana-clouds-tempo-service-with-opentelemetry-collector/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[Grafana、Loki 与 Tempo 将重新授权为 AGPLv3](https://grafana.com/blog/2021/04/20/grafana-loki-tempo-relicensing-to-agplv3/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[用 Python 编写的 demo foobar 上手分布式追踪与 Grafana Tempo](https://grafana.com/blog/2021/05/04/get-started-with-distributed-tracing-and-grafana-tempo-using-foobar-a-demo-written-in-python/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[Grafana Cloud 2021 年 7 月新特性：traces、实时流式、Kubernetes 与 Docker 集成等](https://grafana.com/blog/2021/07/06/whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[Grafana Tempo 随 v1.0 发布正式 GA](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[不依赖 Kubernetes，在 AWS Fargate 上部署 Grafana Loki 与 Grafana Tempo 的指南](https://grafana.com/blog/2021/08/11/a-guide-to-deploying-grafana-loki-and-grafana-tempo-without-kubernetes-on-aws-fargate/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[Grafana Tempo 1.1 发布：新的 hedged requests 把延迟降低 45%](https://grafana.com/blog/2021/08/27/grafana-tempo-1.1-released-new-hedged-requests-reduce-latency-by-45/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[Istio、Tempo 与 Loki 如何加速微服务调试](https://grafana.com/blog/2021/08/31/how-istio-tempo-and-loki-speed-up-debugging-for-microservices/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[用 OpenTelemetry、Tempo 与 Grafana Cloud 为 .NET Web API 插桩](https://grafana.com/blog/2021/02/11/instrumenting-a-.net-web-api-using-opentelemetry-tempo-and-grafana-cloud/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[用 OpenTelemetry 与 Grafana Tempo 为 Java Spring Boot 应用自动插桩 traces 与 logs](https://grafana.com/blog/2021/02/03/auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[用 Tempo、OpenTelemetry 与 Grafana Cloud 入门分布式追踪](https://grafana.com/blog/2021/09/23/intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[Grafana Tempo 1.2 发布：新特性让 traces 监控效率提升 2 倍](https://grafana.com/blog/2021/11/10/grafana-tempo-1.2-released-new-features-make-monitoring-traces-2x-more-efficient/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[推出 Grafana Enterprise Traces，把指标与日志补全为 Grafana Enterprise Stack 可观测性方案](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

## 网络研讨会与演讲

[用 Grafana 可观测性栈缩短 MTTR：Prometheus、Loki 与 Tempo](https://grafana.com/go/webinar/opinionated-observability-stack-prometheus-loki-tempo/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[用 Grafana Tempo 与 Grafana Enterprise Traces 上手分布式追踪](https://grafana.com/go/observabilitycon/2021/tracing/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

[用 Grafana Tempo 做开源分布式追踪](https://grafana.com/go/grafanaconline/2021/grafana-tempo/?pg=blog&plcmt=in-text)

[Grafana 栈入门：用 Grafana 关联指标、日志与 traces](https://grafana.com/go/webinar/apac-correlate-your-metrics-logs-and-traces-with-grafana/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

## 社区故事

[用 Grafana 栈、OpenTelemetry 与 k6 实践左移的可观测性测试](https://grafana.com/blog/2021/12/06/testing-shift-left-observability-with-the-grafana-stack-opentelemetry-and-k6/?pg=grafana-tempo-2021-year-in-review&plcmt=in-text)

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最简单的方式是 Grafana Cloud，它提供适配各种场景的[免费与付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=blog&plcmt=in-text)。如果你还没在用 Grafana Cloud，[今天就来免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)吧！*

## 总结

- **Tempo 的成熟速度是这一年的核心信息**：2020 年 10 月发布、2021 年 6 月 GA、年底 39 万亿 span，说明它在「存得下」这件事上很快通过了规模化验证；但 GA 不等于功能齐备，1.1 与 1.2 分别在延迟和查询效率上补课。
- **1.1 的 45% 延迟下降来自读取路径而非写入**：hedged requests 是典型的「用少量冗余请求换尾延迟」策略，收益与代价（额外查询负载）要一起评估。
- **接入成本已不是障碍**：OpenTelemetry 自动插桩、Python demo、Fargate 无 Kubernetes 部署、Istio 联动，四条路径覆盖了从本地 demo 到生产网格的常见起点。
- **企业版存在的理由是部署约束**：GET 针对的是无法把 traces 放到公有云、需要自托管的组织，能力底座与开源版同为 Tempo。
