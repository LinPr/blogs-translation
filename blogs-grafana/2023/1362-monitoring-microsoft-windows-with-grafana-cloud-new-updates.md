# 用 Grafana Cloud 监控 Microsoft Windows：最新更新

> 原文标题：Monitoring Microsoft Windows with Grafana Cloud: new updates
> 原文链接：https://grafana.com/blog/monitoring-microsoft-windows-with-grafana-cloud-new-updates/
> 发布日期：2023-12-06

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 表格下方，图表按 CPU、内存/磁盘与使用量展示排名前 25 的节点，便于发现高资源占用或饱和
- 这意味着我们能轻松提供具有统一风格与用户体验的 dashboard 与集成
- 与 Linux 集成的机群视图相同，Windows 机群视图 dashboard 是一个综合解决方案，提供统一视角来识别节点上的任何问题或异常
- 新增告警。 通过追踪高资源占用或其他问题，更好地控制 Windows 实例

## 导读

Windows 被开发者、企业和个人广泛使用。这个操作系统以适应性、安全性与可靠性著称，是服务器、桌面与嵌入式设备的首选。它在云中也占据重要地位，是众多大型网站与应用的基础。（全文分 4 个小节展开。）

---

考虑到它如此普及，我们的 [Windows 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-windows-exporter/?pg=blog&plcmt=body-txt)成为最受欢迎的 [Grafana Cloud 解决方案](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)之一 —— 通过预置 dashboard、指标与告警来监控第三方软件 —— 一点也不意外。也正因如此，我们很高兴宣布最近的增强，进一步提升了 Windows 集成在 Grafana Cloud 中的实用性！

这些更新让 Grafana Cloud 的 Windows 集成更全面、更易用，满足不同环境下用户的多样需求，包括需要同时管理 Linux 与 Windows 的环境。以下是关键改进速览：

- **与 Linux 监控对齐。** 我们把 Windows dashboard 的风格与体验同 [Linux 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-linux-node/?pg=blog&plcmt=body-txt)所用的保持一致。
- **三层视图。** 用新的 dashboard 类型监控 Windows 节点：机群视图（fleet view）、单节点概览、以及高级下钻。
- **增强导航。** 用数据链接在不同 dashboard 之间更顺畅地切换。
- **新增告警。** 通过追踪高资源占用或其他问题，更好地控制 Windows 实例。
- **Grafana annotation 集成。** 看到系统重启、日志中的严重系统错误、Windows 服务失败等关键事件。

## 为什么 Windows 集成更新很重要

### 通用操作系统 dashboard

我们相信[监控即代码（monitoring-as-code）](https://thenewstack.io/monitoring-as-code-what-it-is-and-why-you-need-it/)是构建现代可观测系统的正确方式。因此我们用最近重构的 Jsonnet 库 [Grafonnet](https://grafana.github.io/grafonnet/index.html) 这类工具来构建集成 dashboard。Jsonnet 的灵活性与 Grafonnet 对 Grafana schema 版本 10 及以上的完整支持，让我们能在其上构建自己的辅助库，例如 [commonlib](https://jsonnet.org/)或 [logs-lib](https://github.com/grafana/jsonnet-libs/tree/master/logs-lib)。

但这对我们的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用户意味着什么？简单说，有了新的工具栈，我们可以把 dashboard 的不同部分模块化 —— 比如常用 panel —— 在一处定义，在多处复用。这意味着我们能轻松提供具有统一风格与用户体验的 dashboard 与集成。

这正是这里发生的事：Linux 与 Windows 集成的 dashboard 布局与 panel 风格尽可能保持一致。例如，下面是 Linux 集成的概览 dashboard：

%3Aquality(90)%2F&w=3840&q=75)

下面是 Windows 集成，dashboard 设计与之相似：

%3Aquality(90)%2F&w=3840&q=75)

许多公司混合使用 Windows 与 Linux，因此让 dashboard 之间拥有一致的外观与手感，应该能让工程师更容易在 Grafana Cloud 中掌握所有这些环境。

### 机群视图

以前，Windows 集成主要聚焦于分析单个实例的指标与日志。然而在生产环境中，管控范围可能延伸到数十万台 VM，遍历所有这些 VM 会变成一件复杂的事。

与 Linux 集成的机群视图相同，Windows 机群视图 dashboard 是一个综合解决方案，提供统一视角来识别节点上的任何问题或异常。

%3Aquality(90)%2F&w=3840&q=75)

在这个 dashboard 中，表格视图呈现所有节点的关键统计与信息。表格下方，图表按 CPU、内存/磁盘与使用量展示排名前 25 的节点，便于发现高资源占用或饱和。

一旦你在 dashboard 中发现问题，可以利用表格链接或图表的数据链接无缝跳转到具体主机做更详细的检查。Windows 机群视图 dashboard 与 Linux 机群视图 dashboard 一起，构成简化接入 Grafana Cloud 的 VM 机群管理的工具集中关键的一环。

