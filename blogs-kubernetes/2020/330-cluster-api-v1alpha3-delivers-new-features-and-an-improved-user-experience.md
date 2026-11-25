# Cluster API v1alpha3：新特性与更好的用户体验

> 原文标题：Cluster API v1alpha3 Delivers New Features and an Improved User Experience
> 原文链接：https://kubernetes.io/blog/2020/04/21/cluster-api-v1alpha3-delivers-new-features-and-an-improved-user-experience/
> 发布日期：2020-04-21
> 原文作者：Daniel Lipovetsky (D2IQ)

---

## 核心要点

- Cluster API v1alpha3 面向生产与大规模场景带来四项关键能力：声明式控制面管理（KCP）、控制面节点跨故障域分布、不健康节点的自动替换、以及由基础设施管理的节点组（MachinePool）。
- KubeadmControlPlane（KCP）把控制面（含 etcd）变成可直接 `kubectl scale` 与 `kubectl patch` 的对象，结束了「扩容要手搓特殊 Machine、缩容要手动从 etcd 摘成员」的时代。
- KCP 默认管理 etcd，因此要求副本数为奇数；它能与任何提供固定控制面端点（负载均衡或虚拟 IP）的 v1alpha3 Infrastructure Provider 配合。
- 故障域分布遵循均衡策略：新节点落在现存节点最少的域，缩容时从节点最多的域移除；MachineDeployment 与 MachineSet 本身不做跨域分布，需要每个域各建一个。
- MachineHealthCheck 会在节点不健康时删除 Machine，再由 MachineSet 补建；`maxUnhealthy` 阈值与等待时长分别用来防止批量替换和容忍瞬时抖动，且不会删除控制面节点。
- `clusterctl` 被重新设计，`init` / `config cluster` / `move` / `upgrade` 四个子命令覆盖从初始化到「pivot」自管理的全流程，并且它同时是一个 Go 库，可作为集成点；MachinePool 仍是默认关闭的实验特性。

## 导读

v1alpha2 之后，Cluster API 社区在旧金山用两天时间定下了下一版的目标：补齐生产集群必需的能力、让用户体验更直观、让开发本身变得愉快。v1alpha3 就是这份答卷。它第一次让控制面成为声明式资源，第一次让「一个可用区挂了」不再是控制面的生死问题，也第一次让节点自愈成为内置行为而不是外挂脚本。与此同时，`clusterctl` 从一堆命令被重构成一条清晰的工作流：「部署工作负载集群」的手感被刻意做成和「部署一个应用」一样。这篇文章按能力逐项展开，每项都附带可直接套用的清单片段。

---

Cluster API 是一个 Kubernetes 项目，旨在把声明式的、Kubernetes 风格的 API 带到集群的创建、配置和管理中。它在 Kubernetes 核心之上提供可选的、增量的功能，用来管理一个 Kubernetes 集群的生命周期。

在 2019 年 10 月发布 v1alpha2 之后，Cluster API 社区的许多成员在加利福尼亚州旧金山会面，规划下一个版本。这个项目刚刚经历了一次重大转型，交付了一套新架构，承诺让用户更容易采纳这个项目，也让社区能更快地构建它。在那两天里，我们找到了共同的目标：实现管理生产集群所必需的特性，让用户体验更直观，并让开发工作成为一种乐趣。

Cluster API 的 v1alpha3 版本为任何在生产环境和大规模场景下运行 Kubernetes 的人带来了重要特性。亮点包括：

