# Karpenter v1.0.0 对 Kubernetes 自动扩缩意味着什么

> 原文标题：What Karpenter v1.0.0 means for Kubernetes autoscaling
> 原文链接：https://www.cncf.io/blog/2024/11/06/karpenter-v1-0-0-beta/
> 发布日期：2024-11-06

---

## 核心要点

- Karpenter 在 2024 年发布 v1.0.0，标志项目成熟：所有 Karpenter API 在后续 1.x 小版本中保持可用，且不会以破坏性方式变更。
- 它的核心动作只有两个：发现调度器标记为 unschedulable 的 Pod 就供应节点，节点不再需要时就回收。
- 配置面由两种 CRD 组成——`NodePool` 定义「要什么」（实例类型、可用区、架构、spot/on-demand、CPU/内存上限），`NodeClass` 定义「怎么建」（AMI、子网、安全组、IAM）。
- v1.0 引入的 `amiSelectorTerms` + `alias`（`family@version`）让节点 AMI 可以自动跟随，也可以钉死到具体版本。
- `consolidationPolicy: WhenEmptyOrUnderutilized` 加上 `consolidateAfter`（如 `1h`）是成本优化的主力开关，能装箱、也能把节点换成更小规格。
- Karpenter 不只是 autoscaler：它还与 KEDA、Prometheus、Argo Workflows 组合，覆盖事件驱动扩缩与批处理场景。

## 导读

Kubernetes 的 Cluster Autoscaler 是按「节点组」扩容的——你得预先定义好一组同规格机器，扩缩只能在组内做整数倍调整。Karpenter 换了个思路：不看节点组，直接看「有哪些 Pod 调度不上去」，然后按这些 Pod 的约束去云厂商那里现挑最合适的实例。这篇文章由 AWS 的两位架构师撰写，在 v1.0.0 发布的时间点回顾了项目的演进路径，讲清供应与回收两个决策、`NodePool`/`NodeClass` 的职责划分，再展开讲成本优化（consolidation、rightsizing）与节点生命周期管理（AMI alias、漂移升级）。最后给出 KEDA 组合场景与迁移路径。

---

## 引言

