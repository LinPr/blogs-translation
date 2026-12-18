# ICYMI：2020 年阅读量最高的 10 篇博客文章

> 原文标题：ICYMI: The 10 most-read blog posts of 2020
> 原文链接：https://grafana.com/blog/icymi-the-10-most-read-blog-posts-of-2020/
> 发布日期：2020-12-30

---

## 核心要点

- 2020 年阅读量第一的是 Grafana v7.0 发布公告，5 月在 GrafanaCONline 上宣布，主题是新插件架构、可视化、transformations 和原生 trace 支持。
- 榜单前 10 里教学向内容占了大头：Alertmanager 接 Slack/PagerDuty/Gmail、PromQL 入门、Prometheus 直方图可视化、双 Y 轴图表各占一席。
- 10 月发布的 Grafana Tempo 排第 5，其定位是「唯一依赖就是对象存储（GCS/S3）」的 trace ID 查找存储。
- 两个「配置/部署即代码」项目上榜：Grafana as code（Grafonnet）第 4，Tanka 第 9，说明读者在关心怎么把 dashboard 与 Kubernetes 清单纳入版本管理。
- 其余席位是 Loki 入门（第 6）与用 Prometheus 监控客户端证书过期（第 10），即「新技术科普 + 具体运维技巧」两类。

## 导读

这是一份 2020 年的年度回顾榜单，回答的是「这一年大家到底在读什么」。从榜单结构能看出两条主线：一是 Grafana v7.0 与 Tempo 这类平台级变化吸引了最多注意力，二是 PromQL、Alertmanager、直方图、双 Y 轴这些「怎么用」的文章长尾极稳。读完你可以按图索骥补齐 2020 年 Grafana 生态的关键拼图，也能看出社区真正的痛点集中在告警、查询语言和声明式配置这三块。

---

2020 年即将结束，我们回头盘点了这一年里阅读量最高的 10 篇博客文章。如果你当时错过了，这里是再读一次的机会。

### 1. [Grafana v7.0 发布：新的插件架构、可视化、transformations、原生 trace 支持等](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

这次大版本于 5 月在 GrafanaCONline 上宣布，目标是扩展 Grafana 平台：让老用户用起来更容易、更一致，让不熟悉 Grafana 的人也能凭直觉上手。

### 2. [一步步教你配置 Prometheus Alertmanager 接 Slack、PagerDuty 和 Gmail](https://grafana.com/blog/2020/02/25/step-by-step-guide-to-setting-up-prometheus-alertmanager-with-slack-pagerduty-and-gmail/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

跟着 Ivana Huckova 的这篇博客，可以拿到一份面向初学者的指南，把告警通知接到 Slack、PagerDuty 和 Gmail。

### 3. [PromQL 入门：Prometheus 的查询语言](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

又是一篇 101 级别的 [Prometheus](https://grafana.com/oss/prometheus/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text) 文章，Emil Tullstedt 的这篇聚焦 PromQL 查询语言的各项特性。

### 4. [如何用代码配置 Grafana](https://grafana.com/blog/2020/02/26/how-to-configure-grafana-as-code/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

在 FOSDEM 2020 上，Malcolm Holmes 和 Julien Pivotto 讨论了如何用 Grafonnet 生成完全可复现的 Grafana dashboard，以及为什么这样做能带来更好的工作流。

### 5. [发布 Grafana Tempo：一个可大规模扩展的分布式追踪系统](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

Tempo 的创造者 Joe Elliott 讲了这个开源项目的细节：它被设计成一个健壮的 trace ID 查找存储，唯一依赖是对象存储（GCS/S3）。

> 💡 **译注**：把「唯一依赖是对象存储」当作卖点，是因为 trace 数据的查询模式极其单一——绝大多数查询都是「给我这个 trace ID 的完整链路」，而不需要像日志那样做全文检索、也不像指标那样做聚合。既然不需要倒排索引和自建数据库，就可以把海量 trace 直接按块丢进最便宜的 S3/GCS，成本和运维复杂度都随之下一个量级。代价是查询必须从 trace ID 出发，不能像 Jaeger 那样先按 service/tag 泛搜再收敛（这也是 Tempo 后续要靠 TraceQL 与 parquet 二次检索补上的短板）。

### 6. [Loki 入门（勉强算技术向）：一个受 Prometheus 启发的开源日志系统](https://grafana.com/blog/2020/05/12/an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

你的组织需要投资日志管理吗？Grafana Labs 解决方案工程师 Ward Bekker 把关于 [Loki](https://grafana.com/oss/loki/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text) 你需要知道的东西都拆开讲了一遍。

### 7. [如何在 Grafana 中可视化 Prometheus 直方图](https://grafana.com/blog/2020/06/23/how-to-visualize-prometheus-histograms-in-grafana/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

这篇教程讲怎么把 Prometheus histogram 变成 Grafana 里的 stat panel、bar gauge 或 heatmap。

### 8. [学 Grafana：如何使用双 Y 轴图表](https://grafana.com/blog/2020/03/10/learn-grafana-how-to-use-dual-axis-graphs/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

到底为什么要第二个 Y 轴？这篇里 Marcus Olsson 解释了 Grafana 的双 Y 轴图表，以及什么情况下才该用它。

### 9. [介绍 Tanka：我们部署到 Kubernetes 的方式](https://grafana.com/blog/2020/01/09/introducing-tanka-our-way-of-deploying-to-kubernetes/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

YAML 烂透了！Tom Braack 这篇博客引起了广泛共鸣：他讲了现有工具为什么几乎没能缓解这种痛苦，以及 Grafana Labs 用新项目 [Tanka](https://grafana.com/oss/tanka/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text) 做了什么。

### 10. [Pro tip：如何用 Prometheus 监控客户端证书过期](https://grafana.com/blog/2020/03/04/pro-tip-how-to-monitor-client-certificate-expirations-with-prometheus/?pg=icymi-the-10-most-read-blog-posts-of-2020&plcmt=in-text)

这篇展示了如何用 Prometheus 和 Grafana 轻松跟踪证书过期时间。

---

## 总结

- **榜单是「平台级变化 + 基础教程」的双峰结构**：v7.0 与 Tempo 靠新能力登顶，PromQL/Alertmanager/直方图靠长期刚需长尾，中间地带（客户案例、文化类）一篇未进。
- **告警与查询语言是社区真正的痛点**：第 2、3、7、10 名全在「怎么查、怎么告警」上，说明 2020 年多数用户还在把 Grafana 当查询与告警的前端用。
- **声明式配置已经成势**：Grafonnet 与 Tanka 同时进榜，预示了后来 dashboards as code、Grafana as code 的官方化路线。
- **注意榜单的时点**：Tempo 只发布两个月就排到第 5，热度更多来自「又一个 Loki 式的新存储」的新鲜感，而非生产落地的规模。
- 一句话：2020 年的读者在两个方向上找答案——平台又多了什么，以及手里这套查询语言还能怎么用。
