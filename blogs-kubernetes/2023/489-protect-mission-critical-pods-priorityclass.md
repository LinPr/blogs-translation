# 用 PriorityClass 保护你的关键业务 Pod 不被驱逐

> 原文标题：Protect Your Mission-Critical Pods From Eviction With PriorityClass
> 原文链接：https://kubernetes.io/blog/2023/01/12/protect-mission-critical-pods-priorityclass/
> 发布日期：2023-01-12
> 原文作者：Sunny Bhambhani (InfraCloud Technologies)

---

## 核心要点

- PriorityClass 是 `scheduling.k8s.io/v1` 下的集群级对象，把「名字」映射到 `-1000000000` 到 `1000000000` 之间的整数值，这个值决定 Pod 的相对优先级。
- 资源不足时，kube-scheduler 会**抢占**（preempt）低优先级 Pod，为高优先级 Pod 腾出位置；Pod 创建通常远快于新节点上线，所以抢占往往比等扩容更快。
- 未指定 `priorityClassName` 的 Pod 优先级为 **0**；`system-node-critical`（2000001000）高于 `system-cluster-critical`（2000000000），因为节点级需求不满足时集群级组件也无从运行。
- `globalDefault: true` 只影响**此后新建**的 Pod，不会追溯修改已在运行的 Pod；一个集群只能有一个全局默认 PriorityClass。
- 已经在运行的 Pod **不能**原地修改优先级，只能删除后重建——改 `priorityClassName` 后必须重建 Pod 才会生效。
- 优先级本身不强制约束，任何人都能改；要真正落地，需配合 ValidatingAdmissionPolicy，或用 Kyverno、Gatekeeper 这类准入 webhook 做校验。

## 导读

PriorityClass 是 Kubernetes 里最容易被忽略、又最直接影响「出故障时谁先死」的对象之一。默认情况下，kubelet 在节点资源紧张时驱逐 Pod 是「随机」的——它并不知道哪个 Pod 承载着生产流量、哪个是开发环境的实验品。PriorityClass 把这个决定权交回给你：既影响调度顺序（先给谁找节点），也影响驱逐顺序（先杀谁）。这篇译文完整翻译了作者用一个单节点集群做的实验：三个环境各一个 nginx Pod，资源不够时 prod 陷入 `Pending`，加上 PriorityClass 之后 scheduler 主动抢占 dev 的 Pod 把 prod 拉起来。文中还给出一套命名规范与「谁能改优先级」的治理建议。

---

Pod 优先级与抢占通过决定调度和驱逐的顺序，确保在资源紧张时关键业务 Pod 仍然在线。

Kubernetes 已被广泛采用，许多组织把它当作事实上的编排引擎，用来运行那些需要频繁创建和删除的工作负载。

