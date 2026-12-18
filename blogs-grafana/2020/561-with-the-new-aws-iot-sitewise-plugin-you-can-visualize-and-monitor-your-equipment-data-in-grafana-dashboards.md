# 新的 AWS IoT SiteWise 插件：在 Grafana 仪表盘里可视化并监控设备数据

> 原文标题：With the new AWS IoT SiteWise plugin, you can visualize and monitor your equipment data in Grafana dashboards
> 原文链接：https://grafana.com/blog/with-the-new-aws-iot-sitewise-plugin-you-can-visualize-and-monitor-your-equipment-data-in-grafana-dashboards/
> 发布日期：2020-12-17

---

## 核心要点

- Grafana Labs 与 AWS 合作推出 AWS IoT SiteWise 数据源插件，把工业设备数据接进 Grafana 仪表盘。
- 核心能力是在查询编辑器里按 asset model 或按 hierarchy 选资产，再取 property 的值、历史与聚合（如一段时间的平均功率）。
- 插件支持 Grafana 标准告警，也支持 annotations，例如把所有「坏数据」打上标注。
- 配合模板变量，同一块仪表盘可以先看整座风电场的总功率，再下钻到单台风机。
- 可以把 SiteWise 数据与其他数据源的指标混在同一块面板里做关联分析。

## 导读

这篇是 AWS IoT SiteWise 插件的发布说明，回答的是「工业设备数据怎么进 Grafana，能用到什么程度」。结论是它把 SiteWise 的资产模型（model / asset / hierarchy / property）直接映射成 Grafana 的查询维度，所以用起来不像「查一个时序库」，更像「在资产树上点选」。读完你能判断这个插件是否适合你的场景：如果你在建工厂、产线或风电场的运维大屏，它能省掉自己写 ETL 的功夫；如果你只关心指标聚合的精度与延迟，答案则取决于 SiteWise 本身怎么算那些工业性能指标。

---

我们与 AWS 团队合作，刚刚上线了又一个 AWS 集成：[AWS IoT SiteWise plugin for Grafana](https://grafana.com/grafana/plugins/grafana-iot-sitewise-datasource?pg=with-the-new-aws-iot-sitewise-plugin-you-can-visualize-and-monitor-your-equipment-data-in-grafana-dashboards&plcmt=in-text)。

[AWS IoT SiteWise](https://aws.amazon.com/iot-sitewise/) 是一项托管服务，帮助用户大规模地采集、存储、组织并监控跨设施的工业设备数据。制造业、食品饮料业以及能源与公用事业领域的组织使用 AWS IoT SiteWise 来计算常见的工业性能指标，并构建应用，以分析多个站点的工业设备数据。

现在，有了这个新插件，用户可以在 Grafana 中可视化所有这些 AWS IoT SiteWise 指标，充分利用 Grafana 提供的丰富可视化选项，并把它们与来自多个数据源的其他数据组合到同一块 Grafana 仪表盘中。

> 💡 **译注**：这里的关键差别在数据模型，而不是「多了一个数据源」。SiteWise 里的一切围绕 asset model 组织：model 定义一类设备有哪些 property（比如某型号风机的「功率」「转速」「温度」），asset 是 model 的一个实例（具体某台风机），hierarchy 则把 asset 按「风电场 → 风机」这样的父子关系挂成树。传统时序库只认识「指标名 + label」，想按资产树查询就得自己维护映射表；插件把 model / hierarchy / property 直接做成查询维度，正是为了让工业场景的「按设备层级看数据」变成一次点选。

## 功能

我们在 [AWS 文档的入门教程](https://docs.aws.amazon.com/iot-sitewise/latest/userguide/monitor-wind-farm.html#monitor-tutorial-create-project)里描述的风电场示例基础上，做了一块[演示用的 Grafana 仪表盘](https://play.grafana.org/d/avzwehmz/demo-wind-farm?orgId=1)。

下面我们来看看这个插件的一些功能。

### Asset browser

AWS IoT SiteWise 插件的核心功能，是能在 Grafana 仪表盘中展示 asset property 及其聚合。

查询编辑器允许你按 model 选择资产，例如某一型号风机的全部实例……

……或者按 hierarchy 选择，例如风电场里的所有风机。

对每个 asset，你可以取 property 的值，例如它当前发了多少电。

![查询路径：在资产树上按 model 或 hierarchy 选中 asset 与 property，插件把选择翻译成 SiteWise 查询，结果回到 Grafana 面板、告警与标注。](/images/posts/grafana/561-with-the-new-aws-iot-sitewise-plugin-you-can-visualize-and-monitor-your-equipment-data-in-grafana-dashboards/01-query-path.svg)

你还能查看 property 历史——即这些值随时间的变化——以及 property 聚合，例如某一段时间内的平均功率。

使用模板变量，你可以先看整座风电场总功率的全局视图，再下钻到每台风机。

### 告警

插件支持 Grafana 的标准告警。

### 标注

AWS IoT SiteWise 插件同样支持 annotations。例如你可以把所有「坏」数据标记为标注。

## 更多信息

你可以从[插件下载页](https://grafana.com/grafana/plugins/grafana-iot-sitewise-datasource?pg=with-the-new-aws-iot-sitewise-plugin-you-can-visualize-and-monitor-your-equipment-data-in-grafana-dashboards&plcmt=in-text)以及 [AWS 博客](https://aws.amazon.com/about-aws/whats-new/2020/12/introducing-aws-iot-sitewise-plugin-for-grafana/)了解更多关于 AWS IoT SiteWise plugin for Grafana 的信息。关于 [models](https://docs.aws.amazon.com/iot-sitewise/latest/userguide/create-asset-models.html)、[assets](https://docs.aws.amazon.com/iot-sitewise/latest/userguide/create-assets.html)、[hierarchies](https://docs.aws.amazon.com/iot-sitewise/latest/userguide/asset-hierarchies.html) 与 [properties](https://docs.aws.amazon.com/iot-sitewise/latest/userguide/asset-properties.html) 的更多信息，请参阅 [AWS IoT SiteWise 网站](https://aws.amazon.com/iot-sitewise/)或[开发者指南](https://docs.aws.amazon.com/iot-sitewise/)。

---

## 总结

- **插件的价值在模型映射，不在查询语法**：model / asset / hierarchy / property 被做成查询维度，才让「按设备层级看数据」不需要额外维护指标与资产的对应关系。
- **三个使用层次要分清**：单点 property 值用于实时看板，property 历史用于趋势，property 聚合用于跨时段的 KPI（如平均功率），三者的查询写法与延迟特征都不同。
- **模板变量是这个插件真正的下钻开关**：没有它，全局视图与单台设备视图得靠多块面板硬拼。
- **告警与标注都是「Grafana 标准行为」**：这意味着它们受 Grafana 侧的统一评估与权限控制，而不是 SiteWise 自己在云端告警。
- 一句话：这是把工业资产树接进 Grafana 查询层的一块拼图，适合已经有 SiteWise 数据、只缺统一可视化入口的团队。
