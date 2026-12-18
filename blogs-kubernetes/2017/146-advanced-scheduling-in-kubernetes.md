# Kubernetes 中的高级调度

> 原文标题：Advanced Scheduling in Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/03/advanced-scheduling-in-kubernetes/
> 发布日期：2017-03-31
> 原文作者：Ian Lewis（Google）、David Oppenheimer（Google）

---

## 核心要点

- Kubernetes 1.6 把四项高级调度能力一起推进到 beta：node affinity/anti-affinity、taints and tolerations、pod affinity/anti-affinity、custom schedulers。
- node affinity/anti-affinity 是 1.0 起就有的 `nodeSelector` 的泛化，规则分 required（不满足就不调度）与 preferred（有则优先）两类，支持 In / NotIn / Exists / DoesNotExist / Gt / Lt 六种运算符。
- taints and tolerations 反过来从节点侧拒绝 Pod：`kubectl taint nodes node1 key=value:NoSchedule`，只有显式带对应 toleration 的 Pod 才能落上去。
- pod affinity/anti-affinity 按 Pod 之间的相对位置摆放，配合 `topologyKey` 可以实现同 zone 共存或同节点互斥；把 `podAffinity` 换成 `podAntiAffinity`、把 topologyKey 换成 `kubernetes.io/hostname` 即可翻转语义。
- custom scheduler 通过 Pod 的 `schedulerName` 接管调度：默认调度器会直接忽略该 Pod，让它一直 Pending 直到自定义调度器写入 Binding。

## 导读

这篇文章回答的是：默认调度器在什么情况下不够用，以及 1.6 给了哪些抓手。默认行为只保证「资源够、同集合尽量打散、利用率均衡」，但真实需求常常是「这些 Pod 只能落在有特殊硬件的机器上」「这两个服务必须同 zone」「这批节点只留给某组用户」。作者把四类能力分成两组来讲：前三类仍在默认调度器内生效，只是把约束表达得更细；第四类直接旁路默认调度器，把调度权交出去。文中给了每个特性的 YAML 片段和一段 Bash 写的最小自定义调度器，也点明了 beta 迁移的代价——从 alpha 升到 beta 是破坏性变更，旧配置需要改写。读完你能判断某个放置需求该用哪一类原语表达。

---

*编者按：本文是关于 Kubernetes 1.6 新特性的[深度文章系列](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)的一部分。*

