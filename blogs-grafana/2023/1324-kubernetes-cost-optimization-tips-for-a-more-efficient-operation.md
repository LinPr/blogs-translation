# Kubernetes 成本优化：让运维更高效的几条建议

> 原文标题：Kubernetes cost optimization: tips for a more efficient operation
> 原文链接：https://grafana.com/blog/kubernetes-cost-optimization-tips-for-a-more-efficient-operation/
> 发布日期：2023-10-20

---

## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- Kubernetes 为容器化编排提供了无与伦比的灵活性与可扩展性
- 基于自定义指标的水平 pod 自动伸缩（HPA）与垂直 pod 自动伸缩（VPA）可以成为你动态运行时的编排指挥
- 这种做法降低存储成本，同时保持数据可访问性

## 导读

Kubernetes 为容器化编排提供了无与伦比的灵活性与可扩展性。然而，如果你没有高效管理相应的云资源，这种动态性也可能带来意料之外的成本。（全文分 7 个小节展开。）

---

本文中，我们将梳理一系列 Kubernetes 成本优化的最佳实践，帮你让基础设施平稳运行的同时守住预算。我们还会给出 YAML 示例，让你看到这些技术如何落地，并给出延伸阅读资源，方便你深入了解其中任何主题。那就开始吧！

## 实施细粒度的资源配额

在 Kubernetes 世界里，细粒度资源配额就像哨兵，守护着你的资源分配。可以把它理解为给组织中的各部门分配预算，以防超支。

