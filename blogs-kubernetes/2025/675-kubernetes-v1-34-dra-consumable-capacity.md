# Kubernetes v1.34：DRA 可消费容量

> 原文标题：Kubernetes v1.34: DRA Consumable Capacity
> 原文链接：https://kubernetes.io/blog/2025/09/18/kubernetes-v1-34-dra-consumable-capacity/
> 发布日期：2025-09-18
> 原文作者：Sunyanan Choochotkaew (IBM), Lionel Jouin (Ericsson Software Technology), John Belamaric (Google)

---

## 核心要点

- Kubernetes 1.34 以 alpha 引入 `DRAConsumableCapacity`：设备不再只能整块分配，驱动可以把一个设备的 `capacity` 按需切给多个 ResourceClaim。
- 调度器的分配算法被扩展为按容量核算，保证所有消费者累计占用的容量不超过设备总容量——例如 40GiB 的 GPU 可以被 4 个各要 10GiB 的请求同时分走。
- 新增 `DistinctAttribute` 约束，与既有的 `MatchAttribute` 互补，防止同一个 ResourceClaim 内把同一块底层设备重复分配。
- 驱动侧需要设 `AllowMultipleAllocations: true`，并用 `DeviceCapacity.RequestPolicy` 规定单次请求的默认值、最小值与步长（如最小 5GiB、按 5GiB 步进）。
- 每次共享分配都会在状态中带上 `ShareID`，驱动据此区分「指向同一设备、但来自不同 ResourceClaim 请求」的消费者，并各自独立执行容量限制。

## 导读

DRA 要解决的是「稀缺设备怎么分」的问题，但在 1.33 之前，分法只有「整块给」和「静态切片」两种。1.34 的可消费容量把设备容量变成像节点 CPU、内存那样可以被部分申请的额度，让调度器参与容量核算，也让驱动能对每个消费者独立限流。这篇来自 SIG 的公告先回顾设备共享能力的演进，再给出驱动侧与消费者侧的具体写法。读完你会清楚它补上了哪一块空缺，以及为什么必须同时引入 `DistinctAttribute` 这个新约束。

---

Dynamic Resource Allocation（DRA）是 Kubernetes 中用于管理 Pod 与容器之间稀缺资源的 API。它支持更灵活的资源请求，不再局限于「分配 *N* 个设备」，从而覆盖更细粒度的使用场景。借助 DRA，用户可以根据设备属性请求特定类型的设备、为工作负载定义自定义配置，甚至让多个容器或 Pod 共享同一个资源。

本文聚焦设备共享这一能力，并深入介绍 Kubernetes 1.34 引入的新特性：*DRA 可消费容量*（consumable capacity）。它扩展了 DRA，使其支持更细粒度的设备共享。

## 背景：通过 ResourceClaim 实现设备共享

DRA 从一开始就提供了这样一种能力：多个 Pod 通过引用同一个 ResourceClaim 来共享设备。这个设计把资源分配与具体硬件解耦，让设备的供给更动态、更可复用。

Kubernetes 1.33 新增了对 *可分区设备*（partitionable devices）的支持，允许资源驱动对外公布设备上可用的切片，而不是把整块设备当作全有或全无的资源暴露出来。这让 Kubernetes 能更准确地建模可共享的硬件。

但仍缺一块拼图：当设备驱动需要按用户需求管理设备资源中细粒度、动态变化的部分（比如网络带宽）时，当时还不支持；也没法在 ResourceClaim 之外共享这些资源——ResourceClaim 受其 spec 和 namespace 限制。

DRA 的*可消费容量*正是为补上这块空缺而生。

## 可消费容量带来的能力

下面是在启用了 `DRAConsumableCapacity` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) 的集群里能拿到的东西。

### 跨多个 ResourceClaim 或 DeviceRequest 共享同一设备

资源驱动现在可以支持把同一个设备、甚至设备的同一块切片，共享给多个 ResourceClaim 或多个 DeviceRequest。

这意味着，只要该 DRA 驱动允许并支持，来自不同 namespace 的 Pod 就可以同时共享同一台设备。

### 按设备资源额度分配

Kubernetes 扩展了调度器中的分配算法，使其支持按 `capacity` 字段中定义的额度，只分配设备的一部分资源。调度器会保证所有消费者累计分配的容量永远不超过设备的总容量，即便这些消费者分散在多个 ResourceClaim 或 DeviceRequest 上。这与调度器允许 Pod 和容器共享节点上可分配资源的方式非常相似；在此处，它允许 Pod 和容器共享设备上可分配（可消费）的资源。

