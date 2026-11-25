# 在 Grafana Cloud 中观察已删除的 Kubernetes 组件，提升排障与资源管理能力

> 原文标题：Observe deleted Kubernetes components in Grafana Cloud to boost troubleshooting and resource management
> 原文链接：https://grafana.com/blog/observe-deleted-kubernetes-components-in-grafana-cloud-to-boost-troubleshooting-and-resource-management/
> 发布日期：2024-08-09

---


## 核心要点

- 3. 费尽力气把来自不同来源的数据拼成一个历史视图
- 3. 把来自不同工具的数据拼成完整视图
- 在 Grafana Cloud 中回顾整条时间线的能力不仅帮你解决当前问题，还提供了用于提升系统整体韧性的洞察
- 用 kubectl 实现这一点，你必须
- 人工投入： 你必须持续介入才能捕获并保留所需数据

## 导读

作为站点可靠性工程师（SRE），要想有效管理 Kubernetes 基础设施，你需要持续的警觉与对细节的敏锐观察。（全文分 1 个小节展开。）

---

作为这项工作的一部分，你需要看到 Pod、节点与集群的历史数据——即使它们已经被删除或重建。许多 SRE 依赖 kubectl 来做这件事，而它对于实时 Kubernetes 管理确实不可或缺，但在处理历史数据时存在一些显著挑战：

- **人工投入：** 你必须持续介入才能捕获并保留所需数据。
- **复杂性：** 你必须编排多个命令与工具，才能得到完整的历史视图。
- **数据保留：** 你必须搭建并维护额外的基础设施，才能让数据长期可用。

