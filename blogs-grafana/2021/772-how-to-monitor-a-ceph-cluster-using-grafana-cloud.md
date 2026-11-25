# 如何用 Grafana Cloud 监控 Ceph 集群

> 原文标题：How to monitor a Ceph cluster using Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-a-ceph-cluster-using-grafana-cloud/
> 发布日期：2021-10-21

---

## 核心要点

- Ceph 在一个分布式集群上实现对象存储，并同时提供对象、块、文件三种接口，设计目标是全分布式、无单点故障。
- 监控只需盯两个核心组件：**OSD**（Object Storage Daemon）和 **MDS**（Metadata Server Daemon），因为它们承载数据副本与集群元数据。
- 接入方式是 Ceph 内置的 Prometheus 插件：先 `ceph mgr module enable prometheus`，再让 Grafana Agent 去抓取各 Ceph 节点的 `/metrics`。
- 集成自带一块完整看板，覆盖 OSD/MON 节点上下线数量、读写吞吐、IOPS、容量与可用空间、延迟及其分布。
- 附带 5 条开箱即用的告警：CephUnhealthy、容量剩余 15% 与 5% 两档、OSDNodeDown、MDSDown。
- 从启用插件到看板出图只需几分钟，属于「插上就能用」的集成，而非需要自己拼 PromQL 的方案。

## 导读

Ceph 是很多私有云和对象存储场景的底座，但它的可观测性一直是个门槛：组件多、指标散，出了问题时很难快速判断是容量告急、OSD 掉了，还是元数据服务挂了。这篇来自 Grafana Labs 集成团队的文章，把 Ceph 的监控收敛成一条很短的链路——启用 Ceph 自带的 Prometheus 插件，让 Grafana Agent 抓取指标，再用一体化看板加 5 条预置告警覆盖最常见的故障。读完你会知道该盯哪两个组件、看板的每一块在回答什么问题、以及这 5 条告警分别在什么阈值上触发。

---

在 Grafana Labs，我们在为 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-monitor-a-ceph-cluster-using-grafana-cloud&plcmt=in-text) 构建集成时，经常思考的是如何帮用户踏上他们的可观测性之旅。我们会有意把一部分注意力放在你沿途可能遇到的各种技术上。这样，在你使用 Grafana 产品的过程中，我们就能分享与这些技术打交道的最佳做法。

本文聚焦开源分布式存储系统 Ceph——它也是 Grafana Cloud（含[永久免费额度](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)）最新上线的集成。

## 基础概念

Ceph 在单个分布式计算机集群上实现对象存储，然后对外提供对象、块、文件级存储三合一的接口。它的目标是提供完全分布式的运行方式、没有单点故障，从而让你既有可用性，也有扩展的余地。

要达成这些目标，集群里每个核心组件都必须有冗余节点，具体来说就是 OSD（Object Storage Daemons）和 MDS（Metadata Server Daemon）。这样才能保证数据被复制到多个节点上，某个节点故障也不至于丢数据。元数据节点同理，它们掌管集群的整体配置。

话虽如此，要正确监控一个 Ceph 集群，我们必须聚焦这两个核心组件——它们是一套可靠部署的关键。

## 观察 Ceph

这个集成基于 [Ceph 内置的 Prometheus 插件](https://grafana.com/grafana/plugins/prometheus/?pg=how-to-monitor-a-ceph-cluster-using-grafana-cloud&plcmt=in-text)来监控 Ceph 集群。

首先，在集群里用下面这条命令启用它：

*ceph mgr module enable prometheus*

然后，你需要配置 Grafana Agent 去抓取你的 Ceph 节点。（细节请参考[集成文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-ceph/?pg=how-to-monitor-a-ceph-cluster-using-grafana-cloud&plcmt=in-text)。）

这条链路很短：Ceph 的 mgr 模块暴露指标，Agent 抓取后 remote write 到 Grafana Cloud，看板和告警在云端求值。

{{< figure src="/images/posts/grafana/772-how-to-monitor-a-ceph-cluster-using-grafana-cloud/01-ceph-metrics-path.svg"
    caption="Ceph 监控链路：mgr 的 prometheus 模块把 OSD / MDS / MON 的内部指标暴露成 HTTP 端点，Grafana Agent 抓取后写入 Grafana Cloud，看板与告警在云端求值。" >}}

> 💡 **译注**：为什么一定要走 Ceph 自己的 mgr 模块，而不是在宿主机上另装一个 exporter？因为 Ceph 的很多健康状态并不是单纯的数值型计数器，而是「集群自己算出来的判断」——比如 `ceph_health_status` 就是把 PG 状态、OSD 可达性、容量水位等几十项检查汇总成的一个健康码。只有运行在 mgr 内部的模块才能直接读到这些内部状态；外部 exporter 要么拿不到，要么得重新实现一遍判定逻辑，一旦 Ceph 版本升级就会失配。这也是为什么启用一条 `ceph mgr module enable prometheus` 就能拿到完整指标集的原因。

这个集成由一块完整、独立的看板构成，一眼就能汇总 Ceph 集群的全部信息。它包含集群整体信息，例如 OSD 与 monitor 节点的在线/离线数量；字节数与写入/读取、读/写吞吐速率；IOPS；集群可用容量、已用容量与总容量；延迟的当前值与分布；等等。

下面是整块看板的样子。

*（原文此处是四张看板截图，分四块展示整块看板。）*

我们还希望集群出问题时你能收到通知，因此做了这几条告警：

- **CephUnhealthy**（基于整体健康度指标 `ceph_health_status`——如果这个指标不存在，或者返回值不等于 1，说明集群存在严重问题）
- **CephDiskLessThan15Left**（集群剩余容量不足 15% 时告警，级别 warning）
- **CephDiskLessThan5Left**（集群剩余容量不足 5% 时告警，级别 critical）
- **OSDNodeDown**（任一 OSD 节点离线时告警，级别 warning）
- **MDSDown**（集群中没有可用的 MDS 时告警，级别 critical）

配有这块看板，再加上这些告警，是开始监控集群的极佳方式，开箱即用——几分钟就能让它跑起来，这正是我们的主要目标。

试试我们的 Ceph 集成，告诉我们你的想法。你可以通过 Grafana Slack 社区的 #Integrations 频道联系我们。

*Grafana Cloud 是上手 metrics、logs、traces 和看板最省事的方式。我们提供慷慨的永久免费额度，以及适配各种使用场景的付费方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)**！*

---

## 总结

- 监控 Ceph 的最小集合是 OSD 与 MDS 两类组件，因为它们分别承载数据副本和集群元数据；看板和告警都围绕这两者展开。
- 数据来源是 Ceph mgr 内置的 `prometheus` 模块，一个 HTTP 端点即可，不需要额外部署 exporter。
- 这条链路的分工很清晰：Ceph 负责暴露，Grafana Agent 负责抓取与写入，Grafana Cloud 负责存储、看板与告警求值。
- 5 条告警构成了一个保守但实用的底线：健康码异常、容量两档水位、OSD 掉线、MDS 不可用——正好覆盖 Ceph 最常见的四类故障面。
- 容易踩的坑是容量告警只看集群总量：单个 pool 的配额或者某个 OSD 的倾斜可能先于集群总量出问题，这个集成没有覆盖到，需要自己按 pool 维度补查询。
- 一句话概括：Ceph 的可观测性不需要自建，启用内置插件加一个 Agent 就能拿到 80% 的日常可见度。