Kubernetes 调度器的默认行为在大多数场景下都工作得很好——例如，它保证 Pod 只会被放到资源充足的节点上，它会把来自同一集合（[ReplicaSet](https://kubernetes.io/docs/user-guide/replicasets/)、[StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 等）的 Pod 尽量分散到不同节点上，它会尽量平衡各节点的资源利用率，等等。

但有时你就是想控制 Pod 如何被调度。例如，你可能想确保某些 Pod 只调度到带特殊硬件的节点上；或者想把通信频繁的服务放在一起；或者想把一组节点专门留给某批用户。归根结底，你对自己应用该如何调度与部署的了解，远远超过 Kubernetes 能了解的程度。因此 **[Kubernetes 1.6](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale) 提供了四项高级调度特性：node affinity/anti-affinity、taints and tolerations、pod affinity/anti-affinity，以及 custom schedulers**。这些特性在 Kubernetes 1.6 中都已进入 *beta*。

四类能力的定位差异如下图——前三个都在默认调度器内部生效，只是约束的维度不同；第四个则把调度权整体交出去：

![Kubernetes 1.6 的四类高级调度能力：节点亲和性从 Pod 侧挑节点，污点从节点侧排斥 Pod，Pod 亲和性约束 Pod 之间的相对位置，自定义调度器则直接旁路默认调度器。](/images/posts/kubernetes/146-advanced-scheduling-in-kubernetes/01-four-features.svg)

**Node Affinity/Anti-Affinity**

[Node Affinity/Anti-Affinity](https://kubernetes.io/docs/user-guide/node-selection/#node-affinity-beta-feature) 是给「调度器选择哪些节点」设定规则的一种方式。这个特性是 [nodeSelector](https://kubernetes.io/docs/user-guide/node-selection/#nodeselector) 的泛化，后者从 Kubernetes 1.0 起就已存在。规则用大家熟悉的概念来定义——节点上的自定义标签，以及 Pod 中指定的选择器——并且可以是 required 或 preferred，取决于你希望调度器多严格地执行它们。

required 规则必须被满足，Pod 才能调度到某个特定节点上。如果没有节点满足条件（再加上其他所有常规条件，例如节点上有足够的空闲资源满足 Pod 的资源请求），那么该 Pod 就不会被调度。required 规则在 `nodeAffinity` 的 `requiredDuringSchedulingIgnoredDuringExecution` 字段中指定。

例如，如果我们要求 Pod 调度到多 zone Kubernetes 集群中位于 `us-central1-a` 这个 GCE zone 的节点上，可以在 Pod spec 中指定下面这条亲和性规则：

```yaml
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
          - matchExpressions:
            - key: "failure-domain.beta.kubernetes.io/zone"
              operator: In
              values: ["us-central1-a"]
```

"IgnoredDuringExecution" 的意思是：如果节点的标签发生变化、亲和性规则不再被满足，Pod 仍会继续运行。未来计划提供 `requiredDuringSchedulingRequiredDuringExecution`，它会在 Pod 不再满足节点亲和性规则时立刻把 Pod 从节点上驱逐。

preferred 规则的意思是：如果有节点满足规则，它们会被优先选中；只有在没有可用的 preferred 节点时，才会选择非 preferred 的节点。你可以把「要求部署到 us-central1-a」改成「偏好部署到 us-central1-a」，只需把 Pod spec 改用 `preferredDuringSchedulingIgnoredDuringExecution`：

```yaml
  affinity:
    nodeAffinity:
      preferredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
          - matchExpressions:
            - key: "failure-domain.beta.kubernetes.io/zone"
              operator: In
              values: ["us-central1-a"]
```

节点反亲和性可以用否定运算符实现。例如，如果我们希望 Pod 避开 `us-central1-a`，可以这样写：

```yaml
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
          - matchExpressions:
            - key: "failure-domain.beta.kubernetes.io/zone"
              operator: NotIn
              values: ["us-central1-a"]
```

可以使用的合法运算符有 `In`、`NotIn`、`Exists`、`DoesNotExist`、`Gt` 和 `Lt`。

这个特性的其他用例包括：按节点的硬件架构、操作系统版本或特殊硬件来限制调度。Node affinity/anti-affinity 在 Kubernetes 1.6 中是 *beta*。

**Taints and Tolerations**

与之相关的一个特性是「[taints and tolerations](https://kubernetes.io/docs/user-guide/node-selection/#taints-and-toleations-beta-feature)」，它允许你给节点打上标记（taint），使得除非某个 Pod 显式「容忍（tolerate）」这个污点，否则不会有 Pod 调度到该节点上。与 node affinity/anti-affinity 从 Pod 侧标记不同，从节点侧标记特别适用于「集群里大多数 Pod 都应该避开这个节点」的场景。例如，你可能希望把 master 节点标记为只允许 Kubernetes 系统组件调度；或者把一组节点专门留给某批用户；或者让普通 Pod 远离带特殊硬件的节点，从而给需要这些硬件的 Pod 留出空间。

kubectl 命令可以给节点设置污点，例如：

```
kubectl taint nodes node1 key=value:NoSchedule
```

这会创建一个污点，使任何没有对应容忍（key 为 `key`、value 为 `value`、effect 为 `NoSchedule`）的 Pod 都无法调度到该节点上。（其他污点 effect 是 `PreferNoSchedule`，它是 `NoSchedule` 的偏好版本；以及 `NoExecute`，意思是污点应用时，任何正在该节点上运行的、不容忍该污点的 Pod 都会被驱逐。）要让对应的 Pod 容忍这个污点，需要在 PodSpec 中加上这样的 toleration：

```yaml
  tolerations:
  - key: "key"
    operator: "Equal"
    value: "value"
    effect: "NoSchedule"
```

除了在 Kubernetes 1.6 中把 taints and tolerations 推进到 *beta*，我们还引入了一个 *alpha* 特性：当节点出现网络分区之类的问题时，用 taints and tolerations 自定义 Pod 绑定在节点上的时长，而不是使用默认的五分钟。详见文档的[这一节](https://kubernetes.io/docs/user-guide/node-selection/#per-pod-configurable-eviction-behavior-when-there-are-node-problems-alpha-feature)。

**Pod Affinity/Anti-Affinity**

Node affinity/anti-affinity 让你根据节点标签来约束 Pod 可以运行在哪些节点上。但如果你想规定 Pod 之间应当如何相对摆放呢？例如在同一个服务内部分散或紧凑地摆放 Pod，或者相对于其他服务的 Pod 来摆放。这时可以用 [pod affinity/anti-affinity](https://kubernetes.io/docs/user-guide/node-selection/#inter-pod-affinity-and-anti-affinity-beta-feature)，它在 Kubernetes 1.6 中同样是 *beta*。

看一个例子。假设服务 S1 中有若干前端，它们与服务 S2 中的后端通信频繁（一种「南北向」的通信模式）。因此你希望这两个服务共处同一个云厂商 zone，但又不想手工挑选 zone——如果该 zone 故障，你希望 Pod 被重新调度到另一个（单一的）zone。可以用这样一条 pod affinity 规则来表达（假设你给这个服务的 Pod 打上 `service=S2` 标签，给另一个服务的 Pod 打上 `service=S1` 标签）：

```yaml
affinity:
    podAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
      - labelSelector:
          matchExpressions:
          - key: service
            operator: In
            values: ["S1"]
        topologyKey: failure-domain.beta.kubernetes.io/zone
```

与 node affinity/anti-affinity 一样，这里也有 `preferredDuringSchedulingIgnoredDuringExecution` 变体。

Pod affinity/anti-affinity 非常灵活。设想你剖析过服务的性能，发现 S1 的容器与 S2 的容器在同一个节点上时会相互干扰，也许是缓存干扰效应，也许是打满了网络链路。又或者出于安全考虑，你绝不想让 S1 与 S2 的容器共用节点。要实现这些规则，只需对上面的片段做两处改动——把 `podAffinity` 改成 `podAntiAffinity`，把 `topologyKey` 改成 `kubernetes.io/hostname`。

> 💡 **译注**：理解这四类原语的关键，是分清「谁挑谁」和「约束的维度在哪」。node affinity 是 Pod 挑节点（看节点标签），taints 是节点挑 Pod（看 Pod 有没有 toleration），pod affinity 既不看节点标签也不看 Pod 标签本身，而是看「已有哪些 Pod 落在那里」——`topologyKey` 决定了「那里」是 zone 还是单台主机。所以想表达「这两个服务必须同 zone」，用 podAffinity + zone；想表达「它们不能同机」，用 podAntiAffinity + hostname。

**Custom Schedulers**

如果 Kubernetes 调度器的各项特性还不能让你充分控制工作负载的调度，你可以把任意 Pod 子集的调度职责委派给自己的自定义调度器；这些调度器可以与默认调度器并存运行，也可以取而代之。[Multiple schedulers](https://kubernetes.io/docs/admin/multiple-schedulers/) 在 Kubernetes 1.6 中是 *beta*。

正常情况下，每个新 Pod 都由默认调度器调度。但如果你指定了自己自定义调度器的名字，默认调度器就会忽略该 Pod，让你的调度器把这个 Pod 调度到某个节点上。看一个例子。

这里有一个 Pod，我们在其中指定了 `schedulerName` 字段：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: nginx
  labels:
    app: nginx
spec:
  schedulerName: my-scheduler
  containers:
  - name: nginx
    image: nginx:1.10
```

如果我们创建这个 Pod 却没有部署自定义调度器，默认调度器会忽略它，它会一直处于 Pending 状态。所以我们需要一个自定义调度器，去查找并调度 `schedulerName` 字段为 `my-scheduler` 的 Pod。

自定义调度器可以用任何语言编写，简单或复杂皆可。下面是一个用 Bash 写的极简自定义调度器示例，它随机分配节点。注意你需要配合 `kubectl proxy` 运行它才能工作。

```bash
#!/bin/bash

SERVER='localhost:8001'

while true;
do
    for PODNAME in $(kubectl --server $SERVER get pods -o json | jq '.items[] | select(.spec.schedulerName == "my-scheduler") | select(.spec.nodeName == null) | .metadata.name' | tr -d '"')
    ;
    do
        NODES=($(kubectl --server $SERVER get nodes -o json | jq '.items[].metadata.name' | tr -d '"'))
        NUMNODES=${#NODES[@]}
        CHOSEN=${NODES[$[$RANDOM % $NUMNODES]]}
        curl --header "Content-Type:application/json" --request POST --data '{"apiVersion":"v1", "kind": "Binding", "metadata": {"name": "'$PODNAME'"}, "target": {"apiVersion": "v1", "kind": "Node", "name": "'$CHOSEN'"}}' http://$SERVER/api/v1/namespaces/default/pods/$PODNAME/binding/
        echo "Assigned $PODNAME to $CHOSEN"
    done
    sleep 1
done
```

四类能力在一次调度决策中的位置如下图——硬约束在 Filter 阶段一票否决，软偏好在 Score 阶段影响排序，而自定义调度器接管的是整条链路：

![一次调度的两个阶段：Filter 用 required 规则与资源余量筛出可调度节点集合，Score 用 preferred 规则与各种权重函数排序，最后 Binding 把 nodeName 写回 Pod 并交给 kubelet。node/pod affinity 的硬约束在 Filter，软偏好在 Score。](/images/posts/kubernetes/146-advanced-scheduling-in-kubernetes/02-schedule-path.svg)

**了解更多**

Kubernetes 1.6 的[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG.md#v160)里有关于这些特性的更多信息，包括如果你已经在使用其中一个或多个特性的 alpha 版本，该如何修改配置的细节（这是必须做的，因为从 alpha 迁移到 beta 对这些特性而言是破坏性变更）。

**致谢**

这里描述的特性，无论 alpha 还是 beta 形态，都是真正的社区协作成果，参与其中的工程师来自 Google、华为、IBM、Red Hat 等。

**参与进来**

在我们的每周[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)上发出你的声音：

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提出问题（或回答问题）
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 通过 [Slack](http://slack.k8s.io/) 与社区交流（频道 #sig-scheduling）

非常感谢大家的贡献。

---

## 总结

- 四类特性的分界线不在功能强弱，而在「约束写在哪一侧」：node affinity 写 Pod、taints 写节点、pod affinity 写「其他 Pod 的位置」，custom scheduler 写「由谁来做决定」。
- required 与 preferred 的区别，本质是 Filter 与 Score 的区别。required 不满足就没有候选节点，Pod 会一直 Pending；preferred 只影响排序，永远不会让 Pod 无解。
- `IgnoredDuringExecution` 是这组特性的共同前提：规则只在调度那一刻生效，之后节点标签变化不会触发驱逐。真正意义上的「持续满足」当时还只是计划中的 `requiredDuringSchedulingRequiredDuringExecution`。
- 自定义调度器最容易被忽略的成本是「默认调度器会完全跳过这些 Pod」：不部署对应调度器，Pod 就永远 Pending；部署了但没跑通 Binding，也是一样。
- 从 alpha 升到 beta 是破坏性变更，配置必须改写。这是 beta 阶段的常见代价——语义稳定下来之前，字段名会变。
