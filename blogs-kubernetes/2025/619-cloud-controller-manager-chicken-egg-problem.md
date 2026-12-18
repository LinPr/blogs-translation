# Cloud Controller Manager 的先有鸡还是先有蛋问题

> 原文标题：The Cloud Controller Manager Chicken and Egg Problem
> 原文链接：https://kubernetes.io/blog/2025/02/14/cloud-controller-manager-chicken-egg-problem/
> 发布日期：2025-02-14
> 原文作者：Antonio Ojea, Michael McCune

---

## 核心要点

- Kubernetes 1.31 完成了历史上最大的一次迁移——移除了 in-tree cloud provider，但迁移把节点初始化逻辑从 kubelet 挪到了 cloud-controller-manager（CCM），节点就绪因此多了一次异步握手。
- 当 CCM 自己不作为静态 Pod 或独立进程运行，而是由 `Deployment`/`DaemonSet` 这类 Kubernetes 资源托管时，会陷入死锁：CCM 因节点上的污点无法调度，而污点只有 CCM 能移除。
- 两个具体的坑：`node.cloudprovider.kubernetes.io/uninitialized`（NoSchedule）让 CCM 调度不上；`node.kubernetes.io/not-ready`（NoExecute）则直接把已调度的 CCM 驱逐。
- 官方给同集群部署 CCM 的四条建议：用 `hostNetwork`、用可伸缩资源类型并开启 leader election、用 nodeSelector/affinity 把 CCM 钉在控制平面、把污点容忍配全。
- CCM 的多个副本只用于高可用，不提升吞吐——任一时刻只有一个实例在做 reconcile，所以不要给它配 HPA 或按比例扩缩容。

## 导读

从 v1.31 起，所有云厂商的代码都已移出 Kubernetes 主干，装集群这件事的边界因此往外挪了一圈：以前 kubelet 顺手就能把节点的地址、区域、实例类型填好，现在这些字段要等 CCM 起来之后异步补上。对于把 CCM 当普通工作负载跑的安装器（kOps、Cluster API 等），这个先后顺序就可能变成一个真正的死锁：CCM 调度不上 → 污点没人清 → 节点永远 NotReady → CNI 也起不来。这篇文章用两个具体场景把死锁的成因拆开，然后给出四条可直接抄进 manifest 的建议，并附了一份示范 Deployment。

---

