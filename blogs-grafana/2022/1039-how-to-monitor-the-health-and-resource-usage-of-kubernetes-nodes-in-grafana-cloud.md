# 如何在 Grafana Cloud 中监控 Kubernetes 节点的健康状况与资源使用

> 原文标题：How to monitor the health and resource usage of Kubernetes nodes in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-the-health-and-resource-usage-of-kubernetes-nodes-in-grafana-cloud/
> 发布日期：2022-10-26

---

## 核心要点

- Grafana Cloud 的 Kubernetes Monitoring 新增**节点可观测性**：所有 Grafana Cloud 用户（含免费额度）都能用，可按集群筛选、一屏看全部节点的 CPU/内存/存储/pod 密度。
- 节点资源用**三色阈值**判定：**绿色 = 40%–75%**（健康区间）；**黄色 = 低于 40% 或 75%–90%**（前者可能过度配置、后者需关注）；**红色 = 高于 90%**（可能拖长响应时间、kubelet 停止应答、pod 无法重新调度）。
- 不同资源的颜色不一致，本身就是信号——说明 pod 在节点间的放置还可以优化。
- 点进节点即可看到其上所有 pod 的健康状态，用名称左侧竖条的颜色区分：**绿色 = Running**、**黄色 = Pending**、**红色 = 非 Running**，异常 pod 支持一键下钻到日志。
- 作者的核心论点是：靠 autoscaler 不断买资源只会掩盖问题，要定位问题得回到数据——容量利用率、资源管理、pod 放置、故障定位。

## 导读

Kubernetes 集群是架构的脊柱，节点就是脊椎骨——脊柱出问题，整个身体都动不了。这篇文章介绍 Grafana Cloud Kubernetes Monitoring 里新增的节点可观测能力，围绕运维最常问的三个问题展开：集群里所有节点现在什么状态？哪些节点资源配错了？某台节点上的 pod 到底怎么样？文章最有价值的部分是那套三色阈值：它把「这台节点算不算正常」从凭感觉变成了两条清晰的边界（40% 和 90%），并解释了为什么低于 40% 同样值得注意——那不是「省钱」，那是在为没被使用的资源付钱。

---

脊柱对爬行、行走、游泳这些活动都是必需的。就像脊柱让这些功能成为可能一样，你的 Kubernetes 基础设施也需要一副骨架，才能高效、有效地运转。所以，如果 Kubernetes 集群是架构的脊柱，那么 Kubernetes 节点就像脊椎骨——脊椎骨构成脊柱，节点构成 Kubernetes 集群。

无论在虚拟机还是裸金属机器上，Kubernetes 集群中都有两类节点：

- **Worker 节点**：承载你的应用容器，容器以 pod 为单位组织。
- **控制平面节点**：运行控制 Kubernetes 集群所需的各项服务。

如果你希望集群保持在线、应用跑得快，就需要一副健康、高效的节点骨架。有两种方式可以做到：

1. 靠一个昂贵的 autoscaler，不断买进更多云资源、铺开更多节点。资源看起来无穷无尽，但很难精确定位真正的问题在哪。
2. 采用数据驱动的方式，通过一个「有主见」的可观测性工具，做好容量利用、资源管理、pod 放置和故障定位。

