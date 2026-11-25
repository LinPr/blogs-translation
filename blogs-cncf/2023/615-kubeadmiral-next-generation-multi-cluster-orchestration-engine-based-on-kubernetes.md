# KubeAdmiral：基于 Kubernetes 的下一代多集群编排引擎

> 原文标题：KubeAdmiral: next-generation multi-cluster orchestration engine based on Kubernetes
> 原文链接：https://www.cncf.io/blog/2023/11/24/kubeadmiral-next-generation-multi-cluster-orchestration-engine-based-on-kubernetes/
> 发布日期：2023-11-24
> 原文作者：Gary Liu

---

## 核心要点

- 单集群 5000 节点的社区版上限，加上多云的资源池化需求，让 KubeFed v2 的联邦模型在生产规模下失效：静态权重、重调度会打断服务、只支持无状态副本类负载、且必须改用非原生 API。
- KubeAdmiral 支持原生 Kubernetes 资源：`federate-controller` 把原生 Deployment 转成内部对象，用户无需学习新的 `Federated*` API，迁移成本大幅降低。
- 调度器拆成 Filter / Score / Select / Replica 四个阶段，每阶段由可插拔插件实现，外部插件通过 HTTP 接入，改调度逻辑不必改控制面代码。
- 基于实时资源可用性的动态权重调度，让字节跳动所有成员集群的部署率稳定在 95-98% 以上，无需人工干预。
- 副本重调度只分配「增量」而非「总量」，缩容时不会把副本从一个集群整体搬走，从而在伸缩过程中保住可用性。
- 生产数据：KubeAdmiral 目前管理超过 10 万个微服务、1000 万个以上 Pod，分布在数十个联邦集群上，每天支撑 3 万次以上的升级与扩缩容操作。

## 导读

这篇文章回答一个具体问题：Kubernetes 单集群撑不住、又上了多云之后，多集群调度该怎么设计？作者来自字节跳动，先把 KubeFed v2 在生产中暴露的四个痛点逐条摊开（静态权重、重调度丢服务、语义单一、API 不兼容），再给出 KubeAdmiral 的六个对应设计。文中有三个可直接复用的算法细节：调度四阶段插件模型、不可调度 Pod 的自动迁移、以及「只搬增量」的副本重调度。读完后你能判断自己的场景该继续用 KubeFed、CloneSet 类方案，还是需要 KubeAdmiral 这种带状态聚合的联邦控制面。

---

