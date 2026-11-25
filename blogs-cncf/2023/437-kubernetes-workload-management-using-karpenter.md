# 用 Karpenter 管理 Kubernetes 工作负载

> 原文标题：Kubernetes Workload Management using Karpenter
> 原文链接：https://www.cncf.io/blog/2023/06/26/kubernetes-workload-management-using-karpenter/
> 发布日期：2023-06-26
> 原文作者：Himanshu Verma

---

## 核心要点

- Karpenter 不再依赖 Node Group / ASG：它直接调用云 API 逐个创建实例，绕过节点组这层编排，因此能覆盖 AWS 全量的实例类型、可用区与计费方式组合。
- 它与 Cluster Autoscaler 最本质的差异在**调度时序**：Karpenter 先算出容量与调度约束，**乐观地创建 Node 对象并立刻把 pod 绑上去**；CA 则是等节点上线后再交给 kube-scheduler 重新决策。
- 所有行为都由自定义资源 **Provisioner** 描述——taint、可用区/实例类型/架构限制、startup taint、节点到期时间都写在里面；实例类型在 Provisioner 上是可变参数，在 EKS 托管节点组上却是不可变的。
- `consolidation` 是最省钱也最危险的开关：它会在负载可被其他节点容纳时删除节点、或把节点换成更便宜的规格，但前提是**所有 pod 都正确设置了 request/limit**。
- 生产要点：关键批处理任务加 `karpenter.sh/do-not-evict: "true"`，压测时关掉 consolidation 与 Spot，Provisioner 至少跑 2 个副本，且**不要直接删 Provisioner**（会连带删掉它创建的所有节点）。

## 导读

这篇 InfraCloud 的客座文章回答一个很具体的问题：既然 Kubernetes 已经有 Cluster Autoscaler，为什么还要换 Karpenter？答案不是「更快」这么笼统，而是 Karpenter 把「节点组」这层抽象整个拿掉了——它直接根据 pending pod 的约束去挑实例、创建节点、并且当场绑定 pod。文章从概念、与 CA 的逐条对比、Provisioner 的写法，一直讲到部署步骤和一组踩坑经验，其中关于 consolidation 与 request/limit 的那段尤其值得在开启自动缩容前读一遍。

---

如果我们在 Kubernetes 基础设施里不必事先操心 Node Group 的配置、也不必提前为计算资源做 right-sizing（规格压榨），那会是什么样？没看错，Karpenter 不用 Node Group 来管理工作负载。它用节点的 Launch Template，直接管理每一个实例，不配置任何额外的编排机制。Karpenter 让你能充分吃到云的弹性。在 Karpenter 之前，Kubernetes 用户得靠 Amazon EC2 Auto Scaling Group 加 Kubernetes Cluster Autoscaler，或者自己写个 cron 脚本，才能动态调整集群算力。本文会详细讲如何用 Karpenter 提升 Kubernetes 里跑工作负载的效率并降低成本。

## Karpenter 是什么？

