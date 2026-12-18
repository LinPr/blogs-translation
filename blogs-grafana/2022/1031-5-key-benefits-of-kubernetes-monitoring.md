# Kubernetes 监控的 5 个关键收益

> 原文标题：5 key benefits of Kubernetes monitoring
> 原文链接：https://grafana.com/blog/5-key-benefits-of-kubernetes-monitoring/
> 发布日期：2022-10-14
> 原文作者：James Walker

---

## 核心要点

- K8s 监控的目标和老式基础设施监控一致：**保证系统正常运行、出问题时快速响应**，变的是工具与方法。
- **早期报错**：日志、trace、性能指标三者叠加能在影响用户之前给出预警，缩短服务恢复时间并保护品牌声誉。
- **负载优化**：监控能暴露资源争抢和 Pod 在节点间分布不均，靠 `affinity` / `anti-affinity` 这类调度微调就能显著改善性能与可靠性。
- **排障提速**：应用与 K8s 组件的日志往往是找到复现步骤和根因的最快路径，比「假设 + 试错」省下大量开发者工时。
- **成本可视**：自动扩缩容会带来账单失控，必须盯着 node、load balancer、persistent volume 这类**每个都单独计费**的对象。
- **Grafana Cloud 的 Kubernetes Monitoring** 只需开启集成 + 装 Grafana Agent，数分钟内 kube-state metrics、日志、事件和预置 dashboard/告警就能用。

## 导读

这篇文章是 Grafana Cloud Kubernetes Monitoring 的「为什么需要」配套文章，而不是使用教程。它把监控的价值拆成五个可操作的收益——预警、调度优化、排障、成本、产品洞察——每一项都对应到具体的 K8s 对象或数据类型。读完之后，你应该能判断自己集群当前缺的是哪一层可见性：是缺指标、缺日志，还是缺「谁在用哪条端点」这类业务向的信号。

---

Kubernetes 大幅简化了容器化应用的部署与扩缩容，但它也为希望盯住这些新分布式系统的 IT 团队带来了新的挑战。

运维团队需要对自己的 Kubernetes 集群有恰当的可见性，才能追踪性能指标、审计已部署环境的变更，并检索有助于排查应用崩溃的日志。而且，尽管 Kubernetes 监控所需的工具与技术不同于旧版基础设施监控，目标依然相同——确保系统正常运行，并在问题出现时快速响应。

