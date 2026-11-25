# Gardener 项目进展

> 原文标题：Gardener Project Update
> 原文链接：https://kubernetes.io/blog/2019/12/02/gardener-project-update/
> 发布日期：2019-12-02
> 原文作者：Rafael Franzke (SAP), Vasu Chandrasekhara (SAP)

---

## 核心要点

- Gardener 用 kubeception 思路把「创建集群」变成「调谐一个 CRD」：seed 集群托管 shoot 集群的控制平面，SAP 已用它管理数以千计、跨各大 hyperscaler 与私有云的合规集群。
- 过去一年最实质的变化是把 provider 相关代码从核心源码树里全部迁出，核心只留通用逻辑，厂商只需维护自己的 extension controller。
- 扩展点覆盖 DNS、Blob 存储、基础设施、操作系统、网络插件、非必需扩展六类；每一步 reconcile 都被切成一个 CRD，并借 mutating/validating webhook 注入厂商特定配置。
- 新的 `core.gardener.cloud` API 组提供向前向后兼容的 `Shoot` 资源，旧 API 已弃用并将在几个月后移除。
- 下一步三件事：把 operator 推进 seed（gardenlet）、跨 seed 的控制平面迁移、以及自稳定的 Gardener Ring（三节点环形互托，容忍 `n/2+1` 以内的故障）。

## 导读

这篇文章回答的是：当一个公司要把「Kubernetes as a Service」做到上千个集群的规模时，架构会遇到什么瓶颈，Gardener 又是怎么一步步拆解的。作者先回顾 kubeception 的基本形状，再讲这一年最重要的两件事——把厂商特定代码彻底外置成 extension，以及把 API 收敛到 `core.gardener.cloud`，最后讲三个尚未完成的方向：gardenlet、控制平面迁移、Gardener Ring。读完之后你能看清一个多集群管理平面在「可扩展性」和「可恢复性」上各自要付的代价。

---

