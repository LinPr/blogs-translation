# 轻松监控 Linux：Grafana Cloud 集成迎来重大更新

> 原文标题：Monitor Linux with ease: the Grafana Cloud integration gets a major update
> 原文链接：https://grafana.com/blog/monitor-linux-with-ease-the-grafana-cloud-integration-gets-a-major-update/
> 发布日期：2023-05-17

---


## 核心要点

- 下方图表分别展示按 CPU、内存/磁盘与使用率排序的前 25 个节点
- Grafana Agent 过滤配置，减少每个节点产生的时序数量
- 你可以创建 data link，为链接提供更细粒度的上下文，例如把序列名甚至光标所在位置的数值带过去
- 除了已有的 CPU、内存、磁盘与网络指标视图，更新后的 Linux 集成还在顶部新增了一行信息，让你更清楚地了解这是什么机器、分配了哪些资源
- 针对内存、磁盘与文件系统、CPU 子系统同样提供下钻仪表盘

## 导读

Linux 是开发者、企业与个人用户广泛使用的开源操作系统。[Linux](https://www.linux.org/) 以其灵活性、安全性与可靠性著称，因此非常适合作为服务器、桌面与嵌入式设备的选择。它在云上也被大量使用，支撑着世界上许多最大的网站与应用。（全文分 4 个小节展开。）

---

正因为 Linux 如此流行与普及，它也是 Grafana Cloud 使用最多的集成之一，所以我们很高兴分享一些最近的更新，让 [Grafana Cloud 的 Linux 集成](https://grafana.com/solutions/linux-node/monitor/?pg=blog&plcmt=body-txt)变得更加有用！

下面有更多细节，简而言之，我们加入了这些内容：

- 三层视角的 Linux 节点视图，配合新的仪表盘类型——fleet view（集群视图）、单节点概览、以及下钻（drill down）
- 链接与 data link，让视图之间导航更顺畅
- Grafana Agent 过滤配置，减少每个节点产生的时序数量
- 新告警，帮助你更好地掌控 Linux 实例
- 针对重要事件的 Grafana annotations：重启、OOM kill、内核更新

## 为什么 Linux 节点集成的更新很重要

### Fleet view

过去，Linux 集成专注于分析单个特定实例的指标与日志。但如果你在生产环境中，可能管理着成千上万台 VM，逐台翻看并不是件轻松的事。

fleet view 仪表盘就是那块「单一玻璃面板」（single pane of glass），帮你发现节点上的任何问题或异常。

这里的表格视图列出所有节点的主要统计信息与元数据。下方图表分别展示按 CPU、内存/磁盘与使用率排序的前 25 个节点。这些能帮你定位高资源占用或资源饱和。

一旦定位到问题，就可以用表格链接或图表的 [data link](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=monitor-linux-with-ease-the-grafana-cloud-integration-gets-a-major-update&plcmt=in-text#data-links) 跳转到具体主机做进一步检查。你可以创建 data link，为链接提供更细粒度的上下文，例如把序列名甚至光标所在位置的数值带过去。举例来说，如果你的可视化显示四台服务器，你可以为其中一两个添加 data link。

Fleet view 仪表盘与 [Grafana Ansible collection](https://grafana.com/blog/2022/09/01/how-to-get-started-with-the-new-grafana-ansible-collection-for-grafana-cloud/?pg=monitor-linux-with-ease-the-grafana-cloud-integration-gets-a-major-update&plcmt=in-text) 的 agent 角色一起，构成了简化 Linux 集群管理、并与 Grafana Cloud 连通的工具集：Ansible 帮助大规模部署与更新 Grafana Agent，而 Linux 集成帮助查看数据。

### 概览仪表盘

当你在 fleet view 仪表盘点击某个链接时，会进入概览仪表盘，它给出该特定节点最有信息量的指标与日志。除了已有的 CPU、内存、磁盘与网络指标视图，更新后的 Linux 集成还在顶部新增了一行信息，让你更清楚地了解这是什么机器、分配了哪些资源。

在这里，如果你需要进一步检查某个特定资源组（比如内存或网络），只需跳转到对应的下钻仪表盘即可。

### 下钻仪表盘

假设你怀疑该节点的网络栈有问题。你可以从概览仪表盘点击 **Other Node dashboards** 跳到网络仪表盘，查看更多网络指标及其趋势。

这里会包含网卡统计，以及 socket 统计与 TCP、UDP 等协议的指标。

针对内存、磁盘与文件系统、CPU 子系统同样提供下钻仪表盘。比如 CPU 子系统仪表盘大致是这样。

## 指标过滤

这次 Linux 集成更新还配套提供了 Grafana Agent 的新推荐配置，用于过滤来自 node_exporter(unix) 集成模块中那些用处不大但仍有价值的指标。丢弃这类指标可以把采集的时序数量减少三分之一，尤其在 Linux 节点同时作为 Kubernetes 节点使用时更明显，从而帮助你优化 Grafana Cloud [成本](https://grafana.com/pricing/?pg=monitor-linux-with-ease-the-grafana-cloud-integration-gets-a-major-update&plcmt=in-text)。

*（注意：如果你已经部署并运行了 Grafana Agent，请点击[这里](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-linux-node/?pg=monitor-linux-with-ease-the-grafana-cloud-integration-gets-a-major-update&plcmt=in-text#configuration-snippets-for-grafana-agent)查看你的配置是否需要更新。）*

> 💡 **译注**：**node_exporter** 是 Prometheus 生态里采集主机指标的经典 exporter，它会暴露上千个 metrics（每个 CPU 核、每块磁盘、每个网卡、每个挂载点各一套标签组合），而**时序数量 ≈ 指标数 × 标签组合数**。在生产规模下，其中相当一部分（例如各类 `node_*_extents_*`、少见文件系统类型、虚拟网卡）几乎从不被查询，却持续占用存储与计费额度，因此按需 drop 是常见的降本手段。

## 新告警

如果你有一个大型节点集群，告警——配合新的 fleet view——对跟踪可能出现的各种问题极有帮助。本次更新中我们引入了六个新告警，帮助你跟踪节点上的高资源占用或资源饱和。例如，`NodeSystemSaturation` 告警可以在系统很可能耗尽现有资源时通知你，以便你采取相应措施。

## 重启注解：关联事件与指标

虽然我们 Grafana Labs 认为可观测性有多达[四大支柱](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt)（metrics、logs、traces，以及正在成为第四支柱的持续性能分析），但这并不意味着没有其他考虑。事实上，有些人把[事件（events）](https://medium.com/@YuriShkuro/temple-six-pillars-of-observability-4ac3e3deb402)视为可观测性的另一个支柱。这里的要点是：事件可以成为可观测性策略的重要组成部分，而 [Grafana annotations](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=monitor-linux-with-ease-the-grafana-cloud-integration-gets-a-major-update&plcmt=in-text)非常适合可视化关键事件，并把它们与指标关联起来。

本次更新中，我们加入了三类事件作为 annotations：系统重启、内核变更、OOM kill。

把这些重要的系统事件直接放在图表上，有助于理解系统趋势变化的根因。

下图示意三层仪表盘架构，以及它们与采集端的关系：

```
   采集端（客户环境）                        Grafana Cloud
   ┌────────────────────┐
   │ Grafana Agent      │        ┌──────────────────────────────┐
   │  ├─ node_exporter  │───────▶│ ① Fleet view                 │
   │  │   （unix 模块） │        │    表格全节点 + Top25 排序   │
   │  ├─ 指标过滤        │        └───────────────┬──────────────┘
   │  │  （减 1/3 时序）│                        │ 点击节点链接
   │  └─ logs           │                        ▼
   └────────────────────┘        ┌──────────────────────────────┐
                                 │ ② Node overview              │
                                 │    单节点关键指标 + 机型信息 │
                                 └───────────────┬──────────────┘
                                                 │ Other Node dashboards
                                                 ▼
                                 ┌──────────────────────────────┐
                                 │ ③ Drill down                 │
                                 │    CPU / 内存 / 磁盘 / 网络  │
                                 └──────────────────────────────┘

   annotations（重启 / 内核更新 / OOM kill）叠加在①②③的时间轴上
```

从「看清全局」到「定位到节点」再到「深入子系统」，再加上事件注解对齐时间轴，才构成一条完整的排障路径。

这些仪表盘与告警能帮助你轻松地把 Linux 监控搭建起来并跑通，这也是这个集成的目标。

试试我们的 Linux 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

*Grafana Cloud 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 下方图表分别展示按 CPU、内存/磁盘与使用率排序的前 25 个节点
- Grafana Agent 过滤配置，减少每个节点产生的时序数量
- 你可以创建 data link，为链接提供更细粒度的上下文，例如把序列名甚至光标所在位置的数值带过去

**行文脉络**

- 为什么 Linux 节点集成的更新很重要
- 指标过滤
- 新告警
- 重启注解：关联事件与指标

*（本段由正文结构与核心要点自动整理。）*