既然只靠 autoscaler 无法令人满意地解决基础设施问题，我很高兴分享我们新的 Kubernetes 节点可观测性能力——它现在已是 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 的一部分，而这套完整的 Kubernetes 解决方案对所有 [Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用户开放，包括使用慷慨免费额度的用户。（如果你还没有 Grafana Cloud 账号，可以[立即注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）

## Grafana Cloud 中的 Kubernetes 节点可观测性如何工作

搭建和扩展 [Kubernetes 监控](https://grafana.com/solutions/kubernetes/kubernetes-monitoring-introduction/?pg=blog&plcmt=body-txt) 时，复杂度和难度都很高。借助 Grafana Cloud 中 Kubernetes Monitoring 解决方案的节点可观测性，我们提供的功能针对节点管理中的三大痛点。

### 1. 展示集群中所有节点及其状态与当前可用资源使用情况

**这如何让你的日子更轻松：** 通过「一键」式指引，让你一眼看到已存在或潜在的问题，从而缩短平均解决时间（MTTR）。

**你将获得的洞察：**

- 借助简单的集群筛选，鸟瞰某个集群下的所有节点。
- CPU 与内存消耗的彩色编码指示。
- 节点状态，以及对应的 Kubernetes 描述信息。

### 2. 节点容量、利用率与资源管理指示

**这如何让你的日子更轻松：** 建立一个「北极星」，帮你发现配置错误（例如有问题的 replica set），并找出精简配置的机会：

- 按资源使用把 pod 映射到节点。
- 优化集群中的节点数量。
- 在 master 节点层面确保高可用。

**你将获得的洞察：**

- 节点中已用 pod 与可用 pod 的数量对比
- 通过新的彩色编码，一眼看出节点在 CPU、RAM、存储和 pod 密度上是否过度配置或配置不足：

  - **绿色表示使用率在 40% 到 75% 之间：** 这是节点资源的健康状态。资源（CPU、RAM 或存储）处于这样一个阈值：既不算利用不足，也不在危险区间——不会超出可用资源，也就不会驱逐 pod，或让 pod 因无法调度而一直 pending。
  - **黄色表示使用率低于 40%，或在 75% 到 90% 之间：** 使用率低于 40%（任一资源）意味着节点可能过度配置，也就是说你为这份资源付了钱却没有用掉它。75% 到 90% 之间则被视为偏高——不是告警级别的不健康，但值得关注，以免因节点资源不足导致 pod 被驱逐。
  - **红色表示使用率高于 90%：** 你的节点资源已危险地接近满载。我们建议对任何使用率超过 90% 的资源立刻处理，因为它可能导致响应时间变长、kubelet 停止应答、pod 无法被重新调度。

如果不同资源对应的颜色并不一致，这本身可能就是信号：说明还可以做得更好的 pod 放置。

> 💡 **译注**：这套阈值真正反直觉的地方是「低于 40% 也是黄色」。在按资源付费的云环境里，长期低利用率的节点不是「富余」，而是持续浪费——它通常意味着 request 设得过大（比如为了保险给每个容器都配 2 核），于是调度器按虚高的 request 把 pod 摊到更多节点上，节点数随之膨胀。反过来看，如果 CPU 是绿色（40%–75%）而内存是红色，那就是典型的 request/limit 比例失衡，调这一项往往能同时降成本、降 OOM 风险。

### 3. 展示节点上的所有 pod 及其健康指示、状态与日志

**这如何让你的日子更轻松：** 快速判断节点上每个 pod 的健康状况。点击某个节点并滚过总体信息之后，你会看到所选节点内所有 pod 的列表。

你可以根据 pod 名称左侧竖条的颜色，判断每个 pod 的健康状况。

- **绿色：** pod 处于 Running。
- **黄色：** pod 处于 Pending。
- **红色：** pod **不是** Running。

**你将获得的洞察：**

- 一块「单层玻璃窗」（single pane of glass），展示属于该节点的所有 pod 及其健康与状态指示。
- 通过一键日志下钻，排查不健康 pod 的日志。

## 进一步了解 Grafana Cloud 中的节点可观测性

对 Kubernetes 基础设施管理员来说，Grafana Cloud Kubernetes Monitoring 解决方案新增的节点可观测性功能提供了一个简单却强大的工具，给出关键指示，帮你定位整个 Kubernetes 集群中的问题、或指出可改进之处。

下图示意从集群总览逐层下钻到单个 pod 日志的路径，这也是上面三组功能在 UI 中的组织方式：

![节点可观测性的下钻路径：集群总览按集群筛选出节点列表，节点详情给出容量/利用率指示，再往下是该节点的 pod 列表，异常 pod 可一键跳到日志。](/images/posts/grafana/1039-how-to-monitor-the-health-and-resource-usage-of-kubernetes-nodes-in-grafana-cloud/01-drilldown.svg)

维护基础设施的性能与健康固然关键，资源利用率同样重要。事故造成的宕机可能带来巨额成本，资源消耗上的低效同样如此。

但有了节点可观测性、[集群导航](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/?pg=blog&plcmt=body-txt#cluster-navigation)，以及 Grafana Cloud Kubernetes Monitoring 解决方案的全部功能，你可以挺直腰杆——因为你知道，对于组织内各个层次的 Kubernetes 使用场景，你都有一套完整的方案。

如果你想了解 Grafana Cloud 的 Kubernetes Monitoring 如何帮助你的组织，请访问我们的 [Kubernetes Monitoring 解决方案页面](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，阅读相关 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/?pg=blog&plcmt=body-txt)，或点播观看我们的网络研讨会「[用 Grafana Cloud 开箱即用地做 Kubernetes 监控](https://grafana.com/go/webinar/kubernetes-monitoring-with-grafana-cloud/?pg=blog&plcmt=body-txt)」。你也可以参考 [Kubernetes 文档](https://kubernetes.io/docs/concepts/architecture/nodes/) 或我们的 [Kubernetes 监控入门](https://grafana.com/solutions/kubernetes/kubernetes-monitoring-introduction/?pg=blog&plcmt=body-txt) 指南，了解更多 Kubernetes 监控的最佳实践。

## 总结

- 节点是集群的「脊椎骨」：节点状态不好，集群和其上所有应用都不可能稳。所以节点级视图应该是排障的第一站，而不是最后才发现的地方。
- 三色阈值的边界值得记住：40% 以下说明你在为没用的资源付钱，90% 以上说明你在赌 kubelet 还撑得住，中间那段才是可以睡好觉的区间。
- 颜色不一致即线索：CPU 绿、内存红这类组合往往指向 request/limit 设置失衡，是调整配置最直接的入口。
- 「已用 pod / 可用 pod」这个维度容易被忽略：pod 密度打满时，新 pod 会一直 Pending，而 CPU 内存看起来还很空。
- 这套能力的定位是省时间而非深度分析：它把「哪台节点有问题」压缩到一两眼，再配合一键日志下钻把 MTTR 降下来。
