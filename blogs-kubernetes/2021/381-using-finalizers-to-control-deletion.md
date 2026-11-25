# 用 Finalizer 控制删除

> 原文标题：Using Finalizers to Control Deletion
> 原文链接：https://kubernetes.io/blog/2021/05/14/using-finalizers-to-control-deletion/
> 发布日期：2021-05-14
> 原文作者：Aaron Alpar（Kasten）

---

## 核心要点

- 一条 `kubectl delete` 打出 `deleted` 不等于对象已经消失：只要对象上还有 finalizer，Kubernetes 只会给它打上 `deletionTimestamp`，然后一直等下去。
- finalizer 本质上只是资源上的一个 key 列表，像 annotation 一样可以增删；它不指向任何代码，真正执行清理的是监听这个 key 的 controller。
- 对象卡在 `Terminating` 时，用 `patch` 移除 `metadata.finalizers` 即可让后台的删除流程完成——但先要弄清楚为什么有这个 finalizer。
- owner reference 由 name + UID 组成，把同一命名空间内的对象连成树；删父对象默认级联删子对象（`--cascade` 默认 `true`，kubectl v1.20 起默认为 `background`）。
- 传播策略三档：`Foreground` 先删子后删父（后序）、`Background` 先删父后删子（前序）、`Orphan` 忽略 owner reference；`propagationPolicy` 只能用自定义 API 调用指定，kubectl 命令行没有对应参数。
- 命名空间卡住时可 PUT `namespaces/<ns>/finalize` 清空 `spec.finalizers` 强制完成删除，但这会留下孤儿对象，属于有风险操作。

## 导读

「删了但没删掉」是 Kubernetes 新手最常撞上的一堵墙：`kubectl delete` 返回成功，`kubectl get` 里对象却一直停在 `Terminating`。这篇文章从对象生命周期讲起，把 finalizer（删除前的钩子）和 owner reference（对象之间的父子关系）这两套机制拆开，用 ConfigMap 和几条 shell 命令演示每一种组合的实际结果，然后说明传播策略如何决定树内对象的删除顺序。最后给出命名空间强制终结的做法与它的代价。读完你能诊断出任何一个卡住的删除到底卡在哪一环。

---

在 Kubernetes 里删除对象可能颇有挑战。你可能以为自己已经删掉了什么，结果发现它还在。日常运维中，敲一条 `kubectl delete` 然后祈祷一切顺利也许够用，但理解 Kubernetes 的 `delete` 命令如何工作，能帮你搞清楚为什么有些对象在删除之后仍然赖着不走。

在这篇文章里，我会看这些内容：

- 资源的哪些属性决定了删除行为
- finalizer 与 owner reference 如何影响对象删除
- 如何用传播策略改变删除的顺序
- 删除到底是怎么发生的，附带示例

为了简单，所有示例都用 ConfigMap 和基础 shell 命令来演示这个过程。我们会探究这些命令如何工作，并讨论在实际使用中会产生什么后果与结果。

## 基础的 `delete`

Kubernetes 提供了好几个命令，让你可以对对象做创建、读取、更新和删除。就本文而言，我们聚焦四个 `kubectl` 命令：`create`、`get`、`patch` 和 `delete`。

下面是基础 `kubectl delete` 命令的示例：

```
kubectl create configmap mymap
configmap/mymap created
```

```
kubectl get configmap/mymap
NAME    DATA   AGE
mymap   0      12s
```

```
kubectl delete configmap/mymap
configmap "mymap" deleted
```

```
kubectl get configmap/mymap
Error from server (NotFound): configmaps "mymap" not found
```

以 `$` 开头的 shell 命令后面跟的是它的输出。可以看到，我们先执行 `kubectl create configmap mymap`，创建空的 configmap `mymap`。接着 `get` 这个 configmap，证明它确实存在。然后删掉这个 configmap。再尝试 `get` 一次，会得到 HTTP 404 错误，说明这个 configmap 找不到了。

基础 `delete` 命令的状态图非常简单：

{{< figure src="/images/posts/kubernetes/381-using-finalizers-to-control-deletion/01-delete-states.svg"
    caption="没有 finalizer 时删除是一条直路：对象从 etcd 中移除，再 get 就是 404。" >}}

