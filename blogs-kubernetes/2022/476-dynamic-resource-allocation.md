# Kubernetes 1.26：动态资源分配（DRA）的 Alpha API

> 原文标题：Kubernetes 1.26: Alpha API For Dynamic Resource Allocation
> 原文链接：https://kubernetes.io/blog/2022/12/15/dynamic-resource-allocation/
> 发布日期：2022-12-15
> 原文作者：Patrick Ohly (Intel), Kevin Klues (NVIDIA)

---

## 核心要点

- Kubernetes 1.26 引入 `resource.k8s.io/v1alpha1` API 组与 `DynamicResourceAllocation` 特性门控，把「请求资源」从设备插件模型推广成类似 PersistentVolume 的通用机制。
- 新增四个类型：`ResourceClass`（谁来管这类资源）、`ResourceClaim`（要什么）、`ResourceClaimTemplate`（按模板逐 Pod 生成 Claim）、`PodScheduling`（调度期协商载体）。
- 调度器**不知道**集群里有哪些动态资源、能否拆分，这部分信息由第三方 resource driver 负责；驱动把 Claim 标记为 *allocated* 后，调度器才知道资源实际在哪个节点可用。
- 两种分配模式：*立即分配*，以及默认的 *wait for first consumer*（等第一个使用该 Claim 的 Pod 进入可调度状态再分配），语义与 PV/PVC 的延迟绑定一致。
- 一条关键保证：只有 Pod 需要的资源**全部分配并预留**完成后，Pod 才会被调度到节点，避免「调度成功却跑不起来」的 Pending Pod 占着 CPU/内存不放。
- 限制：绕过调度器直接设 `nodeName` 会让 kubelet 拒绝启动 Pod，因为 Claim 没有被预留；该特性仍是 alpha，kube-scheduler、kube-controller-manager、kubelet 都需要开启特性门控。

## 导读

CPU 和内存是「同质可数」的资源，所以调度器自己能算得清；GPU、FPGA、网卡这类设备则不是——它们有拓扑、有型号、有初始化成本，不同厂商还有各自的参数语义。1.26 给出的答案是 DRA：把「申请资源」建模成一张声明式的 Claim，与 PersistentVolume 之于存储完全同构，把「怎么分」留给设备厂商写的 driver。本文给出 API 全貌、wait for first consumer 的两阶段调度握手，以及本地跑起 test driver 的完整命令。

---

动态资源分配（Dynamic Resource Allocation）是一个用于申请资源的新 API。它把持久卷那套 API 泛化到通用资源上，因此可以做到：

- 在不同的 Pod 和容器中访问同一个资源实例；
- 给资源请求附加任意约束，从而拿到你真正想要的那份资源；
- 按用户提供的参数初始化一份资源。

第三方 resource driver 负责解释这些参数，并在请求进来时跟踪与分配资源。

