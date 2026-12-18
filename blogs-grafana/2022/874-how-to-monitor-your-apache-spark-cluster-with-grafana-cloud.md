# 如何用 Grafana Cloud 监控你的 Apache Spark 集群

> 原文标题：How to monitor your Apache Spark cluster with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-your-apache-spark-cluster-with-grafana-cloud/
> 发布日期：2022-03-10

---

## 核心要点

- Apache Spark 应用由三部分组成：Driver Program 负责跑 `main()` 并申请 Executor，Cluster Manager 负责分配资源，Worker Nodes 上才是真正执行任务的 Executor。
- Grafana Cloud 的 Apache Spark 集成第一版只覆盖 Worker Nodes——真正消耗资源、真正跑任务的那一层；Driver Program 的 dashboard 在后续版本规划中。
- 集成的数据来源是 Spark 3.0 起内置的 Prometheus 插件，需要先在集群侧按官方文档启用，再由 Grafana Agent 抓取。
- 集成只包含一块 dashboard，但把活跃 job 数、worker 数、每个 worker 用到的核数、内存相关指标等放在同一个统一视图里。
- 缺少 Prometheus 插件的 Spark 2.x 集群无法直接接这套集成；抓取侧还需要按集成文档配置 Grafana Agent。

## 导读

Spark 的可观测性有个很具体的落差：它的内置 metrics 系统暴露了 driver、executor、JVM、shuffle 等各种指标，但默认格式不是 Prometheus 的，采集端常常接不上。这篇短文讲的正是这块补丁——Grafana Cloud 新增的 Apache Spark 集成，前提是 Spark 3.0+ 打开内置 Prometheus 插件，采集交给 Grafana Agent，可视化收在一张 dashboard 里。它会说清第一版的能力边界（只管 Worker Nodes，不管 Driver），也会给你排查方向：先确认集群侧有没有把指标暴露出来，再看 Agent 有没有抓到。

---

在 Grafana Labs，我们在构建 [Grafana Cloud 的集成](https://grafana.com/docs/grafana-cloud/integrations/integrations/?pg=blog&plcmt=body-txt)时，常常在想如何帮用户踏上他们的可观测性之旅。我们喜欢把一部分注意力放在你在这条路上可能遇到的各种技术上。这样，在你使用 Grafana Labs 产品时，我们就能分享与它们打交道的最佳方式。

这篇文章里，我聚焦 Apache 家族里最常用的平台之一 Spark，带你了解如何使用面向 Grafana Cloud 的新 [Apache Spark 集成](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-apache-spark/?pg=blog&plcmt=body-txt)。（还没有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号？[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）

## 基础

简单说，[Apache Spark](https://spark.apache.org/docs/3.0.0-preview/index.html) 是一个强大的数据处理框架，能快速处理大数据集，并把工作负载分散到多个实例上。

除了快，Spark 还很灵活。它可以用多种方式部署，为 Java、Scala、Python 和 R 提供原生绑定，并支持 SQL、流式数据、机器学习和图处理。

正因为这么强大，它已经成为开发者最关键的分布式数据处理开源系统之一。

## 用 Grafana Cloud 监控 Apache Spark

一个 Apache Spark 应用主要由 3 个组件构成：**Driver Program** 负责运行应用的 `main()` 函数，并在 **Cluster Manager** 分配的 **Worker Nodes** 里申请 Executor 进程。关于 Spark 集群部署架构的更多信息，请参考[集群模式概览文档](https://spark.apache.org/docs/latest/cluster-overview.html)。

Grafana Cloud 的 Apache Spark 集成第一版把重点放在 Worker Nodes 上，因为真正干活的是它们。我们计划后续发布这个集成的新版本，届时也会包含用于监控 Driver Program 的 dashboard。

这个集成基于内置的 Prometheus 插件，该插件从 3.0 版本起可用，需要按照[文档](https://spark.apache.org/docs/3.0.0-preview/monitoring.html)启用。[dzlab](https://dzlab.github.io/) 的[这篇教程](https://dzlab.github.io/bigdata/2020/07/03/spark3-monitoring-1/)可能也有帮助。

下一步是配置 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 去抓取你的 Apache Spark 节点。细节请参考 [Spark 集成文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-apache-spark/?pg=blog&plcmt=body-txt)。

整个链路是这样的：Spark 的 Prometheus 插件在 Worker Node 上暴露指标端点，Grafana Agent 主动去 scrape，指标写入 Grafana Cloud，最后由集成里的 dashboard 呈现 Worker Nodes 与 job 的状态。

![抓取路径：Spark 3.0+ 内置的 Prometheus 插件在 Worker Node 上暴露指标，Grafana Agent 负责 scrape 并推送到 Grafana Cloud，dashboard 只覆盖 Worker Nodes 这一层。](/images/posts/grafana/874-how-to-monitor-your-apache-spark-cluster-with-grafana-cloud/01-scrape-path.svg)

> 💡 **译注**：为什么这里必须讲清「插件由谁暴露、Agent 由谁配置」？因为 Spark 的指标默认并不是以 Prometheus 格式暴露的——早期版本只有基于 servlet 的 JSON metrics endpoint，需要额外适配。Spark 3.0 内置 Prometheus 插件之后，采集端才第一次能像抓普通 exporter 一样抓 Spark；而抓取动作本身仍然在 Grafana Agent 侧完成，这意味着「dashboard 空白」既可能是集群没开插件，也可能是 Agent 没配上，排查要分两段看。

这个集成由单块 dashboard 组成，它给你一个统一概览，呈现 Worker Nodes 的状态以及在其上运行的 job，包括活跃 job 数、集群上的 worker 数、每个 worker 使用的核数、内存消耗相关指标等等。

![Apache Spark 集成 dashboard：Worker Nodes 与 job 的统一概览](https://a-us.storyblok.com/f/1022730/db0226d229/apache-spark-grafana-cloud-integration-dashboard.png)

试用一下面向 Grafana Cloud 的 Apache Spark 集成，告诉我们你的想法，或者分享你认为对完整观测 Spark 集群有帮助的其他功能。你可以在 [Grafana Labs Slack 社区](https://slack.grafana.com/?pg=how-to-monitor-your-apache-spark-cluster-with-grafana-cloud&plcmt=in-text)通过 #Integrations 找到我们。

*Grafana Cloud 是上手指标、日志、trace 与 dashboard 最省事的方式。我们有一个慷慨的永久免费套餐，以及适合每种用例的方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user??pg=blog&plcmt=body-txt)**！*

## 总结

- 集成的边界就是第一版的能力声明：只看 Worker Nodes，Driver Program 的监控要等后续版本，别指望一张 dashboard 覆盖整个 Spark 应用。
- 前置条件有两段且都不能省：Spark 3.0+ 且按文档启用内置 Prometheus 插件；Grafana Agent 按集成文档配置好抓取。
- 三层关系值得先记住：Driver Program 跑 `main()` 并向 Cluster Manager 申请资源，Worker Nodes 上的 Executor 才是真正消耗 CPU 与内存的一层，dashboard 里的 worker 数、活跃 job 数、cores、memory 指标都来自这一层。
- 排查顺序建议固定：先确认 Spark 侧指标端点可达，再确认 Agent 抓取成功，最后才怀疑 dashboard 变量或查询。
- 这是一块「上手即用」的集成，不是完整的 Spark 性能剖析工具——需要深入看 stage、task 级细节时，还要回到 Spark 自身的 UI 与 metrics 系统。
