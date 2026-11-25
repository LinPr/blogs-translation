# Gardener —— Kubernetes 的「植物学家」

> 原文标题：Gardener - The Kubernetes Botanist
> 原文链接：https://kubernetes.io/blog/2018/05/17/gardener/
> 发布日期：2018-05-17

---

## 核心要点

- Gardener 把自己定位成 **Control-Plane-as-a-Service**：每个终端集群（shoot）的控制面组件——`kube-apiserver`、scheduler、controller-manager、etcd——都作为普通 Pod 跑在一个叫 seed 的 Kubernetes 集群里，shoot 本身只剩 worker 节点。因为控制面寄生在 seed 上，shoot 不必凑齐 quorum 数量的 master 节点，成本与浪费直接下降，客户也只拿得到 worker 的完全管理权限。
- Gardener 自身是一个 **aggregated API server + 一组 controller**，跑在第三个集群（garden）里，用 CRD `Shoot` 以声明式描述一整个集群的配置（`apiVersion: garden.sapcloud.io/v1beta1`）。
- 基础设施准备用 Terraform，但代码跑在 seed 里的 `Job`（Terraformer 组件）中，只把结果 `ConfigMap` 写回——因此 Gardener 只需要访问 seed 的 Kubernetes API，不要求公网暴露底层 IaaS API。
- 节点生命周期复用了 Kubernetes 自身的心智模型：`machine-controller-manager` 提供 `MachineDeployment`/`MachineClass`/`MachineSet`/`Machine` 四种资源，并附带一个安全控制器——VM 直接产生费用，必须防止失控扩缩。
- 控制面与 worker 分处不同云账号时，靠一条基于 SSH、后迁移到 OpenVPN 的 VPN 通道打通，迁移后网络带宽显著提升。
- 项目由 SAP 于 2017 年中启动，2018 年已支持 AWS、Azure、GCP、OpenStack，并计划把云端相关的「Botanist」拆成独立组件、最终捐给 CNCF。

## 导读

当一个人要运维几十上百个 Kubernetes 集群时，问题就不再是「怎么装一个集群」，而是「怎么让成千上万个集群活着且保持更新」。Gardener 给出的答案是反转控制面与工作负载的位置：把每个用户的控制面当成 Pod 塞进平台自己的 seed 集群里托管，用户那边只留下 worker。这篇文章用"种子（seed）/ 幼苗（shoot）/ 花园（garden）"的植物学隐喻，把三层集群的角色、控制器的分工、etcd 的备份方式、Terraform 为何要跑在 Job 里、以及节点为什么值得用 CRD 来建模，逐一讲了一遍。它同时也是一份早期 Cluster API 的实战参考——作者明确说 `Shoot` 与 `Machine` 的资源模型和社区方向高度重合。

---

今天，Kubernetes 已经是云端跑软件的自然选择。越来越多的开发者和企业在把应用容器化，其中许多人正在采用 Kubernetes 来自动化部署他们的云原生负载。

有许多开源工具能帮助创建和更新单个 Kubernetes 集群。然而，你需要的集群越多，把这些集群全部维持存活、可观测、可管理且保持最新就越困难。

