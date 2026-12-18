# Grafana 如何为 AWS IoT TwinMaker 的 IoT 数据提供动态可视化

> 原文标题：How Grafana powers the dynamic visualizations of IoT data for AWS IoT TwinMaker
> 原文链接：https://grafana.com/blog/how-grafana-powers-the-dynamic-visualizations-of-iot-data-for-aws-iot-twinmaker/
> 发布日期：2021-12-22

---

## 核心要点

- AWS 在 2021 年 re:Invent 上发布了数字孪生服务 AWS IoT TwinMaker（预览版），用于为楼宇、工厂、工业设备、产线等现实系统建立数字孪生。
- Grafana 在集成中负责取数：把 AWS IoT SiteWise 告警、Amazon Kinesis Video Streams、SQL、Prometheus 等异构数据源统一拉进同一块面板。
- 取数之后由 Grafana 的 Amazon Managed Grafana 的 AWS IoT TwinMaker 插件，把孪生模型渲染成运维人员看设备用的 Web 应用。
- 关键体验是「上下文相关的布局」：用户在模型里缩放、点击某台设备，仪表盘布局随之切换成只与当前视角相关的内容。
- 这一集成体现的是 Grafana 的「大帐篷」（big tent）数据源哲学——不要求数据同源，只负责把现实系统的数据组织起来并可视化。

## 导读

这是一篇简短的产品集成介绍，回答「Grafana 在 AWS 数字孪生方案里到底承担什么角色」。结论是分工明确：TwinMaker 描述物理实体之间的关系与存放孪生模型，Grafana 负责跨数据源取数、按上下文组织面板，并把结果推到运维现场用的界面上。读完之后你能理解这类工业可视化方案的组件边界，以及为什么「上下文相关的布局」比静态大屏更适合现场巡检。

---

在今年的 re:Invent 上，AWS 发布了其新的数字孪生服务 [AWS IoT TwinMaker](https://aws.amazon.com/iot-twinmaker/)（预览版），它让用户可以为楼宇、工厂、工业设备、生产线等现实世界的系统创建数字孪生。

要利用数字孪生来监控和改进某个物理系统的运营，需要从 IoT 传感器、过程仪表、摄像头和企业系统摄取数据，并对来自这些完全不同的源的数据进行整理和关联。而这正是 Grafana 的用武之地。

我们很自豪地分享我们与 AWS IoT TwinMaker 合作完成的工作。Grafana 与种类繁多的数据源之间的互操作性——我们称之为「大帐篷」（big tent）哲学——让 AWS IoT TwinMaker 的用户能够组织和可视化来自其现实系统的数据，无论数据源自何处。

在这篇博文中，我们会走一遍通过 AWS IoT TwinMaker 与 Grafana 集成可以获得的一些很棒的功能。

## 与多种数据源集成

在底层，Grafana 从用户的系统中抓取那些完全不同的数据，涵盖从 [AWS IoT SiteWise](https://grafana.com/blog/2020/12/16/with-the-new-aws-iot-sitewise-plugin-you-can-visualize-and-monitor-your-equipment-data-in-grafana-dashboards/?pg=how-grafana-powers-the-dynamic-visualizations-of-iot-data-for-aws-iot-twinmaker&plcmt=in-text) 告警、[Amazon Kinesis Video Streams](https://aws.amazon.com/kinesis/) 到存放在 SQL、Prometheus 及其他数据源中的 IoT 数据。

下图示意这套集成中的取数路径：

![TwinMaker 只承载孪生模型（实体与设备的关系），真正的指标与视频由 Grafana 通过各数据源插件在查询时实时拉取，因此数据无需先搬进孪生存储。](/images/posts/grafana/820-how-grafana-powers-the-dynamic-visualizations-of-iot-data-for-aws-iot-twinmaker/01-data-path.svg)

数字孪生创建好之后，开发者可以用面向 [Amazon Managed Grafana](https://aws.amazon.com/grafana/) 的 AWS IoT TwinMaker 插件，构建一个基于 Web 的应用，把数字孪生显示在工厂操作员和维护工程师用来监控、检查设施与工业系统的设备上。

> 💡 **译注**：这里的分工值得留意——数字孪生本身通常不存时序数据，它存的是「哪台设备在哪个位置、与其他实体是什么关系」，以及某个面板该绑定哪个数据源。指标和视频在查询时才从 SiteWise、Kinesis 等处拉取。这样设计的好处是孪生模型不会成为又一个数据副本，也不会因为传感器数据量大而膨胀；代价是每次交互都依赖下游数据源可用，数据源的延迟会直接体现在看板上。

## 上下文相关的布局与可视化

在 AWS IoT TwinMaker 中浏览模型时，用户会放大到特定的 IoT 设备，并得到一个根据其当前查看对象生成的 Grafana 仪表盘布局。

例如，在这个饼干工厂的模型里，你可以在针对特定搅拌机定制的仪表盘之间切换，或者查看另一台电机。点击设备会切换布局，以展示与该特定视角相关的内容。

要了解更多关于如何创建数字孪生的信息，请查看 [AWS IoT TwinMaker 文档](https://docs.aws.amazon.com/iot-twinmaker/index.html)，并阅读[如何上手](https://grafana.com/grafana/plugins/grafana-iot-twinmaker-app/?pg=how-grafana-powers-the-dynamic-visualizations-of-iot-data-for-aws-iot-twinmaker&plcmt=in-text)面向 Grafana 的 AWS IoT TwinMaker 应用插件。

## 总结

- **分工是这套方案的核心**：TwinMaker 管孪生模型与实体关系，Grafana 管跨源取数与可视化渲染，两者通过 Amazon Managed Grafana 的插件衔接。
- **「大帐篷」哲学在这里是可验证的工程选择**：SiteWise、Kinesis Video Streams、SQL、Prometheus 走的是不同的插件与查询路径，用户不需要先把数据统一搬到某个存储里。
- **上下文相关布局是相对静态大屏的关键改进**：布局由「用户当前在看哪个实体」驱动，现场巡检时不必在几十块面板里手动找对应那一块。
- **适用边界**：这套集成面向工业/楼宇场景的运维人员，前提是孪生模型已经把实体与设备的关系建好；模型没建好，插件再好也只能显示空面板。
- 容易踩的坑是把「预览版」当成可长期依赖的稳定能力——文中明确标注 AWS IoT TwinMaker 当时仍处于 preview。