### 概览 dashboard

概览 dashboard 是另一个例子，说明我们如何镜像 Linux 集成中的做法。当你点击机群视图 dashboard 里的某个链接，它会带你到概览 dashboard，那里给出关于某个具体节点最有用的指标。除已有的 CPU、内存、磁盘与网络指标视图外，更新后的 Windows 集成还在顶部新增了一行信息区。这让你更清楚自己看的是哪个实例、配置了哪些资源。

%3Aquality(90)%2F&w=3840&q=75)

想进一步查看内存或网络指标这类具体资源组，只需导航到对应的下钻 dashboard。

### 下钻 dashboard

假设你怀疑该节点存在逻辑磁盘问题。你可以从概览 dashboard 点击 **Other Windows** dashboard，跳到文件系统与磁盘 dashboard，查看更丰富的磁盘性能指标及其趋势。

%3Aquality(90)%2F&w=3840&q=75)

下钻 dashboard 还可以查看日志、CPU 与系统。例如下面是日志 dashboard，你可以选择不同的事件通道、来源与严重级别，并跨多台 Windows 主机关联日志：

%3Aquality(90)%2F&w=3840&q=75)

## 新增告警

对于大规模的 Windows 机群，新的机群视图配合告警，在监控与处理潜在问题方面发挥关键作用。本次更新包含[三个新增告警](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-windows-exporter/?pg=blog&plcmt=body-txt#alerts)，用于追踪实例的高资源占用或其他问题。例如 `WindowsNTPTimeOffset` 告警可以帮你发现系统时钟同步的延迟与失败。

## 用 Grafana annotation 关联事件与指标

正如我们在 Linux 集成的[博文](https://grafana.com/blog/2023/05/16/monitor-linux-with-ease-the-grafana-cloud-integration-gets-a-major-update/?pg=blog&plcmt=body-txt)中指出的，事件可以是可观测性战略中的重要信号，而 [Grafana annotation](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=blog&plcmt=body-txt)非常适合可视化关键事件并将它们与指标趋势关联。

在本次更新中，我们加入了三类事件作为 annotation：系统重启、日志中的严重事件、以及 Windows 服务失败。

%3Aquality(90)%2F&w=3840&q=75)

## 现在就使用新的改进版 Windows 集成

通过这次 Windows 集成更新，我们力求让在 Grafana Cloud 中监控多种操作系统比以往更容易。Linux 与 Windows 拥有一致而熟悉的体验与风格，无论问题出现在哪种环境，你都能自在地可视化不同环境并在问题出现时下钻。

试试我们的 Windows 集成，并告诉我们你的想法！如果你已安装 Windows 集成，别忘了在 Connections 控制台中更新它。你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

下图示意这次三层 dashboard 的组织方式：

```
  第一层：fleet view（机群视图）
  ┌────────────────────────────────────────────────────────┐
  │  所有节点表格 + Top 25 按 CPU / 内存 / 磁盘 / 使用量     │
  │  用来回答：哪台机器有问题？                              │
  └───────────────┬────────────────────────────────────────┘
                  │ 点击表格行 / 数据链接
                  ▼
  第二层：overview（单节点概览）
  ┌────────────────────────────────────────────────────────┐
  │  顶部信息行（实例身份 + 已配置资源）                     │
  │  CPU / 内存 / 磁盘 / 网络 关键指标                       │
  │  用来回答：这台机器哪个维度异常？                        │
  └───────────────┬────────────────────────────────────────┘
                  │ 点击 Other Windows dashboards
                  ▼
  第三层：drill down（下钻）
  ┌──────────────────────┬──────────────────────┐
  │  filesystem & disks  │  logs                │
  │  CPU                 │  system              │
  │  用来回答：具体是哪块盘、哪个事件通道出问题？           │
  └──────────────────────┴──────────────────────┘
```

三层之间用 data link 串联，因此从「机群级别的异常」到「单台机器的某个具体资源」只需两次点击。

> 💡 **译注**：这里说的「与 Linux 集成对齐」不只是视觉统一，背后是 Jsonnet 层面的复用 —— panel 定义在 commonlib 里一份，Linux 与 Windows 两个集成都从同一份代码生成，因此字段名、阈值、单位、颜色映射天然一致。这也意味着两边的改进会同时受益：修一个 panel，两个集成一起修。

*Grafana Cloud 是上手指标、日志、trace、dashboard 等等最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 表格下方，图表按 CPU、内存/磁盘与使用量展示排名前 25 的节点，便于发现高资源占用或饱和
- 这意味着我们能轻松提供具有统一风格与用户体验的 dashboard 与集成

**行文脉络**

- 为什么 Windows 集成更新很重要
- 新增告警
- 用 Grafana annotation 关联事件与指标
- 现在就使用新的改进版 Windows 集成

*（本段由正文结构与核心要点自动整理。）*