这不仅耗时而且昂贵，还可能为错误与数据缺失打开大门。而这些错误会导致可见性缺失，妨碍有效的排障、资源管理与合规。但借助 [Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，你可以快速克服这些挑战。为了说明这一点，我们跟着一位面临多重问题的 SRE 走一遍，看看 Kubernetes Monitoring 中的历史可见性如何帮上忙。

### **场景 1：调试部署后的应用问题**

假设你在一家繁忙的科技公司工作，刚刚负责了一次新版应用的部署。一切看起来都正常，直到用户开始报告间歇性失败。当你意识到问题可能出在部署过程中创建又被删除的那些 Pod 上时，恐慌袭来。

起初你拼命运行 `kubectl get pods --all-namespaces` 想捕获 Pod 状态，但有问题的 Pod 已经被删了。接着你用 `kubectl logs <pod-name>` 尝试找日志，但那些 Pod 已不存在。走投无路之下，你用 `kubectl describe pod` 查找事件，希望能把谜题拼起来。这个过程既耗时又容易出错，造成更多延误与挫败。

但有了 Grafana Cloud，你[开箱即得历史可见性](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt#analyze-historical-data)。你可以轻松查看那些已删除 Pod 的状态与日志。你不必再手忙脚乱地在临时日志里翻找，而是能从容访问一条时间线，准确看到部署出问题之前发生了什么。这不仅帮你定位问题，还减少了停机时间与用户的挫败感。

还有其他场景历史数据也能在调试中派上用场。例如，也许你在操作一个 Azure Kubernetes Service 集群时误删了所有节点，以为集群会自愈。结果所有 Pod 都处于 pending 状态，没有可用节点。直接影响很严重：应用不可用、用户请求失败、整体系统稳定性受损。然后你决定升级集群以恢复可用状态。升级集群后，节点重新上线，Pod 从 pending 转为 running。

借助 Grafana Cloud 中的 Kubernetes Monitoring，你可以获得历史可见性，理解导致该问题的事件顺序。你能看到[节点是何时被删除的](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt#find-deleted-kubernetes-objects)、Pod 的确切状态变化，以及系统随时间如何响应。

这些详细的历史数据让你能快速定位根因，并实施预防措施以避免将来再次出现此类中断。在 Grafana Cloud 中回顾整条时间线的能力不仅帮你解决当前问题，还提供了用于提升系统整体韧性的洞察。

### **场景 2：优化资源使用**

部署问题解决后，你的下一个任务是优化 Kubernetes 节点的资源使用。你注意到一些节点长期吃紧，而另一些则利用不足。用 kubectl，你可以用 `kubectl top nodes` 与 `kubectl top pods` 这类命令检查当前用量。但要理解过去的使用趋势就得多花功夫。

用 kubectl 实现这一点，你必须：

1. 搭建持久化日志方案，以随时间采集指标。
2. 定期手动导出并存储这些指标。
3. 费尽力气把来自不同来源的数据拼成一个历史视图。

Grafana Cloud 中的 Kubernetes Monitoring 取代了这套繁琐流程。[节点与 Pod 资源使用](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/optimize-resource-usage/?pg=blog&plcmt=body-txt#discover-usage-over-time)的历史数据随手可得，让你能分析趋势并为资源分配做出明智决策。这种可见性帮你优化基础设施，实现更高效、更具成本效益的运行。

于是，当你正在做资源优化任务时，会想起过去为了定期导出指标、存储起来做历史分析而采用的那套笨重的手工做法。但有了 Grafana Cloud，历史数据可以直接查看，因此你能更快、更准确地做出资源分配决策。

### **场景 3：分析过往事故，为将来做更好规划**

就在一切看似平稳运行时，一场重大故障发生了。作为 SRE，你的职责是分析该事故并确保它不再发生。你需要回看 Kubernetes 基础设施在故障之前、期间与之后的状态。

如果你用 kubectl 完成这项任务，就得走一系列步骤，而这些步骤会带来贯穿本篇博文的那些挑战：

1. 定期手动记录 Pod 与节点的状态。
2. 关联来自不同来源的日志，以重建事件顺序。
3. 把来自不同工具的数据拼成完整视图。

这可能导致分析不完整、根因被忽略。例如，假设你发现故障是因为某次升级后丢了一个节点，造成了严重中断。要靠人工把事件日志与节点状态拼起来会非常困难。

相反，你可以用 Grafana Cloud 快速访问历史数据，理解导致故障的事件顺序。借助 Kubernetes Monitoring，你能轻松识别事故的模式与根因。只需点击几下，你就能可视化集群随时间变化的状态、关联指标与[日志](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt#view-logs-and-events)，并得出可落地的洞察，转化为更有效的事故分析与更好的未来规划。

## 今天就上手 Kubernetes Monitoring

在 Kubernetes 中删除 Pod 与节点有充分理由，包括：

- **应用更新：** 部署新版本应用时可能需要删除旧 Pod。
- **伸缩操作：** 调整 Pod 或节点数量以应对变化负载。
- **安全考量：** 通过移除被入侵或过时的 Pod 来应对漏洞。

但正如本文所示，如果处理不当，它会带来严重问题。Grafana Cloud 中的 Kubernetes Monitoring 把潜在的噩梦变成可管理的任务，使之成为任何 SRE、云基础设施管理员或开发者的必备工具。更多信息请访问 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意 kubectl 的「当下快照」与 Kubernetes Monitoring 的「历史时间线」之间的差别：

```
  kubectl：只有当下这一刻
  ┌──────────────────────────────────────────────────────┐
  │ t0        t1        t2        t3        t4      now  │
  │  ·         ·         ·         ·         ·       ▲   │
  │                                        （Pod 已删除）│
  │                                                  │   │
  │  kubectl get pods    → 查不到                        │
  │  kubectl logs        → 容器已回收                    │
  │  kubectl describe    → 事件已过期                    │
  └──────────────────────────────────────────────────────┘

  Kubernetes Monitoring：保留整条时间线
  ┌──────────────────────────────────────────────────────┐
  │ t0        t1        t2        t3        t4      now  │
  │  ●─────────●─────────●─────────●─────────✕───────    │
  │  创建     Running   Running   重启     Deleted       │
  │  │         │         │         │         │           │
  │  └─ 状态 ──┴─ 指标 ──┴─ 日志 ──┴─ 事件 ──┘           │
  │                                                      │
  │  回答三个问题：                                      │
  │   ① 删之前长什么样？ ② 什么时候变的？ ③ 谁/什么导致？│
  └──────────────────────────────────────────────────────┘

  三个场景共用的能力：
  ┌───────────────┬──────────────────────────────────────┐
  │ 场景 1 部署后 │ 已删除 Pod 的状态与日志              │
  │ 场景 2 资源优化│ 节点/Pod 使用趋势（非仅当前值）      │
  │ 场景 3 事故复盘│ 跨时间关联指标与日志，重建事件顺序   │
  └───────────────┴──────────────────────────────────────┘
```

> 💡 **译注**：核心差别在于**数据模型是「当前状态」还是「时间序列」**。kubectl 查询的是 API server 里的实时对象——Pod 一旦被删除，对象、日志、事件都会在保留期后消失，所以事后复盘只能靠「事前有没有人存下来」。Kubernetes Monitoring 走的是另一条路：不管对象是否还存在，其指标与日志都已作为时间序列写入后端，因此「已删除对象」本质上只是一个带时间范围的查询条件（原文所述 "find deleted Kubernetes objects"）。这也解释了为什么场景 2 的历史趋势不需要额外搭持久化日志方案——采集是持续进行的，而非按需抓取。

---

## 总结

**关键结论**

- 3. 费尽力气把来自不同来源的数据拼成一个历史视图
- 3. 把来自不同工具的数据拼成完整视图
- 在 Grafana Cloud 中回顾整条时间线的能力不仅帮你解决当前问题，还提供了用于提升系统整体韧性的洞察

**行文脉络**

- 今天就上手 Kubernetes Monitoring

*（本段由正文结构与核心要点自动整理。）*
