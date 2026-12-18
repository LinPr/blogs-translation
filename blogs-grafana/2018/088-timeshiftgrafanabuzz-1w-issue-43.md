# timeShift（GrafanaBuzz，周报）第 43 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 43
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-43/
> 发布日期：2018-05-05

---

## 核心要点

- Grafana v5.1 稳定版开放下载，主打 MSSQL Server 数据源、Prometheus heatmap、面板复制粘贴；Docker 镜像改动为**破坏性变更**。
- Tom Wilkie 与 Frederic Branczyk 公开了 **Monitoring Mixins 设计文档**：把 Prometheus 告警、recording rules 和 Grafana dashboard 打包成可复用、可定制的一个单元。
- 本周两个插件更新：Breadcrumbs Panel 修了 query parameter 的 bug，Sidewinder Data Source 在查询编辑器里支持按 tag 过滤。
- 博客圈 5 篇：Monitoring Mixins 设计文档、TTN Gateway 监控第 2 篇、用 Grafana 监控 Docker 服务、Ceph 集群监控、Prometheus + Grafana 入门视频。
- 活动页列出 5 场：SRE 工具链 webinar、Devopsdays Stockholm、Monitorama、TimeSeries Boston、Sensu Summit。

## 导读

这是 timeShift 的第 43 期，篇幅比上一期更短：版本部分基本是 5.1 的重复播报，真正的新信息集中在「Monitoring Mixins 设计文档公开」这一条，以及两个插件的小版本更新。它回答的问题是：监控配置该怎么复用、怎么随开源项目一起分发。Mixins 的答案是把告警规则、recording rules 和 dashboard 打成一个包，用 Jsonnet 参数化——这个思路后来成了 Prometheus 生态里 dashboards-as-code 的主流做法，读这一期等于拿到了它的起点。活动部分的 TimeSeries Boston 那场讲的是「监控 Kubernetes 到底该采哪些指标」，对当时正在搭集群监控的人有直接的选型价值。读完你能理解 Mixins 想解决什么痛点，也能判断这两个插件更新是否与你有关。

---

### 欢迎回到 TimeShift

#### 最新版本

Grafana v5.1 稳定版现已可用，完整变更见 changelog。

- 改进滚动体验
- 改进 Docker 镜像，**含一个破坏性变更**！
- Prometheus 的 heatmap 支持
- Microsoft SQL Server 可作为 metric 与 table 数据源！
- 面板支持复制粘贴，向 dashboard 添加面板时的其他改进
- Graph 面板中左右 Y 轴的 Zero-Line 对齐

查看 release 博客文章，深入了解新版本带来了什么。

**立即下载 Grafana 5.1 稳定版**

#### 博客圈精选