通过定义精确的 CPU 与内存上限，你能防止资源过度分配，确保更高效的利用。当多个团队共享同一集群时，这尤其有用。假设每个团队使用各自的 namespace，管理员可以给每个 namespace 挂上配额，系统随后会跟踪用户新建资源的动作，确保不超出其份额。关于资源配额的更多内容见[这里](https://kubernetes.io/docs/concepts/policy/resource-quotas/)。

**示例 YAML：**

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
    name: resource-quota-demo
spec:
    hard:
        requests.cpu: "2"
        requests.memory: 4Gi
```

## 为 Kubernetes pod 配置自动伸缩

基于自定义指标的水平 pod 自动伸缩（HPA）与垂直 pod 自动伸缩（VPA）可以成为你动态运行时的编排指挥。

HPA 根据应用特定指标自动调整 pod 副本数量。这能确保最优的资源分配，并对变化的工作负载保持响应能力 —— 很像你在家里设好温控器，让供暖系统知道何时根据室外温度波动开关。更多细节见[这篇很棒的文章](https://caiolombello.medium.com/kubernetes-hpa-custom-metrics-for-effective-cpu-memory-scaling-23526bba9b4)，它展示了如何配置 HPA，以及如何借助自定义指标与资源限制榨出更多价值。

**HPA 示例 YAML：**

```yaml
apiVersion: autoscaling/v2beta2
kind: HorizontalPodAutoscaler
metadata:
    name: custom-hpa-example
spec:
    maxReplicas: 10
    metrics:
        - type: Pods
          pods:
              metricName: http_request_latency_ms
              targetAverageValue: 100m
    scaleTargetRef:
        apiVersion: apps/v1
        kind: Deployment
        name: example-app
```

反过来，VPA 依据每个 pod 的实际用量动态调整其 CPU 与内存资源。可以把它想成裁缝按每位穿着者的身形修改衣服，使之完美合身。这种响应式分配在不过度供给的前提下保证了资源效率。众多例子之一见[这里](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler)。

**VPA 示例 YAML：**

```yaml
apiVersion: "autoscaling.k8s.io/v1"
kind: "VerticalPodAutoscaler"
metadata:
    name: "example-vpa"
spec:
    targetRef:
        apiVersion: "apps/v1"
        kind: "Deployment"
        name: "example-app"
    updatePolicy:
        updateMode: "Auto"
    resourcePolicy:
        containerPolicies:
            - containerName: "app-container"
              controlledResources: ["cpu", "memory"]
```

> *注意：虽然 VPA 与 HPA 都有助于控制成本，但它们只应在自定义指标与外置指标的场景下同时使用。在 CPU 或内存上，它们***不应***同时使用。如果你想要单一方式来自动伸缩集群，又愿意冒险，可以试试* *`MultidimPodAutoscaler`**。*

## 为自动伸缩策略加入预测能力

再加上一个编排大师：预测式自动伸缩（predictive autoscaling），它利用历史数据预测资源需求。就像节前囤好食材一样，它基于预测提前扩容资源，确保应用在需要时总能拿到合适的资源。

你可以用多种方法预测 CPU 需求，例如 [Holt-Winters 指数平滑](https://timeseriesreasoning.com/contents/holt-winters-exponential-smoothing/)与[长短期记忆神经网络](https://en.wikipedia.org/wiki/Long_short-term_memory)。唉，关于预测式自动伸缩的完美读物并不存在……不，等一下，[这不就是！](https://www.diva-portal.org/smash/get/diva2:1553841/FULLTEXT01.pdf)

**示例 YAML：**

```yaml
apiVersion: autoscaling/v2beta2
kind: HorizontalPodAutoscaler
metadata:
    name: predictive-hpa-example
spec:
    maxReplicas: 10
    metrics:
        - type: Resource
          resource:
              name: cpu
              targetAverageUtilization: 70
    scaleTargetRef:
        apiVersion: apps/v1
        kind: Deployment
        name: predictive-app
```

## 动态优化存储成本

动态存储优化指的是智能地供给存储，并实施数据生命周期管理策略。这种做法降低存储成本，同时保持数据可访问性。它类似于请一位整理师定期检查你的自助仓储单元，按你的规格最大化利用空间、丢弃陈旧或不想要的物品。

为此，管理员需要先创建一个 StorageClass 对象，它为用户定义 provisioner 与参数。进一步了解请看 [Kubernetes 文档中关于动态卷供给](https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/)的内容。

%3Aquality(90)%2F&w=3840&q=75)

## 细调资源限制（limits）与资源请求（requests）

资源请求声明容器的下限需求，而资源限制防止过度消耗。管理员可以在构建环境时或之后设置限制与请求，但关键是要把这些值设准。

**示例 YAML：**

```yaml
resources:
    requests:
        memory: "2Gi"
        cpu: "500m"
    limits:
        memory: "4Gi"
        cpu: "1"
```

这个例子里，资源请求保证最低可用资源，限制则防止过度使用。

如果你需要更深挖掘，看看[这篇文章](https://medium.com/@jettycloud/making-sense-of-kubernetes-cpu-requests-and-limits-390bbb5b7c92)，它详细讲了请求与限制是什么、如何被执行。作者还点出了需要监控的重要指标，并给出了计算请求与限制的提示。

## 建立主动式的成本治理文化

主动式成本治理意味着与工程团队定期做技术成本复盘，并分享高性价比资源分配实践的知识。这种文化培养成本意识与最优分配实践，类似一个推动成本治理策略与实践的智囊团。

要做好这件事没有放之四海而皆准的剧本；这完全取决于你所在组织的类型与更广泛的公司文化。然而，你越是能让用户意识到其工程决策的财务影响，他们就越可能在未来的选择中把这一点纳入考虑。

下图示意这些手段在成本曲线上的作用位置：

```
   资源用量
      ▲
      │            ╱╲  ← 峰值（如黑五）：预测式伸缩提前扩容
      │        ╱╲ ╱  ╲
      │    ╱╲╱  ╳    ╲╱╲
      │  ╱      ╱ 限制(limits) ────────── 防止单容器吃满节点
      │╱   ╱───╱  ← 实际用量
      │  ╱ 请求(requests) ┈┈┈┈┈┈┈┈┈┈ 调度依据，低于此值无 pod 可用
      └──────────────────────────────▶ 时间

   guardrail 四层：ResourceQuota（namespace 级）
                 → requests/limits（容器级）
                 → HPA / VPA（副本与规格）
                 → 预测式伸缩（提前量）
```

四层是从粗到细、从静态到动态的关系；配额管总量，requests/limits 管调度粒度，HPA/VPA 管变化，预测则管「来不及」。

> 💡 **译注**：requests 与 limits 的区别常被误用。Kubernetes 调度器只看 **requests** 决定 pod 放哪；**limits** 只在运行时生效（CPU 超限被限流 throttling，内存超限被 OOMKill）。把 requests 设得远小于实际用量会导致节点超卖、互相争抢，这也是账单与延迟同时变差的常见根因。

## 用 Grafana Cloud 的 Kubernetes Monitoring 分析成本与效率

上面列出的多数技巧，本质上都是为用户设定资源护栏。但你怎么保证一切按计划运转？更进一步，随着 Kubernetes 集群需求变化，你多半需要不时回头调整这些护栏，这又该怎么办？

借助 Grafana Cloud 中的 Kubernetes Monitoring，你可以跟踪资源用量与成本。而且它还打包了集群导航、日志与事件，让你对集群有完整可见性。

例如，你可以用效率视图（efficiency view）清楚了解当前资源用量的位置。这有助于识别「已分配资源用量」与「实际用量」之间的差距，进而确保性能稳定。Kubernetes Monitoring 方案还提供基于机器学习的资源用量预测，帮你应对黑五那种把资源压垮的尖峰。详情见[这份文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/optimize-resource-use/?pg=kubernetes-cost-optimization-tips-for-a-more-efficient-operation&plcmt=in-text)。

%3Aquality(90)%2F&w=3840&q=75)

为补充这一功能，还有成本监控（cost monitoring）特性，可用于识别资源与成本分配。成本监控基于 [OpenCost](https://www.opencost.io/)，提供细粒度成本可见性，以及基于最佳实践、带有明确观点的成本控制可观测性辅助。关于该特性的完整博客见[这里](https://grafana.com/blog/2023/06/26/rein-in-spending-with-kubernetes-cost-monitoring-in-grafana-cloud/?pg=blog&plcmt=body-txt)。

%3Aquality(90)%2F&w=3840&q=75)

Kubernetes 成本优化是一段动态旅程，需要对细节一丝不苟，并致力于高效的资源管理。遵循本文列出的建议并按需回顾，你就能在自己的 Kubernetes 环境中奏响性能与成本效益的和谐交响。保持警觉、监控资源用量，并随基础设施演进而调整策略，你就能掌握 Kubernetes 成本优化的艺术！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与 dashboard 最省事的方式。我们最近为慷慨的永久免费套餐增加了新特性，包括三个用户可使用全部 Enterprise 插件。而且各种场景都有对应套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- Kubernetes 为容器化编排提供了无与伦比的灵活性与可扩展性

**行文脉络**

- 实施细粒度的资源配额
- 为 Kubernetes pod 配置自动伸缩
- 为自动伸缩策略加入预测能力
- 动态优化存储成本
- 细调资源限制（limits）与资源请求（requests）
- 建立主动式的成本治理文化
- 用 Grafana Cloud 的 Kubernetes Monitoring 分析成本与效率

*（本段由正文结构与核心要点自动整理。）*