- [声明式控制面管理](#声明式控制面管理)
- [支持把控制面节点分布到多个故障域以降低风险](#把控制面节点分布到多个故障域以降低风险)
- [不健康节点的自动替换](#不健康节点的自动替换)
- [支持由基础设施管理的节点组](#由基础设施管理的节点组)

对于想理解这套 API，或者看重一个简单却强大的命令行界面的人，新版本带来了：

- [重新设计的 clusterctl，一个用于安装和管理 Cluster API 生命周期的命令行工具（同时也是一个 Go 库）](#clusterctl)
- [Cluster API Book 中详尽且及时更新的文档](#cluster-api-book)

最后，对于为了自己的基础设施或软件需求而扩展 Cluster API 的人：

- [全新的端到端（e2e）测试框架](#端到端测试框架)
- [关于把 Cluster API 集成进你的集群生命周期栈的文档](#provider-implementers-guide)

这一切都归功于众多贡献者的辛勤工作。

## 声明式控制面管理

*特别感谢 [Jason DeTiberus](https://github.com/detiber/)、[Naadir Jeewa](https://github.com/randomvariable) 和 [Chuck Ha](https://github.com/chuckha)*

基于 Kubeadm 的控制面（KCP）提供了一套声明式 API，用来部署和扩缩 Kubernetes 控制面，其中包括 etcd。这正是许多 Cluster API 用户一直在等待的特性！在此之前，要部署和扩容控制面，用户必须手工创建特殊构造的 Machine 资源；要缩容控制面，用户必须手动从 etcd 集群中移除成员。KCP 把部署、扩缩和升级都自动化了。

> **什么是 Kubernetes 控制面？**
> Kubernetes 控制面的核心是 kube-apiserver 和 etcd。这两者中任何一个不可用，任何 API 请求都无法被处理。这不仅影响核心 Kubernetes API，也影响用 CRD 实现的 API。其他组件，例如 kube-scheduler 和 kube-controller-manager，同样重要，但对可用性的影响程度不同。
>
> 控制面在早期之所以重要，是因为它负责调度工作负载。不过，一些工作负载在控制面中断期间仍可继续运行。今天，工作负载依赖 operator、服务网格和 API 网关，而这些都以控制面为平台。因此，控制面的可用性比以往任何时候都更重要。
>
> 管理控制面是集群运维中最复杂的部分之一。由于典型控制面包含 etcd，它是有状态的，操作必须按正确顺序执行。控制面副本可能失效、也确实会失效，而要维持控制面可用性，就意味着要能替换失效节点。
>
> 控制面可能遭遇完全中断（例如 etcd 永久失去法定人数 quorum），此时恢复（配合定期备份）有时是唯一可行的选择。
>
> 更多细节请阅读 Kubernetes 文档中的 [Kubernetes 组件](https://kubernetes.io/docs/concepts/overview/components/)。

下面是一个 3 副本控制面的示例，用的是 Cluster API Docker Infrastructure——这个 provider 由项目自己维护，用于测试和开发。为简洁起见，其他必需资源（例如 Cluster，以及按名称和命名空间被引用的 Infrastructure Template）没有展示。

```
apiVersion: controlplane.cluster.x-k8s.io/v1alpha3
kind: KubeadmControlPlane
metadata:
  name: example
spec:
  infrastructureTemplate:
    apiVersion: infrastructure.cluster.x-k8s.io/v1alpha3
    kind: DockerMachineTemplate
    name: example
    namespace: default
  kubeadmConfigSpec:
    clusterConfiguration:
  replicas: 3
  version: 1.16.3
```

用 kubectl 部署这个控制面：

```
kubectl apply -f example-docker-control-plane.yaml
```

用和你扩缩其他 Kubernetes 资源一样的方式扩缩控制面：

```
kubectl scale kubeadmcontrolplane example  --replicas=5
```

```
kubeadmcontrolplane.controlplane.cluster.x-k8s.io/example scaled
```

把控制面升级到 Kubernetes 的新补丁版本：

```
kubectl patch kubeadmcontrolplane example --type=json -p '[{"op": "replace", "path": "/spec/version", "value": "1.16.4"}]'
```

> **控制面副本数**
> 默认情况下，KCP 被配置为管理 etcd，并要求副本数为奇数。如果 KCP 被配置为不管理 etcd，推荐但仍不要求使用奇数。奇数副本数能保证 etcd 处于最优配置。想了解为什么你的 etcd 集群应当有奇数个成员，请参阅 [etcd FAQ](https://etcd.io/docs/v3.4.0/faq/#why-an-odd-number-of-cluster-members)。

由于它是 Cluster API 的核心组件，KCP 可以与任何兼容 v1alpha3、且提供固定控制面端点的 Infrastructure Provider 搭配使用——这个端点即负载均衡器或虚拟 IP，它使请求能够到达多个控制面副本。

> **什么是 Infrastructure Provider？**
> 一个计算资源（例如机器、网络等）的来源。社区维护着面向 AWS、Azure、Google Cloud 和 VMWare 的 provider。详情请见 Cluster API Book 中的 [provider 列表](https://cluster-api.sigs.k8s.io/reference/providers.html)。

> 💡 **译注**：KCP 把「控制面」从一组需要人工编排的机器，变成了一个带 `replicas` 字段的对象，但它并没有改变 etcd 的分布式本质。真正被解决的是「顺序」问题：扩容时要先生成证书、加入 etcd 集群、再把新成员加进负载均衡；缩容时要先把成员从 etcd 摘除、等 quorum 稳定、再销毁机器。这些顺序此前写在运维手册里靠人记，现在写进了 controller 的 reconcile 循环。而「固定控制面端点」这个前提之所以必要，是因为 kubeadm 在 join 时需要一个稳定的地址去发现集群——没有 LB/VIP，副本数一变化端点就会变。

## 把控制面节点分布到多个故障域以降低风险

*特别感谢 [Vince Prignano](https://github.com/vincepri/) 和 [Chuck Ha](https://github.com/chuckha)*

Cluster API 用户现在可以把节点部署到不同的故障域中，从而降低因某个域中断而导致集群故障的风险。这对控制面尤其重要：如果一个域中的节点失效，只要控制面对其他域中的节点仍然可用，集群就能继续运行。

{{< figure src="/images/posts/kubernetes/330-cluster-api-v1alpha3-delivers-new-features-and-an-improved-user-experience/01-failure-domains.svg"
    caption="KCP 在故障域之间均匀分布控制面副本：新增节点优先落到现存节点最少的可用域，被标记为 controlPlane: false 的域不参与调度。" >}}

> **什么是故障域？**
> 故障域是一种把「会因某种故障而同时不可用」的资源归为一组的方式。例如，在许多公有云中，「可用区」就是默认的故障域。一个可用区对应一个数据中心。因此，如果某个数据中心因停电或自然灾害而停摆，该可用区内的所有资源都会变得不可用。如果你在自己的硬件上运行 Kubernetes，你的故障域可能是一个机架、一台网络交换机或一个配电单元。

基于 Kubeadm 的 ControlPlane 会在故障域之间分布节点。为把某个域中断时同时失去多个节点的概率降到最低，它会尽量均匀分布：在现存节点最少的故障域中部署新节点，并从现存节点最多的故障域中移除已有节点。

MachineDeployment 和 MachineSet 不会在故障域之间分布节点。要把工作节点部署到多个故障域，需要为每个故障域各创建一个 MachineDeployment 或 MachineSet。

Failure Domain API 可作用于任何基础设施。这是因为每个 Infrastructure Provider 都以自己的方式映射故障域。这个 API 是可选的，所以如果你的基础设施没那么复杂、不需要故障域，就不必支持它。下面这个示例针对 Cluster API Docker Infrastructure Provider。注意其中两个域被标记为适合承载控制面节点，第三个则不是。基于 Kubeadm 的 ControlPlane 只会把节点部署到被标记为合适的域。

```
apiVersion: infrastructure.cluster.x-k8s.io/v1alpha3
kind: DockerCluster
metadata:
  name: example
spec:
  controlPlaneEndpoint:
    host: 172.17.0.4
    port: 6443
  failureDomains:
    domain-one:
      controlPlane: true
    domain-two:
      controlPlane: true
    domain-three:
      controlPlane: false
```

由 Cluster API 项目维护的 [AWS Infrastructure Provider](https://github.com/kubernetes-sigs/cluster-api-provider-aws)（CAPA）把故障域映射到 AWS 可用区。使用 CAPA，你可以把集群部署到多个可用区。首先为多个可用区定义子网。CAPA controller 会为每个可用区定义一个故障域。用 KubeadmControlPlane 部署控制面：它会把副本分布到各个故障域。最后，为每个故障域分别创建一个 MachineDeployment。

## 不健康节点的自动替换

*特别感谢 [Alberto García Lamela](https://github.com/enxebre) 和 [Joel Speed](http://github.com/joelspeed)*

节点变得不健康的原因有很多。kubelet 进程可能停止。容器运行时可能有 bug。内核可能有内存泄漏。磁盘可能被写满。CPU、磁盘或内存硬件可能故障。也可能发生停电。这类故障在较大的集群中尤其常见。

Kubernetes 在设计上就能容忍它们，也能帮助你的应用容忍它们。但无论如何，在集群耗尽资源、Pod 被驱逐或根本无法调度之前，能不健康的节点数量总是有限的。不健康的节点应当在第一时间被修复或替换。

Cluster API 现在包含一个 MachineHealthCheck 资源，以及一个监控节点健康状况的 controller。当它检测到不健康的节点时，会将其移除。（另一个 Cluster API controller 会检测到该节点已被移除，并补建一个新的。）你可以按需配置这个 controller。你可以配置移除节点前等待多久。你也可以为不健康节点的数量设置阈值。达到阈值后，就不再移除更多节点。等待时长可以用来容忍短暂的中断，阈值则用来防止同时替换过多节点。

{{< figure src="/images/posts/kubernetes/330-cluster-api-v1alpha3-delivers-new-features-and-an-improved-user-experience/02-mhc-loop.svg"
    caption="MachineHealthCheck 的自动替换回路：控制器删除不健康的 Machine，MachineSet 随即补建新节点；maxUnhealthy 阈值到达后停止删除，避免故障扩散成批量替换。" >}}

controller 只会移除由 Cluster API MachineSet 管理的节点。controller 不会移除控制面节点——无论这些节点由基于 Kubeadm 的 Control Plane 管理，还是像 v1alpha2 中那样由用户自己管理。更多内容请参见 [MachineHealthCheck 的限制与注意事项](https://cluster-api.sigs.k8s.io/tasks/healthcheck.html#limitations-and-caveats-of-a-machinehealthcheck)。

下面是一个 MachineHealthCheck 的示例。更多细节请见 Cluster API book 中的[配置 MachineHealthCheck](https://cluster-api.sigs.k8s.io/tasks/healthcheck.html)。

```
apiVersion: cluster.x-k8s.io/v1alpha3
kind: MachineHealthCheck
metadata:
  name: example-node-unhealthy-5m
spec:
  clusterName: example
  maxUnhealthy: 33%
  nodeStartupTimeout: 10m
  selector:
    matchLabels:
      nodepool: nodepool-0
  unhealthyConditions:
  - type: Ready
    status: Unknown
    timeout: 300s
  - type: Ready
    status: "False"
    timeout: 300s
```

## 由基础设施管理的节点组

*特别感谢 [Juan-Lee Pang](https://github.com/juan-lee) 和 [Cecile Robert-Michon](https://github.com/CecileRobertMichon)*

如果你运行大型集群，就需要创建和销毁成百上千个节点，有时还要在几分钟内完成。虽然公有云让处理大量节点成为可能，但每创建一个或删除一个节点都单独发一次 API 请求，扩展性可能很差。例如，API 请求可能不得不被延后发送，以保持在速率限制之内。

一些公有云提供把一组节点作为单一实体管理的 API。例如，AWS 有 AutoScaling Groups，Azure 有 Virtual Machine Scale Sets，GCP 有 Managed Instance Groups。在这个 Cluster API 版本中，Infrastructure Provider 可以为这些 API 增加支持，用户则可以通过 MachinePool 资源部署一组 Cluster API Machine。更多信息请参阅 Cluster API 仓库中的[提案](https://github.com/kubernetes-sigs/cluster-api/blob/bf51a2502f9007b531f6a9a2c1a4eae1586fb8ca/docs/proposals/20190919-machinepool-api.md)。

> **实验特性**
> MachinePool API 是一个实验特性，默认不启用。鼓励用户试用它，并反馈它在多大程度上满足了他们的需求。

## 重新构想的 Cluster API 用户体验

### clusterctl

*特别感谢 [Fabrizio Pandini](https://github.com/fabriziopandini)*

如果你是 Cluster API 的新用户，你的第一次体验很可能来自这个项目的命令行工具 clusterctl。随着这次新的 Cluster API 发布，它经过了重新设计，比以往更易用。这个工具就是部署你的第一个[工作负载集群](https://cluster-api.sigs.k8s.io/reference/glossary.html?highlight=pool#workload-cluster)所需要的全部——只需几步。

首先，用 `clusterctl init` [获取你所用 Infrastructure Provider 与 Bootstrap Provider 的配置](https://cluster-api.sigs.k8s.io/clusterctl/commands/init.html)，并部署构成 Cluster API 的所有组件。其次，用 `clusterctl config cluster` [创建工作负载集群的清单](https://cluster-api.sigs.k8s.io/clusterctl/commands/config-cluster.html)。这份清单只是一组 Kubernetes 对象。要创建工作负载集群，只需对清单执行 `kubectl apply`。如果这套流程看起来很眼熟，不必惊讶：用 Cluster API 部署工作负载集群，和用 Kubernetes 部署一个应用工作负载是一样的！

Clusterctl 也帮助处理「第二天」的运维操作。用 `clusterctl move` 把 Cluster、Machine 等 [Cluster API 自定义资源从一个管理集群迁移到另一个](https://cluster-api.sigs.k8s.io/clusterctl/commands/move.html)。这一步——也被称为 [pivot](https://cluster-api.sigs.k8s.io/reference/glossary.html#pivot)——是创建一个用 Cluster API 自我管理的工作负载集群所必需的。最后，当新的 Cluster API 版本可用时，用 `clusterctl upgrade` [升级所有已安装的组件](https://cluster-api.sigs.k8s.io/clusterctl/commands/upgrade.html)。

还有一点！Clusterctl 不只是一个命令行工具，它同时也是一个 Go 库！可以把这个库看作构建在 Cluster API 之上的项目的集成点。clusterctl 的所有命令行功能在库中都可使用，因此很容易集成到你的技术栈里。想开始使用这个库，请阅读它的[文档](https://pkg.go.dev/sigs.k8s.io/cluster-api@v0.3.1/cmd/clusterctl/client?tab=doc)。

### Cluster API Book

*感谢众多贡献者！*

[项目的文档](https://cluster-api.sigs.k8s.io/)非常详尽。新用户应当先了解一些[架构](https://cluster-api.sigs.k8s.io/user/concepts.html)背景，然后跟着[快速开始](https://cluster-api.sigs.k8s.io/user/quick-start.html)创建自己的集群。clusterctl 工具拥有自己的[参考文档](https://cluster-api.sigs.k8s.io/clusterctl/overview.html)。对于任何有兴趣为项目做贡献的人，[开发者指南](https://cluster-api.sigs.k8s.io/developer/guide.html)提供了大量信息。

除了内容本身，项目的文档站点用起来也很愉快。它可搜索、有大纲，甚至支持不同的配色主题。如果你觉得这个站点很像另一个社区项目 [Kubebuilder](https://book.kubebuilder.io/) 的文档，那并非巧合！非常感谢 Kubebuilder 的作者们打造了这样一个出色的文档范例。也十分感谢 [mdBook](https://github.com/rust-lang/mdBook) 的作者们创造了一个出色的文档构建工具。

## 集成与定制

### 端到端测试框架

*特别感谢 [Chuck Ha](https://github.com/chuckha)*

Cluster API 项目被设计成可扩展的。例如，任何人都可以开发自己的 Infrastructure Provider 和 Bootstrap Provider。然而，各 Provider 以统一的方式工作很重要。而且，由于项目仍在演进，要确保 Provider 与核心的新版本保持同步需要投入工作。

端到端测试框架提供了一组标准测试，供开发者验证自己的 Provider 是否与当前 Cluster API 版本正确集成，并帮助识别在 Cluster API 或 Provider 发布新版本之后出现的回归。

关于这个框架的更多细节，请见 Cluster API Book 中的[测试](https://cluster-api.sigs.k8s.io/developer/testing.html?highlight=e2e#running-the-end-to-end-tests)，以及仓库中的 [README](https://github.com/kubernetes-sigs/cluster-api/tree/master/test/framework)。

### Provider Implementer's Guide

*感谢众多贡献者！*

社区为许多流行基础设施维护着 [Infrastructure Provider](https://cluster-api.sigs.k8s.io/reference/providers.html)。不过，如果你想构建自己的 Infrastructure Provider 或 Bootstrap Provider，[Provider Implementer's](https://cluster-api.sigs.k8s.io/developer/providers/implementers-guide/overview.html) 指南解释了整个流程，从创建 git 仓库，到为你的 Provider 创建 CustomResourceDefinition，再到设计、实现和测试 controller。

> **仍在积极开发中**
> Provider Implementer's Guide 仍在积极开发中，可能尚未反映 v1alpha3 版本中的所有变更。

## 加入我们！

Cluster API 项目是一个非常活跃的项目，涵盖许多令人感兴趣的领域。如果你是基础设施专家，可以为某个 Infrastructure Provider 做贡献。如果你喜欢构建 controller，你会找到创新的机会。如果你对测试分布式系统感到好奇，可以帮忙开发项目的端到端测试框架。无论你的兴趣和背景如何，你都能对项目产生真实的影响。

欢迎在我们的每周例会上向大家介绍自己，我们会留出一段专门的时间做问答。你也可以在 Kubernetes Slack 和 Kubernetes 论坛上找到维护者和用户。请查看下面的链接。我们期待见到你！

- 在 Kubernetes [Slack](http://slack.k8s.io/) 上与我们聊天：[#cluster-api](https://kubernetes.slack.com/archives/C8TSNPY4T)
- 加入 [sig-cluster-lifecycle](https://groups.google.com/forum/) Google Group，获取日历邀请并访问文档
- 加入我们的 [Zoom 会议](https://zoom.us/j/861487554)，每周三太平洋时间 10:00
- 在 [Cluster API 社区论坛](https://discuss.kubernetes.io/c/contributors/cluster-api)发帖

## 总结

- **v1alpha3 的分水岭在控制面**：KCP 把「部署、扩缩、升级控制面」从手工编排变成声明式，是这一版最值得迁移的部分；但它默认管理 etcd，副本数必须为奇数。
- **故障域分布的边界要记清**：KCP 会均匀铺开控制面，MachineDeployment/MachineSet 不会——工作节点要跨域，必须每个域各建一个 MachineDeployment。
- **MHC 只处理「被 MachineSet 管理的节点」**：控制面节点不在其管辖范围内，这既是安全设计也是限制；排障时要分清「节点没被替换」是配置问题还是本来就不该被替换。
- **maxUnhealthy 是防雪崩的阀门**：它把「一次域故障导致大面积不健康」与「控制器疯狂删节点」区分开来，配置时应当结合实际域的冗余度来定，而不是随手写个百分比。
- **clusterctl 的角色被重新定位**：它既是 CLI 也是 Go 库，`move`/pivot 让「自管理集群」成为一条标准路径，这比手写迁移脚本可重复得多。
- **两点保留意见**：MachinePool 仍是默认关闭的实验特性；Provider Implementer's Guide 在发布时仍未跟上 v1alpha3 的全部变更。依赖这两项做规划时需要留出余量。
