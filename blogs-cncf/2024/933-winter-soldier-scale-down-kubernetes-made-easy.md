# 冬兵：让 Kubernetes 缩容变简单

> 原文标题：Winter soldier: scale down Kubernetes made easy
> 原文链接：https://www.cncf.io/blog/2024/09/16/winter-soldier-scale-down-kubernetes-made-easy/
> 发布日期：2024-09-16

---

## 核心要点

- 云账单的隐形大头不是生产环境，而是 7×24 常开的非生产环境（Dev / Staging / Testing / Preview），且每个生产环境背后往往挂着多套。
- 只把周末关掉：一年 365 天里有 104 个周末日，约等于节省 **28%** 的年度非生产环境成本，折合「一年多出三个月不用付费」。
- Winter Soldier 是 Devtron 开源的 Kubernetes Operator，以 `Hibernator` 这个 CRD 为核心，支持三种动作：`scale`、`sleep`、`delete`。
- 调度靠三个字段：`timeRangesWithZone` 定时间窗与 `timeZone`、`selectors` 定 inclusions / exclusions、`action` 定动作；一条 CR 就能表达「周五午夜到周一早八休眠 dev 环境」。
- 与 HPA / KEDA 的本质区别是驱动方式：时间驱动按已知规律「预先」缩，负载驱动必须等请求到了才反应，扩缩都有延迟。
- 它可独立运行于任意 Kubernetes 集群，不必先装 Devtron；但通过 Devtron 的 Chart Store 部署能顺带拿到 UI 与 CI/CD 集成。

## 导读

这篇文章要解决一个非常具体的账单问题：非生产环境一直开着，钱就一直流。作者先算了一笔账——只关周末就能省下约 28% 的年度非生产环境开销——然后把开源工具 Winter Soldier 的一段实际配置摊开讲清楚：它怎么用 `Hibernator` CR 描述时间窗，怎么用 inclusions / exclusions 圈定目标工作负载，以及 `sleep`、`scale`、`delete` 三种动作的差别。文末给出完整的 Helm 安装流程与一次真实的 dev 环境缩容演示。读者对象是已经把应用跑在 Kubernetes 上、但还在用「手动 `kubectl scale`」或「干脆不管」的方式管理非生产环境的人。

---

## 为什么非生产环境是成本黑洞

随着各组织涌向云原生范式，大多数人会撞上一个意料之外的问题：基础设施开支飞涨。资源管理低效、缺少合适的按需供给，导致资源持续处于活跃状态，与实际使用模式脱节。这些因素成为云厂商「用多少付多少」模式对组织而言反而变成成本噩梦的主要原因。本文讨论 Devtron 打造的开源工具 Winter Soldier——一个面向 Kubernetes 的定时扩缩容工具，既能帮我们省点钱，也能优化资源利用率。

定时自动扩缩容（time-based autoscaling）按定义好的时间调整工作负载，可用于执行批处理之类的任务，比如让微服务休眠。它最有效的用法，是你已经确切知道服务流量规律的地方。定时扩缩容与我们的成本优化目标完美契合：利用流量规律，我们可以把基础设施缩下去或扩上来。

那么，现在我们要把**生产**环境缩容来优化成本吗……？不。有一个隐藏的罪魁祸首，在每个组织里都显著推高云成本，却几乎没人注意到——**非生产环境**（Dev、Staging、Testing、Preview）。它们存在于每个组织中，而且数量庞大。这些环境全都 7×24 小时运行，在它们身后，计费表也一直在转。

对非生产环境来说，流量规律很容易追踪，定时扩缩容是个不错的选择。举例来说，Dev 环境可以在夜间缩容、白天扩容；同理，这些环境都可以在周末开始时（比如周五傍晚）缩容，周一早上再扩容。把这些环境缩容能对成本产生显著影响，因为每个组织都在一个生产服务器背后维护着多台非生产服务器。

假设你全年每个周六和周日都把非生产环境缩容，我们来算一算能省下多少成本：

- 一年 365 天
- 周末共 104 天（52 × 2）
- 潜在节省 ≈ 一年中多出三个多月，也就是约 **28%** 的年度非生产环境成本

> 💡 **译注**：这里的 28% 是把「一个周末」当成 2/7 的一周来折算的近似值（104 ÷ 365 ≈ 28.5%）。真实收益会略低一些，因为缩容窗口边界对不齐——比如周一早八才拉起，那么周一 0 点到 8 点的时长就不算省下。但这个量级是对的：**不需要改任何代码，只需要承认非生产环境在周末没人用**，成本就掉四分之一。

## Winter Soldier：Devtron 的「金属手臂」

