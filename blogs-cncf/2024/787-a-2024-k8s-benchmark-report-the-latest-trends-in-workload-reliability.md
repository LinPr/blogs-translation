# 2024 年 K8s 基准报告：工作负载可靠性方面的最新趋势

> 原文标题：A 2024 K8s Benchmark Report: the latest trends in workload reliability
> 原文链接：https://www.cncf.io/blog/2024/04/03/a-2024-k8s-benchmark-report-the-latest-trends-in-workload-reliability/
> 发布日期：2024-04-03
> 原文作者：Joe Pelletier

---

## 核心要点

- 数据来自 **33 万+ 工作负载**、数百家组织：即便已经在生产跑 Kubernetes，大量团队仍未对齐最佳实践，代价是安全风险、失控的云成本和可靠性下降。
- **69%** 的组织有 11–50% 的工作负载缺 liveness probe，**66%** 的组织有同样比例缺 readiness probe——容器挂了不会重启，也不会被摘流量。
- **24%** 的组织对超过 **90%** 的工作负载依赖本地缓存镜像（没有把拉取策略设为 `Always`），同一节点上可能跑着多个版本，且不校验镜像来源。
- **55%** 的组织有超过 **21%** 的工作负载没有配置副本（replicas），单副本意味着没有 ReplicaSet 来替换失败的 Pod。
- CPU limits 在改善：**22%** 的组织只有不到 10% 的工作负载缺 CPU limits；不设上限时，CPU 密集型容器会吃掉整节点资源，饿死邻居。
- CPU requests 的缺口在收窄但仍普遍：2022 年 50% 的组织在至少 10% 工作负载上缺 requests，2023 年升到 **78%**，2024 年降到 **67%**。

## 导读

这是一份基于真实集群扫描数据的年度体检报告，只挑「工作负载可靠性」这一个维度，用六组比例告诉你行业整体卡在哪里：探针缺失、镜像拉取策略、副本数、CPU limits 与 requests。它的价值不在于观点，而在于基数——33 万+ 工作负载、数百家组织，2024 年的数据还与 2022、2023 两年做了对比，能看出哪些项在改善、哪些在原地踏步。读完你会拿到一份可以直接拿去自查的清单：这六项里，你的集群中了几项。

---

