# 理解你的 Kubernetes 成本驱动因素，以及控制支出的最佳方式

> 原文标题：Understand your Kubernetes cost drivers and the best ways to rein in spending
> 原文链接：https://grafana.com/blog/understand-your-kubernetes-cost-drivers-and-the-best-ways-to-rein-in-spending/
> 发布日期：2024-07-31

---


## 核心要点

- 要管理和降低成本，你需要同时关注这两个部分——减少不必要的用量，以及优化你为实际使用资源所支付的价格
- 超额供给（Over-provisioning）： 分配超过所需的资源通常会导致不必要的支出
- 存储管理不当： 存储资源管理不当会导致高成本，尤其是在不需要时却使用了高性能存储
- 财务团队： 这些人员虽然不决定你的账单有多大，但他们监控并管理云支出，常常推动成本优化策略
- 内存利用率： 监控内存使用，避免 OOM（out-of-memory）错误与不必要的成本

## 导读

在本系列（共两篇）的[上一篇博文](https://grafana.com/blog/2024/07/29/monitor-these-kubernetes-signals-to-help-rightsize-your-fleet/?pg=understand-your-kubernetes-cost-drivers-and-the-best-ways-to-rein-in-spending&plcmt=in-text)中，我们讨论了为了确保资源供给最优，你需要在 Kubernetes 环境中监控的关键信号。这些信号包括 CPU 与内存利用率偏高、Pod 频繁被驱逐、应用性能缓慢，以及其他表明资源供给过度或不足的指标。监控这些信号对于维护一个高效、具成本效益且环境可持续的 Kubernetes 环境至关重要。（全文分 4 个小节展开。）

---

本篇将更进一步，给出如何降低 Kubernetes 相关成本的可操作信息。我们会拆解这些成本由什么驱动、由谁负责，以及如何有效度量并优化你的资源使用。开始吧。

## 是什么在驱动 Kubernetes 成本？

从根本上说，运行 Kubernetes 环境所关联的成本可以用一个公式概括：

Spend = usage × rate

这里的 *usage*（用量）指被消耗的资源量中那些未被使用或使用不足的部分。*Rate*（费率）是这些资源的单位成本。要管理和降低成本，你需要同时关注这两个部分——减少不必要的用量，以及优化你为实际使用资源所支付的价格。

> *关于这个公式更深入的讨论，可以看看我的同事 Mark Poko 与 JuanJo Ciarlante 的这场 [KubeCon 2023 演讲](https://www.youtube.com/watch?v=8eiLXtL3oLk)。*

接下来，我们来拆解驱动这些成本的资源、行为与角色。

### 资源

- **计算资源：** CPU 与内存是主要成本驱动因素。用得越多，账单越高。
- **存储：** 持久卷与磁盘 I/O 也对成本有显著贡献。
- **网络：** 数据传输成本会不断累积，对带宽需求高的应用尤其如此。
- **托管服务：** 如果你使用 GKE（Google Kubernetes Engine）或 EKS（Amazon Elastic Kubernetes Service）这类托管 Kubernetes 服务，服务费也会成为成本结构的一部分。

### 行为

- **超额供给（Over-provisioning）：** 分配超过所需的资源通常会导致不必要的支出。
- **让资源闲置：** 不活跃的节点或持久卷依然会产生费用。
- **不设置 request limit：** 没有恰当的消费护栏，应用会累积出不必要的成本。
- **不受控的伸缩：** 只不断扩容集群而不相应缩容，会造成低效。
- **存储管理不当：** 存储资源管理不当会导致高成本，尤其是在不需要时却使用了高性能存储。

### 角色

- **DevOps 工程师：** 负责管理 Kubernetes 集群、配置节点并设置自动伸缩。
- **开发者：** 编写运行在 Kubernetes 集群上的应用。他们的代码与资源 requests 直接影响用量。
- **云架构师：** 设计整体云基础设施与资源利用策略。
- **财务团队：** 这些人员虽然不决定你的账单有多大，但他们监控并管理云支出，常常推动成本优化策略。

## 经验教训：来自 Grafana Labs 的顶级省钱技巧

既然我们已经讲了是什么驱动 Kubernetes 成本，接下来看看如何把这些账单降下来。优化需要持续学习与改进，在内部大规模管理 Kubernetes 多年之后，我们也学到了不少东西。

我们的平台团队在我们面向全球客户的 SaaS 平台 Grafana Cloud 上运行着高可靠且高效的部署。以下是关于高效运行 Kubernetes 集群的三条最重要心得。

**1. 定期监控并调整。** 使用 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 与 [Grafana](https://grafana.com/grafana/?pg=blog&plcmt=body-txt) 这类工具密切关注资源利用率。基于观察到的使用模式定期审视并调整资源 requests 与 limits。

**2. 借助自动伸缩。** 实施 Horizontal Pod Autoscaler（HPA）与 Cluster Autoscaler 这类自动伸缩工具。它们有助于确保集群按实际需求扩缩容，避免供给过度与利用率不足。

**3. 优化资源分配。** 移除不必要的进程，微调应用性能，并确保资源 requests 与 limits 设置合理。这一步有助于高效利用可用资源并降低成本。

## 监控用量，才知道该从哪里砍

如果你想正确落实上述任何策略，就必须准确度量用量，才能据此调整。以下是一些值得观察的维度，帮助降低 Kubernetes 成本。

**节点**

- **CPU 利用率：** 确保节点不会持续处于利用过高或过低的状态。
- **内存利用率：** 监控内存使用，避免 OOM（out-of-memory）错误与不必要的成本。
- **磁盘 I/O：** 磁盘操作量高可能说明瓶颈或存储使用低效。

**工作负载**

- **应用性能指标：** 使用 Prometheus 这类工具采集应用性能的详细指标。
- **资源 requests 与 limits：** 确保 Pod 设置了合适的资源 requests 与 limits。

**闲置资源**

- **利用率不足的节点：** 持续显示低利用率的节点应被整合或缩容。
- **利用率不足的节点：** 持续显示低利用率的节点应被整合或缩容。
- **持久卷：** 检查是否有未使用或利用不足的持久卷。

> #### **调整调度器（Tuning the scheduler）**
>
> 如果你使用 AWS 或 Google Cloud，优化 Kubernetes 调度器有助于获得更好的资源利用率：
>
> - GKE 中的 `OPTIMIZE_UTILIZATION`：GKE 提供用于优化资源利用率的配置。调整这些设置有助于降低成本。
> - AWS 上的 Karpenter：如果使用 AWS，Karpenter 是一个开源、灵活、高性能的 Kubernetes 集群自动扩缩器，可用于提升资源效率。

## 用 Grafana 实施监控

Grafana 是监控与可视化 Kubernetes 指标的强大工具。它与 Prometheus 及其他数据源集成良好，能提供关于集群性能与资源使用的完整视图。

- **搭建仪表盘：** 创建仪表盘来监控 CPU、内存、磁盘 I/O 与网络使用。
- **借助 OpenCost：** 获得关于资源使用与成本的详细洞察，从而更高效、更具成本效益地管理基础设施。
- **告警：** 为关键指标配置告警，主动管理资源使用并防止成本超支。
- **使用 Kubernetes Monitoring：** Kubernetes Monitoring 应用提供了资源利用率可视化、指标与告警的托管式方案。

稍加练习并配上合适的工具，任何团队都能制定出可落地的策略来降低 Kubernetes 相关成本。而且别忘了，监控与优化资源利用率所需的一切工具都在 Grafana Cloud 开箱即用的 [Kubernetes Monitoring 应用](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)中提供。这是快速获得洞察的简便路径，并且在 Grafana Cloud 的所有套餐中都可用，包括我们的永久免费套餐。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意 `Spend = usage × rate` 这条公式如何把成本拆成两个可下手的杠杆：

```
                        Spend = usage × rate
                                  │
              ┌───────────────────┴───────────────────┐
              ▼                                       ▼
    ┌───────────────────┐                   ┌───────────────────┐
    │  usage（用量）    │                   │  rate（费率）     │
    │  实际被计的容量   │                   │  单位资源价格     │
    └─────────┬─────────┘                   └─────────┬─────────┘
              │                                       │
    ┌─────────▼──────────────┐              ┌─────────▼──────────┐
    │ · over-provisioning    │              │ · 实例类型选择     │
    │ · 闲置节点 / 持久卷    │              │ · 竞价 / 预留实例  │
    │ · 无 request 限制      │              │ · 存储分级         │
    │ · 只扩不缩             │              │ · 托管服务费       │
    │ · 存储选型错配         │              │ · 跨区流量         │
    └─────────┬──────────────┘              └─────────┬──────────┘
              │                                       │
              └───────────────────┬───────────────────┘
                                  ▼
                    ┌──────────────────────────────┐
                    │ 度量维度                     │
                    │  Node     → CPU/内存/磁盘 I/O│
                    │  Workload → 性能指标/req/lim │
                    │  Idle     → 低利用节点/卷    │
                    └──────────────────────────────┘
```

> 💡 **译注**：这条 `Spend = usage × rate` 的公式看似朴素，但它解释了为什么「只看账单」几乎无法优化——账单是乘积的结果，无法告诉你究竟是「用太多」还是「单价太高」。两者对应的措施完全不同：`usage` 侧要靠 rightsizing、VPA 推荐值、缩容闲置资源；`rate` 侧则要靠实例类型/计费模式（预留、Spot）、存储分级、跨区流量治理。原文强调的「usage refers to the amount of resources consumed that are either unused or underused」也点出了关键：Kubernetes 的成本不是按实际耗用计，而是按**声明的 requests 预留**计——这正是超额供给最贵的地方。

---

## 总结

**关键结论**

- 要管理和降低成本，你需要同时关注这两个部分——减少不必要的用量，以及优化你为实际使用资源所支付的价格
- 超额供给（Over-provisioning）： 分配超过所需的资源通常会导致不必要的支出
- 存储管理不当： 存储资源管理不当会导致高成本，尤其是在不需要时却使用了高性能存储

**行文脉络**

- 是什么在驱动 Kubernetes 成本？
- 经验教训：来自 Grafana Labs 的顶级省钱技巧
- 监控用量，才知道该从哪里砍
- 用 Grafana 实施监控

*（本段由正文结构与核心要点自动整理。）*