去年，我们在 [Kubernetes 社区会议](https://www.youtube.com/watch?v=DpFTcTnBxbM&feature=youtu.be&t=1642)上介绍过 [Gardener](https://gardener.cloud)，也在 [Kubernetes 博客](https://kubernetes.io/blog/2018/05/17/gardener/)上发过一篇文章。在 SAP，我们运行 Gardener 已经超过两年，成功管理着数以千计的[合规](https://k8s-testgrid.appspot.com/conformance-gardener)集群，版本各异，分布在所有主流 hyperscaler 上，也分布在众多通常随收购进入企业的各类基础设施和私有云中。

我们经常被问到：为什么少数几个能动态伸缩的集群不够用？我们最初进入 Kubernetes 的旅程也是类似的心态。但我们意识到，当把 Kubernetes 的架构和原则应用到生产场景时，内部和外部客户很快就需要合理的关注点分离与所有权划分，而这在多数情况下会导致使用多个集群。因此，一个可扩展、可托管的 Kubernetes as a Service 方案往往也是落地的前提。尤其是当一个较大的组织在不同 provider、不同区域上运行多个产品时，集群数量会迅速涨到数百甚至数千。

今天，我们想汇报过去一年在可扩展性与可定制性方面实现了什么，以及下一个里程碑打算做什么。

## 简要回顾：Gardener 是什么？

Gardener 的主要原则是为所有操作复用 Kubernetes 原语，这通常被称为 inception 或 kubeception。社区的反馈是：我们最初的[架构图](https://github.com/gardener/documentation/wiki/Architecture)看起来「让人窒息」，但稍微深入一点材料就会发现，我们做的一切都是「Kubernetes 的方式」。关于 API、控制循环等的学习成果都可以直接复用。

核心想法是：用所谓的 **seed** 集群来托管终端用户集群（按植物学命名，叫 **shoot**）的控制平面。

下图是这三个层次的关系：

{{< figure src="/images/posts/kubernetes/305-gardener-project-update/01-kubeception.svg"
    caption="kubeception 的三层：garden 集群只提供 Gardener API 与调度逻辑，seed 集群用 Kubernetes 自身承载 shoot 的控制平面，shoot 是最终交付给用户的业务集群。" >}}

Gardener 以同质化的方式提供原生 Kubernetes 集群即服务，与底层基础设施 provider 无关，使用上游提供的 `k8s.gcr.io/*` 镜像作为开放发行版（更新：`k8s.gcr.io` 已被弃用，改用 `registry.k8s.io`）。这个项目完全构建在 Kubernetes 扩展概念之上，因此它自己增加了一个 custom API server、一个 controller-manager 和一个 scheduler，用来创建并管理 Kubernetes 集群的生命周期。它用自定义资源扩展 Kubernetes API，其中最核心的是 Gardener 的集群规格（`Shoot` 资源），你可以用它以声明式的方式「订购」一个 Kubernetes 集群（用于 day-1，也用于调谐 day-2 的所有管理活动）。

借助 Kubernetes 作为基础基础设施，我们得以设计出组合式的[水平与垂直 Pod 自动伸缩器（HVPA）](https://github.com/gardener/hvpa-controller)；配置好自定义启发式规则后，它会自动对所有控制平面组件做纵向扩缩或横向扩缩。这让快速扩容成为可能，甚至能突破通常固定数量的 master 节点带来的容量上限。这一架构特性是与许多其他 Kubernetes 集群供给工具的主要差异之一。但在我们的生产环境中，Gardener 不只是通过 bin-packing 控制平面有效降低了总拥有成本，它还简化了「day-2 运维」的实现（比如集群升级或健壮性保障），本质上依然是靠复用 Kubernetes 所有成熟的特性和能力。

新引入的 Gardener 扩展概念让各 provider 只需维护自己的扩展，而不必再往核心源码树里开发。

## 可扩展性

由于过去几年的增长，Kubernetes 代码库里曾积累了大量 provider 特定代码，如今这些代码正被外置出核心源码树。Project Gardener 也经历了同样的事：随着时间推移，围绕云厂商、操作系统、网络插件等的各种特定实现越积越多。一般而言，这会显著增加可维护性、可测试性以及发新版本的工作量。我们的社区成员 [Packet](https://www.packet.com) 曾在树内为他们的基础设施[贡献 Gardener 支持](https://www.packet.com/kubernetes/)，并因此承受了上述种种负担。

于是，类似 Kubernetes 社区决定把 cloud-controller-manager 移出树外、把卷插件改为 CSI 等做法，Gardener 社区[提出](https://github.com/gardener/gardener/blob/master/docs/proposals/01-extensibility.md)并实现了同样的扩展概念。Gardener 核心源码树如今不再包含任何 provider 特定内容，厂商可以只专注于自己的基础设施细节，核心贡献者也能重新变得敏捷。

通常，创建一个集群需要一串相互依赖的步骤：从生成证书和准备基础设施开始，继续到供给控制平面与 worker 节点，最后以部署系统组件结束。这里我们要强调，所有这些步骤都是必需的（参见 [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way)），所有 Kubernetes 集群创建工具都在以某种方式（不同程度地自动化）实现同样的步骤。

Gardener 扩展概念的总体思路，是让[这个流程](https://github.com/gardener/gardener/blob/0.31.1/pkg/controllermanager/controller/shoot/shoot_control_reconcile.go#L69-L298)变得更通用，并为每一步切出一个自定义资源，作为理想的扩展点。

下图把这条流程里最关键的几个扩展点抽了出来：

{{< figure src="/images/posts/kubernetes/305-gardener-project-update/02-reconcile-flow.svg"
    caption="reconcile 流程中的扩展点：每个阶段都是一个 CRD，由对应的 extension controller 消费；Gardener 核心只负责按顺序推进状态机，不关心 provider 细节。" >}}

借助 Gardener 的 flow 框架，我们隐式地为所有基础设施、所有可能的集群状态都得到了一个可复现的状态机。

Gardener 的扩展方式为以下类别定义了充当理想扩展点的自定义资源：

- DNS provider（例如 Route53、CloudDNS……），
- Blob 存储 provider（例如 S3、GCS、ABS……），
- 基础设施 provider（例如 AWS、GCP、Azure……），
- 操作系统（例如 CoreOS Container Linux、Ubuntu、FlatCar Linux……），
- 网络插件（例如 Calico、Flannel、Cilium……），
- 非必需的扩展（例如 Let's Encrypt 证书服务）。

### 扩展点

除了利用自定义资源定义，我们还实际使用了 seed 集群中的 mutating / validating webhook。extension controller 本身运行在这些集群里，对它们所负责的 CRD 和工作负载资源（如 `Deployment`、`StatefulSet` 等）做出反应。与 [Cluster API](https://cluster-api.sigs.k8s.io) 的方式类似，这些 CRD 里也可以包含 provider 特定信息。

步骤 2 到 10（也就是上面流程图中段到后段）涉及基础设施特定的元数据，这些元数据指向基础设施特定的实现。例如 DNS 记录可能是 `aws-route53`、`google-clouddns`，隔离网络甚至可能是 `openstack-designate`，还有更多。接下来我们以步骤 4 和步骤 6 为例（基于 AWS 的实现）来考察这些通用概念。如果你感兴趣，可以在我们的[扩展文档](https://github.com/gardener/gardener/tree/master/docs/extensions)里读到完整记录的 API 契约。

### 示例：`Infrastructure` CRD

在 AWS 上，Kubernetes 集群在被使用之前需要一定的基础设施准备，包括创建 VPC、子网等。`Infrastructure` CRD 的用途就是触发这一准备工作：

```
apiVersion: extensions.gardener.cloud/v1alpha1
kind: Infrastructure
metadata:
  name: infrastructure
  namespace: shoot--foobar--aws
spec:
  type: aws
  region: eu-west-1
  secretRef:
    name: cloudprovider
    namespace: shoot--foobar—aws
  sshPublicKey: c3NoLXJzYSBBQUFBQ...
  providerConfig:
    apiVersion: aws.provider.extensions.gardener.cloud/v1alpha1
    kind: InfrastructureConfig
    networks:
      vpc:
        cidr: 10.250.0.0/16
      zones:
      - name: eu-west-1a
        internal: 10.250.112.0/22
        public: 10.250.96.0/22
        workers: 10.250.0.0/19
```

基于 `Shoot` 资源，Gardener 会在自己的 reconcile 流程中创建这个 `Infrastructure` 资源。AWS 特定的 `providerConfig` 属于终端用户 `Shoot` 资源里的配置，Gardener 并不解析它，只是把它传给 seed 集群里的 extension controller。

在当前的实现中，AWS 扩展会在 `eu-west-1a` 可用区创建一个新的 VPC 和三个子网。此外它还会创建一个 NAT 网关和互联网网关、弹性 IP、路由表、安全组、IAM 角色、实例配置文件以及一个 EC2 密钥对。

完成这些任务后，它会汇报状态以及一些 provider 特定的输出：

```
apiVersion: extensions.gardener.cloud/v1alpha1
kind: Infrastructure
metadata:
  name: infrastructure
  namespace: shoot--foobar--aws
spec: ...
status:
  lastOperation:
    type: Reconcile
    state: Succeeded
  providerStatus:
    apiVersion: aws.provider.extensions.gardener.cloud/v1alpha1
    kind: InfrastructureStatus
    ec2:
      keyName: shoot--foobar--aws-ssh-publickey
    iam:
      instanceProfiles:
      - name: shoot--foobar--aws-nodes
        purpose: nodes
      roles:
      - arn: "arn:aws:iam::<accountID>:role/shoot..."
        purpose: nodes
    vpc:
      id: vpc-0815
      securityGroups:
      - id: sg-0246
        purpose: nodes
      subnets:
      - id: subnet-1234
        purpose: nodes
        zone: eu-west-1b
      - id: subnet-5678
        purpose: public
        zone: eu-west-1b
```

`providerStatus` 里的信息可以在后续步骤中使用，例如用于配置 cloud-controller-manager，或用来装配 machine-controller-manager。

### 示例：部署集群控制平面

Gardener 的主要特性之一是它所管理的集群在不同基础设施上保持同质。因此，它仍然负责把与 provider 无关的控制平面组件（如 etcd、kube-apiserver）部署进 seed 集群。而 cloud-controller-manager 或 CSI controller 这类 provider 相关的控制平面组件，则由一个专门的 `ControlPlane` CRD 触发部署。不过本节我们要关注的是标准组件的定制。

让我们看 kube-apiserver 和 kube-controller-manager 两个 `Deployment`。我们为 Gardener 写的 AWS 扩展还没有使用 CSI，而是依赖树内的 EBS 卷插件。因此它需要启用 `PersistentVolumeLabel` 准入插件，并把 cloud provider 配置提供给 kube-apiserver。类似地，kube-controller-manager 也会被要求使用树内的卷插件。

包含 `kube-apiserver` 容器的 kube-apiserver `Deployment` 由 Gardener 这样部署：

```
containers:
- command:
  - /hyperkube
  - apiserver
  - --enable-admission-plugins=Priority,...,NamespaceLifecycle
  - --allow-privileged=true
  - --anonymous-auth=false
  ...
```

AWS 扩展通过一个 `MutatingWebhookConfiguration` 注入上述参数，并把 spec 改成这样：

```
containers:
- command:
  - /hyperkube
  - apiserver
  - --enable-admission-plugins=Priority,...,NamespaceLifecycle,PersistentVolumeLabel
  - --allow-privileged=true
  - --anonymous-auth=false
  ...
  - --cloud-provider=aws
  - --cloud-config=/etc/kubernetes/cloudprovider/cloudprovider.conf
  - --endpoint-reconciler-type=none
  ...
  volumeMounts:
  - mountPath: /etc/kubernetes/cloudprovider
    name: cloud-provider-config
volumes:
- configMap:
    defaultMode: 420
    name: cloud-provider-config
  name: cloud-provider-config
```

kube-controller-manager 的 `Deployment` 以类似方式处理。

seed 集群里的 webhook 可以用来修改任何与 Gardener 或其他扩展部署的 shoot 集群控制平面相关的东西。对于 shoot 集群内的资源，有类似的 webhook 概念，用于 extension controller 需要定制 Gardener 部署的系统组件的场景。

> 💡 **译注**：为什么用 webhook 注入而不是让 Gardener 直接渲染完整 spec？因为「哪些 flag 必需」是 provider 的知识，不是 Gardener 核心的知识。把注入点留成 mutating webhook 后，添加一个新 provider 不需要改 Gardener 的模板代码，扩展只需声明「我要在这类对象上加这些字段」；代价是排查问题时必须记得把 webhook 这段「不可见的改写」算进去。

### 注册 extension controller

Gardener API 用两个特殊的资源来注册和安装扩展。注册本身通过 `ControllerRegistration` 资源声明。最简单的做法是定义 Helm chart 以及渲染它所需的 values，不过任何其他部署机制也可以通过自定义代码支持。

Gardener 会判断某个 seed 集群是否需要某个 extension controller，并创建一个 `ControllerInstallation` 来触发部署。

到目前为止，每一个已注册的 extension controller 都会被部署到每一个 seed 集群，而一般来说并非必要。将来 Gardener 会变得更有选择性，只把特定 seed 集群上需要的扩展部署下去。

我们的动态注册方式允许在运行中的系统里增删扩展——不需要重新构建或重启任何组件。

### 现状

我们最近引入了新的 `core.gardener.cloud` API 组，其中包含完全向前向后兼容的 `Shoot` 资源，并且允许 provider 在不修改 Gardener 核心源码树的前提下使用 Gardener。

我们已经把所有控制器都改成使用这个新 API 组，并弃用了旧 API。最终，几个月后我们会移除旧 API，因此建议终端用户尽快开始迁移到新 API。

除此之外，我们已经让所有相关扩展都能参与 shoot 的健康状态，并实现了相应的契约。基本想法是 CRD 可以带有 `.status.conditions`，Gardener 会读取它们并与自己的标准健康检查合并进 `Shoot` 的 status 字段。

另外，我们还想实现一些易用的库函数，方便为 CRD 编写 defaulting 与 validation webhook，用来校验由终端用户控制的 `providerConfig` 字段。

最后，我们会把 [`gardener/gardener-extensions`](https://github.com/gardener/gardener-extensions) 仓库拆成多个独立仓库，只保留其中用于编写 extension controller 的通用库函数。

## 下一步

Kubernetes 已经把许多基础设施管理上的挑战外部化了。inception 设计通过把生命周期操作委托给一个独立的管理平面（seed 集群）解决了其中大部分问题。但如果 garden 集群或某个 seed 集群挂了呢？我们又该如何扩展到需要并行调谐的数万个受管集群之外？我们正在进一步投入，加固 Gardener 的可扩展性与灾难恢复能力。下面简要展开其中三个特性：

### Gardenlet

从 Gardener 项目一开始，我们就在实现 [operator 模式](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)：我们有一个自定义的 controller-manager，作用于自己的自定义资源。现在，当你思考 [Gardener 架构](https://github.com/gardener/documentation/wiki/Architecture)时，会发现它与 Kubernetes 架构有有趣的相似之处：shoot 集群可以类比为 pod，seed 集群可以看作 worker 节点。受此观察启发，我们引入了 **gardener-scheduler**。它的主要任务是为新订购的集群找到一个合适的 seed 集群来托管控制平面，就像 kube-scheduler 为新创建的 pod 找到合适的节点一样。为一个区域（或 provider）提供多个 seed 集群并分散负载，还能缩小潜在故障的爆炸半径。

不过，Kubernetes 与 Gardener 架构之间仍有一个显著差异：Kubernetes 在每个节点上都运行一个主「agent」，即 kubelet，主要负责管理该节点上的 pod 与容器。Gardener 用的是它的 controller-manager，负责所有 seed 集群上的所有 shoot 集群，并且从 garden 集群集中执行它的调谐循环。

虽然这在今天对数千个集群的规模工作良好，但我们的目标是遵循 Kubernetes 原则实现真正的可扩展性（突破单个 controller-manager 的容量）：我们正在把逻辑（或者说 Gardener operator）分发到 seed 集群中，并引入一个对应的组件，恰如其分地命名为 **gardenlet**。它将成为 Gardener 在每个 seed 集群上的主「agent」，只负责位于该 seed 集群中的 shoot 集群。

gardener-controller-manager 仍会保留它针对 Gardener API 其他资源的控制循环，但它将不再与 seed/shoot 集群通信。

下图对比了控制回路位置的变化：

{{< figure src="/images/posts/kubernetes/305-gardener-project-update/03-gardenlet.svg"
    caption="gardenlet 把控制回路从 garden 下推到每个 seed：controller-manager 只处理 Gardener API 资源，每个 seed 上的 gardenlet 只处理本 seed 内的 shoot，机制上等价于 kubelet。" >}}

反转控制流甚至可以让 seed/shoot 集群被放在防火墙之后，不再需要（通过 VPN 隧道）直连它们。

### Seed 集群之间的控制平面迁移

当一个 seed 集群故障时，用户的静态工作负载会继续运行。但集群的运维管理将不再可能，因为运行在故障 seed 中的 shoot 集群 API server 已经不可达。

我们已经实现了把受 seed 灾难影响而故障的控制平面迁移到另一个 seed，目前正在把这项独特能力完全自动化。事实上，这种做法不仅可行，我们已经在生产环境多次执行过故障切换流程。

自动化的故障切换能力将使我们能实现更全面的灾难恢复与可扩展性品质，例如自动供给与再平衡 seed 集群，或针对所有不可预见情况的自动迁移。再一次，想想这与 Kubernetes 在 pod 驱逐和节点排空上的相似之处。

### Gardener Ring

Gardener Ring 是我们提供和管理 Kubernetes 集群的新方法，它不依赖外部供给工具来完成初始集群的创建。通过以递归方式使用 Kubernetes，我们可以避免命令式工具集，从而大幅降低管理复杂度，同时用一个自稳定的环形系统创造新的品质。

Ring 的思路与 self-hosting、基于静态 pod 的部署在概念上不同。它的想法是创建一个由三个（或更多）shoot 集群组成的环，每个集群托管其后继者的控制平面。

一个集群的故障不会影响 Ring 的稳定性与可用性；而由于控制平面被外部化，故障集群可以被 Gardener 的自愈能力自动恢复。只要还有至少 `n/2+1` 个集群构成的法定人数，Ring 就会始终自我稳定。把这些集群跑在不同的云厂商上（或至少在不同区域/数据中心），可以降低失去法定人数的可能性。

Gardener 的分布式实例共享同一份数据的方式，是部署多个独立的 kube-apiserver 实例连接到同一个 etcd 集群。这些 kube-apiserver 组成一个无节点的 Kubernetes 集群，可以作为 Gardener 及其相关应用的「数据容器」。

我们在内部运行着由 Ring 保护的测试环境，它确实让我们免于人工干预。借助已经就位的自动化控制平面迁移，我们可以轻松地 bootstrap Ring，这既解决了「初始集群问题」，也提升了整体健壮性。

## 快速上手！

如果你有兴趣编写扩展，可能想看看下面这些资源：

- [GEP-1：可扩展性提案文档](https://github.com/gardener/gardener/blob/master/docs/proposals/01-extensibility.md)
- [GEP-4：新的 `core.gardener.cloud/v1alpha1` API](https://github.com/gardener/gardener/blob/master/docs/proposals/04-new-core-gardener-cloud-apis.md)
- [AWS 的示例 extension controller 实现](https://github.com/gardener/gardener-extensions/tree/master/controllers/provider-aws)
- [Gardener Extensions Golang 库](https://godoc.org/github.com/gardener/gardener-extensions/pkg)
- [扩展契约文档](https://github.com/gardener/gardener/tree/master/docs/extensions)
- [Gardener API 参考](https://gardener.cloud/api-reference/)

当然，对项目的任何其他贡献也非常欢迎！我们一直在寻找新的社区成员。

如果你想试用 Gardener，请看我们的[快速安装指南](https://gardener.cloud/installer/)。这个安装器会在几分钟内搭好一套完整、可直接用于测试与评估的 Gardener 环境。

## 欢迎贡献！

Gardener 项目以开源方式开发，托管在 GitHub 上：<https://github.com/gardener>

如果你看到 Gardener 项目的潜力，请通过 GitHub 加入我们。

我们每周五欧洲中部时间 10–11 点有[公开社区会议](https://docs.google.com/document/d/1314v8ziVNQPjdBrWp-Y4BYrTDlv7dq2cWDFIa9SMaP4)，在 Kubernetes workspace 里有公开的 [#gardener Slack](https://kubernetes.slack.com/messages/gardener) 频道。另外，我们正在筹划 [2020 年 Q1 的 Gardener Hackathon](https://docs.google.com/document/d/1EQ_kt70gwybiL7FY8F7Dx--GtiNwdv0oRDwqQqAIYMk/edit#heading=h.a43vkkp847f1)，期待在那里见到你！

---

## 总结

- **kubeception 的收益与代价是同一件事**：把控制平面放进 Pod 换来了统一的管理面与故障迁移能力，代价是 seed 成了新的故障域——这也正是 gardenlet、控制平面迁移、Ring 三个后续方向存在的理由。
- **扩展点的本质是「把 provider 知识搬出核心」**：六类 CRD + webhook 注入让核心源码树不含任何厂商代码，Packet 在树内维护的痛苦是这次重构的直接动因。
- **`core.gardener.cloud` 是迁移信号**：旧 API 已弃用并计划移除，用户应尽快切到新 API 组；`Shoot` 完全向前向后兼容。
- **gardenlet 是把 kubelet 模式复制到 seed 层**：控制流反转之后，单个 controller-manager 的容量不再是天花板，seed 也能藏在防火墙后。
- **Ring 的可用性来自法定人数而非某个组件**：只要存活集群不少于 `n/2+1`，环就自我稳定；因此把三个集群放到不同云/区域是必要设计，而不是可选项。
- **一句话**：Gardener 的演进路线是不断把「中心化的智能」下推到「靠近资源的 agent」，与 Kubernetes 自身从静态 pod 走向 kubelet 的路径同构。
