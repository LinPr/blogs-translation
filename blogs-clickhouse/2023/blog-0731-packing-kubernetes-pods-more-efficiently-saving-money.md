# 在 AWS EKS 里对 ClickHouse Pod 做装箱，一年省下数百万美元

> 原文标题：Saving Millions of Dollars by Bin-Packing ClickHouse Pods in AWS EKS
> 原文链接：https://clickhouse.com/blog/packing-kubernetes-pods-more-efficiently-saving-money
> 发布日期：2023-10-12

---

## 核心要点

- ClickHouse Cloud 把客户的 ClickHouse 集群（server 与 keeper）跑在 Kubernetes 上，AWS 区域用 EKS，不同集群的 server pod 允许落到同一台节点，隔离靠 Namespace + Cilium。
- 通过 `eks-node-viewer` 观测发现，大集群的整体 CPU 利用率只有约 **50%**，很多昂贵的大机型节点长期空转，而 EC2 是按小时计费、不看用量。
- 根因是 kube-scheduler 默认的 **LeastAllocated** 打分策略偏好空闲节点，把 Pod 打散，并且让节点利用率很难跌破 cluster autoscaler 的缩容阈值。
- 调低缩容阈值、超额分配（overprovisioning）、加 `safe-to-evict` 注解主动驱逐这三条路都被否掉，原因是都会干扰在跑的查询。
- 最终方案是改用 **MostAllocated** 打分策略做装箱：EKS 当时不支持通过配置定制 kube-scheduler，于是自建镜像 + Deployment + 选主，三个副本保证高可用。
- 结果：集群利用率从约 50% 提升到 **70%**，节点数量减少约 **10%**，EC2 成本下降 **20% 以上**，且客户无感知；文中结论段给出的整体资源利用率提升为 **20–30%**。

## 导读

这是一篇讲「调度器打分方向」如何直接换算成云账单的实战复盘。作者没有停在「改个参数就好了」，而是把被否决的三个方案及否决理由逐条摆出来，让读者看到为什么在**有状态工作负载**上做装箱比在无状态服务上难得多：任何以驱逐为代价的优化，都会打断正在执行的查询。文中还记下了两个容易被忽略的连带问题——系统组件 Pod 因本地存储无法被回收，以及 overprovisioning Pod 与自定义调度器之间的抢占失效。想在自己集群里做类似改造的读者，可以按它的灰度节奏和压测清单直接照抄。

---

