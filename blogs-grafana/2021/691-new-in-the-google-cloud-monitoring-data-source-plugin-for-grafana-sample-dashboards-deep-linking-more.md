# Grafana 的 Google Cloud Monitoring 数据源插件新进展：示例 dashboard、深度链接，以及更多

> 原文标题：New in the Google Cloud Monitoring data source plugin for Grafana: sample dashboards, deep linking, more
> 原文链接：https://grafana.com/blog/new-in-the-google-cloud-monitoring-data-source-plugin-for-grafana-sample-dashboards-deep-linking-more/
> 发布日期：2021-07-01

---

## 核心要点

- Google Cloud Monitoring（前身 Stackdriver）已经是 Grafana 的内置数据源，装好即可建 dashboard，不必再装第三方插件。
- 官方把 [monitoring-dashboard-samples](https://github.com/GoogleCloudPlatform/monitoring-dashboard-samples/tree/master/dashboards) 里最热门的 15 个 GCP 示例 dashboard 转成了 Grafana 格式，可从 dashboard 列表直接安装，改比从零建省事。
- 新增到 Cloud Monitoring Metrics Explorer 的深度链接：在 Grafana 面板上点一下就能带着上下文跳到 GCP 控制台对应的那条时间序列，排障时不用再手工重建查询。
- 查询界面跟进 Cloud Monitoring 2020 年底的新建 dashboard 流程，支持对 delta 与 cumulative 两类 metric kind 做预处理——delta 可选 rate，cumulative 可选 rate 或 delta。
- Monitoring Query Language（MQL）编辑器已在该插件中启用，已有的 MQL 查询可以直接在 Grafana 里跑。

## 导读

这篇是 Google 与 Grafana Labs 合作成果的更新说明，回答的是「Grafana 里的 Cloud Monitoring 数据源现在能干什么、比两年前强在哪」。四条增量分别对应四类日常痛点：没有现成面板、排障时在 Grafana 与 GCP 控制台之间来回找同一条曲线、指标类型（delta / cumulative）与想要的口径对不上、以及高级计算只能回控制台写 MQL。读完你会知道每个功能解决哪一步的摩擦，以及哪一条最值得马上试。

---

两年多以前，Google 团队开始与 Grafana Labs 合作，为 Google Cloud Monitoring（当时叫 Stackdriver）构建[数据源插件](https://grafana.com/docs/grafana/latest/datasources/google-cloud-monitoring/?pg=new-in-the-google-cloud-monitoring-data-source-plugin-for-grafana-sample-dashboards-deep-linking-more&plcmt=in-text)。今天，Grafana 已内置对 Google Cloud Monitoring 的支持，用户把它添加为数据源之后，就能很快开始为 Cloud Monitoring 的指标搭建 dashboard。

我们一直在改进这个插件，这篇博客介绍几个新做出来的功能。

## GCP 服务的示例 dashboard

修改总比从零创建容易！我们从 [GitHub 上的 Google Cloud Monitoring dashboard 示例库](https://github.com/GoogleCloudPlatform/monitoring-dashboard-samples/tree/master/dashboards)里挑了 15 个最热门的示例 dashboard，转成 Grafana 兼容的格式，然后让用户可以从 dashboard 列表里安装它们。有了这个示例库，你可以轻松导入一个示例、套到测试项目上、按需修改再保存。

> 💡 **译注**：这一步的价值在于「迁移成本」。Google 的示例库是给 Cloud Monitoring 原生 dashboard 用的 JSON，字段结构、指标命名、聚合方式都跟 Grafana 的 dashboard model 不同，直接导入是打不开的。官方做了一次批量转换，等于替用户把「读懂 GCP 原生面板在算什么」这件苦活干完了——你拿到的是一个能跑出图的面板，改它比照着重写快得多。注意它是**示例**：转换只保证指标和布局可读，阈值、告警、变量仍要按自己的项目替换。

## 深度链接到 Google Cloud Monitoring Metrics Explorer

有时候你需要在 Grafana 界面和 Google Cloud 控制台之间来回切换来排障。但上下文很容易丢失，想定位到同一条时间序列并不容易。我们在 Grafana dashboard 上引入了到 Cloud Monitoring Metrics Explorer 的深度链接。你可以通过这个链接轻松登录 GCP 控制台，直接落到你想进一步排查的那条时间序列上。

## 与新建 dashboard 流程对齐的改进版查询界面

Cloud Monitoring 在 2020 年底上线了改进后的 dashboard 创建流程，同时带来了针对 [delta 与 cumulative 两种 metric kind](https://cloud.google.com/monitoring/api/v3/kinds-and-types) 的预处理概念。对于 delta 指标，你可以按 rate 来预处理；对于 cumulative 指标，你可以选择按 rate 还是按 delta 来呈现。

这样你就可以选择按原始格式可视化数据，也可以选择一种能方便地转换成速率或数值变化量的格式。

下图是这几项改动在链路中的位置：

![GCP 服务的指标先进 Cloud Monitoring，再由内置数据源插件查询；新查询界面负责 metric kind 的预处理，MQL 编辑器走同一条查询通道，深度链接则把上下文反向带回 Metrics Explorer。](/images/posts/grafana/691-new-in-the-google-cloud-monitoring-data-source-plugin-for-grafana-sample-dashboards-deep-linking-more/01-query-path.svg)

> 💡 **译注**：delta 与 cumulative 的区别决定了「取速率」这一步该由谁做。cumulative 指标（例如 `compute.googleapis.com/instance/cpu/utilization` 之外的很多计数器）是从某个起点累加至今的值，查询时要靠 rate 或相邻两点差分才有意义；delta 指标本身就是区间增量，再套一次 rate 就是错的。Cloud Monitoring 的原生面板把这件事藏在 metric kind 的处理逻辑里，而 Grafana 这边的查询界面必须把它显式暴露成一个选项——这就是为什么「对齐新建 dashboard 流程」值得单独写一条：选错了口径，曲线形状可能看着正常，数值却差一个数量级。

## Monitoring Query Language（MQL）界面已启用

去年，Cloud Monitoring 正式发布了 Monitoring Query Language（MQL），这是一个可以执行高级计算的工具。我们现在在插件里启用了 MQL 编辑器，因此你可以直接在 Grafana 界面里运行已有的 MQL 查询。

## 结语

想了解更多关于如何开始使用 Grafana 的 Google Cloud Monitoring 原生数据源，[请看文档](https://grafana.com/docs/grafana/latest/datasources/google-cloud-monitoring/?pg=new-in-the-google-cloud-monitoring-data-source-plugin-for-grafana-sample-dashboards-deep-linking-more&plcmt=in-text)。我们很想听听你还希望看到哪些功能！

*上手 Grafana dashboard、metrics、logs 和 traces 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=new-in-the-google-cloud-monitoring-data-source-plugin-for-grafana-sample-dashboards-deep-linking-more&plcmt=in-text)，我们全托管的可组合可观测性栈。[免费与付费方案看这里](https://grafana.com/get/?pg=new-in-the-google-cloud-monitoring-data-source-plugin-for-grafana-sample-dashboards-deep-linking-more&plcmt=in-text)。*

---

## 总结

- **内置数据源是前提**：Cloud Monitoring 已随 Grafana 一起发布，插件不再需要单独安装，这降低了整条链路的起步成本。
- **示例 dashboard 解决「第一屏」**：15 个热门 GCP 面板可直接安装，但要记得它们只是模板，阈值和变量需要按项目替换。
- **深度链接解决「上下文丢失」**：从 Grafana 面板跳进 GCP 控制台的同一条时间序列，省掉手工重建查询这一步；这是排障流程里最容易被低估的一环。
- **metric kind 的预处理必须显式选**：delta 指标按 rate 处理、cumulative 指标按 rate 或 delta 呈现，选错口径不会报错，只会给你一条数值不对的曲线。
- **MQL 编辑器把高级计算留在 Grafana**：已有 MQL 查询不用再回控制台执行，这是从「只看图」走向「在 Grafana 里算」的一步。