[**Prometheus Monitoring Mixins：用 jsonnet 把 dashboard、告警与 exporter 打包在一起**](https://docs.google.com/document/d/1A9xvzwqnFVSOZ5fD3blKODXfsat5fg6ZhnKu9LK3lB4/edit#heading=h.gt9r2h2gklj3)：Tom Wilkie 发布了一份设计文档，针对「预先配好的监控配置很难做」这个痛点。他和 Frederic 提出的方案实现了「Monitoring Mixins」这个概念：一个配置包，里面装着 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-43&plcmt=in-text) 告警、Prometheus recording rules 和 Grafana dashboard。这个讨论正在进行且非常活跃，如果你对这个话题有看法，记得去留言。

[**TTN Gateway + 用 Resin.io 做监控 - 第 2 篇**](https://www.bjoerns-techblog.de/2018/05/ttn-gateway-monitoring-mit-resin-io-part-2/)：这篇文章建立在[上一篇](https://www.bjoerns-techblog.de/2018/04/ttn-gateway-monitoring-mit-resin-io/)的基础上，讲如何监控你的 TTN（The Things Network）网关。第 2 篇展示了如何采集更多指标，从而更完整地看清 TTN 网关的性能。

[**Prometheus：用 Grafana 监控 Docker 服务**](https://aperogeek.fr/prometheus-monitor-docker-services-with-grafana/)：一篇快速教程，讲如何为本地 Docker 实例搭建 Prometheus 监控。

[**用 Prometheus 和 Grafana 监控 Ceph 集群**](https://computingforgeeks.com/monitoring-ceph-cluster-with-prometheus-and-grafana/)：了解如何用 [DigitalOcean 的 Ceph exporter](https://github.com/digitalocean/ceph_exporter) 抓取元信息来监控 Ceph 集群，并在 Grafana 里把数据可视化。

[**入门 - 用 Prometheus 和 Grafana 做现代监控**](https://www.youtube.com/watch?v=GAUvfjxl9T0)：这个视频教程是监控的入门介绍，梳理了一些基本原则，并带你走一遍用 Prometheus 和 Grafana 监控一个 Web 服务器的过程。

> 💡 **译注**：为什么 Mixins 非要用 Jsonnet，而不是直接发 JSON 或 YAML？因为一个「开箱即用」的监控配置必须能被使用者改：集群名、job 名、阈值、告警路由都要换。纯 JSON/YAML 没法表达「默认值 + 覆盖」，只能靠人手动改，改完下次上游更新就冲突。Jsonnet 是带函数、import、对象合并（`+:`）的配置语言，mixins 可以声明一组带默认值的字段，使用者只写要覆盖的那几项，剩下的自动继承——这正是「上游发布最佳实践、下游只做定制并保持可更新」的关键机制。

#### Grafana 插件

这周有两个插件更新，带来新特性与 bug 修复。更新插件很简单：自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 一键更新。

**插件更新**

- **Breadcrumbs Panel** —— 本次更新修复了一个 query parameter 的 bug。
- **Sidewinder Data Source** —— 这个数据源插件现在支持在查询编辑 UI 里按 tag 过滤。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Innovate Everywhere: Choosing the Right Tools when Building your SRE Toolchain | Webinar - 2018 年 5 月 16 日 13:00 EDT**

Leonard Gram —— 一起看看 SRE 团队可以搭起哪些关键工具，来驱动创新与可用性的文化。

听众可以了解到：

- 行业对服务可靠性与可用性的预期
- 如何为组织里每个人创建简单、轻量的系统表达
- VictorOps、Grafana 和 InfluxData 如何协同，构成一套 engagement system（参与体系）

**Devopsdays Stockholm 2018 | 瑞典斯德哥尔摩 - 2018 年 5 月 24–25 日**

Carl Bergquist —— Carl 会聊 Grafana 的方方面面：分享一些历史、Grafana 5.1 的新东西，以及 vNext 里可以期待什么。

**Monitorama 2018 PDX | 俄勒冈州波特兰 - 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**TimeSeries Boston | 2018 年 7 月 17 日**

Jacob Lisi：*Kubernetes 长什么样？用 Grafana 做性能监控与可视化* —— 监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标才最该放进 dashboard、最该用来告警？Jacob 会讲如何用 Grafana Kubernetes 插件和 PromQL 最有效地监控与可视化你的 Kubernetes 集群。讨论的话题包括：(1) 监控 Kubernetes 时该采什么、怎么采；(2) 如何把 Kubernetes 当数据源，让你的 Grafana dashboard 上一个台阶；(3) 管理多个集群时该怎么办。这些话题都会讲到，帮大家把 Kubernetes 监控做到最好。

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们是今年 Sensu Summit 的自豪赞助商！夏天来波特兰玩，顺便从监控领域最锐利的运维工程师那里学到一大堆东西！

#### Grafana Labs 正在招人！

我们对开源软件充满热情，也乐于攻克复杂挑战来构建未来。我们的代码从全球各个角落发出，并且热爱与社区协作。如果你觉得这很带劲，那你运气不错——我们正在招人！

查看我们的开放职位。

#### 下周见！

感谢你读完又一期 timeShift。你希望在这里看到什么？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_43&pg=timeshiftgrafanabuzz-1w-issue-43&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_43&pg=timeshiftgrafanabuzz-1w-issue-43&plcmt=in-text)。

## 总结

- Monitoring Mixins 的意义不在「打包」而在「可覆盖」：默认值与用户定制分层，才让上游能持续更新而不与下游分叉。
- 一个 mixin 的边界通常是一个组件（Kubernetes、Consul、Cassandra），而不是一个团队——按组件分发，使用者按需拼装。
- 插件更新的信号很明确：Breadcrumbs Panel 与 Sidewinder Data Source 都还是小修小补，说明 2018 年中的 Grafana 插件生态仍处在「补基础功能」的阶段。
- TimeSeries Boston 那场演讲的问题清单（采什么、怎么当数据源、多集群怎么办）就是 k8s 监控的三个经典难题，直到今天仍是选型时的第一组问题。
- 本期没有独家版本信息，5.1 的内容与上一期重复；会议与 webinar 的日期只在该时间窗内有效。