![K8s_scheduler_more_text.png](https://clickhouse.com/uploads/K8s_scheduler_more_text_78920b874d.png)

## 引言

在 ClickHouse Cloud，我们很喜欢 Kubernetes，客户们的 ClickHouse 集群（server 与 keeper）就跑在 Kubernetes 上。托管在 AWS 的 ClickHouse 集群使用 [Elastic Kubernetes Service](https://aws.amazon.com/eks/)（EKS）。来自不同 ClickHouse 集群的 server pod 可以被调度到同一台 EKS 节点上，我们用 Kubernetes Namespace 加 Cilium 做隔离。随着新区域的 EKS 集群为服务客户而不断开通，我们的机队规模显著增长，EC2 实例的基础设施成本也随之上涨。

为了优化成本，我们分析了 EKS 节点的利用率。EC2 实例是按小时计费而不是按用量计费，所以一台利用率不足的节点、乃至整个利用率不足的机队，都意味着我们在把钱白白留在桌上。通过提升利用率、减少所需 EC2 节点总数，成本就能降下来。下面就是我们如何改进 Pod 分配、并省下数百万美元的过程。

## 评估 EKS 节点利用率

为了让资源消耗尽可能高效，我们做了一次专项分析，弄清 Pod 到底是怎么被分配的。我们分析了 EKS 集群节点的 CPU / 内存利用率。下面的截图来自 [eks-node-viewer](https://github.com/awslabs/eks-node-viewer)，一个按节点可视化 EKS 资源利用率的工具。

![previous_k8s_cpu.jpg](https://clickhouse.com/uploads/previous_k8s_cpu_3c4ab350de.jpg)

![previous_k8s_cpu_2.jpg](https://clickhouse.com/uploads/previous_k8s_cpu_2_27d8d192e1.jpg)

图 1 展示了我们某个较大 EKS 集群的 CPU 利用率百分比。整个集群的 CPU 利用率大约在 50%。此外，许多又大又贵的节点（图 2 所示）并没有被充分利用。基于 `eks-node-viewer` 对我们各集群的观测结果，我们得出结论：server pod 在节点之间的装箱并不紧凑。两个本可以调度到同一台节点上的 ClickHouse pod，却被调度到了不同节点上，导致同样数量的 pod 需要更多 EC2 节点、单节点资源利用率更低、机队成本更高。集群里大量节点上的 CPU / 内存资源基本处于空闲状态，但我们照样在为这些节点付费。

## 根因分析

经过一番排查，我们定位到了利用率偏低的根因。

1. Kubernetes 默认调度器在给待调度的 pod 选择节点时，使用 **_[LeastAllocated](https://kubernetes.io/docs/reference/scheduling/config/)_** 打分策略。该策略偏好可用资源更多的节点，这就导致 pod 在集群节点上被稀疏地分散开。
2. 这种 **_[LeastAllocated](https://kubernetes.io/docs/reference/scheduling/config/)_** 打分策略让节点缩容变得非常不可能发生。设想某个节点上有一个旧 pod 被终止了：之后调度器就会优先把新 pod 往这台节点上放。于是节点利用率很难跌破 cluster autoscaler 的回收阈值。

同时，我们对新方案还有三条额外的需求与约束：

1. 提升整个机队的资源（CPU / 内存）利用率，从而压缩 EC2 占用与成本。
2. 不影响客户体验，例如不增加 ClickHouse 实例的开通时间。
3. 尽量减少对客户正在运行实例的干扰。

综合考虑这些因素，我们探索了几种可能的方案。

## 调整 cluster autoscaler 与超额分配（已放弃）

一个显而易见的做法是调低 [cluster autoscaler 的缩容阈值](https://aws.github.io/aws-eks-best-practices/cluster-autoscaling/#additional-parameters)。但这也意味着会有更多客户 pod 被频繁驱逐，不满足第 3 条要求（不干扰客户查询）。

我们也短暂考虑过通过调整 resource request 与 limit 来做节点超额分配。但超额分配资源会引起争抢：无论是 CPU 争抢（查询被限流）还是内存争抢（可能被 OOM kill），在客户体验上都是不可接受的。

## 主动装箱 Pod（已放弃）

我们还考虑过给 ClickHouse pod 加上 [cluster-autoscaler.kubernetes.io/safe-to-evict](https://kubernetes.io/docs/reference/labels-annotations-taints/#cluster-autoscaler-kubernetes-io-safe-to-evict) 注解。这允许 Kubernetes cluster autoscaler 在节点利用率跌破某个阈值时驱逐 pod。然而 pod 被驱逐会给客户带来干扰，例如一个长查询会被打断。

我们其实已经为 ClickHouse server 配置了 [PodDisruptionBudget](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/#pod-disruption-budgets)，把 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 中同一时刻不可用的 pod 限制为一个。但按我们的经验，让 cluster autoscaler 在随机时刻终止一些 pod，对 ClickHouse 这类有状态工作负载来说仍然过于粗暴。

因此我们决定不采用这条路径。

## 用 MostAllocated 打分策略做 [装箱](https://kubernetes.io/docs/concepts/scheduling-eviction/resource-bin-packing/)

最终我们决定把 kube-scheduler（Kubernetes 默认调度器）的打分策略从 LeastAllocated 改为 [MostAllocated](https://kubernetes.io/docs/concepts/scheduling-eviction/resource-bin-packing/)，让集群装箱更紧凑。这个方案为我们的 pod 引入了 [bin-packing](https://en.wikipedia.org/wiki/Bin_packing_problem) 范式。它为什么有效？

1. 当需要创建新 pod 时，调度器现在会偏好利用率更高的节点。这让集群的整体利用率随时间推移不断提高。
2. 当某台节点上的旧 pod 被终止后，这台节点不太会被优先考虑，因此更容易达到低利用率阈值。最终 cluster autoscaler 就能把它从集群中移除，从而降低总成本。

该策略属于 **NodeResourcesFit** 插件，而该插件在 Kubernetes 中默认启用。这个设置打开之后，在 pod 调度阶段，Kubernetes 调度器会执行以下动作：

* 首先，它找出集群中满足 pod request spec 所需资源的节点。这是「过滤阶段（filtering phase）」。
* 接着，它按综合资源利用率（CPU 与内存）从高到低给过滤后的节点排序。这称为「打分阶段（scoring phase）」。
* 被选中承载该 pod 的节点，永远是既能装下它、利用率又最高的那一个。

有了能满足我们全部要求的方案，接下来我们研究如何在 EKS 中指定这套调度策略。

## EKS 对 kube-scheduler 定制的支持情况

当我们开始研究如何在 EKS 中为 kube-scheduler 设置该策略时，发现 EKS 并不支持通过 EKS 设置 / 配置来定制 kube-scheduler。这个[特性已被不少用户提出请求](https://github.com/aws/containers-roadmap/issues/1468)，但目前 AWS 没有迹象表明会在不久的将来支持。既然无法通过 EKS 设置做到，我们就选择自己在 Kubernetes 集群里搭一个自定义调度器。

## 带 `most-allocated` 打分策略的自定义调度器

为了在集群里为 pod 搭一个自定义调度器，我们主要参照了 [Kubernetes 提供的这份实用指南](https://kubernetes.io/docs/tasks/extend-kubernetes/configure-multiple-schedulers/)。Kubernetes 也允许你自己编写调度器二进制，不过在我们的场景里并不需要，因为现成的 kube-scheduler 镜像配上 `most-allocated` 打分策略就满足要求了。为了在集群内创建这个调度器，我们采取了以下步骤：

1. 构建 kube-scheduler 镜像并部署到我们的容器镜像仓库。我们找不到任何托管该镜像的公共仓库。自己维护这个镜像并不理想，但目前没有别的办法。
2. 按[指南](https://kubernetes.io/docs/tasks/extend-kubernetes/configure-multiple-schedulers/)所述，为该调度器创建一个 Deployment。在 configMap 中，我们提供了打分策略的相关设置——`MostAllocated`，以及考虑分配时 CPU / 内存各自的权重。configMap 里的 profile 部分如下所示：

```yaml
 profiles:
        - pluginConfig:
            - args:
                apiVersion: kubescheduler.config.k8s.io/v1beta3
                kind: NodeResourcesFitArgs
                scoringStrategy:
                    resources:
                        - name: cpu
                          weight: 1
                        - name: memory
                          weight: 1
                    type: MostAllocated
              name: NodeResourcesFit
          plugins:
            score:
                enabled:
                    - name: NodeResourcesFit
                      weight: 1
          schedulerName: <schedulerName>
```

3. 为了保证高可用，我们在自定义调度器的 Deployment 里定义了三个 pod 并启用选主（leader election），这样只有一个 pod 在做实际调度，另外两个待命。
4. 把该调度器部署到集群，然后在 [PodSpec](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.26/#podspec-v1-core) 里指定 `schedulerName`，把我们的 pod 切换到这套 most-allocated 调度器上。

通过这套配置，我们可以保证调度吞吐与现有 kube-scheduler 相近，同时让自定义调度器本身具备冗余。我们还以最小的干扰提升了集群资源利用率。

{{< figure src="/images/posts/clickhouse/blog-0731-packing-kubernetes-pods-more-efficiently-saving-money/01-compare.svg" caption="LeastAllocated 把 Pod 打散到空闲节点、让缩容难以发生；MostAllocated 反其道而行，把 Pod 往已用率高的节点上挤，使老节点能跌破阈值被回收。" >}}

## 系统工具类工作负载

我们的 EKS 集群里有一些承担工具类负载的系统 pod，例如 CoreDNS、ArgoCD、Cilium Cluster Mesh 等。有时，这些 pod 就是一台低利用率节点上仅剩的 pod。cluster autoscaler 在驱逐其中部分 pod 时有问题，因为它们使用了本地存储。而这些被占住的节点，反过来就无法被缩容。

为了解决这个问题，我们给所有这类系统工具类工作负载都加上了 [safe-to-evict: true](https://kubernetes.io/docs/reference/labels-annotations-taints/#cluster-autoscaler-kubernetes-io-safe-to-evict) 注解。

## 用超额分配换取更顺滑的扩容

EKS cluster autoscaler 自身的 pod 也可能阻碍节点被回收。对于 autoscaler，我们选择让它跑在小型节点上，而不是给它配 `safe-to-evict: true`。这样稳定性更好。

在 ClickHouse Cloud 中，我们使用了 EKS cluster autoscaler 推荐的[超额分配（overprovisioning）](https://aws.github.io/aws-eks-best-practices/cluster-autoscaling/#overprovisioning)工作负载。我们创建资源需求相近、但 [PriorityClass](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#priorityclass) 更低的负载；较低优先级使得这些超额分配的 pod 可以让位给 ClickHouse pod。

我们发现，当超额分配的 pod 使用 `default-scheduler`、而 ClickHouse pod 使用自定义调度器时，抢占不生效，因为每个调度器只会抢占由它自己调度的 pod。在这种情况下，cluster autoscaler 还会误以为不需要扩容。为了修复这一点并让行为更一致，我们让超额分配的 pod 也使用自定义调度器。

## 测试与灰度发布

为了确保自定义调度器不会带来性能下降，我们还做了一些 pod 调度压力测试。我们创建了一个 job 持续产生需要被自定义调度器调度的 pod，然后杀掉持有 lease 锁的那个调度器 pod。我们观察到其他待命的调度器 pod 很快接管，pod 调度没有受到明显影响，调度吞吐从测试结果看也不是问题。

另一个潜在风险是 pod 冷启动时间变长。既然集群装得更满了，_理论上_ 新建实例更容易触发 nodegroup 扩容来调度待处理的 pod。为了观察这一点，我们测量了 P90 与 P99 冷启动时间来检查影响。我们确认这个影响可以忽略不计，这可能是因为为承载 ClickHouse 服务而进行的节点供给并不频繁，不足以造成大的影响。

真正上线时，我们仍然循序渐进：

1. 我们按区域逐个发布调度器变更，先从几个小区域开始。
2. 在单个区域内，我们先只更新较小的 ClickHouse 实例，然后逐步把该调度器应用到集群内所有实例。
3. 一旦 pod spec 的 _'schedulerName'_ 字段被更新为这个自定义调度器，正在运行的 ClickHouse pod 就会用新调度器重新调度。由于我们已经给 StatefulSet 配置了 pod disruption budget 和优雅关闭（避免打断正在执行的查询），调度器变更期间客户实例没有出现任何中断。经过这一次重新调度之后，运行中的 pod 就再也不会受调度器变更影响——这一点正是之前的方案做不到的，从而满足了第 3 条要求。

## 发布后的集群利用率

作为这些改动的直接结果，集群利用率提升到了 70%。

![new_k8s_cpu.jpg](https://clickhouse.com/uploads/new_k8s_cpu_26536b948a.jpg)

我们观察到节点数量减少了约 10%，其中最大的节省来自几台 24xl 大节点的清理。配合大节点的减少，我们在 EC2 成本上实现了 20% 以上的下降。

最后，我们还与 [AWS Cost and Usage Report](https://docs.aws.amazon.com/cur/latest/userguide/what-is-cur.html) 做了交叉核对，确认节省幅度与之相近。

> 💡 **译注**：为什么换一个打分方向就能省钱，关键在于「缩容是间接发生的」。cluster autoscaler 本身不追求高利用率，它只会回收那些持续低于阈值的节点；而只要调度器还偏爱空闲节点，那台节点就会一直有新 pod 补进来，利用率永远回不到阈值以下。MostAllocated 把新 pod 引向已经繁忙的节点，等于主动「停喂」那些空闲节点，让它们自然地低下去、被回收。也就是说，省钱不是调度器直接做到的，而是调度器改变了 autoscaler 的输入信号。

## 结论

总结一下：我们通过把 Kubernetes 调度器的打分策略改为 `MostAllocated`，显著降低了 EKS 基础设施成本。具体做法是在 EKS 集群里搭建自定义调度器（kube-scheduler 镜像 + `MostAllocated` 打分策略）。这个方案很好地平衡了降本与维持客户工作负载稳定性。我们还仔细给几个可抢占的系统负载加了注解，确保节点能被及时回收。

对我们来说，这个项目成功的衡量标准既包括实现的成本节省，也包括客户侧可靠性与性能没有下降。

通过上述改动，我们把 EKS 集群资源利用率提升了 20–30%，并在 EKS 集群的 EC2 实例上获得了与之相称的成本节省。

## 总结

- **一句话结论**：把 kube-scheduler 的打分策略从 LeastAllocated 换成 MostAllocated，是不改动工作负载、不影响可用性前提下最直接的降本手段；本例中集群利用率从约 50% 升到 70%，EC2 成本下降 20% 以上。
- **为什么默认策略贵**：LeastAllocated 偏好空闲节点，等于持续给空闲节点「喂」新 pod，使它们永远无法跌破缩容阈值。装箱的收益不是调度器直接产生的，而是它改变了 cluster autoscaler 的输入信号。
- **被否决的三个方案值得记住**：调低缩容阈值、资源超额分配、`safe-to-evict` 注解驱逐。它们的共同问题是都要靠「驱逐或争抢」来腾空间，而 ClickHouse 这类有状态负载承受不起长查询被打断。
- **实施前提**：EKS 不支持通过配置定制 kube-scheduler，必须自建镜像 + Deployment，并用三副本选主保证调度器自身高可用；自维护镜像的代价要提前评估。
- **两个易踩的连带坑**：一是 CoreDNS、ArgoCD、Cilium Cluster Mesh 这类用本地存储的系统 pod 会占住节点、阻止回收，需要打 `safe-to-evict: true`；二是 overprovisioning pod 与 ClickHouse pod 必须用同一个调度器，否则抢占失效、autoscaler 还会误判不需要扩容。
- **灰度节奏**：先小区域、再小实例、最后全量；靠 PodDisruptionBudget + 优雅关闭扛住那一次重新调度，此后运行中的 pod 不再受调度器变更影响。