根据 Gartner 的说法，到 [2028 年云计算将成为维持企业竞争力的必备要素](https://www.gartner.com/en/newsroom/press-releases/2023-11-29-gartner-says-cloud-will-become-a-business-necessity-by-2028)。事实上，2024 年公有云服务的支出预计将达到 6790 亿美元。云支出结构复杂、成本来自多个来源，但不可否认的是，许多组织正在把应用和服务迁到云上，并用 Kubernetes 来有效管理容器、保障工作负载的可靠性。

Fairwinds 基于 **33 万+ 工作负载**、数百家组织的数据，制作了 [2024 年 Kubernetes 基准报告](https://www.fairwinds.com/kubernetes-config-benchmark-report)，分析 2024 年的趋势，并与 2022、2023 年的基准结果做对比。尽管组织已经在生产环境中部署 Kubernetes 工作负载，很多组织在对齐 Kubernetes 最佳实践方面仍面临挑战。遗憾的是，没有对齐可能带来严重后果：安全风险上升、云成本失控、应用与服务的[可靠性](https://www.fairwinds.com/blog/kubernetes-best-practices-reliability)下降。基准分析覆盖了所有这些主题，而本文聚焦与工作负载可靠性相关的六个方面，帮助你识别自己做得好的地方与需要改进的地方。

这六个方面并非同一类问题，它们分别作用在 Pod 生命周期的不同阶段：

{{< figure src="/images/posts/cncf/787-a-2024-k8s-benchmark-report-the-latest-trends-in-workload-reliability/01-lifecycle.svg"
    caption="六项配置的落点：requests 影响调度器把 Pod 放到哪，limits 影响运行中抢多少，readiness 与 liveness 影响健康判定，replicas 影响故障后的替换，imagePullPolicy 影响用的是哪一份镜像。" >}}

## 缺少 liveness 与 readiness 探针

[liveness probe](https://www.fairwinds.com/blog/a-guide-to-understanding-kubernetes-liveness-probes-best-practices) 表示容器是否在运行，这是判断 Kubernetes 工作负载是否按设计工作的基础指标。如果 liveness probe 进入失败状态，Kubernetes 会发送信号自动重启容器。重启容器的目的是把服务恢复到可运行状态。但如果你没有确保 Pod 里的每个容器都配有 liveness probe，不工作的容器很可能会一直跑下去，持续消耗资源，某些情况下还会引发应用错误。

类似地，[readiness probe](https://www.fairwinds.com/blog/increase-kubernetes-reliability-a-best-practices-guide-for-readiness-probes) 表示容器是否已准备好接收流量，这同样影响应用的整体可靠性。容器终究会失败、需要重启，而 Kubernetes 的 liveness 与 readiness 探针在此时确保容器可用、可服务流量方面起着重要作用。从基准数据看，最新数据显示 **69%** 的组织有 11–50% 的工作负载缺少 liveness probe；同样，我们看到 **66%** 的组织有 11–50% 的工作负载缺少 readiness probe。你确认过自己的工作负载都配好了 liveness 与 readiness probe 吗？

> 💡 **译注**：为什么两个探针缺一不可？它们回答的是两个不同的问题。liveness 答「要不要重启」，readiness 答「要不要给流量」。只配 liveness：容器活着但依赖还没就绪时，流量照样打进来，用户看到 500。只配 readiness：进程死锁了但 HTTP 端口还在监听，探针一直通过，Kubernetes 永远不会重启它，故障会一直挂着。两者都缺，等于把「容器是否健康」这件事完全交给运气。

## 拉取策略没有设为 Always

在 Kubernetes 中，拉取策略（pull policy）是一个决定 Kubernetes 何时以及如何为 Pod 拉取容器镜像的设置。它告诉 Kubernetes 的工作节点（kubelet）在运行 Pod 时如何处理镜像下载。遗憾的是，依赖本地缓存的 Docker 镜像可能带来可靠性与安全问题。默认情况下，如果镜像还没有缓存在要运行它的节点上，Kubernetes 会[拉取该镜像](https://www.fairwinds.com/blog/kubernetes-basics-tutorial-how-to-set-image-pull-policy-to-always)。但如果你用的是缓存版本，可能导致同一节点上跑着多个版本的镜像。它还可能引入潜在的安全漏洞，主要原因是 Kubernetes 会直接使用镜像的缓存版本，而不校验其来源。2024 年基准显示受影响的工作负载数量在增加：**24%** 的组织对超过 **90%** 的工作负载依赖缓存镜像，这可能显著影响应用的可靠性。

## Deployment 缺少副本

基准报告从 2023 年开始把「缺少副本」纳入分析，因为我们发现很多工作负载没有配置副本。2024 年，**55%** 的组织有超过 **21%** 的工作负载缺少副本。副本有助于维持容器的稳定性与可用性，因为 ReplicaSet 会替换失败的 Pod。你的工作负载中有多少比例缺少副本？

## 缺少 CPU limits

最新的基准数据显示，越来越多的组织在设置 [CPU limits](https://training.fairwinds.com/action-item-setting-kubernetes-cpu-limits)。分析表明，**22%** 的组织只有不到 10% 的工作负载缺少 CPU limits。如果不指定 CPU limits，容器就没有任何上限，这会成为问题：CPU 密集型容器可能用尽节点上所有可用 CPU，从而饿死其他容器所需的资源。设置 CPU limits 有助于提升应用的[成本效率](https://www.fairwinds.com/blog/kubernetes-benchmark-report-managing-k8s-workload-costs-2024)与可靠性，所以值得检查它们是否到位、设置是否合理。

## 缺少 CPU requests

看新数据，组织似乎已经意识到确保 [CPU requests](https://training.fairwinds.com/action-items-setting-kubernetes-cpu-requests) 被设置的价值。2022 年，只有 50% 的组织在至少 10% 的工作负载上缺少 requests，而 2023 年这一比例升到 78%。今年，降到 **67%** 的组织有 10% 或更多工作负载受缺少 CPU requests 影响。

与 CPU limits 类似，如果不设置 CPU requests，单个 Pod 可能吃掉节点的全部 CPU 与内存，从而饿死其他 Pod。设置资源 requests 能保证 Pod 获得所需资源，这有助于提升应用与服务的可靠性。

## 工作负载可靠性依然充满挑战

Kubernetes 在 2024 年及以后为组织带来非凡的价值，这意味着如果你想满足自身环境与业务需求，理解 Kubernetes 中众多配置项并知道如何恰当调整它们至关重要。Kubernetes 基准报告可以帮助你了解同行在配置工作负载时哪些地方做得好、哪些地方存在缺口，以及他们是否持续对齐最佳实践。用这些信息来调整你的部署，让它尽可能安全、可靠、成本高效。

现在就阅读[《Kubernetes 基准报告》](https://www.fairwinds.com/kubernetes-config-benchmark-report)。

---

## 总结

- **把这份报告当成一份自查清单**：检查自己集群的这六项——liveness/readiness probe、`imagePullPolicy: Always`、replicas、CPU limits、CPU requests——每一项都能用一条 `kubectl` 查询或一个策略引擎扫出来，成本极低而收益直接。
- **探针缺失是最普遍的缺口**：69% / 66% 这个量级说明「容器挂了不会重启」在行业里仍然常见。这不是认知问题，而是新工作负载模板没有把这些字段变成默认值。
- **`Always` 不只是为了拿新版本**：原文强调的核心是「不校验来源」——依赖缓存镜像意味着你在信任节点上那份可能被替换过的副本。对生产负载，`Always` 配合摘要（digest）固定版本才是完整解法。
- **limits 与 requests 是两个方向的错误**：不设 limits 会饿死邻居（争抢），不设 requests 会让调度器误判节点剩余容量（超卖）。前者影响同节点其他 Pod，后者影响整个集群的落点决策。
- **趋势要看口径**：原文里 CPU requests 的 50% → 78% → 67% 是「至少 10% 工作负载受影响」的组织比例，与「工作负载受影响比例」不是同一个数，横向对比其他报告时别混用。