项目地址：[https://github.com/kubewharf/kubeadmiral](https://github.com/kubewharf/kubeadmiral)

自 2014 年发布以来，Kubernetes 已成为云原生编排与调度系统的事实标准，为全球基础设施开发者带来了巨大的价值。随着越来越多的企业拥抱云原生技术并把工作负载迁移到 Kubernetes，其集群规模迅速增长。社区版 Kubernetes 单集群上限为 5000 节点，已经跟不上大型企业应用的规模需求。此外，许多公司正在采用多云架构，以实现降本、提升资源与运维效率、地理级容灾以及环境隔离。因此，对多集群编排与调度工具的需求正在上升。

## 字节跳动的 Kubernetes 简史

### 专属集群

在字节跳动拥抱云原生的早期，出于隔离考虑，每条业务线都运行在各自独立的专属集群里。但这导致资源弹性与效率低下，具体表现在几个方面：

- 每条业务线都必须维护独立的资源缓冲，用于扩缩容与升级。
- 应用与特定集群紧耦合，随着应用规模变化，需要人工迁移资源来平衡利用率。
- SRE 团队必须同时深入理解业务与集群，才能高效地管理资源。

最终的结果是资源管理低效、整体部署率不理想。

### KubeFed v2

为了解决这些挑战，字节跳动的技术基础设施团队在 2019 年开始基于 KubeFed v2 探索集群联邦。目标是跨业务线池化资源、减少不必要的缓冲、并提升资源管理效率。KubeFed v2 引入了 host 集群与 member 集群的概念。用户在 host 集群里创建联邦工作负载（例如 `FederatedDeployment`），KubeFed 根据这些联邦工作负载在 member 集群中调度与分发工作负载。每个联邦工作负载包含三个主要字段：`Template`（指定要分发到 member 集群的工作负载）、`Placement`（指定目标 member 集群）、`Overrides`（指明模板在某些集群中应如何变化）。例如，下面的 `FederatedDeployments` 指示 KubeFed 在 `cluster1` 与 `cluster2` 中分别创建副本数为 2 和 3 的 `Deployment`：

```yaml
apiVersion: types.kubefed.k8s.io/v1beta1
kind: FederatedDeployment
metadata:
  name: test-deployment
spec:
  template:
    metadata:
      labels:
        app: nginx
    spec:
      replicas: 5
      # more Deployment fields...
  placement:
    clusters:
    - name: cluster1
    - name: cluster2
  overrides:
  - clusterName: cluster1
    clusterOverrides:
    - path: /spec/replicas
      value: 2
  - clusterName: cluster2
    clusterOverrides:
    - path: /spec/replicas
      value: 3
```

对于 `Deployment` 与 `ReplicaSet`，KubeFed 支持基于 `ReplicaSchedulingPreference`（RSP）把期望副本数拆分到多个集群。用户可以为每个集群配置权重、最小副本数与最大副本数，RSP 控制器会计算出一个合法的副本分布，并更新 `FederatedDeployment` 或 `FederatedReplicaSet` 的 `Placement` 与 `Overrides` 字段。

RSP 调度（图片来源：https://www.kubernetes.org.cn/5702.html）

KubeFed 奠定了字节跳动 Kubernetes 集群联邦的基础。但我们很快发现 KubeFed 无法满足生产要求。主要痛点有：

1. **跨集群资源利用率不均衡**——KubeFed 的 RSP 只支持静态集群权重，无法动态适应集群资源的波动。
2. **重调度造成服务中断**——重调度过程中，副本可能在集群之间被突然迁移，破坏服务可用性。
3. **调度语义受限**——KubeFed 通过 RSP 支持无状态、基于副本的资源，但不支持有状态工作负载、job 等更多样的资源。而且扩展现有调度语义很困难。
4. **接入成本高**——KubeFed 要求创建联邦对象，与原生 Kubernetes API 不兼容。用户与下游平台需要彻底改造自己的使用方式。

### KubeAdmiral

随着字节跳动云原生基础设施的演进，我们对效率、可扩展性、性能与成本提出了更高标准。与此同时，集群的规模与数量随业务一起迅猛增长。此外，无状态微服务之外的工作负载——包括有状态服务、存储、离线与机器学习任务——也开始拥抱云原生技术。在这种背景下，KubeFed 的局限越来越难以应付。因此，2021 年底，我们在 KubeFed v2 的基础上开始研发下一代集群联邦系统。我们把它命名为 KubeAdmiral，寄托的期望是：它管理多个集群，能像一位经验丰富的海军上将指挥舰队那样得心应手。

字节跳动 Kubernetes 演进时间线

KubeAdmiral 为各类主流业务场景提供了更强的多集群编排与调度能力。今天在字节跳动，KubeAdmiral 管理着超过 10 万个微服务、1000 万个以上 Pod，运行在数十个联邦 Kubernetes 集群上。它每天支撑 3 万次以上的升级与扩缩容操作，并在无需人工干预的情况下维持 95-98% 的稳定部署率。

## KubeAdmiral 特性一览

KubeAdmiral 不仅支持原生 Kubernetes 资源与第三方自定义资源，还提供了丰富且可扩展的调度框架。此外，凭借多年生产实践经验，它在调度与分发的诸多细节上做了打磨。

{{< figure src="/images/posts/cncf/615-kubeadmiral-next-generation-multi-cluster-orchestration-engine-based-on-kubernetes/01-architecture.svg"
    caption="KubeAdmiral 的控制面闭环：federate-controller 把原生资源转成内部对象，调度器算出放置与副本数，分发到 member 集群执行，status-aggregator 再把分散的状态聚合回原生资源的 status。" >}}

### 1. 丰富的多集群调度能力

调度器是 KubeAdmiral 的核心组件，负责计算工作负载在 member 集群中的期望位置。在调度基于副本的工作负载时，它还会计算每个集群应得的副本数。作为 KubeAdmiral 的「大脑」，它的决策直接影响容错、资源效率与稳定性等关键方面。

KubeFed 为基于副本的工作负载提供了 RSP 调度器，但其可定制性与可扩展性非常有限，修改其行为需要改代码。此外，它不支持有状态服务、job 类资源等需要不同调度语义的对象。

KubeAdmiral 引入了更完备的调度语义。它支持更灵活、更细粒度的集群选择机制——通过标签、污点等筛选集群，并基于资源利用率、亲和性等为集群打分。它不止于副本类工作负载，还支持调度有状态工作负载与 job 类资源。此外，它还带来了一些便利特性，例如自动依赖调度（`ConfigMap` 等依赖可以自动跟随其 `Deployment` 到相应的 member 集群）。调度行为可以通过 `PropagationPolicy` 对象配置，如下所示：

```yaml
apiVersion: core.kubeadmiral.io/v1alpha1
kind: PropagationPolicy
metadata:
  name: mypolicy
  namespace: default
spec:
  # Many different ways to select clusters.
  placement:
  # Manually specify desired clusters and replica weights, if required.
  - cluster: cluster-01
    preferences:
      weight: 4
  - cluster: cluster-02
    preferences:
      weight: 3
  - cluster: cluster-03
    preferences:
      weight: 4
  # Filter clusters based on label selectors.
  clusterSelector:
    IPv6: "true"
  # Filter clusters based on affinity.
  clusterAffinity:
  - matchExpressions:
    - key: region
      operator: In
      values:
      - us-east
  # Filter clusters based on taints and tolerations.
  tolerations:
  - key: "key1"
    operator: "Equal"
    value: "value1"
    effect: "NoSchedule"
  # Mode of scheduling - divide or duplicate.
  schedulingMode: Divide
  reschedulePolicy:
    # Only schedule on creation and do not reschedule afterwards.
    # Suitable for stateful workloads.
    disableRescheduling: false
    # When rescheduling should be triggered.
    # More triggers: reschedule more frequently - favor agility.
    # Fewer triggers: reschedule less frequently - favor stability.
    rescheduleWhen:
      policyContentChanged: true
      clusterLabelsChanged: false
    # Whether to rebalance replicas on reschedule.
    # Enabling rebalance results in optimal placement, but at the potential cost
    # of disrupting existing replicas.
    replicaRescheduling:
      avoidDisruption: true
  # Limit propagation to a single cluster.
  # Suitable for job-like workloads.
  maxClusters: 1
```

KubeAdmiral 支持基于 `OverridePolicy` 生成 `Overrides`，不必手写：

```yaml
apiVersion: core.kubeadmiral.io/v1alpha1
kind: OverridePolicy
metadata:
  name: example
  namespace: default
spec:
  # Flexible ways to select target clusters.
  overrideRules:
  - targetClusters:
      # Select clusters by name.
      clusters:
      - on-prem-1
      - edge-1
      # Select clusters by label.
      clusterSelector:
        region: us-east
        az: az1
      # Select clusters by affinity.
      clusterAffinity:
      - matchExpressions:
        - key: region
          operator: In
          values:
          - us-east
      # Change the container image in the target clusters using jsonpatch.
      overriders:
        jsonpatch:
        - path: "/spec/template/spec/containers/0/image"
          operator: replace
          value: "nginx:test"
```

### 2. 调度器扩展

借鉴 kube-scheduler 的设计，KubeAdmiral 提供了灵活的调度框架。它把调度过程拆成四个清晰的阶段：Filter、Score、Select、Replica，从而简化整个流程。每个阶段由独立插件处理，形成逻辑上的分离，促进模块化。例如，在上面那个 `PropagationPolicy` 示例里，大部分行为都是通过内置调度插件实现的。这种做法的妙处在于：插件可以随时增删，而不影响其余插件。这大大简化了调度器逻辑，降低了整体复杂度。虽然 KubeAdmiral 的内置插件已经覆盖了常见场景，用户仍可针对特殊的细分场景编写自定义调度插件来增强功能。这让用户可以无缝对接内部或已有的系统。KubeAdmiral 调度器通过 HTTP 协议与外部插件交互，用户因此能以极小的代价扩展调度逻辑，而无需修改 KubeAdmiral 控制面。插件只需要输出期望的位置，绑定与生效由 KubeAdmiral 负责。

{{< figure src="/images/posts/cncf/615-kubeadmiral-next-generation-multi-cluster-orchestration-engine-based-on-kubernetes/02-scheduler-stages.svg"
    caption="调度四阶段：Filter 先排除不满足污点/亲和性的集群，Score 为剩下的集群打分，Select 定下放置位置，Replica 把副本数按权重拆给各集群。每个阶段都是可插拔插件。" >}}

### 3. 不可调度工作负载的自动迁移

对于副本调度，KubeAdmiral 会计算每个 member 集群应收到的副本数，并在把资源分发到 member 集群之前覆盖模板中的 replicas 字段。资源分发到 member 集群后，各集群的 `kube-scheduler` 再把相应的 Pod 分配到可用节点上。至此，完整的调度链才算闭合。

偶尔会出现 `kube-scheduler` 找不到合适节点的情况，原因包括节点故障、资源不足、节点亲和性要求未被满足等。如果不处理，这些不可调度的 Pod 会一直处于 pending。KubeAdmiral 的做法是把不可调度的 Pod 自动迁移到其他集群，从而整体上获得更好的资源利用率。

举个例子，假设有三个集群 A、B、C，权重相同，共 6 个副本。经过 KubeAdmiral 的初次调度，每个集群分到 2 个副本。如果一段时间后 C 集群的 2 个副本没能被 `kube-scheduler` 调度成功，KubeAdmiral 会把它们自动挪到 A 和 B，确保全部集群合计仍有 6 个副本可用。

| 项 | A | B | C |
| --- | --- | --- | --- |
| 权重 | 1 | 1 | 1 |
| 初始副本分布 | 2 | 2 | 2 |
| 不可调度副本数 | 0 | 0 | 2 |
| 再平衡后的副本分布 | 3 | 3 | 0 |

### 4. 基于实时资源可用性的动态副本分配

在多集群环境下，随着机器上下线，各集群的资源利用率会波动。只依赖 KubeFed RSP 提供的静态权重副本调度，很容易导致利用率偏斜。部署率高（译注：此处指资源已分配比例高）的集群在升级时容易出现 Pod pending，而部署率低的集群则有闲置资源被浪费。

作为解决方案，KubeAdmiral 引入了基于实时集群资源利用率的动态权重调度。它通过采集每个集群的总资源与已分配资源来算出可用资源量，并以此作为副本调度的权重。最终在所有 member 集群之间实现动态负载均衡。在实践中，借助这一方法，我们能在所有 member 集群中维持 95-98% 以上的稳定部署率。

### 5. 更精细的副本重调度

KubeFed 的副本重调度算法在扩缩容操作中通常给出不够理想的分布。举个例子，假设当前 30 个副本分布在 3 个等权重的 member 集群 A、B、C 上。如果工作负载缩容到 9 个副本，KubeFed 会有两种可能行为，取决于用户是否启用 `rebalance`：

- 若 `rebalance = false`，KubeFed 保留现有副本，无视集群权重。
- 若 `rebalance = true`，KubeFed 无视当前分布，按权重重新平衡副本。

如上所见，KubeFed 无法在不牺牲服务可用性的前提下，给出同时满足容错与负载均衡要求的分布。为解决这一点，KubeAdmiral 设计了一套更精细的副本重调度算法，既保证服务可用性，又让分布尽可能接近最优。算法的要点是：分配副本的**增量**，而不是副本的**总量**。

仍然用上面从 30 个副本缩容到 9 个副本的场景，精细化算法大致如下：

1. 当前分布 = [15, 15, 0]；当前副本总数：30
2. 期望分布 = [3, 3, 3]；期望副本总数：9
3. 距离 = 期望 − 当前 = [-12, -12, 3]；距离总和：-21
4. 对于缩容，去掉所有正向距离项；距离 = [-12, -12, 0]
5. 以距离向量 [-12, -12, 0] 作为权重来分配距离总和 -21；调整量 = [-10, -11, 0]
6. 最终分布 = 当前 + 调整量 = [15, 15, 0] + [-10, -11, 0] = [5, 4, 0]

| 项 | A | B | C |
| --- | --- | --- | --- |
| 权重 | 10 | 10 | 10 |
| 缩容前副本数 | 15 | 15 | 0 |
| 变化量 | -10 | -11 | 0 |
| 缩容后副本数 | 5 | 4 | 0 |

> 💡 **译注**：第 4 步「去掉正向距离项」是这套算法的关键。C 集群当前是 0 个副本、期望 3 个，距离为正 +3；如果按权重直接分配总量，缩容时反而可能往 C 上加副本，等于一边缩容一边扩容。只搬「减量」就避免了这种无意义搬迁，也避免了把 A 或 B 的副本整体清空后再重建——这正是 KubeFed 在 `rebalance = true` 时会掉进的服务中断陷阱。

### 6. 支持原生 Kubernetes 资源 API

与需要用户使用不兼容的「联邦」API 的 KubeFed 不同，KubeAdmiral 面向单集群 Kubernetes 用户的使用习惯，提供对原生 Kubernetes API 的支持。用户创建原生资源（例如 `Deployment`）后，KubeAdmiral 的 `federate-controller` 会自动把它转换成内部对象，供下游的 KubeAdmiral 控制器使用。这让用户能以较低的接入成本，从单集群架构快速过渡到多集群架构。

然而，KubeAdmiral 不止于此。在单集群中，Kubernetes 控制器会更新资源状态以反映当前状况。例如，`Deployment` 的 status 反映其 rollout 进度与当前副本数。用户或上层系统常常依赖这类状态。在多集群环境中，状态被填充在分发到各 member 集群的独立 `Deployment` 上。用户必须逐个检查各集群中资源的状态，视角被割裂，运维效率下降。

为解决这个问题并无缝支持原生资源，KubeAdmiral 引入了状态聚合。KubeAdmiral 的 `status-aggregator` 会从 member 集群收集并聚合各个资源的状态，再写回原生资源。这让用户一眼就能看到全局资源状态。

## 结语

KubeAdmiral 已在字节跳动内部孵化了一段时间，并成为字节跳动内部 PaaS 平台 TCE 的组成部分。经过大规模应用的实战检验，它积累了许多有价值的实践经验。为了回馈社区，KubeAdmiral 已在 GitHub 上正式开源。

展望未来，我们计划继续推进 KubeAdmiral，特别是在以下几个方面：

- 持续提升有状态与 job 类工作负载的编排调度能力，发展自动迁移、基于成本的调度等高级能力，拥抱多云批处理计算的新时代。
- 改善用户体验、进一步降低用户的认知负担，力求开箱即用。
- 提升可观测性，优化日志与指标，增强调度器的可解释性。
- 探索单集群一键迁移等特性，进一步简化接入体验。

多集群编排与调度不是一个简单的题目。希望我们的经验与方案对社区有用。我们期待更多朋友加入 KubeAdmiral 社区，也欢迎大家试用 KubeAdmiral 并提出建议！

---

## 总结

- **KubeFed 的四个坑，就是 KubeAdmiral 的设计清单**：静态权重 → 动态权重、重调度丢服务 → 只搬增量、语义单一 → 四阶段插件化、API 不兼容 → 原生 API 加 `federate-controller` 转换。
- **调度四阶段（Filter / Score / Select / Replica）是理解全局的钥匙**：前三个阶段决定「放哪些集群、各放多少比例」，Replica 阶段才把比例落成具体副本数；四个阶段都是插件，外部插件以 HTTP 接入。
- **两层调度器要分清**：KubeAdmiral 只决定「副本分到哪个集群」，Pod 落到哪个节点仍由各 member 集群的 `kube-scheduler` 决定。所谓「自动迁移不可调度 Pod」，本质是把上层的副本分配结果再平衡一次。
- **重调度的取舍是可配置的**：`rescheduleWhen` 决定多频繁地重算（敏捷 vs 稳定），`replicaRescheduling.avoidDisruption` 决定是否为了最优分布而牺牲现有副本，`disableRescheduling` 则适合有状态负载。
- **代价与前提**：状态聚合意味着 KubeAdmiral 要持续从所有 member 集群拉取状态，集群数量与资源规模越大，控制面的读取压力越明显；这套模型的前提是有稳定的集群注册与标签体系，否则选择器与亲和性规则会失效。
