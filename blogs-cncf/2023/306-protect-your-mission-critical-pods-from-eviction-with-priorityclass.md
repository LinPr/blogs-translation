# 用 PriorityClass 保护你的关键业务 Pod 不被驱逐

> 原文标题：Protect your mission-critical pods from eviction with PriorityClass
> 原文链接：https://www.cncf.io/blog/2023/02/06/protect-your-mission-critical-pods-from-eviction-with-priorityclass/
> 发布日期：2023-02-06

---

## 核心要点

- `PriorityClass` 是 `scheduling.k8s.io/v1` 的集群级对象，把名字映射到一个 `-1000000000 ~ 1000000000` 的整数；未设置 `priorityClassName` 的 Pod 优先级为 0。
- 优先级不只是「排队顺序」，它直接决定**抢占**：资源不足时调度器会驱逐低优先级 Pod 来给高优先级 Pod 腾位置，节点故障时也是低优先级先被牺牲。
- 官方 demo 里三个 Pod 的 `requests` 分别是 256Mi/0.2、1.5Gi/1.5、2Gi/2，单节点装不下时 `prod-nginx` 卡在 Pending；给 prod 加上 `prod-pc`（4000000）后，`dev-nginx` 被 Preempted 并 Kill，prod 随即 Scheduled。
- 内置的 `system-node-critical`（2000001000）高于 `system-cluster-critical`（2000000000），占据 10 亿以上的取值空间——自定义 PriorityClass 不能以 `system-` 开头。
- 已存在的 Pod **无法修改**优先级，必须删除重建；`globalDefault: true` 也只对之后创建的 Pod 生效。
- PriorityClass 本身只是「声明」，不保证被使用：可以用 ValidatingAdmissionPolicy（alpha）或 Kyverno / Gatekeeper 的 validating admission webhook 强制命名空间只能选特定类。

## 导读

Kubernetes 默认的调度是「尽力而为」：资源不够，后来的 Pod 就排队等着，谁先被驱逐也说不准。这篇文章用一个可复现的小实验说明：单节点上 dev / preprod / prod 三个 Pod 装不下时，prod 会一直 Pending；而一旦给 prod 声明了更高的 PriorityClass，dev 会被主动杀掉让位。全文逐步走过调度器的工作方式、三个真实业务场景、PriorityClass 的字段约束与 hands-on 步骤，最后落到「怎么强制团队真的用上它」。读完你能给关键业务 Pod 加一道成本几乎为零的保护。

---

Kubernetes 已被广泛采用，许多组织把它当作事实上的编排引擎，用来运行那些需要频繁创建和删除的工作负载。

