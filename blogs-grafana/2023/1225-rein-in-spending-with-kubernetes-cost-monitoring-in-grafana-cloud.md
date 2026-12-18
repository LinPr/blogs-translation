# 用 Grafana Cloud 的 Kubernetes 成本监控管住开支

> 原文标题：Rein in spending with Kubernetes cost monitoring in Grafana Cloud
> 原文链接：https://grafana.com/blog/rein-in-spending-with-kubernetes-cost-monitoring-in-grafana-cloud/
> 发布日期：2023-06-27

---


## 核心要点

- OpenCost 已成为 Grafana Labs 理解自身 Kubernetes 云开销、提升效率的重要资源，我们近期也加入了 OpenCost 社区，成为贡献伙伴
- 它也与近期发布的资源利用效率特性相辅相成，两者都包含在 Kubernetes Monitoring 方案中，而该方案在 Grafana Cloud 的所有档位中可用
- 在 Kubernetes Monitoring 的 Cost 视图中，你会看到提供全面洞察的可视化，让你能立刻开始
- 通过持续监控与优化，你可以消除不必要的开支、提升成本效率、最大化投资回报
- 细粒度成本可见性。 获得跨集群舰队（fleet）的成本明细，从而找出资源密集的组件并合理分配资源，例如 pods、deployments 与持久卷（PV）

## 导读

随着你的 Kubernetes 基础设施——以及你的业务——不断增长，管理整套栈的头痛也随之增长。而由于控制成本对组织的健康至关重要，你需要对这套复杂系统有可见性，才能确保钱花得明智。（全文分 3 个小节展开。）

---

