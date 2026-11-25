# 现在你可以在 Grafana 可观测性仪表盘里接入 Amazon Timestream 了

> 原文标题：Now you can add Amazon Timestream to your Grafana observability dashboard
> 原文链接：https://grafana.com/blog/now-you-can-add-amazon-timestream-to-your-grafana-observability-dashboard/
> 发布日期：2020-10-01

---

## 核心要点

- AWS 于 2020-10-01 发布 Amazon Timestream，一款面向 IoT 场景、快速可扩展的无服务器时序数据库。
- Grafana 开箱即用地支持 Timestream，无需额外开发就能把原生 SQL 风格的 Timestream 查询直接画成面板。
- Grafana Labs 应用 VP Ryan McKinley 表示，Grafana 的定位是让用户自己拼装可观测性仪表盘，因此与各技术厂商共建数据源插件是长期优先级。
- 这篇是产品发布公告，正文只有一段介绍、一段引语和一句邀请反馈，没有配置步骤或插件细节。

## 导读

这是一篇很短的发布公告，回答的是「Timestream 发布当天，Grafana 用户能不能直接用」。答案是能：通过 Grafana 的 Timestream 数据源，原生查询可以直接在面板里可视化，不需要自己写转换层。读完你会知道 Timestream 的定位（IoT、无服务器、时序）、Grafana 在其中扮演的角色，以及这篇公告本身没有覆盖什么——具体的插件安装、查询语法和鉴权配置，都得到文档里找。

---

今天，AWS 发布了 [Amazon Timestream](https://aws.amazon.com/timestream/)，一款面向 IoT 用例专门打造的快速、可扩展的无服务器时序数据库。如果你正打算试试 Timestream，那么可以放心：Grafana 开箱即用地支持把 Timestream 的原生查询可视化出来。

下面是在 Grafana 中可视化的几个 Timestream SQL 风格查询的示例：

> 💡 **译注**：这里说的「开箱即用」是指数据源插件随 Grafana 一起提供，而不是要你先装一个第三方插件。意义在于选型：团队评估时序数据库时，最怕的是「库里写进去了、看板却画不出来」，中间得自己搭一层导出或转换服务。Grafana 直接认 Timestream 的原生查询语言，等于把这个成本降到了零——但也仅止于此，查询性能、跨库 join、长期成本这些真正决定选型的问题，公告并没有回答。

Grafana Labs 应用副总裁 Ryan McKinley 表示：“Grafana 已经成为世界上最流行的可视化技术，尤其是因为它让用户能够自己拼装可观测性仪表盘。我们把与各技术领域的领先者合作、共同构建支持用户关键目标的插件当作优先事项。Amazon Timestream 作为 IoT 与时序数据的数据源很有潜力，我们很期待看到社区如何利用它。”

我们期待看到你用 Timestream 和 Grafana 做出什么。欢迎告诉我们你的想法！

## 总结

- **这条公告的信息量只有一个点**：Timestream 上线当天，Grafana 就能直接查它，不用自己造中间层。
- **适用场景由 AWS 定义**：Timestream 面向 IoT 与时序数据、主打无服务器与自动伸缩，不是通用 OLTP 数据库的替代品。
- **公告不等于教程**：插件安装位置、鉴权方式（AWS IAM）、查询编辑器用法，文中一概未提，实际落地要回到 Grafana 数据源文档。
- **对选型的意义在「可视化侧不再是阻塞项」**：数据能进库、也能立刻被画出来，剩下的取舍就回到写入成本、查询延迟与保留策略上。
- 一句话：这是一次「数据源覆盖面 +1」的宣布，不是一篇能照着做的操作指南。