这正是项目 [Gardener](https://github.com/gardener) 关注的事。它不是又一个 provisioning 工具，而是被设计成**以服务的形式管理 Kubernetes 集群**。它能在多种云厂商上提供[符合 Kubernetes 一致性要求](https://github.com/cncf/k8s-conformance)的集群，并具备大规模维护成百上千个集群的能力。在 SAP，我们不仅在自家平台上面对这种异构的多云与本地部署挑战，也在大大小小的客户那里遇到了同样的、落地 Kubernetes 与云原生的需求。

受 Kubernetes 的可能性与自托管能力启发，Gardener 的根基就是 Kubernetes 本身。自托管——也就是把 Kubernetes 组件跑在 Kubernetes 里——在社区里是个热门话题，而我们采用了一种特殊的模式，以满足「以最低总拥有成本运营大量集群」的需求。我们取一个初始的 Kubernetes 集群（称为 seed 集群），把终端用户集群的控制面组件（例如 API server、scheduler、controller-manager、etcd 等）作为普通的 Kubernetes Pod 播种（seed）进去。本质上，seed 集群的职责是在规模下交付健壮的 Control-Plane-as-a-Service。沿用我们的植物学术语，终端用户集群在准备发芽时被称为 shoot 集群。考虑到网络延迟与其他故障场景，我们建议每个云厂商的每个区域各有一个 seed 集群，用于承载众多 shoot 集群的控制面。

总体而言，这种复用 Kubernetes 原语的做法已经简化了控制面的部署、管理、扩缩容以及打补丁/升级。由于它构建在高可用的初始 seed 集群之上，我们可以让 shoot 集群的控制面绕开「需要凑够 quorum 数量的 master 节点」这一要求，从而减少浪费与成本。此外，实际的 shoot 集群只由 worker 节点组成，可以把这些节点的完全管理权限授予各自的属主，由此形成必要的关注点分离，以交付更高水平的 SLO。架构角色与运维归属的定义如下：

- Kubernetes as a Service 的提供方拥有、运营并管理 garden 与 seed 集群。它们代表所需的基础设施版图中的组成部分。
- shoot 集群的控制面运行在 seed 中，因而处在服务提供方独立的安全域内。
- shoot 集群的机器运行在客户自己的云账号与环境中、归客户所有，但仍由 Gardener 管理。
- 对于本地部署或私有云场景，把 seed 集群（以及 IaaS）的归属权与管理权下放也是可行的。

下图示意这三层集群的职责划分：

{{< figure src="/images/posts/kubernetes/212-gardener/01-landscape.svg"
    caption="Gardener 的三层结构：garden 集群只跑 Gardener 自身与 Shoot CRD，seed 集群承载每个 shoot 的控制面与基础设施 Job，shoot 只有 worker 节点且位于客户账号内。" >}}

Gardener 以 aggregated API server 的形式开发，并捆绑了一组 controller。它运行在另一个专用 Kubernetes 集群（称为 garden 集群）里，并通过自定义资源扩展 Kubernetes API。其中最核心的是 `Shoot` 资源，它允许以声明式的方式描述一个用户 Kubernetes 集群的全部配置。相应的 controller 会像 Kubernetes 原生 controller 一样监听这些资源，把世界的实际状态推向期望状态（从而产生 create、reconcile、update、upgrade 或 delete 操作）。

下面的示例清单展示了需要指定哪些内容：

```yaml
apiVersion: garden.sapcloud.io/v1beta1
kind: Shoot
metadata:
  name: dev-eu1
  namespace: team-a
spec:
  cloud:
    profile: aws
    region: us-east-1
    secretBindingRef:
      name: team-a-aws-account-credentials
    aws:
      machineImage:
        ami: ami-34237c4d
        name: CoreOS
      networks:
        vpc:
          cidr: 10.250.0.0/16
        ...
      workers:
      - name: cpu-pool
        machineType: m4.xlarge
        volumeType: gp2
        volumeSize: 20Gi
        autoScalerMin: 2
        autoScalerMax: 5
  dns:
    provider: aws-route53
    domain: dev-eu1.team-a.example.com
  kubernetes:
    version: 1.10.2
  backup:
    ...
  maintenance:
    ...
  addons:
    cluster-autoscaler:
      enabled: true
    ...
```

一旦发送到 garden 集群，Gardener 就会接手并 provision 出真正的 shoot。上面没有展示的是：每个操作都会补充 `Shoot` 的 `status` 字段，标明当前是否有操作正在执行、记录最近一次错误（如果有的话）以及相关组件的健康状态。用户可以用纯正的 Kubernetes 风格来配置和监控集群状态。我们的用户甚至自己写了自定义 controller 来监听并修改这些 `Shoot` 资源。

## 技术深入

Gardener 实现了一种 Kubernetes 的「inception」思路，因而它借助 Kubernetes 自身的能力来完成操作。它提供了一组 controller（见 `[A]`）监听 `Shoot` 资源，其中主 controller 负责 create、update、delete 这类标准操作。另一个名为 shoot care 的 controller 执行定期健康检查与垃圾回收，第三个 controller（shoot maintenance）的任务则覆盖诸如把 shoot 的机器镜像更新到最新可用版本之类的动作。

对每个 shoot，Gardener 都会在 seed 中创建一个专用 `Namespace` 并施加适当的安全策略，在其中预先创建后续所需的、以 `Secret` 形式管理的证书。

### etcd

一个 Kubernetes 集群的后端数据存储 etcd（见 `[B]`）以 `StatefulSet` 形式部署，带一个副本和 `PersistentVolume(Claim)`。遵循最佳实践，我们还会运行另一个 etcd 分片实例来存储 shoot 的 `Event`。无论如何，主 etcd Pod 都会配一个 sidecar：校验静态数据、定期打快照，然后高效地备份到对象存储。当 etcd 数据丢失或损坏时，该 sidecar 会从最近的可用快照恢复。我们计划开发增量/持续备份，以避免（在恢复场景下）恢复出的 etcd 状态与集群实际状态之间出现偏差 [1]。

### Kubernetes 控制面

如前所述，我们把其他 Kubernetes 控制面组件放进原生 `Deployment`，并以滚动更新策略运行它们。这样做的好处是：不仅能复用 Kubernetes 已有的部署与更新能力，还能复用它的监控与存活探针能力。控制面内部使用集群内通信，而 API Server 的 `Service` 通过负载均衡器对外暴露（见 `[C]`）。为了统一生成部署清单（主要取决于 Kubernetes 版本和云厂商），我们决定使用 [Helm](https://github.com/kubernetes/helm) chart，不过 Gardener 只利用 Tiller 的模板渲染能力，直接部署渲染出的清单，完全不运行 Tiller [2]。

### 基础设施准备

创建集群的首要前提之一，是在云厂商侧准备好基础设施，包括网络与安全组。在我们当前按厂商实现的 in-tree 版本（称为 Botanist）中，我们用 [Terraform](https://github.com/hashicorp/terraform) 完成这项任务。Terraform 为主要云厂商提供了不错的抽象，并具备并行、重试机制、依赖图、幂等性等能力。然而我们发现，Terraform 在错误处理方面比较棘手，它没有提供可用于提取错误根因的技术接口。目前，Gardener 会根据 shoot 的规约生成一份 Terraform 脚本，并存进 seed 集群对应 namespace 里的 `ConfigMap`。随后 [Terraformer 组件](https://github.com/gardener/terraformer)以 `Job` 形式运行（见 `[D]`），执行挂载进来的 Terraform 配置，并把产生的 state 写回另一个 `ConfigMap`。以这种方式使用 Job 原语，可以继承它的重试逻辑，从而在临时性的网络问题或资源受限面前获得容错能力。更重要的是，Gardener 只需访问 seed 集群的 Kubernetes API 就能把 Job 提交给底层 IaaS。这个设计对私有云场景至关重要——私有云里 IaaS API 通常不对外暴露。

### Machine controller manager

接下来需要的是用来调度集群实际负载的节点。然而 Kubernetes 并没有提供申请节点的原语，这迫使集群管理员使用外部机制。需要考虑的是完整的生命周期：从初始 provision 开始，到提供安全修复，再到执行健康检查和滚动更新。最初我们用实例化静态机器、或使用云厂商实例模板的方式创建 worker 节点，但结论是（这也来自我们此前运行云平台的生产经验）这种做法需要投入大量精力。在 KubeCon 2017 的讨论中我们意识到，管理集群节点最好的方式，当然还是再次应用 Kubernetes 的核心概念，让系统自管理它运行的节点/机器。为此我们开发了 [machine controller manager](https://github.com/gardener/machine-controller-manager)（见 `[E]`），它用 `MachineDeployment`、`MachineClass`、`MachineSet` 与 `Machine` 资源扩展 Kubernetes，使得（虚拟）机器可以像 `Deployment`、`ReplicaSet` 与 `Pod` 一样，在 Kubernetes 上下文里被声明式管理。我们复用了既有 Kubernetes controller 的代码，只需把创建、删除、列举机器的少数 IaaS/云厂商相关方法抽象成专门的 driver。把 Pod 与 Machine 放在一起比较时，一个微妙的差异就浮现出来：创建虚拟机会直接产生费用，而一旦发生意外，费用可能迅速攀升。为防止这种失控，machine controller manager 附带一个安全 controller：它会终止孤儿机器，并在超过特定阈值与超时后冻结 `MachineDeployment` 与 `MachineSet` 的滚动推进。此外，我们复用官方现有的 [cluster-autoscaler](https://github.com/kubernetes/autoscaler/tree/master/cluster-autoscaler)，其中已包含「该扩哪个节点池、该缩哪个节点池」的复杂逻辑。由于它的云厂商接口设计良好，我们让 autoscaler 在触发扩容或缩容时，直接修改对应 `MachineDeployment` 资源的副本数。

### 插件（Addons）

除了提供正确配置好的控制面，每个 Kubernetes 集群还需要一些系统组件才能工作。通常包括 kube-proxy、一个 overlay 网络、集群 DNS 和一个 ingress controller。除此之外，Gardener 还允许用户订购可选的 add-on（在 shoot 资源定义里配置），例如 Heapster、Kubernetes Dashboard 或 Cert-Manager。同样，Gardener 通过 Helm chart 渲染这些组件的清单（部分改编和挑选自[上游 chart 仓库](https://github.com/kubernetes/charts/tree/master/stable)）。不过，这些资源是在 shoot 集群里管理的，因此拥有完全管理权限的用户可以调整它们。于是 Gardener 依靠既有的看守机制 [kube-addon-manager](https://github.com/kubernetes/kubernetes/tree/master/cluster/addons/addon-manager)（见 `[F]`）来确保已部署的资源始终与计算出的期望配置一致。

> 💡 **译注**：为什么 Terraform 一定要塞进 `Job` 里跑，而不是由 Gardener 直接调用？关键在于「谁能看见 IaaS API」。私有云场景下，底层 IaaS 的 API 往往只在内网可达；如果由 garden 集群里的 Gardener 直接调 Terraform，就得为它打通到 IaaS 的公网或专线路径，等于把管理面暴露出去。改成 Job 之后，Terraform 进程在 seed 内部启动、使用的是 Pod 自身的网络位置，Gardener 与它的全部交互退化为「写 ConfigMap / 读 ConfigMap」。副作用是白赚了 Job 的重试语义：进程崩了 Job controller 会重建，连接抖动由 Job 的 backoff 兜住。

下图示意一个 `Shoot` 资源被各 controller 与组件消费的关系：

{{< figure src="/images/posts/kubernetes/212-gardener/02-components.svg"
    caption="Shoot CRD 作为唯一入口：控制器 [A] 负责生命周期，etcd [B]、控制面 [C]、Terraformer [D]、machine controller manager [E] 与 kube-addon-manager [F] 分别在 seed 与 shoot 两侧落实配置。" >}}

### 网络隔离（air gap）

shoot 集群的控制面运行在你的友好平台提供方管理并供给的 seed 里，而 worker 节点通常 provision 在用户自己的另一个云厂商（计费）账号中。这些 worker 节点一般被放进私有网络 [3]，seed 控制面里的 API Server 通过一个基于 ssh 的简易 [VPN](https://github.com/gardener/vpn) 方案与它们建立直接通信（见 `[G]`）。我们最近把基于 SSH 的实现迁移到了基于 [OpenVPN](https://github.com/OpenVPN/openvpn) 的实现，网络带宽显著提升。

### 监控与日志

监控、告警和日志对于监督集群、保持其健康、避免故障与其他问题至关重要。[Prometheus](https://github.com/prometheus/prometheus) 已成为 Kubernetes 领域使用最广的监控系统。因此我们在每个 seed 的 `garden` namespace 里部署一个中心 Prometheus 实例。它采集该 seed 所有 kubelet 的指标，包括 seed 集群中运行的所有 Pod 的指标。此外，在每一个控制面旁边，都会为 shoot 自身 provision 一个专属的租户 Prometheus 实例（见 `[H]`）。它既采集自身控制面的指标，也采集运行在 shoot worker 节点上的 Pod 的指标。前者通过拉取中心 Prometheus 的 federation 端点、并过滤出该 shoot 相关的控制面 Pod 来实现。除此之外，Gardener 还部署两个 [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics) 实例，一个负责控制面、一个负责工作负载，用于暴露集群级指标以丰富数据。[node exporter](https://github.com/prometheus/node_exporter) 提供更详细的节点统计。一个专属的租户 [Grafana](http://github.com/grafana/grafana) 仪表盘通过清晰的图表呈现分析与洞察。我们还为关键事件定义了告警规则，并使用 [AlertManager](https://github.com/prometheus/alertmanager) 在告警触发时向运维与支持团队发邮件。

[1] 这也是不支持 point-in-time recovery 的原因。到目前为止，Kubernetes 里还没有实现可靠的基础设施 reconcilation。因此，从旧备份恢复却不刷新所涉集群的实际工作负载与状态，通常帮助不大。

[2] 做出这个决定最相关的标准是：Tiller 需要一条 port-forward 连接来通信，而我们的自动化用例中这条连接太不稳定、太容易出错。不过我们期待 Helm v3 能用 `CustomResourceDefinition` 与 Tiller 交互。

[3] Gardener 既可以指示 Terraformer 创建并准备好这些网络，也可以被要求复用已存在的网络。

## 可用性与交互

尽管管理整个 Gardener 只需要熟悉的 `kubectl` 命令行工具，我们仍提供了一个统一的 [dashboard](https://github.com/gardener/dashboard) 以便舒适地交互。它让用户能轻松跟踪集群健康状态，也让运维人员能监控、调试和分析自己负责的集群。shoot 被分组进逻辑上的 project，管理一组集群的团队可以在其中协作，甚至通过集成的工单系统（例如 GitHub Issues）跟踪问题。此外，dashboard 帮助用户添加和管理他们的基础设施账号 secret，并在一处查看其所有 shoot 集群最相关的数据，而不受这些集群部署在哪家云厂商的影响。

更聚焦于开发者和运维人员日常职责的，是 Gardener 命令行客户端 [`gardenctl`](https://github.com/gardener/gardenctl)：它引入便捷的高层抽象，用简单命令压缩并复用来自/发往大量 seed 与 shoot 集群的信息与操作。

```
$ gardenctl ls shoots
projects:
- project: team-a
  shoots:
  - dev-eu1
  - prod-eu1

$ gardenctl target shoot prod-eu1
[prod-eu1]

$ gardenctl show prometheus
NAME           READY     STATUS    RESTARTS   AGE       IP              NODE
prometheus-0   3/3       Running   0          106d      10.241.241.42   ip-10-240-7-72.eu-central-1.compute.internal

URL: https://user:password@p.prod-eu1.team-a.seed.aws-eu1.example.com
```

## 展望与未来计划

Gardener 已经能够在 AWS、Azure、GCP、OpenStack 上管理 Kubernetes 集群 [4]。实际上，由于它只依赖 Kubernetes 原语，它也能很好地契合私有云或本地部署的要求。从 Gardener 的视角看，唯一的差异是底层基础设施的质量与可扩展性——Kubernetes 这门「通用语言」为我们的方案提供了很强的可移植性保证。

尽管如此，前方仍有挑战。我们正在探索在这个开源项目中加入「创建一个 federation 控制面并委派给多个 shoot 集群」这一选项的可能性。前面几节里我们没有解释如何 bootstrap garden 与 seed 集群本身。你确实可以使用任何生产就绪的集群 provisioning 工具，或云厂商的 Kubernetes as a Service 产品。我们基于 Terraform 构建了一个统一的工具 [Kubify](https://github.com/gardener/kubify)，并复用了许多前面提到的 Gardener 组件。我们设想的未来是：所需的 Kubernetes 基础设施可以整体由一个初始的 bootstrap Gardener 孵化出来，我们已经在讨论如何实现。

我们关注的另一个重要话题是灾难恢复。当某个 seed 集群故障时，用户的静态工作负载会继续运行。然而，集群将无法再被管理。我们正在考虑把受灾 shoot 的控制面迁移到另一个 seed。概念上这个方案是可行的，而且我们已经有实现它所需的组件，例如 etcd 的自动备份与恢复。这个项目的贡献者不仅受命为生产环境开发 Gardener，我们中的大多数人甚至以真正的 DevOps 模式在运行它。我们完全信任 Kubernetes 的概念，并致力于践行「吃自己的狗粮」。

为了让 Botanist（其中包含实现里与基础设施提供方相关的部分）能够更独立地演进，我们计划定义清晰的接口，并把 Botanist 拆分为独立组件。这与 Kubernetes 目前对 cloud-controller-manager 的做法类似。当前所有云厂商相关的部分都在 Gardener 核心仓库里，这对扩展或支持新的云厂商构成了一道软性障碍。

再看 shoot 实际是如何 provision 的，我们还需要在「拥有数千节点和 Pod（甚至更多）的超大集群」上积累更多经验。对于大集群，我们可能必须以横向扩展的方式部署 API server 等组件来分摊负载。幸运的是，基于 Prometheus 自定义指标的 horizontal pod autoscaling 会让这件事在我们的架构下相对容易。此外，在生产负载上运行我们集群的团队反馈说，Gardener 应当通过预先安排好的 Kubernetes [QoS](/docs/tasks/configure-pod-container/quality-service-pod/) 来提供支持。毋庸置疑，我们的志向是融入并为 [Kubernetes Autopilot](https://speakerdeck.com/thockin/a-few-things-to-know-about-resource-scheduling) 的愿景做出贡献。

[4] 原型已验证 CTyun 与 Aliyun。

## Gardener 是开源的

Gardener 项目以开源方式开发，托管在 GitHub 上：<https://github.com/gardener>

SAP 从 2017 年中开始做 Gardener，专注于构建一个易于演进和扩展的项目。因此，我们现在正在寻找更多合作伙伴与项目贡献者。如上所述，我们完全依赖 Kubernetes 的原语、插件和规范，并采纳其创新的云原生思路。我们期待与 Kubernetes 社区对齐并做出贡献。事实上，我们设想把整个项目捐给 CNCF。

目前，与社区协作的一个重要焦点是几个月前在 SIG Cluster Lifecycle 内成立的 [Cluster API 工作组](https://sigs.k8s.io/cluster-api)。它的首要目标是定义一个可移植的、用于表示 Kubernetes 集群的 API，其中包括控制面与底层基础设施的配置。我们已经有的 `Shoot` 与 `Machine` 资源，与社区正在推进的内容之间重合度高得惊人。因此我们加入了该工作组，积极参与其例会，努力把生产中的经验回馈回去。自私一点说，塑造一个健壮的 API 也符合我们自己的利益。

如果你看到了 Gardener 项目的潜力，请在 GitHub 上进一步了解它，并通过提问、参与讨论和贡献代码来帮助我们把 Gardener 做得更好。也欢迎试一试我们的[快速开始环境](https://github.com/gardener/landscape-setup-template)。

期待在那里见到你！

---

## 总结

- **架构的核心是一次位置反转**：控制面不在用户集群里，而是作为 Pod 跑在平台的 seed 集群；用户集群只剩 worker。由此省掉 shoot 侧凑 quorum 的 master 节点，也让平台方与用户方的权限边界天然清晰。
- **三个集群各司其职**：garden 放 Gardener 自身与 `Shoot` CRD，seed 承载控制面与基础设施 Job，shoot 承载业务负载。跨云账号的部分用 VPN 打通，而不是把两端放到同一网络。
- **`Shoot` 是唯一交互面**：用户写一份声明式清单，controller 负责收敛；`status` 字段回传进行中操作、错误与组件健康度——这让集群本身变成可被 GitOps 工具管理的 Kubernetes 对象。
- **地图之外的部分没有被假装解决**：文章自己承认的可复用边界包括——不支持 point-in-time recovery（因为缺少可靠的基础设施 reconciliation）、需要另用 Kubify 之类工具 bootstrap garden/seed、以及超大集群下控制面可能要横向扩展。
- **值得留意的工程细节**：Terraform 跑在 `Job` 里以规避 IaaS API 暴露并继承重试；Helm 只用渲染不用 Tiller（原因是 port-forward 在自动化里不稳定）；`machine-controller-manager` 专门加了安全控制器，因为 VM 失控会直接烧钱。
- 与 Cluster API 工作组的关系说明这不是一个孤立造轮子的项目——`Shoot`/`Machine` 与社区规范的重合，是它主动对齐生态的信号。