本文会介绍 Kubernetes 监控最重要的几个收益，也会讨论为什么 [Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 能帮你更高效地拿到这些收益。

## Kubernetes 监控的 5 个收益

生产应用需要被监控，这样你才能发现错误、优化资源使用并管理成本。Kubernetes 也不例外：监控往往就是「一个高效集群」与「一个利用率不足、性能糟糕的集群」之间的分水岭。

下面是 Grafana Cloud 接入这条链路的样子：

![在 Grafana Cloud 里开启集成后，Grafana Agent 以 DaemonSet + Deployment 形式采集 kube-state metrics，经 remote_write 写入 Prometheus，再由预置的 dashboard 与告警直接消费。](/images/posts/grafana/1031-5-key-benefits-of-kubernetes-monitoring/01-k8s-monitoring-flow.svg)

### 1. 实时告警与早期错误发现

主动监控 Kubernetes 集群，能帮你在错误影响用户之前就发现它们。日志文件、trace 和性能指标让你看到集群里正在发生什么，从而对用量尖峰和上升的错误率提前预警。实时告警能在问题刚出现时就通知你，避免「用户先发现问题」那种尴尬对话。这缩短了服务恢复时间，也就保护了品牌声誉。

### 2. 更好的负载管理与优化

全面的监控有助于更好的负载管理和更优的资源利用。监控 Kubernetes 集群可以揭示是否存在过度的资源争抢，或者应用 Pod 在节点间分布不均。像[设置 affinity 与 anti-affinity](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node) 这样的简单调度调整，就能显著提升性能与可靠性——但如果你看不到真实世界中的集群使用情况，就会错过这些机会。

### 3. 更轻松的排障

排障时监控也能帮上忙。访问应用与 Kubernetes 组件的日志，往往是发现复现步骤、并逐步挖掘根因的最佳方式。没有监控方案的话，你就得先假设问题可能的原因，然后靠试错去验证修复。这会增加开发者的工作量，对不熟悉系统的新人尤其如此。能更早定位问题，就减少了停机时间，也让每个人都更愿意参与进来。

### 4. 实时的成本可见性

Kubernetes 的[账单惊吓](https://www.techtarget.com/searchitoperations/tip/How-to-reduce-the-cost-of-Kubernetes)是真实存在的。自动扩缩容架构让你能实时适应需求变化，但它也可能让成本迅速螺旋上升。监控是必需的，这样你才能看到当前云账号里部署了多少 [node](https://kubernetes.io/docs/concepts/architecture/nodes)、[load balancer](https://kubernetes.io/docs/concepts/services-networking) 和 [persistent volume](https://kubernetes.io/docs/concepts/storage/persistent-volumes)。这些对象通常每一个都会在你的云服务商那里单独计费。

### 5. 强大的洞察

Kubernetes 监控能产出独特的洞察，指出提升服务的机会。除了简单的性能指标之外，监控还能揭示用户如何与你的应用交互，这可以为未来的产品决策提供依据。[ingress controller](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers) 这类组件的数据会揭示哪些端点被调用得最多，以及有多少数据流过你的基础设施。当你寻找需要进一步扩展的功能时——无论是因为用户活跃度高，还是因为可发现性差导致使用率低——这些信息就是一个起点。

> 💡 **译注**：这五条里真正只有 Kubernetes 才成立的是第 2 和第 4 条。资源争抢、Pod 在节点间分布不均、以及「node + load balancer + persistent volume 分别计费」都是 K8s 抽象层特有的成本结构——传统虚拟机时代你数机器就够了，K8s 里一个 `Service` 就可能悄悄创建一个云端负载均衡器。第 1、3、5 条其实是任何分布式系统的通用收益，只是 K8s 的动态性让它们更紧迫：Pod 会被重调度、IP 会变，没有指标与日志的关联几乎无法排障。

## 今天就在 Grafana Cloud 中试用 Kubernetes Monitoring

显然，监控 Kubernetes 集群有很多理由。但如果手工去做，要获得这些收益会极其费力，还会提高出错概率，而错误可能在不知不觉中把小问题放大。

这就是我们[最近推出 Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/blog/2022/07/13/introducing-kubernetes-monitoring-in-grafana-cloud/?pg=5-key-benefits-of-kubernetes-monitoring&plcmt=in-text) 的原因——它帮你处理了许多手工难点，让你能专注于把 Kubernetes 监控的价值发挥到最大。无论你是 SRE、应用开发者还是 DevOps 管理员，[Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 都能让排查事故、发布变更和维护服务器变得更容易。

*原文配图：Grafana Cloud 中的 Kubernetes Monitoring 集群概览。*

Kubernetes Monitoring 对所有 [Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用户可用，包括使用慷慨的[免费层](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)的用户。要开始使用，你只需要在 Grafana Cloud 账号里启用该集成，并[安装 Grafana Agent](https://grafana.com/docs/agent/latest/?pg=5-key-benefits-of-kubernetes-monitoring&plcmt=in-text) 到你的集群上。几分钟之内，kube-state metrics 就会被送到 Prometheus 和 Grafana，用户即可访问自己所有的 Kubernetes 指标、日志和事件，以及预置的 dashboard 和告警。

*原文配图：预置的 Kubernetes 指标 dashboard。*

想了解更多，请看我们的 [Kubernetes 监控入门指南](https://grafana.com/solutions/kubernetes/kubernetes-monitoring-introduction/?pg=blog&plcmt=body-txt)。

如果你有兴趣探索 Grafana Cloud 中的 Kubernetes Monitoring 如何帮助你的组织，可以前往我们的 [Kubernetes 解决方案页](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、阅读[相关的 Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/?pg=blog&plcmt=body-txt)，或点播我们的 webinar [《用 Grafana Cloud 开箱即用地做 Kubernetes 监控》](https://grafana.com/go/webinar/kubernetes-monitoring-with-grafana-cloud/?pg=blog&plcmt=body-txt)。

> *如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，享受不限量的 metrics、logs、traces 与用户席位，长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **监控的收益要按「你现在缺哪一层」来取**。只有指标没有日志和事件，排障时仍然要靠猜；只有日志没有指标，就发现不了资源争抢和成本漂移。
- **第 2 条（调度优化）最容易被忽略也最便宜**。`affinity` / `anti-affinity` 是纯配置改动，不需要新增任何组件，前提是你先看得见 Pod 在节点上的真实分布。
- **成本可见性的关键是认识到 K8s 对象会分别计费**。node、load balancer、persistent volume 各有价格标签，自动扩缩容放大的正是这部分，而不是「机器数量」。
- **Grafana Cloud 的路径是「开集成 + 装 Agent」**，重在把采集端的复杂度收走；但这也意味着采集配置的控制权在平台侧，需要更细粒度采集时仍要回到自建 Grafana Agent / Alloy。