Kubernetes 1.31
[完成了 Kubernetes 历史上规模最大的一次迁移](https://kubernetes.io/blog/2024/05/20/completing-cloud-provider-migration/)，
移除了 in-tree cloud provider。组件迁移本身已经完成，但它给用户和安装器项目（例如 kOps 或
Cluster API）留下了一些额外的复杂度。下面我们会逐一过一遍这些附加步骤与失败点，并对集群
所有者给出建议。这次迁移相当复杂，有些逻辑必须从核心组件中抽出来，为此新建了四个子系统：

1. **Cloud controller manager**（[KEP-2392](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cloud-provider/2392-cloud-controller-manager/README.md)）
2. **API server network proxy**（[KEP-1281](https://github.com/kubernetes/enhancements/tree/master/keps/sig-api-machinery/1281-network-proxy)）
3. **kubelet credential provider plugins**（[KEP-2133](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2133-kubelet-credential-providers)）
4. **存储迁移到 [CSI](https://github.com/container-storage-interface/spec?tab=readme-ov-file#container-storage-interface-csi-specification-)**（[KEP-625](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/625-csi-migration/README.md)）

[cloud controller manager 是控制平面的一部分](https://kubernetes.io/docs/concepts/architecture/cloud-controller/)。
它是一个关键组件，接替了原先位于 kube-controller-manager 和 kubelet 中的一部分功能。

cloud controller manager 最关键的职能之一是 node controller，它负责节点的初始化。

如下图所示，**kubelet** 启动时会向 apiserver 注册 Node 对象，并给节点打上污点，好让
cloud-controller-manager 优先处理它。刚注册的 Node 缺少云厂商相关的信息，例如 Node Addresses，
以及携带云厂商信息的 Labels，比如 Node、Region 和实例类型。

![节点初始化链路：kubelet 注册一个带 uninitialized 污点的 Node，CCM 的 node controller 补齐云厂商信息并移除污点，节点才算真正就绪。](/images/posts/kubernetes/619-cloud-controller-manager-chicken-egg-problem/01-node-init-flow.svg)

这个新的初始化流程会给节点就绪引入一些延迟。以前 kubelet 在创建节点的同时就能完成初始化；
现在逻辑挪到了 cloud-controller-manager 上，对于那些不像控制平面其他组件那样部署 controller
manager 的 Kubernetes 架构（常见做法是静态 Pod、独立二进制，或带污点容忍并使用
`hostNetwork` 的 DaemonSet/Deployment，详见下文），就会在集群引导阶段引发一个
[先有鸡还是先有蛋的问题](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/#chicken-and-egg)。

> 💡 **译注**：这个顺序问题之所以棘手，是因为它把「节点就绪」和「CCM 可运行」两件事绑成了环：
> CCM 需要被 kube-scheduler 调度到一个可接受的节点上，而节点要变得可接受，又必须先由 CCM
> 把污点清掉。打破这个环的办法不是改调度器，而是让 CCM 的生命周期不依赖正常的 Pod 调度路径
> ——这也是官方建议 `hostNetwork` + 控制平面 nodeSelector + 全量 tolerations 的原因。

## 依赖问题的实例

如前所述，在引导阶段 cloud-controller-manager 有可能无法被调度，从而让集群无法正常初始化。
以下是这个问题具体表现的几个例子，以及它们背后的根本原因。

这些例子假设你用一个 Kubernetes 资源（例如 `Deployment`、`DaemonSet` 或类似对象）来控制
cloud-controller-manager 的生命周期。由于这些方式依赖 Kubernetes 来调度
cloud-controller-manager，就必须格外小心，确保它真的能调度成功。

### 实例：CCM 因 uninitialized 污点而无法调度

正如
[Kubernetes 文档所述](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/#running-cloud-controller-manager)，
当 kubelet 以命令行参数 `--cloud-provider=external` 启动时，它对应的 `Node` 对象会被加上一个
名为 `node.cloudprovider.kubernetes.io/uninitialized` 的 no schedule 污点。由于
cloud-controller-manager 正是负责移除这个 no schedule 污点的一方，就可能出现这样的局面：
由 Kubernetes 资源（例如 `Deployment` 或 `DaemonSet`）托管的 cloud-controller-manager
自己也调度不上去。

如果 cloud-controller-manager 在控制平面初始化期间无法被调度，那么由此产生的所有 `Node`
对象都会带着 `node.cloudprovider.kubernetes.io/uninitialized` 这个 no schedule 污点。这同时
意味着该污点不会被移除，因为移除它是 cloud-controller-manager 的职责。如果这个 no schedule
污点不被移除，那么关键工作负载——比如容器网络接口（CNI）控制器——就无法调度，集群会停留在
不健康的状态。

### 实例：CCM 因 not-ready 污点而无法调度

下一个例子可能出现在这样的情形中：容器网络接口（CNI）正在等待 cloud-controller-manager
（CCM）提供 IP 地址信息，而 CCM 又没有容忍那个本应由 CNI 移除的污点。

[Kubernetes 文档](https://kubernetes.io/docs/reference/labels-annotations-taints/#node-kubernetes-io-not-ready)
对 `node.kubernetes.io/not-ready` 污点的描述是：

> "Node controller 通过监控节点健康状态来判断节点是否就绪，并相应地添加或移除该污点。"

导致 Node 资源带上此污点的原因之一，是该节点上的容器网络尚未初始化。由于
cloud-controller-manager 负责把 IP 地址写入 Node 资源，而容器网络控制器又需要这些 IP 地址
才能正确配置容器网络，在某些情况下节点就可能永久卡在 not ready 且未初始化的状态。

这种情形与第一个例子的成因类似，只是这次用的是 `node.kubernetes.io/not-ready` 污点，且效果
是 no execute，因此会导致 cloud-controller-manager 无法运行在带该污点的节点上。如果
cloud-controller-manager 无法运行，它就不会去初始化节点。这会级联到容器网络控制器无法正常
运行，节点最终同时携带 `node.cloudprovider.kubernetes.io/uninitialized` 和
`node.kubernetes.io/not-ready` 两个污点，集群停留在不健康的状态。

下图把这条自我维持的环路画了出来：

![依赖环：CCM 一旦被污点挡住，就没人能清污点；污点不清，CNI 与节点都起不来，集群引导卡死。](/images/posts/kubernetes/619-cloud-controller-manager-chicken-egg-problem/02-dependency-loop.svg)

## 我们的建议

运行 cloud-controller-manager 并不存在唯一的「正确方式」，细节取决于集群管理员和用户的具体
需求。在规划集群以及 cloud-controller-manager 的生命周期时，请考虑以下指引。

对于运行在它所管理的同一个集群中的 cloud-controller-manager：

1. 使用 host 网络模式，而不是 Pod 网络：大多数情况下，cloud controller manager 需要与
   基础设施关联的 API service endpoint 通信。把 `hostNetwork` 设为 true 可以确保
   cloud controller 走 host 网络而不是容器网络，从而拥有与宿主机操作系统相同的网络访问
   能力。它同时也去掉了对网络插件的依赖。这能保证 cloud controller 可以访问基础设施
   endpoint（务必对照你的基础设施提供商的说明检查网络配置）。
2. 使用可伸缩的资源类型。`Deployments` 和 `DaemonSets` 很适合用来控制 cloud controller
   的生命周期。它们既便于为冗余而运行多份副本，也能借助 Kubernetes 调度保证在集群中的
   合理放置。在使用这些原语控制 cloud controller 的生命周期并运行多个副本时，必须记得
   启用 leader election，否则各个 controller 会互相冲突，可能导致集群中的节点无法完成
   初始化。
3. 把 controller manager 容器定向到控制平面。可能存在其他需要运行在控制平面之外的
   controller（例如 Azure 的 node manager controller），但 controller manager 本身应当
   部署到控制平面。用 node selector 或 affinity 段把 cloud controller 的调度引导到控制
   平面，确保它们运行在受保护的空间里。cloud controller 对集群的节点增删至关重要，因为
   它们构成了 Kubernetes 与物理基础设施之间的链路。把它们运行在控制平面上，有助于让它们
   获得与其他核心集群控制器相近的优先级，并与非特权的用户工作负载保持一定隔离。
   1. 值得一提的是，用 anti-affinity 段阻止 cloud controller 运行在同一台宿主机上也
      非常有用，可以保证单节点故障不会降低 cloud controller 的性能。
4. 确保 tolerations 允许其运行。在 cloud controller 容器的 manifest 上使用 tolerations，
   确保它能被调度到正确的节点，并且在节点仍在初始化时也能运行。这意味着 cloud controller
   应当容忍 `node.cloudprovider.kubernetes.io/uninitialized` 污点，同时也应容忍与控制平面
   相关的任何污点（例如 `node-role.kubernetes.io/control-plane` 或
   `node-role.kubernetes.io/master`）。此外，容忍 `node.kubernetes.io/not-ready` 污点也
   很有用，可以保证即使节点尚未可供健康监控，cloud controller 依然能运行。

对于那些不会运行在其所管理集群上的 cloud-controller-manager（例如运行在独立集群上的托管
控制平面），规则会更多地受制于运行 CCM 的那个集群环境的依赖关系。给自管理集群的建议在这里
可能并不适用，因为冲突类型和网络约束都会不同。这类场景请参考你所采用拓扑的架构与需求。

### 示例

下面是一个体现上述指引的 Kubernetes Deployment 示例。需要强调的是，它仅用于演示；生产环境
请查阅你的云厂商文档。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  labels:
    app.kubernetes.io/name: cloud-controller-manager
  name: cloud-controller-manager
  namespace: kube-system
spec:
  replicas: 2
  selector:
    matchLabels:
      app.kubernetes.io/name: cloud-controller-manager
  strategy:
    type: Recreate
  template:
    metadata:
      labels:
        app.kubernetes.io/name: cloud-controller-manager
      annotations:
        kubernetes.io/description: Cloud controller manager for my infrastructure
    spec:
      containers: # the container details will depend on your specific cloud controller manager
      - name: cloud-controller-manager
        command:
        - /bin/my-infrastructure-cloud-controller-manager
        - --leader-elect=true
        - -v=1
        image: registry/my-infrastructure-cloud-controller-manager@latest
        resources:
          requests:
            cpu: 200m
            memory: 50Mi
      hostNetwork: true # these Pods are part of the control plane
      nodeSelector:
        node-role.kubernetes.io/control-plane: ""
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - topologyKey: "kubernetes.io/hostname"
            labelSelector:
              matchLabels:
                app.kubernetes.io/name: cloud-controller-manager
      tolerations:
      - effect: NoSchedule
        key: node-role.kubernetes.io/master
        operator: Exists
      - effect: NoExecute
        key: node.kubernetes.io/unreachable
        operator: Exists
        tolerationSeconds: 120
      - effect: NoExecute
        key: node.kubernetes.io/not-ready
        operator: Exists
        tolerationSeconds: 120
      - effect: NoSchedule
        key: node.cloudprovider.kubernetes.io/uninitialized
        operator: Exists
      - effect: NoSchedule
        key: node.kubernetes.io/not-ready
        operator: Exists
```

在决定如何部署 cloud controller manager 时，有一点值得注意：不建议使用按集群比例扩缩，
或基于资源的 Pod 自动伸缩。运行多个 cloud controller manager 副本是保证高可用与冗余的
好做法，但并不会带来更好的性能。总体来说，任一时刻只会有一个 cloud controller manager
实例在对集群做 reconcile。

## 总结

- **迁移的代价是时序**：v1.31 移除 in-tree cloud provider 之后，节点初始化从「kubelet 顺手做完」变成「kubelet 注册 + CCM 异步补全」，多出来的一跳正是所有引导期故障的来源。
- **两个污点对应两种死法**：`node.cloudprovider.kubernetes.io/uninitialized` 是 NoSchedule，让 CCM 根本调度不上去；`node.kubernetes.io/not-ready` 是 NoExecute，把已经跑起来的 CCM 驱逐掉，并靠 CNI 与 CCM 的相互等待自我维持。
- **打破环的关键是让 CCM 的生命周期绕开 Pod 调度路径**：`hostNetwork: true`、控制平面 nodeSelector、以及把 `uninitialized` / `not-ready` / 控制平面污点全部容忍，缺一不可。
- **多副本只为高可用**：`replicas: 2` 配合 `--leader-elect=true` 和 `podAntiAffinity` 才是正解；不要给 CCM 配 HPA 或按集群规模扩缩，任一时刻只有一个实例在 reconcile。
- **跨集群托管控制平面是另一套问题**：这时网络与依赖约束由宿主集群决定，上面这份 manifest 不能直接照搬，需要按实际拓扑重新设计。