因此，合理地调度 Pod 是确保应用 Pod 在 Kubernetes 集群中正常启动并运行的关键。本文深入探讨围绕资源管理的若干用例，借助 [PriorityClass](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#priorityclass) 对象保护关键业务或高优先级 Pod 不被驱逐，确保应用 Pod 处于运行状态并能对外提供服务。

## Kubernetes 中的资源管理

控制平面由多个组件构成，其中调度器（通常是内置的 [kube-scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/)）负责为 Pod 分配节点。

每当创建一个 Pod，它都会进入 "pending" 状态，之后调度器判断哪个节点最适合放置这个新 Pod。

在后台，调度器运行在一个无限循环中，寻找没有设置 `nodeName` 且[已具备调度条件](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-readiness/)的 Pod。对每一个需要调度的 Pod，调度器都会尝试决定它应该运行在哪个节点上。

如果调度器找不到任何合适的节点，Pod 就会一直停留在 pending 状态，这显然不理想。

#### 注意：

仅举几例，`nodeSelector`、`taints and tolerations`、`nodeAffinity`、基于可用资源（例如 CPU 与内存）的节点排名，以及其他若干条件，都会被用来决定 Pod 的放置位置。

下面的图（第 1 步到第 4 步）展示了这个请求流程：

![Pod 创建后进入 Pending，调度器先在队列中取出待调度 Pod，再过滤出可用节点、打分排序，最后绑定到得分最高的节点。](/images/posts/kubernetes/489-protect-mission-critical-pods-priorityclass/01-scheduling-flow.svg)

## 典型用例

下面是一些真实场景，其中可能需要对 Pod 的调度和驱逐进行控制。

1. 假设你计划部署的 Pod 很关键，而你又面临一些资源约束。一个例子是基础设施组件（比如 Grafana Loki）的 DaemonSet：Loki 的 Pod 必须在每个节点上先于其他 Pod 运行。在这种情况下，你可以通过手动找出并删除不需要的 Pod，或者给集群加一个新节点来保证资源可用。这两种做法都不合适：前者执行起来很繁琐，后者则要花时间和金钱。
2. 另一个用例是一个集群承载着下面这些环境及其对应优先级的 Pod：

   - 生产（`prod`）：最高优先级
   - 预生产（`preprod`）：中等优先级
   - 开发（`dev`）：最低优先级

   当集群资源消耗很高时，节点上的 CPU 和内存就会出现竞争。虽然集群级自动伸缩*可能*会加节点，但那需要时间。在等待期间，如果没有更多节点可以扩容，一些 Pod 就会停留在 Pending 状态，或者因为争抢资源而导致服务降级。如果 kubelet 确实要从节点上驱逐一个 Pod，那么这个驱逐是随机的，因为 kubelet 并不掌握「哪些 Pod 该驱逐、哪些该保留」的特殊信息。
3. 第三个例子是一个由队列应用或数据库支撑的微服务遇到资源紧张，结果队列或数据库被驱逐。这种情况下，在数据库恢复服务之前，其他所有服务都会变得毫无用处。

此外还可能有其他场景，需要你控制 Pod 的调度顺序或驱逐顺序。

## Kubernetes 中的 PriorityClass

PriorityClass 是 Kubernetes 中的一种集群级 API 对象，属于 `scheduling.k8s.io/v1` API 组。它包含 PriorityClass 名称（定义在 `.metadata.name`）与一个整数值（定义在 `.value`）之间的映射。这个值就是调度器用来判断 Pod 相对优先级的依据。

此外，当你用 kubeadm 或托管 Kubernetes 服务（例如 Azure Kubernetes Service）创建集群时，Kubernetes 会用 PriorityClass 保护运行在控制平面节点上的 Pod。这确保即使资源紧张，CoreDNS、kube-proxy 等关键集群组件也能够运行。

Pod 的这种可用性是通过一个特殊的 PriorityClass 实现的，它保证这些 Pod 处于运行状态，从而不影响整个集群。

```
$ kubectl get priorityclass
NAME                      VALUE        GLOBAL-DEFAULT   AGE
system-cluster-critical   2000000000   false            82m
system-node-critical      2000001000   false            82m
```

下图借助一个例子展示了它到底如何工作，具体细节会在后面的章节展开。

![prod Pod 找不到可容纳它的节点时，调度器不是干等，而是选中某个低优先级 Pod 作为牺牲者，驱逐后把位置让给高优先级 Pod。](/images/posts/kubernetes/489-protect-mission-critical-pods-priorityclass/02-preemption.svg)

> 💡 **译注**：为什么 `system-node-critical` 要比 `system-cluster-critical` 高一级？因为集群级组件（CoreDNS、kube-proxy）本身也是以 Pod 形式跑在节点上的，一旦节点级的关键需求（网络、存储、kubelet 自身）拿不到资源，这些集群级 Pod 即使被调度成功也运行不起来。所以优先级链必须从「节点能正常工作」开始往上叠，否则保护就是悬空的——这也是文档里那句话的意思：节点级需求没满足，集群关键 Pod 也无从工作。

### Pod 优先级与抢占

[Pod 抢占](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#preemption) 是 Kubernetes 的一项特性，允许集群基于优先级抢占 Pod（为了新的 Pod 而移除已有的 Pod）。[Pod 优先级](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#pod-priority)表示一个 Pod 在调度时相对其他 Pod 的重要程度。如果资源不足以运行当前所有 Pod，调度器会尝试驱逐低优先级的 Pod，而不是高优先级的 Pod。

此外，当一个健康的集群发生节点故障时，通常会抢占低优先级 Pod，为高优先级 Pod 在可用节点上腾出空间。即使集群能自动拉起新节点，这个过程也会发生——因为 Pod 的创建通常远快于新节点的启动。

### PriorityClass 的要求

在配置 PriorityClass 之前，有几件事需要考虑。

1. 决定需要哪些 PriorityClass。例如，按环境、按 Pod 类型、按应用类型等划分。
2. 你的集群的默认 PriorityClass 资源。没有 `priorityClassName` 的 Pod 会被视为优先级 0。
3. 为所有 PriorityClass 使用一致的命名约定。
4. 确保你的工作负载 Pod 使用了正确的 PriorityClass。

## PriorityClass 动手示例

假设有 3 个应用 Pod：一个用于 prod，一个用于 preprod，一个用于开发。下面是它们各自的示例 YAML 清单文件。

```
---
# development
apiVersion: v1
kind: Pod
metadata:
  name: dev-nginx
  labels:
    env: dev
spec:
  containers:
  - name: dev-nginx
    image: nginx
    resources:
      requests:
        memory: "256Mi"
        cpu: "0.2"
      limits:
        memory: ".5Gi"
        cpu: "0.5"
```

```
---
# preproduction
apiVersion: v1
kind: Pod
metadata:
  name: preprod-nginx
  labels:
    env: preprod
spec:
  containers:
  - name: preprod-nginx
    image: nginx
    resources:
      requests:
        memory: "1.5Gi"
        cpu: "1.5"
      limits:
        memory: "2Gi"
        cpu: "2"
```

```
---
# production
apiVersion: v1
kind: Pod
metadata:
  name: prod-nginx
  labels:
    env: prod
spec:
  containers:
  - name: prod-nginx
    image: nginx
    resources:
      requests:
        memory: "2Gi"
        cpu: "2"
      limits:
        memory: "2Gi"
        cpu: "2"
```

你可以用 `kubectl create -f <FILE.yaml>` 命令创建这些 Pod，然后用 `kubectl get pods` 命令查看它们的状态。你能看到它们是否已经启动、看起来是否准备好对外提供服务：

```
$ kubectl get pods --show-labels
NAME            READY   STATUS    RESTARTS   AGE   LABELS
dev-nginx       1/1     Running   0          55s   env=dev
preprod-nginx   1/1     Running   0          55s   env=preprod
prod-nginx      0/1     Pending   0          55s   env=prod
```

坏消息：生产环境的这个 Pod 仍然处于 Pending，没有在提供任何流量。

我们来看看到底为什么：

```
$ kubectl get events
...
...
5s          Warning   FailedScheduling   pod/prod-nginx      0/2 nodes are available: 1 Insufficient cpu, 2 Insufficient memory.
```

在这个例子里，只有一个工作节点，而这个节点的资源已经紧张了。

接下来看看，既然 prod 应该被赋予比其他环境更高的优先级，PriorityClass 能在这种情况下帮上什么忙。

## PriorityClass API

在根据这些需求创建 PriorityClass 之前，先看看一个 PriorityClass 的基础清单长什么样，并列出一些前置条件：

```
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: PRIORITYCLASS_NAME
value: 0 # any integer value between -1000000000 to 1000000000 
description: >-
  (Optional) description goes here!
globalDefault: false # or true. Only one PriorityClass can be the global default.
```

下面是 PriorityClass 的一些前置条件：

- PriorityClass 的名称必须是合法的 DNS 子域名。
- 当你创建自己的 PriorityClass 时，名称不应以 `system-` 开头，因为这些名字由 Kubernetes 保留（例如两个内置 PriorityClass 就用的是这类名字）。
- 它的绝对值应当在 -1000000000 到 1000000000（10 亿）之间。
- 更大的数值被 `system-cluster-critical`（此 Pod 对集群至关重要）与 `system-node-critical`（节点严重依赖此 Pod）这类 PriorityClass 占用。`system-node-critical` 的优先级高于 `system-cluster-critical`，因为一个集群关键 Pod 只有在它所在节点满足了所有节点级关键需求时才能好好工作。
- 有两个可选字段：
  - `globalDefault`：为 true 时，此 PriorityClass 会用于那些没有指定 `priorityClassName` 的 Pod。一个集群中只能存在一个 `globalDefault` 为 true 的 PriorityClass。如果没有任何 PriorityClass 的 globalDefault 被设为 true，那么所有未定义 `priorityClassName` 的 Pod 都会按 0 优先级处理（也就是最低优先级）。
  - `description`：一个字符串，写明有意义的说明，让别人知道什么情况下该用这个 PriorityClass。

#### 注意：

添加一个 `globalDefault` 为 `true` 的 PriorityClass，并不意味着它会对已经运行的 Pod 生效。它只适用于在该 PriorityClass 创建之后才出现的 Pod。

### 实际使用 PriorityClass

这里举个例子。接下来创建几个与环境相关的 PriorityClass：

```
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: dev-pc
value: 1000000
globalDefault: false
description: >-
  (Optional) This priority class should only be used for all development pods.
```

```
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: preprod-pc
value: 2000000
globalDefault: false
description: >-
  (Optional) This priority class should only be used for all preprod pods.
```

```
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: prod-pc
value: 4000000
globalDefault: false
description: >-
  (Optional) This priority class should only be used for all prod pods.
```

使用 `kubectl create -f <FILE.YAML>` 命令创建一个 pc，再用 `kubectl get pc` 检查它的状态。

```
$ kubectl get pc
NAME                      VALUE        GLOBAL-DEFAULT   AGE
dev-pc                    1000000      false            3m13s
preprod-pc                2000000      false            2m3s
prod-pc                   4000000      false            7s
system-cluster-critical   2000000000   false            82m
system-node-critical      2000001000   false            82m
```

新的 PriorityClass 已经就位。接下来需要在 Pod 清单或 Pod 模板（在 ReplicaSet 或 Deployment 中）里做一点小改动。换句话说，你需要在 `.spec.priorityClassName`（一个字符串值）中指定优先级类的名字。

先把之前的生产 Pod 清单文件改成已分配 PriorityClass 的版本，然后删除 Production Pod 并重新创建它。你无法为已经存在的 Pod 修改优先级类。

在我的集群里，我这样试了之后发生了下面这些事。起初改动看起来是成功的，Pod 状态也更新了：

```
$ kubectl get pods --show-labels
NAME            READY   STATUS    	RESTARTS   AGE   LABELS
dev-nginx       1/1     Terminating	0          55s   env=dev
preprod-nginx   1/1     Running   	0          55s   env=preprod
prod-nginx      0/1     Pending   	0          55s   env=prod
```

dev-nginx 这个 Pod 正在被终止。一旦它成功终止、并且腾出了足够 prod Pod 使用的资源，控制平面就能调度这个 prod Pod 了：

```
Warning   FailedScheduling   pod/prod-nginx    0/2 nodes are available: 1 Insufficient cpu, 2 Insufficient memory.
Normal    Preempted          pod/dev-nginx     by default/prod-nginx on node node01
Normal    Killing            pod/dev-nginx     Stopping container dev-nginx
Normal    Scheduled          pod/prod-nginx    Successfully assigned default/prod-nginx to node01
Normal    Pulling            pod/prod-nginx    Pulling image "nginx"
Normal    Pulled             pod/prod-nginx    Successfully pulled image "nginx"
Normal    Created            pod/prod-nginx    Created container prod-nginx
Normal    Started            pod/prod-nginx    Started container prod-nginx
```

三个环境的优先级差异最终落在一条数值阶梯上：

![系统级 PriorityClass 占据 20 亿量级，留给业务的空间在百万到亿级之间；示例里 prod 4000000 > preprod 2000000 > dev 1000000，未设置则为 0。](/images/posts/kubernetes/489-protect-mission-critical-pods-priorityclass/03-priority-ladder.svg)

## 强制执行

当你配置好 PriorityClass，它们就按你定义的样子存在。然而，对你的集群做改动的人（以及工具）可以自由设置任何 PriorityClass，或者干脆不设。不过，你可以借助 Kubernetes 的其他特性来确保你期望的优先级真的被应用。

作为一个 Alpha 特性，你可以定义 [ValidatingAdmissionPolicy](https://kubernetes.io/blog/2022/12/20/validating-admission-policies-alpha/) 和 ValidatingAdmissionPolicyBinding，例如让进入 `prod` 命名空间的 Pod 必须使用 `prod-pc` 这个 PriorityClass。再用另一个 ValidatingAdmissionPolicyBinding 确保 `preprod` 命名空间使用 `preprod-pc`，以此类推。在*任何*集群里，你都可以通过 validating admission webhook，使用 [Kyverno](https://kyverno.io/) 或 [Gatekeeper](https://open-policy-agent.github.io/gatekeeper/) 之类的外部项目来实施类似的控制。

无论用哪种方式，Kubernetes 都给了你选项，确保 PriorityClass 按你的意图被使用；或者退一步，在用户选了不合适的选项时给出[警告](https://open-policy-agent.github.io/gatekeeper/website/docs/violations/#warn-enforcement-action)。

## 小结

上面的示例及其事件展示了 Kubernetes 这项特性带来了什么，以及若干可以使用它的场景。再强调一次，它有助于确保关键业务 Pod 处于运行状态、能够对外提供服务，并在资源紧张时决定集群的行为。

它赋予你一定的能力，去决定 Pod 的调度顺序与[抢占](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#preemption)顺序。因此，你需要合理地定义 PriorityClass。例如，如果你用集群自动伸缩器按需添加节点，请确保它以 `system-cluster-critical` 这个 PriorityClass 运行。你不会想陷入这样的境地：自动伸缩器已经被抢占，再也没有新节点上线。

如果你有任何疑问或反馈，欢迎通过 [LinkedIn](http://www.linkedin.com/in/sunnybhambhani) 联系我。

---

## 总结

- **PriorityClass 同时影响调度与驱逐两个阶段**：调度时决定谁先拿到节点，资源不足时决定谁被抢占、谁被 kubelet 驱逐。
- **默认值很危险**：不写 `priorityClassName` 就是 0 优先级，在资源竞争中处于最底层；生产负载必须显式指定并统一命名。
- **`globalDefault` 不追溯**：它只对创建之后新建的 Pod 生效，已经在跑的 Pod 需要重建才会拿到新优先级。
- **改优先级必须重建 Pod**：Pod 的 `.spec.priorityClassName` 不可原地修改，滚动更新是唯一的落地方式。
- **抢占不是免费的**：被抢占的低优先级 Pod 会被终止并重新排队，对 dev/preprod 这类可中断环境可接受，对持有状态的服务则不适用。
- **优先级需要治理**：定义本身不构成强制，配合 ValidatingAdmissionPolicy、Kyverno 或 Gatekeeper 才能防止有人随意填一个大数字。