尽管这个操作很直白，但还有其他因素会干扰删除，包括 finalizer 和 owner reference。

## 理解 Finalizer

要说清 Kubernetes 里的资源删除，了解 finalizer 的工作原理会有帮助，也能帮你理解为什么有些对象删不掉。

finalizer 是资源上的一组 key，用于发出「删除前操作」的信号。它们控制资源的垃圾回收，其设计意图是提醒 controller：在移除某个资源之前需要执行哪些清理操作。不过，finalizer 并不一定指名要执行的代码；资源上的 finalizer 本质上只是一个 key 列表，跟 annotation 很像。和 annotation 一样，它们是可以被改动的。

你很可能遇到过的一些常见 finalizer 是：

- `kubernetes.io/pv-protection`
- `kubernetes.io/pvc-protection`

上面这两个 finalizer 用在 volume 上，防止意外删除。类似地，有些 finalizer 可以用来阻止任何资源被删除，但并不由任何 controller 管理。

下面这个自定义 configmap 没有任何额外属性，只包含一个 finalizer：

```
cat <<EOF | kubectl create -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: mymap
  finalizers:
  - kubernetes
EOF
```

configmap 的资源控制器并不知道该怎么处理 `kubernetes` 这个 finalizer key。我把这类 finalizer 称作 configmap 上的「死」finalizer，因为它通常是给 namespace 用的。下面是在尝试删除这个 configmap 时发生的事：

```
kubectl delete configmap/mymap &
configmap "mymap" deleted
jobs
[1]+  Running kubectl delete configmap/mymap
```

Kubernetes 会回报对象已被删除，但它并没有以传统意义被删除，而是处在删除的过程中。当我们再次尝试 `get` 这个对象时，会发现对象被修改了，多了一个 deletion timestamp。

```
kubectl get configmap/mymap -o yaml
apiVersion: v1
kind: ConfigMap
metadata:
  creationTimestamp: "2020-10-22T21:30:18Z"
  deletionGracePeriodSeconds: 0
  deletionTimestamp: "2020-10-22T21:30:34Z"
  finalizers:
  - kubernetes
  name: mymap
  namespace: default
  resourceVersion: "311456"
  selfLink: /api/v1/namespaces/default/configmaps/mymap
  uid: 93a37fed-23e3-45e8-b6ee-b2521db81638
```

简而言之，发生的事情是对象被**更新**了，而不是被删除了。因为 Kubernetes 看到对象上带有 finalizer，于是阻止了从 etcd 中移除该对象。deletion timestamp 表示删除请求已经发出，但只有当我们编辑对象并移除 finalizer 之后，删除才会真正完成。

下面演示用 `patch` 命令移除 finalizer。如果我们想删除一个对象，可以直接在命令行上 patch 它、去掉 finalizer。这样，后台正在跑的删除就会完成，对象也就被删掉了。再尝试 `get` 这个 configmap，它已经不在了。

```
kubectl patch configmap/mymap \
    --type json \
    --patch='[ { "op": "remove", "path": "/metadata/finalizers" } ]'
configmap/mymap patched
[1]+  Done  kubectl delete configmap/mymap

kubectl get configmap/mymap -o yaml
Error from server (NotFound): configmaps "mymap" not found
```

下面是 finalization 的状态图：

{{< figure src="/images/posts/kubernetes/381-using-finalizers-to-control-deletion/02-finalize-states.svg"
    caption="带 finalizer 的删除是两段式：先写 deletionTimestamp 把对象标成 Terminating，等 finalizer 列表被清空后才真正从 etcd 移除。" >}}

所以，如果你尝试删除一个带有 finalizer 的对象，它会一直停留在 finalization 阶段，直到 controller 移除了 finalizer key，或者你用 kubectl 把 finalizer 移除掉。一旦 finalizer 列表为空，对象才能真正被 Kubernetes 回收，并被放进队列、从 registry 中删除。

> 💡 **译注**：为什么 finalizer 要用「key 列表」这种看起来很不结构化的形式，而不是一个回调函数？因为 API server 不能执行任意代码。它只能观察到一个字符串列表，真正干活的是集群里另一个 controller：它 watch 到某对象带上了自己的 finalizer key，就去做外部资源清理（比如删掉云上的负载均衡器），做完再把 key 从列表里摘掉。这套设计的代价就是——controller 挂了，对象就永远删不掉。