因此，Pod 的合理调度是确保应用 Pod 在 Kubernetes 集群中无故障运行的关键。本文深入探讨围绕资源管理的用例，借助 [PriorityClass](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#priorityclass) 对象来保护关键业务或高优先级 Pod 不被驱逐，并确保应用 Pod 持续运行、正常提供服务。

## Kubernetes 中的资源管理

控制面由多个组件构成，其中调度器（通常是内置的 [kube-scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/)）负责为 Pod 分配节点。

每当创建 Pod，它会进入「pending」状态，随后调度器判断哪个节点最适合放置这个新 Pod。

在后台，调度器作为一个无限循环运行，寻找没有设置 `nodeName`、且[已具备调度条件](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-readiness/)的 Pod。对每个需要调度的 Pod，调度器都要决定应由哪个节点来运行它。

如果调度器找不到任何节点，Pod 就会停留在 pending 状态，这并不理想。

***注意：** 仅举几例，`nodeSelector`、`taints and tolerations`、`nodeAffinity`、基于可用资源（例如 CPU 和内存）的节点排名，以及其他若干条件，都会被用来决定 Pod 的落点。*

下图从第 1 点到第 4 点解释了请求流程：

```
   ┌────────────────────────────────────────────────────────────┐
   │ ① 创建 Pod：还没有 nodeName，状态 Pending                  │
   └──────────────────────────────┬─────────────────────────────┘
                                  │
                                  ▼
   ┌────────────────────────────────────────────────────────────┐
   │ ② Filter：resources / taint / nodeAffinity / nodeSelector  │
   │    Score ：可用资源多、负载低的节点优先                    │
   └──────────────────────────────┬─────────────────────────────┘
                                  │
                                  ▼
   ┌────────────────────────────────────────────────────────────┐
   │ ③ 有可行节点 → 写入 Pod 的 nodeName（Bind）                │
   │    没有可行节点 → Pod 继续停在 Pending                     │
   └──────────────────────────────┬─────────────────────────────┘
                                  │
                                  ▼
   ┌────────────────────────────────────────────────────────────┐
   │ ④ 该节点的 kubelet 拉镜像、建容器，Pod 变 Running          │
   └────────────────────────────────────────────────────────────┘
```

第 ① 步 Pod 被创建但还没有 `nodeName`；第 ② 步调度器完成 Filter/Score 两个阶段；第 ③ 步把选中的节点写回 Pod 的 `nodeName`；第 ④ 步该节点上的 kubelet 才开始真正创建容器。注意调度器本身并不启动容器，它只做「贴标签」这一步。

## 典型用例

以下是一些真实场景，其中需要对 Pod 的调度与驱逐加以控制。

1. 假设你要部署的 Pod 很关键，而资源又比较紧张。一个例子是[基础设施组件（如 Grafana Loki）的 DaemonSet](https://www.infracloud.io/blogs/grafana-loki-log-monitoring-alerting/)。Loki 的 Pod 必须先于其他 Pod 在每个节点上运行。这种情况下，你可以通过手工找出并删除不需要的 Pod、或给集群加一个新节点来保证资源可用。两种做法都不理想：前者执行起来繁琐，后者则要花时间和金钱。
2. 另一个用例是同一个集群承载了如下环境及其对应优先级：—— 生产（`prod`）：最高优先级 —— 预生产（`preprod`）：中等优先级 —— 开发（`dev`）：最低优先级

   当集群资源消耗很高时，节点上的 CPU 与内存就会产生竞争。虽然集群级自动扩缩容*可能*会加节点，但那需要时间。在此期间，如果没有更多节点可扩，一些 Pod 可能停留在 Pending 状态，或者服务因资源竞争而退化。如果 kubelet 真从节点上驱逐了某个 Pod，这个驱逐是随机的——因为 kubelet 并不掌握哪些 Pod 该驱逐、哪些该保留的特殊信息。
3. 第三个例子可能是一个由队列应用或数据库支撑的微服务遇到资源紧张，结果队列或数据库被驱逐。这种情况下，在其他服务能够重新访问数据库之前，它们全都会变得毫无用处。

还可能有其他场景需要你控制 Pod 的调度顺序或驱逐顺序。

## Kubernetes 中的 PriorityClass

PriorityClass 是 Kubernetes 中的一个集群级 API 对象，属于 `scheduling.k8s.io/v1` API 组。它包含 PriorityClass 名字（定义在 `.metadata.name`）与一个整数值（定义在 `.value`）之间的映射。这个值代表调度器用来判断 Pod 相对优先级的依据。

此外，当你用 kubeadm 或[托管 Kubernetes 服务](https://www.infracloud.io/managed-services-kubernetes/)（例如 Azure Kubernetes Service）创建集群时，Kubernetes 会用 PriorityClass 保护运行在控制面节点上的 Pod。这确保 CoreDNS、kube-proxy 这类关键集群组件在资源紧张时仍能运行。

Pod 的这种可用性是通过一个特殊的 PriorityClass 实现的，它确保这些 Pod 持续运行，且整体集群不受影响。

```
$ kubectl get priorityclass
NAME                      VALUE        GLOBAL-DEFAULT   AGE
system-cluster-critical   2000000000   false            82m
system-node-critical      2000001000   false            82m
```

后文的动手示例会用一个具体例子展示它究竟如何工作。

### Pod 优先级与抢占

[Pod 抢占](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#preemption)是 Kubernetes 的一个特性，允许集群基于优先级抢占 Pod（为新的 Pod 移除一个已存在的 Pod）。[Pod 优先级](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#pod-priority)表示在调度时一个 Pod 相对其他 Pod 的重要程度。如果没有足够资源运行当前所有 Pod，调度器会优先驱逐低优先级 Pod，而不是高优先级 Pod。

此外，当一个健康的集群发生节点故障时，通常是低优先级 Pod 被抢占，以便在可用节点上给高优先级 Pod 腾出空间。即便集群能自动拉起新节点也会如此——因为创建 Pod 通常比拉起新节点快得多。

> 💡 **译注**：这里的关键区分是「调度」与「抢占」两件事。调度是「这个 Pod 放哪」，抢占是「放不下时牺牲谁」。抢占触发后受害者并不会优雅退出——进入 Terminating 后有一段默认 30 秒的宽限期，这段时间里高优先级 Pod 仍在 Pending。所以优先级解决的是「谁先活」，不是「零中断」；真正要求零中断的组件还得靠 PDB + 多副本。

### PriorityClass 的前提要求

在设置 PriorityClass 之前，有几件事需要考虑。

1. 决定需要哪些 PriorityClass。例如按环境、按 Pod 类型、按应用类型等划分。
2. 你集群的默认 PriorityClass。没有 `priorityClassName` 的 Pod 会被当作优先级 0。
3. 为所有 PriorityClass 使用一致的命名约定。
4. 确保工作负载的 Pod 真的运行在正确的 PriorityClass 下。

## PriorityClass 动手示例

假设有三个应用 Pod：一个用于 prod，一个用于 preprod，一个用于开发。下面是各自的三份示例 YAML manifest。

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

你可以用 `kubectl create -f <FILE.yaml>` 命令创建这些 Pod，然后用 `kubectl get pods` 检查状态，看看它们是否已就绪、能否对外提供服务：

```
$ kubectl get pods --show-labels
NAME            READY   STATUS    RESTARTS   AGE   LABELS
dev-nginx       1/1     Running   0          55s   env=dev
preprod-nginx   1/1     Running   0          55s   env=preprod
prod-nginx      0/1     Pending   0          55s   env=prod
```

坏消息。生产环境的 Pod 仍然是 Pending，没有处理任何流量。

来看看为什么：

```
$ kubectl get events
...
...
5s          Warning   FailedScheduling   pod/prod-nginx      0/2 nodes are available: 1 Insufficient cpu, 2 Insufficient memory.
```

在这个例子里，只有一个 worker 节点，而这个节点的资源已经紧张。

现在看看在这种情况下 PriorityClass 如何帮忙——毕竟 prod 应当获得比其他环境更高的优先级。

## PriorityClass API

在按这些需求创建 PriorityClass 之前，先看看一个基础的 PriorityClass manifest 长什么样，并列出一些前置条件：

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

以下是 PriorityClass 的一些前置条件：

- PriorityClass 的名字必须是合法的 DNS 子域名。
- 自己创建 PriorityClass 时，名字不应以 `system-` 开头，因为这些名字被 Kubernetes 保留（例如两个内置 PriorityClass 就使用了它们）。
- 其绝对值应在 -1000000000 到 1000000000（10 亿）之间。
- 更大的数字被 `system-cluster-critical`（该 Pod 对集群至关重要）与 `system-node-critical`（节点严重依赖该 Pod）这类 PriorityClass 占用。`system-node-critical` 的优先级高于 `system-cluster-critical`，因为一个 cluster-critical 的 Pod 只有在其所在节点的所有节点级关键需求都被满足时才能正常工作。
- 有两个可选字段：
  - `globalDefault`：为 true 时，该 PriorityClass 用于那些没有指定 `priorityClassName` 的 Pod。一个集群中只能存在一个 `globalDefault` 为 true 的 PriorityClass。

    如果没有 `globalDefault` 设为 true 的 PriorityClass，所有未定义 `priorityClassName` 的 Pod 都将被视为优先级 0（即最低优先级）。
  - `description`：一个有意义的字符串，让人们知道何时该使用这个 PriorityClass。

***注意：** 添加一个 `globalDefault` 为 `true` 的 PriorityClass 并不意味着它会同样作用于那些已经在运行的 Pod。它只对 PriorityClass 创建之后才出现的 Pod 生效。*

### PriorityClass 实战

这里有个例子。接下来创建一些针对具体环境的 PriorityClass：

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

用 `kubectl create -f <FILE.YAML>` 命令创建 PriorityClass，用 `kubectl get pc` 检查其状态。

```
$ kubectl get pc
NAME                      VALUE        GLOBAL-DEFAULT   AGE
dev-pc                    1000000      false            3m13s
preprod-pc                2000000      false            2m3s
prod-pc                   4000000      false            7s
system-cluster-critical   2000000000   false            82m
system-node-critical      2000001000   false            82m
```

新的 PriorityClass 已经就位。接下来需要对 Pod manifest 或 Pod 模板（在 ReplicaSet 或 Deployment 中）做一点小改动。换句话说，你需要在 `.spec.priorityClassName` 指定优先级类名（一个字符串值）。

先更新刚才的生产 Pod manifest 文件，为它分配 PriorityClass，然后删除生产 Pod 并重新创建。你无法为一个已存在的 Pod 修改优先级类。

在我的集群里试这个操作时，发生的事情如下。首先，改动看起来成功了，Pod 状态已更新：

```
$ kubectl get pods --show-labels
NAME            READY   STATUS    	RESTARTS   AGE   LABELS
dev-nginx       1/1     Terminating	0          55s   env=dev
preprod-nginx   1/1     Running   	0          55s   env=preprod
prod-nginx      0/1     Pending   	0          55s   env=prod
```

dev-nginx 这个 Pod 正在被终止。一旦它成功终止、且腾出足够资源给 prod Pod，控制面就能调度 prod Pod：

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

下面这张图把这个抢占过程串起来：

```
   ┌──────────────────────────────────────────────────────┐
   │ ① prod-nginx 带上 prod-pc(4000000) 重建              │
   │    → FailedScheduling：cpu / memory 不足             │
   └───────────────────────────┬──────────────────────────┘
                               │
                               ▼
   ┌──────────────────────────────────────────────────────┐
   │ ② 算抢占代价：唯一候选 dev-nginx（优先级 0）         │
   │    低于 prod 的 4000000，可以抢                      │
   └───────────────────────────┬──────────────────────────┘
                               │
                               ▼
   ┌──────────────────────────────────────────────────────┐
   │ ③ Preempted → Killing：dev-nginx 停容器，进入宽限期  │
   └───────────────────────────┬──────────────────────────┘
                               │
                               ▼
   ┌──────────────────────────────────────────────────────┐
   │ ④ Scheduled to node01 → Pulling → Created → Started  │
   │    prod-nginx 变成 Running                           │
   └──────────────────────────────────────────────────────┘
```

注意第 ③ 步与第 ④ 步之间存在时间差：dev-nginx 从 Terminating 到资源真正释放不是瞬时的，prod-nginx 会在这段时间继续保持 Pending。

## 强制实施

当你设置好 PriorityClass，它们就以你定义的形式存在。然而，对你的集群做改动的人（以及工具）可以自由选择任意 PriorityClass，或者完全不设置 PriorityClass。不过，你可以借助其他 Kubernetes 特性来确保你想要的优先级真的被应用。

作为一项 alpha 特性，你可以定义 [ValidatingAdmissionPolicy](https://kubernetes.io/blog/2022/12/20/validating-admission-policies-alpha/) 与 ValidatingAdmissionPolicyBinding，例如让进入 `prod` 命名空间的 Pod 必须使用 `prod-pc` 这个 PriorityClass。再用另一个 ValidatingAdmissionPolicyBinding 确保 `preprod` 命名空间使用 `preprod-pc`，以此类推。在*任何*集群中，你都可以通过 validating admission webhook，用 [Kyverno](https://kyverno.io/) 或 [Gatekeeper](https://open-policy-agent.github.io/gatekeeper/) 这类外部项目来实施类似的控制。

无论你用什么方式，Kubernetes 都给了你选项，确保 PriorityClass 按你的期望被使用，或者至少当用户选了不合适的选项时[给出警告](https://open-policy-agent.github.io/gatekeeper/website/docs/violations/#warn-enforcement-action)。

## 小结

上面的例子及其事件展示了这个 Kubernetes 特性带来的能力，以及若干可以使用它的场景。再强调一次：它有助于确保关键业务 Pod 持续运行、能够处理流量，并在资源紧张时决定集群的行为。

它赋予你一定的权力，去决定 Pod 的调度顺序与[抢占](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/#preemption)顺序。因此，你需要合理地定义 PriorityClass。例如，如果你有按需加节点的集群自动扩缩容组件，请务必让它以 `system-cluster-critical` 这个 PriorityClass 运行。你肯定不希望出现自动扩缩容组件自己被抢占、结果没有新节点上线的局面。

如果你有任何疑问或反馈，欢迎通过 [LinkedIn](http://www.linkedin.com/in/sunnybhambhani) 联系我。

想要采用云原生与 Kubernetes 技术栈？了解为什么这么多初创公司和企业都信任 InfraCloud，把它作为 [Kubernetes 咨询服务的首选供应商](https://www.infracloud.io/kubernetes-consulting-partner/)来推进 Kubernetes 落地。

---

## 总结

- **优先级决定两件事**：调度时的相对排序，以及资源不足时谁被抢占。两者由同一个 `value` 驱动，不需要额外配置。
- **取值有边界**：自定义 PriorityClass 的绝对值必须落在 ±10 亿之内，10 亿以上留给内置的 `system-cluster-critical` / `system-node-critical`，且自定义名字不能用 `system-` 前缀。
- **改优先级只能重建**：Pod 的 `priorityClassName` 不可原地修改；`globalDefault: true` 同样只对新 Pod 生效，别指望改配置能影响存量工作负载。
- **最容易被忽略的坑**：自动扩缩容组件（cluster autoscaler）自己没有足够优先级时，可能先被抢占，导致「本来要加节点却没人加了」的死局，务必给它 `system-cluster-critical`。
- **声明不等于强制**：PriorityClass 只是可用选项，团队仍可用任意或空值。生产环境建议用 Kyverno / Gatekeeper 的 validating webhook 按命名空间约束，或用 ValidatingAdmissionPolicy（alpha）做原生校验。
- **一句话**：优先级是零成本的可用性保险，但它保的是「谁先活」而不是「不中断」——真正的高可用仍需多副本与 PDB。