该特性扩展了这样一类场景：设备驱动能够在设备**内部**、以进程为粒度管理资源——例如从虚拟 GPU 中分配指定大小的内存（如 8 GiB），或为分配给特定 Pod 的虚拟网络接口设置带宽上限。目标是提供安全且高效的资源共享。

下图示意一个设备的容量如何被拆给多个消费者：

![ResourceSlice 里的设备以 capacity 公布 40GiB 内存并允许重复分配，调度器按每个 ResourceClaim 的请求扣减额度，每笔分配在状态里带上各自独立的 ShareID。](/images/posts/kubernetes/675-kubernetes-v1-34-dra-consumable-capacity/01-capacity-split.svg)

> 💡 **译注**：为什么这个特性和「可分区设备」不是同一件事？可分区设备是在 ResourceSlice 里**静态**切好若干片（比如网卡切成 8 个 VF），驱动公布的是既有的切片清单；而可消费容量把 `capacity` 变成调度器可以**按数值扣减**的资源，驱动只需声明「这块设备总量多少、单次最少要多少、按多大步进」，具体切多少由每个请求自己说。前者需要驱动事先枚举组合，后者把组合权交回给调度器和用户，这也是它能支持「按进程限带宽」这类动态需求的原因。

### `DistinctAttribute` 约束

该特性还引入了一个新约束 `DistinctAttribute`，它是既有 `MatchAttribute` 约束的补充。

`DistinctAttribute` 的主要目的是防止同一个底层设备在单个 ResourceClaim 内被多次分配——既然我们分配的是设备的份额（或子集），这种情况就有可能发生。该约束确保每一笔分配都指向彼此不同的资源，即使它们属于同一个 device class。

它对某些场景很有用，比如分配分别连接到不同子网的网络设备，以扩大覆盖范围，或在故障域之间提供冗余。

## 如何使用可消费容量？

`DRAConsumableCapacity` 在 Kubernetes 1.34 中作为 alpha 特性引入。需要在 kubelet、kube-apiserver、kube-scheduler 和 kube-controller-manager 上启用该[特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)：

```
--feature-gates=...,DRAConsumableCapacity=true
```

### 作为 DRA 驱动开发者

如果你是用 Golang 编写 DRA 驱动的开发者，可以把 ResourceSlice 中的某个设备设为可被多个 ResourceClaim（或 `devices.requests`）分配，方法是将 `AllowMultipleAllocations` 设为 `true`：

```
Device {
  ...
  AllowMultipleAllocations: ptr.To(true),
  ...
}
```

此外，你还可以在 `DeviceCapacity` 中定义 `RequestPolicy` 字段，用来限制每个设备的 `Capacity` 应当如何被每个 `DeviceRequest` 消费。下面的例子定义了一条策略：一块 40 GiB 内存的 GPU，每次请求至少分配 5 GiB，且每次分配都是 5 GiB 的整数倍。

```
DeviceCapacity{
  Value: resource.MustParse("40Gi"),
  RequestPolicy: &CapacityRequestPolicy{
    Default: ptr.To(resource.MustParse("5Gi")),
    ValidRange: &CapacityRequestPolicyRange {
      Min: ptr.To(resource.MustParse("5Gi")),
      Step: ptr.To(resource.MustParse("5Gi")),
    }
  }
}
```

这部分内容会发布到 ResourceSlice 上，下面只截取一部分：

```
apiVersion: resource.k8s.io/v1
kind: ResourceSlice
...
spec:
  devices:
  - name: gpu0
    allowMultipleAllocations: true
    capacity:
      memory:
        value: 40Gi
        requestPolicy:
          default: 5Gi
          validRange:
            min: 5Gi
            step: 5Gi
```

一笔指定了所消耗容量份额的分配，会在分配状态中带上 `ShareID` 字段：

```
claim.Status.Allocation.Devices.Results[i].ShareID
```

这个 `ShareID` 让驱动能够区分不同分配：它们指向**同一个设备或同一块静态分区切片**，但来自**不同的 `ResourceClaim` 请求**。它充当每个共享切片的唯一标识符，使驱动可以跨多个消费者独立地管理和执行资源限制。

### 作为消费者

作为消费者（或用户），可以像下面这样用 ResourceClaim 请求设备资源：