动态资源分配是一个 *alpha 特性*，只有在启用 `DynamicResourceAllocation` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)与 `resource.k8s.io/v1alpha1` [API 组](/docs/concepts/overview/kubernetes-api/#api-groups-and-versioning "A set of related paths in the Kubernetes API.")之后才会生效。细节见 `--feature-gates` 与 `--runtime-config` 这两个 [kube-apiserver 参数](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/)。kube-scheduler、kube-controller-manager 与 kubelet 组件同样需要开启该特性门控。

kube-scheduler 的默认配置当且仅当特性门控打开时才启用 `DynamicResources` 插件。自定义配置则可能需要自行修改才能把它包含进去。

开启动态资源分配之后，就可以安装 resource driver 来管理某类硬件了。Kubernetes 自带一个用于端到端测试的 test driver，也可以手工运行它。分步指引见[下文](#运行-test-driver)。

## API

新的 `resource.k8s.io/v1alpha1` [API 组](/docs/concepts/overview/kubernetes-api/#api-groups-and-versioning "A set of related paths in the Kubernetes API.")提供了四个新类型：

- **`ResourceClass`**：定义某类资源由哪个 resource driver 处理，并为它提供公共参数。ResourceClass 由集群管理员在安装 resource driver 时创建。
- **`ResourceClaim`**：定义某工作负载所需的一个具体资源实例。它由用户创建（生命周期手工管理，可在不同 Pod 之间共享），或由控制面依据 ResourceClaimTemplate 为单个 Pod 创建（生命周期自动管理，通常只被一个 Pod 使用）。
- **`ResourceClaimTemplate`**：定义用于创建 ResourceClaim 的 spec 与部分元数据。由用户在部署工作负载时创建。
- **`PodScheduling`**：由控制面与 resource driver 内部使用，用于在某个 Pod 的 ResourceClaim 需要被分配时协调 Pod 调度。

ResourceClass 与 ResourceClaim 的参数存放在独立对象中，通常使用安装 resource driver 时创建的 [CRD](/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/ "Custom code that defines a resource to add to your Kubernetes API server without building a complete custom server.")所定义的类型。

开启这个 alpha 特性后，Pod 的 `spec` 会定义该 Pod 运行所需的 ResourceClaim：这些信息写入新增的 `resourceClaims` 字段。该列表中的条目要么引用一个 ResourceClaim，要么引用一个 ResourceClaimTemplate。引用 ResourceClaim 时，所有使用这份 `.spec` 的 Pod（例如 Deployment 或 StatefulSet 中的 Pod）共享同一个 ResourceClaim 实例；引用 ResourceClaimTemplate 时，每个 Pod 都会得到自己的 ResourceClaim 实例。

对于 Pod 内定义的容器，`resources.claims` 列表决定该容器能否访问这些资源实例，这使得同一 Pod 内的一个或多个容器之间可以共享资源。例如，可以让一个 init 容器在应用使用资源之前先完成资源的初始化。

下面是一个虚构的 resource driver 的示例。这个 Pod 会创建两个 ResourceClaim 对象，每个容器访问其中一个。

假设已安装一个名为 `resource-driver.example.com` 的 resource driver，以及如下 resource class：

```
apiVersion: resource.k8s.io/v1alpha1
kind: ResourceClass
name: resource.example.com
driverName: resource-driver.example.com
```

终端用户可以这样申请两个 `resource.example.com` 类型的具体资源：

```
---
apiVersion: cats.resource.example.com/v1
kind: ClaimParameters
name: large-black-cats
spec:
  color: black
  size: large
---
apiVersion: resource.k8s.io/v1alpha1
kind: ResourceClaimTemplate
metadata:
  name: large-black-cats
spec:
  spec:
    resourceClassName: resource.example.com
    parametersRef:
      apiGroup: cats.resource.example.com
      kind: ClaimParameters
      name: large-black-cats
---
apiVersion: v1
kind: Pod
metadata:
  name: pod-with-cats
spec:
  containers: # two example containers; each container claims one cat resource
  - name: first-example
    image: ubuntu:22.04
    command: ["sleep", "9999"]
    resources:
      claims:
      - name: cat-0
  - name: second-example
    image: ubuntu:22.04
    command: ["sleep", "9999"]
    resources:
      claims:
      - name: cat-1
  resourceClaims:
  - name: cat-0
    source:
      resourceClaimTemplateName: large-black-cats
  - name: cat-1
    source:
      resourceClaimTemplateName: large-black-cats
```

## 调度

与原生资源（CPU、内存）以及[扩展资源](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/#extended-resources)（由 device plugin 管理、由 kubelet 上报）不同，调度器并不了解集群中有哪些动态资源可用，也不知道它们能怎样切分以满足某个 ResourceClaim 的要求。这由 resource driver 负责。驱动为某个 Claim 预留好资源后，就把该 Claim 标记为 *allocated*，这同时也告诉调度器：被申请的资源实际在集群的哪个位置可用。

ResourceClaim 可以在创建时立即获得资源分配（*立即分配*），而不考虑哪些 Pod 会使用该资源。默认行为（*wait for first consumer*）则把分配推迟到某个依赖该 ResourceClaim 的 Pod 进入可调度状态时。这种提供两种分配方式的设计，与 Kubernetes 用 PersistentVolume 和 PersistentVolumeClaim 处理存储供给的方式相似。

在 wait for first consumer 模式下，调度器会检查某个 Pod 所需的全部 ResourceClaim。如果该 Pod 有任何 ResourceClaim，调度器就创建一个 PodScheduling（一个代表该 Pod 请求调度细节的特殊对象）。PodScheduling 与 Pod 同名同命名空间，并以该 Pod 作为 owner。调度器通过它的 PodScheduling，把自认为适合该 Pod 的节点告知负责这些 ResourceClaim 的 resource driver。驱动则通过排除那些自身资源不足的节点来应答。

一旦拿到这些资源信息，调度器就选定一个节点，并把该选择存入 PodScheduling 对象。随后 resource driver 依据相关的 ResourceClaim 分配资源，使这些资源在选定的节点上可用。资源分配完成后，调度器才尝试把 Pod 调度到合适的节点上。此时调度仍可能失败；例如在这期间另一个 Pod 被调度到了同一个节点。若发生这种情况，已分配的 ResourceClaim 可能被撤销分配，以便改调度到其他节点。

在这个过程中，ResourceClaim 也会为 Pod 预留（reserved）。目前 ResourceClaim 要么由单个 Pod 独占使用，要么可被不限数量的 Pod 使用。

下图展示 wait for first consumer 模式下调度器与驱动之间的协商过程：

![调度器只负责挑节点：它通过 PodScheduling 把候选节点交给驱动，驱动排除资源不足的节点并回写可调度集合；选定节点后驱动分配并预留资源，若期间该节点被抢占则回收资源、换节点重试。](/images/posts/kubernetes/476-dynamic-resource-allocation/01-scheduling-loop.svg)

一个关键特性是：除非 Pod 的全部资源都已分配并预留，否则 Pod 不会被调度到某个节点。这避免了「Pod 被调度到某个节点却无法在那里运行」的情形——这种情形的坏处在于，这样的 Pending Pod 还会一直占着为它预留的 RAM、CPU 等其他资源。

四个 API 类型之间的关系如下图：

![ResourceClass 由管理员安装驱动时创建，声明谁来管这类资源；ResourceClaim 描述要什么，可由用户手工创建，也可由 ResourceClaimTemplate 逐 Pod 生成；Pod 通过 spec.resourceClaims 引用，容器再用 resources.claims 声明自己能访问哪几条；PodScheduling 是调度期协商用的临时对象。](/images/posts/kubernetes/476-dynamic-resource-allocation/02-api-objects.svg)

> 💡 **译注**：为什么调度器不能像处理 GPU 那样自己把动态资源算清楚？因为「扩展资源」只是一个整数（`nvidia.com/gpu: 2`），节点上还剩几张卡，kubelet 上报即可，调度器做减法就够了。但 DRA 面对的情况是：资源必须成组分配（同一块 GPU 上的两个 MIG 切片）、有拓扑约束（NVLink 互联、NUMA 邻近）、分配前需要初始化（刷 FPGA、挂载网络存储），甚至资源根本不在节点上（网络附接设备）。这些知识只存在于厂商代码里，所以 Kubernetes 把「分配决策」整个外包给 driver，自己只保留两件事：调度顺序的把控，以及「没分配完不许调度」的原子性保证。

## 限制

使用 ResourceClaim 的 Pod 必须由调度器插件参与调度。通过设置 `nodeName` 字段绕过调度器，会导致 kubelet 拒绝启动该 Pod，因为 ResourceClaim 没有被预留，甚至根本没有被分配。未来可能会移除这个[限制](https://github.com/kubernetes/kubernetes/issues/114005)。

## 编写 resource driver

一个动态资源分配驱动通常由两个独立但需互相协作的组件构成：一个集中式控制器，以及一组节点本地 kubelet 插件的 DaemonSet。集中式控制器与调度器协调所需的大部分工作可以由样板代码完成，只有「针对本插件拥有的 ResourceClass 真正分配 ResourceClaim」这一步业务逻辑需要定制。为此 Kubernetes 提供了下面这个包，里面既有调用这套样板代码的 API，也有一个 `Driver` 接口供你实现自定义业务逻辑：

- [k8s.io/dynamic-resource-allocation/controller](https://github.com/kubernetes/dynamic-resource-allocation/tree/release-1.26/controller)

同样地，把节点本地插件注册到 kubelet、以及启动一个实现 kubelet 插件 API 的 gRPC 服务，也可以复用样板代码。用 Go 编写的驱动推荐使用下面这个包：

- [k8s.io/dynamic-resource-allocation/kubeletplugin](https://github.com/kubernetes/dynamic-resource-allocation/tree/release-1.26/kubeletplugin)

这两个组件之间如何通信由驱动开发者自行决定。[KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/3063-dynamic-resource-allocation/README.md) 中给出了[一种基于 CRD 的做法](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/3063-dynamic-resource-allocation#implementing-a-plugin-for-node-resources)。

在 SIG Node 内部，我们还计划提供一个完整的[示例驱动](https://github.com/kubernetes-sigs/dra-example-driver)，可作为其他驱动的模板。

## 运行 test driver

以下步骤直接从 Kubernetes 源码启动一个本地单节点集群。前提是集群节点使用的容器运行时支持 [Container Device Interface](https://github.com/container-orchestrated-devices/container-device-interface)（CDI）。例如你可以运行 CRI-O [v1.23.2](https://github.com/cri-o/cri-o/releases/tag/v1.23.2) 或更高版本。containerd v1.7.0 发布之后，我们预计你也可以用它或任何更高的版本。下面的示例中使用 CRI-O。

首先克隆 Kubernetes 源码。在该目录下运行：

```
$ hack/install-etcd.sh
...

$ RUNTIME_CONFIG=resource.k8s.io/v1alpha1 \
  FEATURE_GATES=DynamicResourceAllocation=true \
  DNS_ADDON="coredns" \
  CGROUP_DRIVER=systemd \
  CONTAINER_RUNTIME_ENDPOINT=unix:///var/run/crio/crio.sock \
  LOG_LEVEL=6 \
  ENABLE_CSI_SNAPSHOTTER=false \
  API_SECURE_PORT=6444 \
  ALLOW_PRIVILEGED=1 \
  PATH=$(pwd)/third_party/etcd:$PATH \
  ./hack/local-up-cluster.sh -O
...
```

要开始使用你的集群，可以另开一个终端/标签页运行：

```
$ export KUBECONFIG=/var/run/kubernetes/admin.kubeconfig
```

集群起来之后，在另一个终端里运行 test driver 控制器。后续所有命令都必须设置 `KUBECONFIG`。

```
$ go run ./test/e2e/dra/test-driver --feature-gates ContextualLogging=true -v=5 controller
```

再开一个终端运行 kubelet 插件：

```
$ sudo mkdir -p /var/run/cdi && \
  sudo chmod a+rwx /var/run/cdi /var/lib/kubelet/plugins_registry /var/lib/kubelet/plugins/
$ go run ./test/e2e/dra/test-driver --feature-gates ContextualLogging=true -v=6 kubelet-plugin
```

修改这些目录的权限，是为了能以普通用户身份运行（以及在用 delve 时调试）kubelet 插件——这很方便，因为它可以直接复用已经填充好的 Go 缓存。记得在完成后用 `sudo chmod go-w` 恢复权限。或者你也可以构建出二进制并以 root 身份运行。

现在集群已经可以创建对象了：

```
$ kubectl create -f test/e2e/dra/test-driver/deploy/example/resourceclass.yaml
resourceclass.resource.k8s.io/example created

$ kubectl create -f test/e2e/dra/test-driver/deploy/example/pod-inline.yaml
configmap/test-inline-claim-parameters created
resourceclaimtemplate.resource.k8s.io/test-inline-claim-template created
pod/test-inline-claim created

$ kubectl get resourceclaims
NAME                         RESOURCECLASSNAME   ALLOCATIONMODE         STATE                AGE
test-inline-claim-resource   example             WaitForFirstConsumer   allocated,reserved   8s

$ kubectl get pods
NAME                READY   STATUS      RESTARTS   AGE
test-inline-claim   0/2     Completed   0          21s
```

test driver 做的事不多，它只是按照 ConfigMap 里的定义设置环境变量。测试 Pod 会把环境变量打印出来，因此可以检查日志来确认一切正常：

```
$ kubectl logs test-inline-claim with-resource | grep user_a
user_a='b'
```

## 下一步

- 阅读 [Dynamic Resource Allocation](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/3063-dynamic-resource-allocation/README.md) 这份 KEP，了解更多设计细节。
- 阅读 Kubernetes 官方文档里的[动态资源分配](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)。
- 你可以参与 [SIG Node](https://github.com/kubernetes/community/blob/master/sig-node/README.md) 和/或 [CNCF Container Orchestrated Device Working Group](https://github.com/cncf/tag-runtime/blob/master/wg/COD.md)。
- 你可以在动态资源分配的项目看板 [project board](https://github.com/orgs/kubernetes/projects/95/views/1) 上查看或评论。
- 为了让这个特性走向 beta，我们需要硬件厂商的反馈，因此这里发出一份行动号召：试用这个特性，思考它能如何帮助你用户遇到的问题，然后动手写 resource driver……

---

## 总结

- **问题**：扩展资源只能用整数表示数量，无法表达拓扑、参数、成组分配与初始化，「谁适合用哪块设备」的知识只掌握在厂商手里，调度器无从判断。
- **答案**：DRA 把这套逻辑建模为 Claim——`ResourceClass` 声明谁来管，`ResourceClaim` 声明要什么，`ResourceClaimTemplate` 负责逐 Pod 生成，`PodScheduling` 承载调度期协商。结构上与 PV/PVC 完全同构，理解存储那套就能迁移过来。
- **关键机制**：默认 *wait for first consumer*。调度器先给出候选节点，驱动排除不可用节点，调度器定节点，驱动再分配并预留；失败可以回收重来。只有全部资源就绪，Pod 才会被调度——这条保证避免了「占了 CPU 却永远跑不起来」的资源死锁。
- **边界与坑**：alpha 阶段，三处组件都要开门控；`nodeName` 绕过调度器会被 kubelet 拒绝；`ResourceClaim` 的共享语义按「独占/不限」两档，不是任意共享。
- **落地路径**：驱动分集中式 controller 与节点本地 kubelet 插件两部分，两者都有 `k8s.io/dynamic-resource-allocation` 的样板包，只需实现 `Driver` 接口的业务逻辑。

一句话概括：DRA 让「申请一块有特定属性、需要初始化、还可能被多个 Pod 共享的设备」变成一句声明，把分配决策权交回给最懂硬件的那个组件。