## Owner References

owner reference 描述的是多组对象之间如何关联。它们是资源上的属性，用来指定对象之间的关系，因此整棵资源树都可以被删除。

当存在 owner reference 时，finalizer 规则会被一并处理。一条 owner reference 由 name 和 UID 组成。owner reference 连接的是同一命名空间内的资源，而且必须带上 UID 这条引用才能生效。Pod 通常带有指向其所属 replica set 的 owner reference。因此，当 deployment 或 stateful set 被删除时，其子 replica set 和 pod 也会在这个过程中被删除。

下面是一些关于 owner reference 及其工作方式的示例。在第一个例子里，我们先创建父对象，再创建子对象。结果是一个非常简单的 configmap，其中包含一条指向父对象的 owner reference：

```
cat <<EOF | kubectl create -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: mymap-parent
EOF
CM_UID=$(kubectl get configmap mymap-parent -o jsonpath="{.metadata.uid}")

cat <<EOF | kubectl create -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: mymap-child
  ownerReferences:
  - apiVersion: v1
    kind: ConfigMap
    name: mymap-parent
    uid: $CM_UID
EOF
```

在存在 owner reference 的情况下删除子对象，并不会删除父对象：

```
kubectl get configmap
NAME           DATA   AGE
mymap-child    0      12m4s
mymap-parent   0      12m4s

kubectl delete configmap/mymap-child
configmap "mymap-child" deleted

kubectl get configmap
NAME           DATA   AGE
mymap-parent   0      12m10s
```

在这个例子里，我们重新创建了上面那对父子 configmap。现在，当从父对象入手删除（而不是删子对象），并且子对象到父对象存在 owner reference 时，我们再 `get` configmap，会发现命名空间里一个都不剩：

```
kubectl get configmap
NAME           DATA   AGE
mymap-child    0      10m2s
mymap-parent   0      10m2s

kubectl delete configmap/mymap-parent
configmap "mymap-parent" deleted

kubectl get configmap
No resources found in default namespace.
```

总结一下，当存在从子对象指向父对象的 owner reference 时，删除父对象会自动删除子对象。这被称为 `cascade`（级联）。cascade 默认为 `true`，不过你可以用 `--cascade=orphan` 选项让 `kubectl delete` 删除对象并让它的子对象成为孤儿。*更新：从 kubectl v1.20 起，cascade 的默认值为 `background`。*

在下面的例子里，有一个父对象和一个子对象，注意 owner reference 依然在。如果我用 `--cascade=orphan` 删除父对象，父对象没了，子对象仍然存在：

```
kubectl get configmap
NAME           DATA   AGE
mymap-child    0      13m8s
mymap-parent   0      13m8s

kubectl delete --cascade=orphan configmap/mymap-parent
configmap "mymap-parent" deleted

kubectl get configmap
NAME          DATA   AGE
mymap-child   0      13m21s
```

`--cascade` 选项对应 API 中的传播策略（propagation policy），它让你可以改变树内对象的删除顺序。下面的例子通过 API 访问构造了一个自定义的删除 API 调用，使用 background 传播策略：

```
kubectl proxy --port=8080 &
Starting to serve on 127.0.0.1:8080

curl -X DELETE \
  localhost:8080/api/v1/namespaces/default/configmaps/mymap-parent \
  -d '{ "kind":"DeleteOptions", "apiVersion":"v1", "propagationPolicy":"Background" }' \
  -H "Content-Type: application/json"
{
  "kind": "Status",
  "apiVersion": "v1",
  "metadata": {},
  "status": "Success",
  "details": { ... }
}
```

注意，传播策略无法通过 kubectl 在命令行上指定。你必须用自定义的 API 调用来指定它。只要起一个 proxy，让你可以从客户端访问 API server，然后执行一条只带 URL 的 `curl` 命令来发起那个 `delete` 调用即可。

传播策略有三种不同的选项：

- `Foreground`：先删子对象，再删父对象（后序）
- `Background`：先删父对象，再删子对象（前序）
- `Orphan`：忽略 owner reference