```
apiVersion: resource.k8s.io/v1
kind: ResourceClaim
...
spec:
  devices:
    requests: # for devices
    - name: req0
      exactly:
        deviceClassName: resource.example.com
        capacity:
          requests: # for resources which must be provided by those devices
            memory: 10Gi
```

这份配置确保所请求的设备至少能提供 10GiB 的 `memory`。

需要注意的是，**任何**至少拥有 10GiB 内存的 `resource.example.com` 设备都可以被分配。如果选中了一台不支持多次分配的设备，这次分配就会占掉整块设备。若只想筛选支持多次分配的设备，可以这样写 selector：

```
selectors:
  - cel:
      expression: |-
        device.allowMultipleAllocations == true
```

## 与 DRA 设备状态集成

在设备共享中，一般性的设备信息通过 ResourceSlice 提供。但有些细节是在分配之后才动态设置的，这些信息可以通过 ResourceClaim 的 [`.status.devices`](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-observability/#resourceclaim-device-status) 字段传递。该字段只在启用了 `DRAResourceClaimDeviceStatus` 特性门控的集群中才会发布。

如果你确实具备*设备状态*支持，驱动可以在 `ShareID` 之外额外暴露设备特有的信息。一个特别有用的场景是虚拟网络：驱动可以把分配到的 IP 地址写进状态里。这对网络服务的日常运维和故障排查都很有价值。

想了解更多，可以观看我们在 [KubeCon Japan 2025 - Reimagining Cloud Native Networks: The Critical Role of DRA](https://sched.co/1x71v) 的演讲录像。

## 接下来可以做什么？

- 看看 [CNI DRA Driver 项目](https://github.com/kubernetes-sigs/cni-dra-driver)，它是 DRA 与 Kubernetes 网络集成的示例。可以试着接入 `macvlan`、`ipvlan` 或智能网卡这类网络资源。
- 开始启用 `DRAConsumableCapacity` 特性门控，并在虚拟化或可分区设备上做实验。用*可消费容量*来表达你的工作负载（例如：按比例切分的带宽或内存）。
- 把反馈告诉我们：

  - ✅ 哪些地方好用？
  - ⚠️ 哪些地方不好用？

  如果遇到需要修复的问题，或有可以增强的地方，请[提交新 issue](https://github.com/kubernetes/enhancements/issues) 并引用 [KEP-5075](https://github.com/kubernetes/enhancements/issues/5075)，或者通过 [Slack（#wg-device-management）](https://kubernetes.slack.com/archives/C0409NGC1TK) 联系我们。

### 结语

可消费容量支持增强了 DRA 的设备共享能力：它允许跨 namespace、跨 claim 地有效共享设备，并且按照每个 Pod 的实际需求来定制份额。它还让驱动有能力执行容量限制、提升了调度的精确度，并打开了带宽感知网络、多租户设备共享等新场景。

试起来，拿可消费资源做实验，一起塑造 Kubernetes 动态资源分配的未来。

### 延伸阅读

- [Kubernetes 文档中的 DRA](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)
- [DRA 可分区设备的 KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-scheduling/4815-dra-partitionable-devices)
- [DRA 设备状态的 KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/4817-resource-claim-device-status)
- [DRA 可消费容量的 KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-scheduling/5075-dra-consumable-capacity)
- [Kubernetes 1.34 发布说明](https://www.kubernetes.dev/resources/release/#kubernetes-v134)

---

## 总结

- **补的是「部分分配」这一层**：1.32/1.33 解决了「多 Pod 引用同一 Claim」与「静态切片」，1.34 才让单块设备的容量本身成为可被调度器扣减的资源。
- **调度器是唯一仲裁者**：容量超额不可能发生，因为扣减发生在调度阶段；驱动不需要自己再算总和，只需要按 `ShareID` 落实每个消费者的实际限制。
- **`RequestPolicy` 决定切分粒度**：`default` / `min` / `step` 三个字段既约束了用户请求，也决定了驱动可以接受什么样的配额形状，设计驱动时应先定好这组策略。
- **`DistinctAttribute` 是安全阀**：一旦允许共享，同一个 Claim 内就可能反复命中同一块硬件；需要「一块设备只能出现一次」的场景，必须显式声明该约束。
- **alpha 阶段的边界**：特性门控要在四个组件上同时打开，且跨 namespace 共享依赖具体驱动的实现，生产环境暂不宜依赖。