正因如此，我们很高兴在 Grafana Cloud 中推出 [Kubernetes 成本监控](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/manage-costs/?pg=blog&plcmt=body-txt)这一新特性。Kubernetes 成本监控受我们内部成本管理经验的启发，实时度量并分摊基础设施与容器成本。它也与近期发布的[资源利用效率特性](https://grafana.com/blog/2023/03/03/how-to-optimize-resource-utilization-with-kubernetes-monitoring-for-grafana-cloud/?pg=blog&plcmt=body-txt)相辅相成，两者都包含在 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 方案中，而该方案在 Grafana Cloud 的所有档位中可用。

Kubernetes 成本监控特性基于 [OpenCost](https://www.opencost.io/)，这是一个[开源成本监控工具](https://github.com/opencost/opencost)，提供对 Kubernetes 当前与历史开销及资源分配的可见性。OpenCost 已成为 Grafana Labs 理解自身 Kubernetes 云开销、提升效率的重要资源，我们近期也[加入了 OpenCost 社区](https://grafana.com/blog/2023/02/02/how-grafana-labs-uses-and-contributes-to-opencost-the-open-source-project-for-real-time-cost-monitoring-in-kubernetes/?pg=blog&plcmt=body-txt)，成为贡献伙伴。

在这篇博客中，我们将深入 Grafana Cloud 中 Kubernetes 成本监控的技术细节。我们也会探讨它对站点可靠性工程师（SRE）、Kubernetes 管理员与工程负责人的诸多好处——他们每个人都能以不同方式使用这套方案，对自己的 Kubernetes 成本获得细粒度控制。

## Grafana Cloud 中的 Kubernetes 成本监控是什么？

Kubernetes 成本监控是 Grafana Cloud 中 Kubernetes Monitoring 方案的一个特性，让你管理 Kubernetes 基础设施所消耗的云资源成本。在 Kubernetes Monitoring 的 Cost 视图中，你会看到提供全面洞察的可视化，让你能立刻开始：

- **细粒度成本可见性。** 获得跨集群舰队（fleet）的成本明细，从而找出资源密集的组件并合理分配资源，例如 pods、deployments 与持久卷（PV）。
- **实时成本监控。** 借助 Grafana 端到端的 Kubernetes 监控方案，主动发现与成本相关的异常或资源消耗尖峰。
- **扩缩容评估。** 通过 Kubernetes 的自动扩缩工具（如水平与垂直 autoscaler）基于需求动态调整资源，从而准确预测扩缩容带来的成本影响。
- **更快解决问题。** 把成本监控与我们的[资源利用效率特性](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt#resource-utilization-efficiency)结合，找出资源瓶颈并改善整体性能。

> 💡 **译注**：**OpenCost** 的核心思路是「**用请求量而不是用量来分摊成本**」。Kubernetes 里每个容器都会声明 `requests`（调度时预留的量），节点本身有价格（来自云厂商价目表）。OpenCost 按时间加权算出「每个 Pod 占据了节点多少比例的 requests」，再乘以节点单价，就得到该 Pod 的分摊成本。这带来一个非常重要的推论：**成本由 `requests` 决定，而不是由实际使用量决定**。所以你常见的现象——「集群 CPU 实际利用率只有 15%，但账单按 100% 收」——在 OpenCost 里会如实呈现为「这些 Pod 在为它们申请了却没用到的资源付钱」。这也解释了为什么本文反复强调「right-sizing resource requests」：调小 requests 在这套模型里是**直接、立即**的省钱手段，而调小实际负载不一定。

下图示意 OpenCost 的成本分摊路径：

```
  云厂商价目表                        节点成本（$/小时）
 ┌──────────────┐                    ┌──────────────┐
 │ 实例单价     │───────────────────▶│ node-1       │
 │ 存储单价     │                    │ $0.192/h     │
 └──────────────┘                    └──────┬───────┘
                                            │ 按 requests 占比分摊
                          ┌─────────────────┼─────────────────┐
                          ▼                 ▼                 ▼
                   ┌────────────┐    ┌────────────┐    ┌────────────┐
                   │ Pod A      │    │ Pod B      │    │ 系统预留   │
                   │ req 1 CPU  │    │ req 2 CPU  │    │ （不可分摊）│
                   │ → 1/4 成本 │    │ → 2/4 成本 │    │ → 1/4      │
                   └────────────┘    └────────────┘    └────────────┘
                          │                 │
                          └────────┬────────┘
                                   ▼
                        按 namespace / deployment
                        / team 聚合 → 成本归因报表
```

注意那条「系统预留」分支：节点上未被任何 Pod 申请的部分仍然产生费用，但不会分摊给业务团队——这部分恰恰是「集群利用率偏低」的信号。

## 不同角色，同一目标

我们的 Kubernetes 成本监控特性最大的优势之一，是它的通用性。无论你是在构建与部署应用、确保系统可靠性与性能，还是在管理云支出的预算，你都可以用上它，今天就开始找到节省空间。

### Grafana Cloud 中的 Kubernetes 成本监控如何帮助 SRE？

- SRE 可以监控并分析 Kubernetes 中单个 Pod 的成本。通过理解 Pod 层级的成本构成，他们能找出成本密集的 deployment 或 service，并调整资源利用，例如修改副本数或对资源 requests 做合理设置（right-sizing）。
- SRE 可以把成本监控作为[事件管理](https://grafana.com/products/cloud/incident/?pg=blog&plcmt=body-txt)的一个因素。例如，如果成本突然上升并伴随性能下降，他们可以优先排查并解决问题，防止成本进一步升级。

### Grafana Cloud 中的 Kubernetes 成本监控如何帮助 Kubernetes 管理员？

- 管理员可以用集群层级的成本可视化，在集群层面监控并分析成本，利用 CPU、内存与存储利用率找出成本密集的组件。
- Kubernetes 成本监控让管理员能通过集群分组机制，跨不同云厂商或 Kubernetes 发行版对比成本。
- 管理员可以监控 Kubernetes 中用于数据存储的 PV 成本。通过分析这些成本，他们能找出利用率偏低或容量过大的卷，回收存储资源，从而节省开支。
- 他们还可以基于资源用量把成本分摊到不同 namespace。通过监控 namespace 层级的成本，管理员能找出资源密集的 namespace，便于把成本分摊到具体团队或项目，并鼓励对资源消耗负责。
- 管理员可以优化集群自动扩缩。通过把成本数据与集群指标一起分析，他们能微调自动扩缩策略，基于成本考量设置阈值，确保集群按需扩缩的同时控制成本。

### Grafana Cloud 中的 Kubernetes 成本监控如何帮助工程负责人？

- 工程负责人可以基于 Kubernetes 成本监控呈现的精选数据，建立成本治理实践与策略。通过使用 Kubernetes resource quotas 与 limit ranges，他们能以有成本意识的决策方式，强制执行计算资源与存储申请。
- 通过把成本与性能指标一起监控，工程负责人可以通过为需求挑选最高效的扩缩策略，在性能与成本之间达成最优平衡。

## 了解更多 Grafana Cloud 中的 Kubernetes Monitoring

通过持续监控与优化，你可以消除不必要的开支、提升成本效率、最大化投资回报。借助 Kubernetes 成本监控，你可以掌控预算，并落实[主动告警机制](https://grafana.com/blog/2023/03/17/how-to-migrate-existing-grafana-dashboards-and-alerts-into-kubernetes-monitoring-in-grafana-cloud/?pg=blog&plcmt=body-txt#migrating-existing-kubernetes-alerts-to-grafana-cloud)，在资源分配、扩缩策略与技术投资上做出数据驱动的决策。

而通过把现有仪表盘统一到 Grafana Cloud 之中，你最终会构建一个按需定制、并且因为我们的 Kubernetes Monitoring 方案提供开箱即用特性而更强大的 Kubernetes 生态。

想了解更多 Grafana Cloud 中的 Kubernetes Monitoring，请访问[我们的解决方案页面](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，或按需观看我们的[用 Grafana Cloud 开箱即用地做 Kubernetes 监控](https://grafana.com/go/webinar/kubernetes-monitoring-with-grafana-cloud/?pg=blog&plcmt=body-txt)网络研讨会。

*如果你还没在用 Grafana Cloud——上手可观测性最简单的方式——请[立即注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，享受不限量的指标、日志、trace 与用户，长期保留，以及访问全部企业级插件。*

---

## 总结

**关键结论**

- OpenCost 已成为 Grafana Labs 理解自身 Kubernetes 云开销、提升效率的重要资源，我们近期也加入了 OpenCost 社区，成为贡献伙伴
- 它也与近期发布的资源利用效率特性相辅相成，两者都包含在 Kubernetes Monitoring 方案中，而该方案在 Grafana Cloud 的所有档位中可用
- 在 Kubernetes Monitoring 的 Cost 视图中，你会看到提供全面洞察的可视化，让你能立刻开始

**行文脉络**

- Grafana Cloud 中的 Kubernetes 成本监控是什么？
- 不同角色，同一目标
- 了解更多 Grafana Cloud 中的 Kubernetes Monitoring

*（本段由正文结构与核心要点自动整理。）*