下图对比了这三种顺序：

{{< figure src="/images/posts/kubernetes/381-using-finalizers-to-control-deletion/03-propagation.svg"
    caption="Foreground 让父对象等到所有子对象都被回收，所以在整个过程中父对象一直可见；Background 让父对象立刻消失，子对象的回收异步发生；Orphan 直接切断引用，子树留在原地。" >}}

请记住，当你删除对象且指定了 owner reference 时，finalizer 会在过程中被尊重。这可能导致整棵对象树持续存在，最终你得到的是一个部分完成的删除。此时，你必须去看对象上现存的 owner reference 以及任何 finalizer，才能搞清楚到底发生了什么。

> 💡 **译注**：为什么 `--cascade` 和 `propagationPolicy` 不是一回事？`--cascade` 是 kubectl 的客户端糖，只对「删这个对象」这一动作生效；而 `propagationPolicy` 是 `DeleteOptions` 里的字段，能被 controller 直接写进 API 调用。这也是为什么像 Argo CD、Operator 这类程序化删除只能走 API——它们在代码里构造 `DeleteOptions`，没法去 shell 里拼 kubectl 参数。

## 强制删除命名空间

有一种情况可能需要为一个命名空间强制执行 finalization。如果你已经删除了一个命名空间、并且清理掉了它下面的所有对象，但这个命名空间依然存在，那么可以通过更新命名空间的子资源 `finalize` 来强制完成删除。这会通知 namespace controller 需要从命名空间上移除 finalizer 并执行所有清理：

```
cat <<EOF | curl -X PUT \
  localhost:8080/api/v1/namespaces/test/finalize \
  -H "Content-Type: application/json" \
  --data-binary @-
{
  "kind": "Namespace",
  "apiVersion": "v1",
  "metadata": {
    "name": "test"
  },
  "spec": {
    "finalizers": null
  }
}
EOF
```

这个操作应当谨慎使用，因为它可能只删掉了命名空间，却把孤儿对象留在这个（现已不存在的）命名空间里——这对 Kubernetes 来说是一个令人困惑的状态。如果发生这种情况，可以手动重建该命名空间，有时孤儿对象会重新出现在刚刚创建的命名空间下面，从而允许你手动清理与恢复。

## 关键要点

如这些例子所示，finalizer 会妨碍在 Kubernetes 中删除资源，尤其当对象之间存在父子关系时。通常，在代码里加上 finalizer 是有原因的，因此你在手动删除它之前应该总是先调查清楚。owner reference 让你可以指定并移除整棵资源树，不过 finalizer 在这个过程中仍会被尊重。最后，传播策略可以通过自定义 API 调用来指定删除的顺序，让你掌握对象如何被删除的控制权。既然你对 Kubernetes 中的删除机制多了解了一些，我们建议你在自己的测试集群上动手试一试。

---

## 总结

- **`deleted` 是「请求已受理」，不是「对象已消失」。** 判断是否真的删掉，要看 `kubectl get` 是否 404，或者对象上是否还挂着 `deletionTimestamp`。
- **finalizer 是协调点，不是清理逻辑本身。** 它把「什么时候可以删」的决定权交给写它的 controller；因此卡在 `Terminating` 往往说明那个 controller 不在了，而不是 Kubernetes 出 bug。
- **强制摘 finalizer 之前先问为什么。** 直接 patch 掉 `metadata.finalizers` 会让外部资源（云盘、负载均衡器、DNS 记录）变成无人认领的孤儿，代价通常比多等几分钟大得多。
- **命名空间删除是递归的，因此最容易卡。** 它会等所有子对象清空；只要有一个对象带着某个已下线 controller 的 finalizer，整个 namespace 就会永远停在 `Terminating`。
- **传播策略与 `--cascade` 不是同一个概念。** 前者是 `DeleteOptions` 的字段，程序化删除必须用它；后者只是 kubectl 的便捷开关，且默认值在 v1.20 变过（`true` → `background`）。
- **一个自检习惯：** 生产环境的 CRD 如果自带 finalizer，就把对应 controller 的可用性纳入告警——它挂了不会影响业务流量，但会让所有删除操作静默堆积。