[Winter Soldier](https://github.com/devtron-labs/winter-soldier?ref=devtron.ai) 是 Devtron 推出的开源工具，为 Kubernetes 工作负载提供定时扩缩容能力。借助 Winter Soldier 的定时扩缩容，我们可以降低云成本。它部署后可以执行这类任务：

1. 批量删除闲置资源
2. 对 Kubernetes 工作负载进行扩缩容

Winter Soldier 可以在三种模式下运行：「scale」「sleep」和「delete」。这是它能执行的三类动作。如果把 Winter Soldier 的动作定义为 `scale`，Kubernetes 工作负载就会按预设时间扩容。

如前所述，非生产环境往往在云成本中占据可观比重。为这些环境实施 Winter Soldier 后，我们就能在夜间和周末这类非高峰时段自动缩容非生产基础设施。

基础设施缩容当然也可以手动完成，但那会耗费系统管理员大量精力和时间。

定时扩缩容是唯一的方法吗？不是，也可以用 [HPA](https://devtron.ai/blog/configuring-kubernetes-hpa-on-a-k8s-cluster/) 或[事件驱动的自动扩缩容](https://devtron.ai/blog/introduction-to-kubernetes-event-driven-autoscaling-keda/)。但在已知准确流量规律的前提下，定时扩缩容是更推荐的做法。HPA 和事件驱动扩缩容是在请求到达时才调整工作负载，因此扩缩都需要时间。

下面我们看看 Winter Soldier 能帮什么忙，以及如何在你的 Kubernetes 基础设施中实施它。

Winter Soldier 以 Kubernetes Operator 的形式提供，需要名为 `Hibernator` 的自定义资源定义（CRD）。Devtron 提供了 Helm chart，用于在 Kubernetes 集群中部署 Winter Soldier，让整件事更简单。

**注意：** Winter Soldier 可以独立用于任何 Kubernetes 集群。不过本文仍以 Devtron 为载体，因为它提供了很多额外功能——管理 Kubernetes 原生应用、支持无缝的 CI/CD 操作，以及 Helm 应用的可视化。

它的工作路径可以用一张图概括：一条 `Hibernator` CR 同时约束「何时」和「对谁」：

{{< figure src="/images/posts/cncf/933-winter-soldier-scale-down-kubernetes-made-easy/01-operator-path.svg"
    caption="Winter Soldier 的作用路径：Hibernator CR 里的时间窗与对象选择器，由 Operator 翻译成对 Deployment / Rollout / StatefulSet 的 replicas 调整。" >}}

## Winter Soldier 实战

本节我们部署 Winter Soldier，并配置它缩容 dev 环境。目标是让 dev 环境在周五午夜到周一早上之间缩容。dev 环境的当前状态见图 1：此刻在 Devtron 的 Resource Browser 里有 2 个应用在运行，各自的 Pod 都在。

[图 1]：Resource Browser 的 Pod 列表

**第 1 步：** 安装 Devtron

Devtron 是一个开源、模块化的 Kubernetes 面板，旨在简化 Kubernetes 运维。它构建在 ArgoCD、Grafana、Trivy 等一批流行开源工具之上，采用模块化设计，能力可以从一个进阶的 Kubernetes 面板扩展为 Kubernetes 原生 CI/CD 流水线、DevSecOps、持续交付和 GitOps，取决于你的需求。它的安装非常直接。

```
helm repo add devtron https://helm.devtron.ai

helm repo update devtron

helm install devtron devtron/devtron-operator \
--create-namespace --namespace devtroncd
```

安装与集成的更多细节见 [Devtron 文档](https://docs.devtron.ai/install?ref=devtron.ai)。

**第 2 步：** Winter Soldier 的 Helm Chart

进入 Chart Store。

[图 2]：Chart Store

选择 Winter Soldier 的 Helm Chart：`devtron/winter-soldier`

[图 3]：Winter Soldier Helm Chart

点击该 chart 后，可以看到 chart 简介、README，以及 Configure & Deploy 选项。

[图 4]：Winter Soldier README

**第 3 步：** 配置 Winter Soldier

[图 5]：配置 Winter Soldier

下面看我们的环境里 Winter Soldier 的配置。我们希望 dev 环境在周末缩容，即周五夜间到周一早上。

```
Default values for winter-soldier.

replicaCount: 1
image: quay.io/devtron/winter-soldier:abf5a822-196-14744
graceperiod: 10

resources: {}
   limits:
     cpu: 100m
     memory: 128Mi
   requests:
     cpu: 100m
     memory: 128Mi

nodeSelector: {}

tolerations: []

affinity: {}

  Provide the list of Hibernator objects in the yaml format with your custom requirements.
hibernator: []
  - apiVersion: pincher.devtron.ai/v1alpha1
    kind: Hibernator
    metadata:
      name: sleep-hibernator
    spec:
      timeRangesWithZone:
        timeZone: "Asia/Kolkata"
       timeRanges:
        - timeFrom: 00:00
          timeTo: 06:59:59
          weekdayFrom: Fri
          weekdayTo: Mon
      selectors:
      - inclusions:
        - objectSelector:
           name: "all"
            type: "deployment,rollout,StatefulSet"
        exclusions:
        - namespaceSelector:
            name: “devtron-ci,devtron-cd,argo,kube-system,devtroncd”
          objectSelector:
             name: ""
              type: "deployment,rollout,StatefulSet"
     action: sleep
```

- 在 `resources` 段里，你可以为 Winter Soldier 自身设置资源限制与请求，按集群情况调整即可。
- 在 `hibernator` 段里，我们定义 Winter Soldier 如何管理资源：`timeRangesWithZone` 中要给出 `timeZone`，例如这里用的是 `Asia/Kolkata`；`timeRanges` 里用 `timeFrom` 定义开始时间、`timeTo` 定义结束时间，`weekdayFrom` 和 `weekdayTo` 同理。`selectors` 里，`inclusions` 指定要管理哪些资源，`exclusions` 定义例外。
- 在 `hibernator` 的 `spec` 段里，可以定义 `pause: true` 和 `pauseUntil: "Jan 2, 2026 3:04pm"`。通过 `pause` 动作，我们可以把已经排好计划的 `hibernator` 在指定时间窗内暂停。
- 在 `action` 里定义 Winter Soldier 的目标。上面的例子里我们设成了 `sleep`；按需也可以设成 `delete` 或 `scale`。

配置设定完成后，就可以继续部署 Winter Soldier 了。

**第 4 步：** Winter Soldier 生效

在部署 Winter Soldier 之前，我们 dev 环境中的应用运行正常。

[图 6]：部署 Winter Soldier 之前的应用详情页

Winter Soldier 的 `sleep` 动作对 dev 环境应用的影响：部署 Winter Soldier 之前，我们在 `dev` 环境部署了 `frontend-app` 和 `backend-app`，两者都在运行。看看 Winter Soldier 采取了哪些动作。

[图 7]：frontend 应用被缩容

再看看同一环境中的其他应用。

[图 8]：backend 应用被缩容

现在 Winter Soldier 已部署完成，我们也查看了应用事件。为了验证，接下来到 Devtron 的 Resource Browser 里查看 dev 环境的情况。

[图 9]：Resource Browser 的 Pod 列表

图 9 显示 Winter Soldier 已经把图 1 中原本可见的 Pod 缩容掉了——当前 dev 环境里没有任何活跃 Pod 在运行。

> 💡 **译注**：`sleep` 与 `scale` 的区别值得留意。`sleep` 通常意味着把副本数降到 0 并记录原始值，恢复时按记录还原；而 `scale` 是按配置显式指定目标副本数，更适合「白天 N 个副本、夜间 M 个副本」这种本来就存在基础负载的场景。如果你的 dev 环境在夜间仍有少量定时任务要跑，用 `scale` 到 1 比 `sleep` 到 0 更稳妥。另外，`delete` 会真的删掉资源，恢复依赖 GitOps 或 Helm 的重新同步——把它用在「用完即弃」的 preview 环境最合适，用在有人手工改过的 dev 环境上就要慎重了。

## 结论

定时扩缩容让组织可以基于可预测的流量规律自动调整资源分配，例如在夜间和周末缩容。Winter Soldier 是一个强大的开源工具，帮助组织为其环境实施定时扩缩容。借助 Winter Soldier，组织只需在周末（尤其是在开发、预发、测试这类非生产环境中）缩容工作负载，就能把云基础设施成本削减约 28%——相当于全年总成本的一大部分。

如果你喜欢 winter-soldier，欢迎去 [GitHub 上给个 ⭐️](https://github.com/devtron-labs/winter-soldier/?ref=devtron.ai)。加入它活跃成长的 [Discord 社区](https://discord.devtron.ai/?ref=devtron.ai)，有问题就提出来。

{{< figure src="/images/posts/cncf/933-winter-soldier-scale-down-kubernetes-made-easy/02-time-vs-load.svg"
    caption="两种缩容驱动方式的差别：时间驱动按计划提前腾出容量，负载驱动要等请求到达才反应；非生产环境的用法选前者。" >}}

## 总结

- **先找对目标**：成本优化不该从生产环境动手，非生产环境的副本数量往往是生产的数倍，而闲置率接近 100%。
- **周末就能拿到 28%**：只算周末两天、不改架构、不重写应用，104/365 就是这部分收益的天花板，也是最低门槛的起点。
- **CR 是关键抽象**：`Hibernator` 把「时间窗 + 对象选择 + 动作」三件事收进一个对象，运营同学不用改 Helm values 就能调整策略。
- **排除项比包含项更重要**：`exclusions` 里必须显式排掉 `kube-system`、`devtron-cd`、`argo` 这类系统命名空间，否则一次误缩容会把整个平台的基础组件一起关掉。
- **它能独立跑，不必绑 Devtron**：Operator + CRD 可以装在任意集群，Devtron 只是提供了一个带 UI 的部署入口，不要因为「不想装一整套平台」而放弃这个工具。
- **时间驱动不是 HPA 的替代品**：生产环境该用 HPA / KEDA 按需扩缩，非生产环境才适合按计划开关；两者是「计划」与「反馈」的分工。