[Karpenter](https://karpenter.sh/) 是一个开源项目，提供节点生命周期管理，用来优化 Kubernetes 集群上运行工作负载的效率与成本。AWS 在 2021 年创建并开源了 Karpenter，帮助客户自动化集群中基础设施的选择、供应与扩缩，并让 Kubernetes 用户能更充分地利用不同云厂商的独特基础设施能力。2023 年，[项目晋级为 beta](https://aws.amazon.com/blogs/containers/karpenter-graduates-to-beta/)，AWS 通过 Kubernetes Autoscaling Special Interest Group（SIG）把项目的厂商中立核心部分[贡献](https://github.com/kubernetes/org/issues/4258)给了 Cloud Native Computing Foundation（CNCF）。2024 年，AWS [发布了 Karpenter 1.0.0 版本](https://aws.amazon.com/blogs/containers/announcing-karpenter-1-0/)，这是项目成熟度上的最后一个里程碑。从这次发布开始，所有 Karpenter API 在未来的 1.0 小版本中都会保持可用，且不会以导致破坏性变更的方式修改。[Karpenter 以开源](https://github.com/kubernetes-sigs/karpenter)软件（OSS）形式提供，采用 Apache 2.0 许可证。它把「Kubernetes 应用感知与工作负载装箱」的通用逻辑，与「针对特定云厂商发出启动或终止计算资源的 API 请求」这件事分离开来。通过开发与各自计算 API 交互的云厂商专属集成，Karpenter 让 AWS、Azure、GCP 等云厂商能在各自环境中利用它的能力。2023 年，Microsoft 发布了 [Karpenter Provider](https://github.com/Azure/karpenter-provider-azure)，用于在 Azure Kubernetes Service（AKS）上运行 Karpenter。

今天，Karpenter 已在 Kubernetes 社区中广受欢迎，各类组织与企业都在用它提升应用可用性、降低运维开销、提高成本效率。

## Karpenter 如何工作

Karpenter 在 Kubernetes 集群中的职责，是做出**具备应用感知与 Kubernetes 感知的计算容量决策**。它以 Kubernetes Operator 的形式实现，运行在集群内，管理集群的计算基础设施。Karpenter 做两类决策：供应新的计算资源，以及在不再需要时回收这些资源。它的工作方式是：监听被 Kubernetes 调度器标记为 unschedulable 的 Pod，评估这些 Pod 提出的调度约束（资源请求、node-selector、亲和性、容忍度、拓扑分布约束），供应满足 Pod 需求的节点，并在节点不再需要时回收节点。Karpenter 的工作负载 consolidation（整合）特性会主动识别利用率不足的工作负载，把它们重新调度到成本更优的实例集合上——既可能复用集群中已有的实例，也可能启动新的、更优化的实例，从而最大化资源利用率、最小化运维成本。

Karpenter 的扩缩通过 Kubernetes 原生 YAML 控制，具体是使用 [NodePool](https://karpenter.sh/docs/concepts/nodepools/) 与 [NodeClass](https://karpenter.sh/docs/concepts/nodeclasses/) 这两种自定义 Kubernetes 资源。

下图是这个供应循环的形状：

{{< figure src="/images/posts/cncf/1010-karpenter-v1-0-0-beta/01-provision.svg"
    caption="Karpenter 的供应循环：监听 unschedulable Pod，解析其调度约束，调用云厂商 API 创建实例，节点注册后 Pod 被绑定。" >}}

NodePool 对 Karpenter 在集群中供应的节点设定约束。每个 NodePool 定义诸如实例类型、可用区、架构（例如 AMD64 或 ARM64）、容量类型（spot 或 on-demand）等要求，以及适用于该 NodePool 中所有节点的其他节点设置。它还允许对 NodePool 可消耗的 CPU、内存、GPU 等资源总量设置上限。下面是 NodePool 配置的一个示例。

```
apiVersion: karpenter.sh/v1beta1  
kind: NodePool  
metadata:  
  name: default  
spec:  
  template:  
    spec:  
      requirements:  
      - key: karpenter.k8s.aws/instance-category  
        operator: In  
        values: ["c","m","r","t"]  
      - key: "karpenter.k8s.aws/instance-family"  
        operator: In  
         values: ["m5","m5d","c5","c5d","c4","r4"]  
      - key: karpenter.k8s.aws/instance-size  
        operator: NotIn  
        values: ["nano","micro","small","medium"]  
      - key: topology.kubernetes.io/zone  
        operator: In  
        values: ["us-west-2a","us-west-2b"]  
      - key: kubernetes.io/arch  
        operator: In  
        values: ["amd64","arm64"]  
  limits:  
    cpu: 100
```

NodePool requirement 的完整字段列表请参考 [Karpenter 文档](https://karpenter.sh/docs/concepts/nodepools/)。

下面是带 taint、以及用户自定义 label 与 annotation 的 NodePool 示例，这些设置会加到 Karpenter 供应的所有节点上。

```
apiVersion: karpenter.sh/v1beta1  
kind: NodePool  
spec:  
  template:  
    metadata:  
      annotations:  
        application/name: "app-a"  
      labels:  
        team: team-a  
    spec:  
      taints:  
      - key: example.com/special-taint  
        value: "true"  
        effect: NoSchedule
```

```
apiVersion: apps/v1  
kind: Deployment  
metadata:  
 name:  
spec: myapp  
   nodeSelector:  
     team: team-a
```

Karpenter 支持所有标准的 Kubernetes 调度约束，例如 node selector、node affinity、taint/toleration 以及拓扑分布约束。这让应用可以在 Karpenter 供应的节点上使用这些约束来调度 Pod。

Karpenter 中的 NodeClass 让你能为集群中的节点配置云厂商专属设置。每个 NodePool 引用一个 NodeClass，后者决定 Karpenter 供应节点时的具体配置。例如在 AWS 的 [EC2NodeClass](https://karpenter.sh/docs/concepts/nodeclasses/) 里，你可以指定 [Amazon Machine Image (AMI)](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/AMIs.html) 族、子网与安全组选择器、[AWS Identity and Access Management (IAM)](https://aws.amazon.com/iam/) role / instance profile、节点 label 以及各种 Kubelet 配置；Azure 侧对应的则是 [AKSNodeClass](https://learn.microsoft.com/en-gb/azure/aks/node-autoprovision?tabs=azure-cli#node-image-updates)。

{{< figure src="/images/posts/cncf/1010-karpenter-v1-0-0-beta/02-nodepool-nodeclass.svg"
    caption="NodePool 与 NodeClass 的分工：NodePool 声明「要什么」，通过 nodeClassRef 引用 NodeClass 决定「怎么建」。" >}}

## 不止于扩缩

Karpenter 不只是 Kubernetes 的高效集群自动扩缩器。它还能优化计算成本、帮助升级与打补丁数据面工作节点，并与其他 CNCF 工具组合出强大而富有想象力的用例。

### 成本优化

上一节我们看到 Karpenter 如何根据 Pod 的资源请求供应合适的虚拟工作机（VM）。随着 Kubernetes 集群中的工作负载变化与扩缩，可能需要启动新实例来确保它们获得所需的计算资源。随着时间推移，当某些工作负载缩容或被移出集群，这些实例可能变得利用率不足。Karpenter 的工作负载 consolidation 会自动寻找机会，把这些工作负载重新调度到一组成本更优的实例上——无论这些实例已在集群中，还是需要新启动。

在上述图景里，第一个节点利用率很高，其余节点则没有被充分利用。用 Karpenter，你可以在 NodePool YAML 中启用 consolidation 特性：

```
apiVersion: karpenter.sh/v1  
kind: NodePool  
metadata:  
  name: default  
spec:  
  disruption:  
    consolidationPolicy: WhenEmptyOrUnderutilized
```

Karpenter 始终在评估并努力降低集群成本。它会在依然尊重 Pod 资源与调度约束的前提下，把工作负载整合到数量最少、成本最低的实例上。在上述场景中，Karpenter 会把这些 Pod 从最后两个节点移到第二个节点，并终止因此变空的节点。

Karpenter 依据「已调度 Pod 数量最少」来优先选择要整合的节点。对于会遇到需求突发或运行可中断作业（interruptible jobs）的用户，频繁创建与删除 Pod（pod churn）可能是个隐患。Karpenter 提供了 `consolidateAfter` 设置，用来控制它多快尝试整合节点，以维持最优容量并最小化节点 churn。通过指定小时、分钟或秒为单位的值，用户可以决定在 Pod 增加或删除之后，Karpenter 延迟多久才发起整合动作。

```
 apiVersion: karpenter.sh/v1
kind: NodePool
metadata:
  name: default
spec:
  disruption:
    consolidationPolicy: WhenEmptyOrUnderutilized
    consolidateAfter: 1h   
```

借助 consolidation，Karpenter 还会对工作节点做规格调整（rightsizing）。例如下面这种情况：如果 Karpenter 把第三个节点上的 Pod 整合到第二个节点（m5.xlarge），资源仍然有冗余。此时 Karpenter 会改为供应一个更小的节点（m5.large）并把 Pod 整合过去，从而进一步降低成本。

想进一步了解 consolidation，请参考[官方文档](https://karpenter.sh/docs/concepts/disruption/)。

#### 工作节点的生命周期管理

Karpenter 可以确保你的工作节点始终运行最新的节点镜像 / Amazon Machine Image (AMI)。在 NodeClass YAML 中，可以这样指定 AMI 族与版本：

```
apiVersion: karpenter.k8s.aws/v1  
kind: EC2NodeClass  
metadata:  
  name: default  
spec:  
  amiSelectorTerms:  
  - alias: bottlerocket@latest
```

`amiSelectorTerms` 是 NodeClass 的必需字段，1.0 版本引入了新术语 `alias`，它由 AMI 族与版本组成（`family@version`）。如果 NodeClass 中存在 alias，Karpenter 会选择云厂商为该族提供的 AMI。借助这个新特性，用户也可以把节点钉到某个具体的 AMI 版本。在 AWS 侧，可以配置以下 [Amazon Elastic Kubernetes Service (Amazon EKS)](https://aws.amazon.com/eks/) 优化 AMI 族：`al2`、`al2023`、`bottlerocket`、`windows2019`、`windows2022`。

由这个 NodeClass 供应的所有节点都会使用最新的 [bottlerocket](https://aws.amazon.com/bottlerocket/) AMI。因为这个 alias 用了 `@latest` 版本，当云厂商为集群所运行的 Kubernetes 版本发布新的优化 AMI 时，Karpenter 会自动更新工作节点的 AMI，并遵守 Kubernetes 的调度约束。工作节点以滚动部署的方式升级。如果集群升级到更新的版本，Karpenter 也会自动把工作节点升级到该新版本对应的最新 AMI，全自动、无需人工干预。这消除了管理开销，让你始终跑在最新、最安全的 AMI 上。这在预生产环境中表现很好——自动升级到最新版本便于测试；但在生产环境，建议对 AMI 版本施加更多控制。

另一个选择是把工作节点钉到某个具体的 AMI 版本，写法如下：

```
apiVersion: karpenter.k8s.aws/v1  
kind: EC2NodeClass  
metadata:  
  name: default  
spec:  
  amiSelectorTerms:  
  - alias: bottlerocket@v1.20.3
```

在这种情况下，即使云厂商发布了新的 bottlerocket AMI，Karpenter 也不会让工作节点发生漂移（drift）。

Karpenter 同样支持自定义 AMI。你可以在 `amiSelectorTerms` 中使用已有的 tag、name 或 ID 字段来选择 AMI。下面的例子里，ID 为 `ami-123` 的 AMI 被选中用于供应节点。`amiFamily: Bottlerocket` 会把预生成的 user data 注入到供应的节点中。

```
apiVersion: karpenter.k8s.aws/v1  
kind: EC2NodeClass  
metadata:  
  name: default  
spec:  
...  
  amiFamily: Bottlerocket  
  amiSelectorTerms:  
    - id: ami-123
```

要升级工作节点时，把 `amiSelectorTerms` 改成选择另一个 AMI，节点就会漂移并升级到指定的 AMI。

**Karpenter 与其他 CNCF 项目的协作**

Karpenter 可以与其他 CNCF 项目配合，为常见用例提供强大的方案。一个突出的例子是把 Kubernetes Event Driven Autoscaling（KEDA）与 Karpenter 结合，实现事件驱动的工作负载。借助 KEDA，你可以根据待处理的事件数量来驱动 Kubernetes 中任何容器的扩缩。一个流行的实现是扩容工作节点，以容纳处理队列消息的 Pod。

> 💡 **译注**：KEDA 与 Karpenter 是两级接力：KEDA 看的是「队列有多长」这类外部指标，它负责把 `Deployment` 的副本数（Pod 数）调上去；Karpenter 看的是「有没有 Pod 调度不上去」，再据此决定要不要加机器。所以事件堆积时是先扩 Pod、Pod pending 了才触发加节点，两者职责不重叠，KEDA 不需要知道节点从哪来。

用户常常希望在非工作时段缩减工作节点数量。KEDA 与 Karpenter 也能支撑这个用例：用 KEDA 的 Cron 触发器按时间表调整副本数，副本降到零之后，Karpenter 的 consolidation 会把空出来的节点回收掉。

Karpenter 还可以与 Prometheus、Argo Workflows、Grafana 等其他 CNCF 项目组合，覆盖多样的用例。可以看[这场演讲](https://www.youtube.com/watch?v=rq57liGu0H4)（KubeCon EU 2024），了解 Argo Workflows 如何与 Karpenter 组合，从而从 Cluster Autoscaler 迁移过来。

## 采用 Karpenter

上手 Karpenter 可以跟着官方的 [Getting Started with Karpenter](https://karpenter.sh/docs/getting-started/getting-started-with-karpenter/) 指南，其中给出了用 [eksctl](https://eksctl.io/) 创建 EKS 集群并接入 Karpenter 的分步流程。如果你更愿意用 Terraform，可以使用 [Amazon EKS Blueprints for Terraform](https://aws-ia.github.io/terraform-aws-eks-blueprints/getting-started/)，它包含一个 Karpenter 模块，能简化在 EKS 集群旁部署 Karpenter 的过程。此外，也有文档介绍如何与其他 Kubernetes 发行版配合，例如 AWS 上的 [kOps](https://kops.sigs.k8s.io/operations/karpenter/)。如果你希望在已有的 EKS 集群上从 Kubernetes Cluster Autoscaler 迁移到 Karpenter 做自动节点供应，可以参考[这份指南](https://karpenter.sh/docs/getting-started/migrating-from-cas/)获取详细步骤。

## 下一步

Karpenter 已经远远超出了「一个自动扩缩工具」的范畴，展现出它在云原生生态中的多面性与更深层的集成。它不仅能扩缩工作节点，还能驱动成本效率、无缝管理生成式 AI 等多样工作负载、精准地推动数据面升级，等等。

展望未来，Karpenter 的可能性是无穷的，尤其是当组织开始探索突破性的用例时。Karpenter 与其他 CNCF 项目组合后能达到的高度，我们才刚开始触及表面。它对下一代基础设施的贡献潜力巨大，我们非常期待看到用户提出的那些富有创造力且强大的用例——让他们的云上运维更高效、更可扩展、更智能。

想要参与塑造 Karpenter 的未来，可以在[这里](https://github.com/aws/karpenter-provider-aws)投票和评论，告诉我们该做哪些特性。

如果你参加 KubeCon NA 2024，可以在 AWS 展台 F1 与我们见面，或参加我们的 Karpenter 动手工作坊 [Tutorial: Kubernetes Smart Scaling: Getting Started with Karpenter](https://sched.co/1i7n3) 了解更多。

### 作者

**Rajdeep Saha，Principal Solutions Architect，AWS**

Raj 是 AWS 容器与无服务器方向的 Principal Specialist SA。他架构过服务数百万用户的高关注度 AWS 应用，是 Kubernetes、Serverless、DevOps 与系统设计方面的认证讲师，发表过博客，并在 AWS re:Invent、KubeCon、AWS Summit 等重要活动上做过广受好评的演讲。

**Praseeda Sathaye，Principal SA，Containers & OSS**

Praseeda Sathaye 是 Amazon Web Services 应用现代化与容器方向的 Principal Specialist，常驻加州湾区。她长期帮助客户加速云原生采用之旅：用微服务策略、容器化、平台工程、GitOps、Kubernetes 与 service mesh 来现代化其平台基础设施和内部架构。Praseeda 积极倡导在 Amazon Elastic Kubernetes Service (EKS) 上利用生成式 AI（GenAI）释放前沿技术的全部潜力，支撑 AI 驱动的应用开发。

---

## 总结

- **控制面换了**：从「预先定义节点组、按组扩缩」变成「从 Pod 需求反推实例规格」，这是 Karpenter 相对 Cluster Autoscaler 最本质的差异，也是它能跨实例族与可用区自由选型的前提。
- **两种 CRD 各司其职**：`NodePool` 是可移植的供应策略（含 `limits` 上限），`NodeClass` 承载云厂商细节；换云厂商时通常只重写 NodeClass，NodePool 基本不动。
- **consolidation 是省钱主力，但要防 churn**：`WhenEmptyOrUnderutilized` 配合 `consolidateAfter`（示例 `1h`）能同时实现装箱与降规格，而 `consolidateAfter` 的长度就是在「省钱」和「少折腾 Pod」之间调参。
- **AMI 别名决定升级节奏**：`@latest` 适合预生产（自动跟新、滚动升级），`family@vX.Y.Z` 或 `id` 适合生产（可控、不漂移）；改 `amiSelectorTerms` 本身就是触发节点漂移升级的手段。
- **v1.0 的承诺是 API 稳定**：1.x 范围内不会做破坏性变更，这让 NodePool/NodeClass 的写法可以作为长期基础设施代码维护。
- **迁移不是重写**：官方提供了从 Cluster Autoscaler 迁移的指南，Karpenter 与 KEDA、Argo Workflows 等项目的组合也不需要改动应用侧。
