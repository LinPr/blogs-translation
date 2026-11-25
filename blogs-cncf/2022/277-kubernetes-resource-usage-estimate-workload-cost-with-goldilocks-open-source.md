# Kubernetes 资源用量：用开源 Goldilocks 估算工作负载成本

> 原文标题：Kubernetes resource usage: estimate workload cost with Goldilocks Open Source
> 原文链接：https://www.cncf.io/blog/2022/11/28/kubernetes-resource-usage-estimate-workload-cost-with-goldilocks-open-source/
> 发布日期：2022-11-28

---

## 核心要点

- Goldilocks 开源版 v4.5.0 新增成本估算：用 `Cost Settings` 把 CPU/内存单价折算到每个工作负载，直接给出「当前每小时花多少、按建议改完能省多少」。
- 使用成本功能需要输入邮箱换取 API token；换一台机器访问同一块 dashboard 也要重新输一次邮箱，属于按客户端而非按集群授权。
- 单价可选用 AWS 或 GCP 的实例类型自动折算，也可手工填；Goldilocks 会自动算出每 GB 内存与每核 CPU 的每小时成本。
- 原文示例：某个 demo 应用每小时 $0.0747，按建议调整 CPU/内存后每小时可省 $0.0729——单看很小，但乘以 Pod 数量与运行时长后会显著放大。
- 定位边界明确：Goldilocks 适合集群数量不多的团队；跨多集群的统一成本视图需要 Fairwinds Insights 这类治理平台。

## 导读

requests/limits 设多少，一直是 Kubernetes 上最典型的「拍脑袋」环节：设高了浪费钱，设低了随时被 OOMKill 或限流。Goldilocks 的做法是读取 VerticalPodAutoscaler 的推荐值，把「应该设多少」直接摆到 dashboard 上。v4.5.0 补上了缺失的最后一块——把资源量换算成钱，于是「要不要改」从技术判断变成了成本判断。这篇文章篇幅短，重点在成本功能的开启方式与两个关键限制。

---

如果你正在寻找如何设置 Kubernetes 资源 limits 与 requests 的方法，那你来对地方了。Goldilocks 是一个开源工具，通过帮用户设置合适的 CPU/内存来优化资源，让工程师省去大量试错猜测。这些改动能帮你判断自己是在过度供给还是供给不足，并据此设定预算。

观看视频：[Kubernetes Cost Management with Goldilocks](https://www.youtube.com/watch?v=6bGd4GkAoTM)

## 新报告可用：估算工作负载成本

Goldilocks 开源用户现在可以升级到[最新版本](https://github.com/FairwindsOps/goldilocks)（v4.5.0），使用新功能来估算工作负载的成本，以及采纳建议后带来的成本影响。

以往要先翻云账单找出费率，再手动输入 CPU 小时数或内存量来算花销；现在 Goldilocks 把这些耗时的活都做了。用户既省时间，也能更准确地配置 Kubernetes 工作负载，从而影响云上消费。

## 工作方式

升级 Goldilocks 后，用户会看到一个输入邮箱地址以解锁成本估算的提示。

输入邮箱后，你会通过邮件收到一个 API token，它会被添加到 dashboard 中。注意：在另一台电脑上工作的人需要重新输入自己的邮箱地址，即使他们看的是同一个 dashboard。

API key 输入完成后，提示框会被一个 `Cost Settings` 对话框取代。

用户可以选择 AWS 或 GCP 的实例类型，也可以手工设置成本。向下滚动，就能看到每个工作负载都标注了成本数据。Goldilocks 会自动计算每 GB 内存与每核 CPU 每小时的费用。

这些数据可以回溯到各个工作负载，并给出增加或减少 CPU/内存的建议。

在上面的例子中可以看到，运行这个 demo 应用的成本是每小时 $0.0747。Goldilocks 实际上建议了对 CPU 和内存的调整，可帮助每小时降低 $0.0729 的成本。这些数字看起来很小，但在大量 Pod 与长时间运行上累加起来就相当可观。随着用户在 Kubernetes 上运行更大的工作负载，建议带来的收益也会更显著。

下图示意成本估算在 Goldilocks 内部的数据来源与流向：

{{< figure src="/images/posts/cncf/277-kubernetes-resource-usage-estimate-workload-cost-with-goldilocks-open-source/01-cost-flow.svg"
    caption="Goldilocks 自身不产生用量数据：VPA 基于 metrics-server 的历史用量给出推荐值，dashboard 再把推荐值与 Cost Settings 里的单价相乘，得到「当前成本 vs 建议后成本」的对比。" >}}

对于运行少量 Kubernetes 集群的团队，Goldilocks 是个很好的选择。当需要更深入的 Kubernetes 成本可见性与优化能力时，用户应考虑 Fairwinds Insights，也就是我们的 Kubernetes 治理平台。

Insights 提供跨多个集群的集中式 Kubernetes 成本视图，为各团队带来一致性与对齐，并具备消除云成本浪费的能力。

### 资源：

- 关于 [Goldilocks](https://www.fairwinds.com/goldilocks) 的更多信息
- [GitHub](https://github.com/FairwindsOps/goldilocks)
- [文档](https://goldilocks.docs.fairwinds.com/)

> 💡 **译注**：为什么 Goldilocks 要依赖 VPA 而不是自己去采样？因为「推荐资源量」这件事 VPA 已经做了很多年，它有成熟的历史用量聚合与百分位算法（默认取 P90 附近并加上安全余量）。Goldilocks 的价值在于**降低使用门槛**：VPA 的推荐值存在 CRD 里、对人不友好，Goldilocks 把它摊成一张可读的表，v4.5.0 再乘上单价变成钱——技术建议由此变成可以被审批的预算项。

---

## 总结

- **它解决的是决策成本，不是采集成本**：Goldilocks 读 VPA 的推荐值并可视化，v4.5.0 之后再加上单价折算，本质是把已有的技术信号翻译成财务语言。
- **成本功能有使用门槛**：需邮箱换取 API token，且按客户端授权——换机器要重输，团队共用一块大屏时这点要提前想到。
- **单价取法有两种**：选 AWS/GCP 实例类型自动折算，或手工填数字；后者适合自建机房或已有合约价的场景。
- **数字要看放大效应**：单 Pod 每小时省几分钱没有意义，乘以 Pod 数与运行时长才有意义，评估时应按月度、按命名空间汇总来看。
- **适用边界**：少量集群用 Goldilocks 足够；多集群统一治理与成本归因是 Insights 这类商业平台的领域，两者不是替代关系。