[Karpenter](https://github.com/aws/karpenter) 是一个开源的节点供给（provisioner）工具，能在正确的时机快速[部署 Kubernetes](https://www.infracloud.io/kubernetes-consulting-partner/) 基础设施、给出正确的节点。它显著提升集群上运行工作负载的效率并降低成本。它会针对无法调度的 pod，自动供给新节点。

## Karpenter 与 Cluster Autoscaler 有何不同？

- **为充分利用云的弹性而设计**：Karpenter 支持 Amazon Web Services 提供的全量实例类型。同时你可以选择 On-Demand、Spot 这类购买方式，以及可用区选项。Cluster Autoscaler 在设计上并不具备处理成百上千种实例类型、可用区和购买方式的能力。
- **无节点组的供给**：Karpenter 直接管理每一个实例，不使用 Node Group 这类额外的编排机制。而 Cluster Autoscaler 是基于 Node Group 工作的。
- **调度强制执行**：在确定要启动的容量与调度约束之后，Karpenter 会乐观地创建 Node 对象，并立即把 pod 绑定上去。相比之下，Cluster Autoscaler 不会把 pod 绑定到它创建的节点上，而是依赖 kube-scheduler 在节点上线之后重新做出同样的调度决策。
- **规格压榨（right-sizing）**：用 Karpenter 时，我们不必事先操心计算资源的规格是否合适。它给了我们定义多种资源类型的灵活性，从而把运维开销降到最低并优化成本。Cluster Autoscaler 则要求你事先定义好计算资源。

下图是两者在「pod 调度不上去」之后的分叉路径：

{{< figure src="/images/posts/cncf/437-kubernetes-workload-management-using-karpenter/01-ca-vs-karpenter.svg"
    caption="Cluster Autoscaler 走「扩 ASG → 等节点上线 → kube-scheduler 再调度」；Karpenter 直接算容量、创建 Node 对象并立刻绑定 pod，少了一个等待与重决策的环节。" >}}

## Karpenter 如何工作？

由于 Karpenter 与 Kubernetes 的特性紧密集成，它会观察集群内的事件，然后向云厂商发送指令。一旦检测到新 pod，它就评估调度约束、按所需约束供给节点、把 pod 调度到新建节点上，并在不再需要时移除节点，从而把调度延迟和基础设施成本都压到最低。

这背后的核心概念是一个名为 Provisioner 的自定义资源，Karpenter 用它来定义供给配置。Provisioner 里包含影响「能供给哪些节点」以及「这些节点具备什么属性」的约束（例如移除节点的定时器）。

Provisioner 可以设置成这样一些行为：

- 定义 taint，限制哪些 pod 能跑在 Karpenter 的节点上。
- 把节点创建限制在特定可用区、实例类型、操作系统和计算机架构（比如 ARM）。
- 通过定义 startup taint，告诉 Karpenter 它应该先给节点打上 taint，但这个 taint 是临时的。
- 设置节点到期（定时器）的默认值。

下图是这个控制循环的完整链路：

{{< figure src="/images/posts/cncf/437-kubernetes-workload-management-using-karpenter/02-provision-loop.svg"
    caption="Karpenter 观察 pending pod → 读 Provisioner 约束 → 估算所需容量 → 调 EC2 API 创建实例并写 Node 对象 → 原地绑定 pod；负载下降后再由 consolidation 回收节点。" >}}

## Karpenter 的关键特性与收益

- [Consolidation（合并）](https://karpenter.sh/preview/concepts/deprovisioning/#consolidation)：开启后，Karpenter 会主动降低**集群成本**——当某个节点上的工作负载可以被其他节点承接时移除该节点；当工作负载发生变化、某个节点可以换成更便宜的规格时替换它。
- **Provisioner** 作为 Kubernetes 自定义资源，比 EKS 托管的节点组**灵活**得多（例如实例类型在托管节点组上是不可变参数，而在 Provisioner 上不是）。
- 节点**启动速度快**，对动态资源请求的响应效率高。
- **省钱**：可以用 Spot 实例，并以 On-Demand 作为回退。
- Karpenter 在缩容和驱逐 pod 时会遵守你的 **PodDisruptionBudget**。
- 供给 GPU 节点的方式很灵活，可以按工作负载来定，并用 [GPU 时间片](https://medium.com/jina-ai/using-karpenter-to-manage-gpu-nodes-with-time-slicing-129098a72cb6) 来省钱。

> 💡 **译注**：为什么「无节点组」能带来实质收益？因为节点组本质上是「同构」的约束——一个 ASG 里的机器规格、可用区、计费类型基本一致，想混用就得建很多组，而每组又各自有一份扩缩容策略。Karpenter 把「我要什么样的机器」从「建哪些组」变成「声明一组约束」，于是几百种实例类型 × 多个可用区 × Spot/On-Demand 的组合可以写进同一个 Provisioner，由它每次实时挑选最便宜且能满足 pod 的那个。代价是决策权从静态配置转移到了运行时控制器，所以 Provisioner 的约束和 pod 的 request 必须写准。

## 部署 Karpenter

首先，我们需要创建一个 IAM role，供 Karpenter 控制器用来供给新实例。控制器会使用 **IAM Roles for Service Accounts**（IRSA），这需要一个 OIDC endpoint。细节见这里：[karpenter-IRSA-details](https://github.com/infracloudio/karpenter-sample-files/blob/main/karpenter-IRSA-details.txt)

第 1 步：应用 karpenter 的自定义资源定义：

- Provisioner：`kubectl apply -f https://raw.githubusercontent.com/aws/karpenter/main/pkg/apis/crds/karpenter.sh_provisioners.yaml`
- AWS Node Template：`kubectl apply -f https://raw.githubusercontent.com/aws/karpenter/main/pkg/apis/crds/karpenter.k8s.aws_awsnodetemplates.yaml`

第 2 步：按需参考 values 文件：[karpenter-values-sample](https://github.com/infracloudio/karpenter-sample-files/blob/main/karpenter-values-sample.yaml)

第 3 步：安装或升级 karpenter：

```
helm upgrade --install \
        karpenter karpenter/karpenter\
        --version 0.26.1 \
        --values custom-values.yaml \
        --namespace karpenter \
        --wait
```

安装完成后，可以看到下列资源已被创建。

第 4 步：等 karpenter 的 pod 跑起来之后，参考示例 Provisioner 文件并按需修改：[karpenter-provisioner-sample](https://github.com/infracloudio/karpenter-sample-files/blob/main/karpenter-provisioner-sample.yml)

- 启用 consolidation 特性：你可以开启这个特性来主动降低集群成本。Karpenter 的做法是识别出「某个节点上的工作负载可以被其他节点承接」的时刻，从而移除该节点：

```yaml
spec:
  consolidation:
    enabled: true
```

- 使用 Node Template：它可以配置 AWS 特有的设置，比如：
  - `spec.subnetSelector`
  - `spec.securityGroupSelector`
  - `spec.amiFamily`
  - `spec.amiSelector`

```yaml
  providerRef:
    name: ${LABEL}-provisioner-ref
---
apiVersion: karpenter.k8s.aws/v1alpha1
kind: AWSNodeTemplate
metadata:
  name: ${LABEL}-provisioner-ref
```

- 在较低的测试环境里使用 Spot 实例来降低工作负载成本：

```yaml
  - key: karpenter.sh/capacity-type
    operator: In
    values: ["on-demand","spot"]
```

- 在 `- key: kubernetes.io/arch` 下面，我们甚至可以启用 arm64 架构，与 amd64 架构并用，从而额外省钱：

```yaml
  - key: kubernetes.io/arch
    operator: In
    values: ["arm64"]
```

关于 spec 的更多细节，见 [Karpenter 文档的 Provisioners 页面](https://karpenter.sh/preview/concepts/provisioners/)。

第 5 步：完成所需的修改并应用 provisioner CRD：

```
kubectl apply -f provisioner.yaml
```

## 降低成本——Spot 与 On-Demand 的灵活搭配

Karpenter 能解决的真实问题是：以高性价比的方式应对工作负载的波动。传统做法是手工扩容 worker 节点来应对流量增长，既耗时又费钱。Karpenter 对动态资源请求的高效响应，让用户可以在不宕机的前提下扛住流量增长。为了降低成本，可以用 Spot 实例并以 on-demand 回退。此外，Karpenter 提供时间片 GPU 节点，让用户可以跑高性能计算类工作负载。这些特性帮用户优化资源、节省成本，同时保证工作负载高效运行。

## Karpenter 的局限

- 目前它只绑定在 Amazon Web Services 上。
- Karpenter 自己的 pod 仍然需要部署在一个托管节点组里。不过在新的改动下，它可以[跑在 Fargate 上](https://github.com/aws/karpenter/pull/1834)。

## 一些经验

- 开启 **consolidation** 之前，务必确保所有 pod 都设置了[合适的 CPU/RAM request/limit](https://learnk8s.io/setting-cpu-memory-limits-requests)。如果没设对，你会遇到大量 OOM、[readiness 与 liveness 探针超时](https://github.com/aws/karpenter/issues/2365)，以及 pod 崩溃 / 延迟问题。原因在于 Karpenter 是依据 Request/Limit 来供给节点的。如果某个 pod 没有定义任何 Request/Limit，它可能吃掉 worker 节点的大部分资源；当 Karpenter 再往这个节点上分配新 pod 时，新 pod 拿不到它请求的资源。
- 在关键的批处理任务上，可以加注解 `karpenter.sh/do-not-evict: "true"`，这样在任务完成前该节点不会被回收。
- 做**负载/性能**测试期间，**关掉** consolidation 与 Spot 特性，以获得更好的测试结果。
- 不要删除 Provisioner，因为它会把它供给出来的所有 worker 节点一并删掉。如果你想保留某个由该 provisioner 供给的 worker 节点，就删掉它的 EC2 tag：`karpenter.sh/provisioner-name`。tag 一旦移除，这个节点就不再受 Karpenter 管理。之后你需要手动 drain 并删除该节点。
- 如果 worker 节点上跑着杀毒、监控、审计类 agent，请配置[保留系统资源](https://karpenter.sh/preview/concepts/provisioners/#reserved-resources)，以免影响业务 pod。
- 可以用 [Spec.userdata](https://karpenter.sh/preview/concepts/node-templates/#specuserdata) 在 worker 节点启动时安装软件工具。
- 最好给所有 provisioner [设置资源上限](https://karpenter.sh/preview/concepts/provisioners/#speclimitsresources)，这样任何多余的 pod 或批处理任务都不会带来意外账单。
- 如果你的 pod 没有做好[优雅关闭](https://pracucci.com/graceful-shutdown-of-kubernetes-pods.html)和[Pod 生命周期](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)处理，Spot 实例的表现会很糟。
- 由于所有供给任务都由 Karpenter pod 负责，最好让它跑 2 个副本。

## 原文小结

在 provisioner 配置这件事上，Karpenter 能做的远多于 Kubernetes Cluster Autoscaler。例如，Karpenter 不使用 ASG 而直接管理节点组，新 pod 会立即绑定到节点上，因此比 Autoscaler 快得多。

借助灵活的 provisioner 动态分配 Spot 与 On-Demand 实例，我们可以大幅降低基础设施成本。用 provisioner 还可以创建 arm64（AWS Graviton）worker 节点，既省钱又提升性能。开启 consolidation 特性后，它会通过删除利用率不足的节点、把 pod 合并到数量更少但规格合适的节点上，自动调整集群规模。

感谢阅读本文。希望它对你有用且有趣。欢迎在 [LinkedIn](http://www.linkedin.com/in/hverma95) 上和我们聊聊你的看法。

想采用云原生与 Kubernetes 技术栈？了解一下为什么众多初创公司和企业都信任 InfraCloud，把它视为 [最佳 Kubernetes 咨询服务商](https://www.infracloud.io/kubernetes-consulting-partner/) 之一。

## 总结

- **换掉的是「节点组」这层抽象，不只是换个自动扩缩器。** 一旦不再需要预先分组，实例类型、可用区、Spot/On-Demand 就能在运行时逐次挑选，这是 Karpenter 成本优势的来源。
- **提速的关键是「先绑定再上线」。** Karpenter 乐观地把 pod 绑到尚在创建中的节点上，省掉 CA 那一轮等待与重调度；但这也意味着调度失败会以 pod 侧的形式暴露。
- **Provisioner 是全部行为的单一入口。** taint、架构、可用区、到期时间、资源上限都写在这里，所以它是评审重点——尤其是 `spec.limits.resources`，没有它，一个失控的批处理任务就能把账单拉爆。
- **`consolidation` 是收益与风险的同一枚硬币。** 它靠 request/limit 判断节点能否被回收，配置不准就会换来 OOM 与探针超时；压测期间应关闭。
- **删除前先想清楚所有权。** 删 Provisioner 会连带删除它创建的节点；要「留下」某个节点，得先摘掉 `karpenter.sh/provisioner-name` tag。
