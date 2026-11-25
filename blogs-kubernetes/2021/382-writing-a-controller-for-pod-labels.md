# 为 Pod 标签写一个控制器

> 原文标题：Writing a Controller for Pod Labels
> 原文链接：https://kubernetes.io/blog/2021/06/21/writing-a-controller-for-pod-labels/
> 发布日期：2021-06-21
> 原文作者：Arthur Busser（Padok）

---

## 核心要点

- Service 只能按 label 选 Pod，而同一个 ReplicaSet 里的 Pod label 完全相同，想精确引流到某一个 Pod 就必须自己动 label。
- mutating admission webhook 走不通：ReplicaSet 创建 Pod 时只发 `namePrefix`，真实 `name` 在 webhook 调用**之后**才由 API server 生成，webhook 里根本拿不到 Pod 名。
- 正确做法是写一个只 watch Pod 的 controller，在 Pod 落盘之后补上 `pod-name` label——StatefulSet 原生就是这么做的，但 Deployment / ReplicaSet 没有。
- 用 Operator SDK v1.4.2 加三条命令即可脚手架：`operator-sdk init`、`create api --kind=Pod --controller=true --resource=false`，得到 `controllers/pod_controller.go`。
- `Reconcile` 的实质是一个幂等循环：取对象、比较期望状态与实际状态、不同才写回；写回遇到 `Conflict` 或 `NotFound` 要 `Requeue` 重新走一遍。
- RBAC 要收紧到实际用到的动词：默认生成的 `create;update;patch;delete` 与 `pods/status`、`pods/finalizers` 权限对本文的 controller 都是多余的。

## 导读

这篇文章是一个完整的「从零写一个 Kubernetes controller」的实操记录，目标很小：给带特定 annotation 的 Pod 加一个值等于 Pod 名字的 label。小目标背后藏着几个容易踩的坑——为什么 admission webhook 拿不到 Pod 名、为什么 `Reconcile` 必须写成幂等的、为什么更新冲突要重新入队而不是重试。文中给出每一步的完整 Go 代码和真实运行日志，读完你可以照着它把一个 controller 跑在 KinD 上，并理解 `Reconcile` 里那几行错误处理为什么不能省。

---

[Operator](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/) 正被证明是在 Kubernetes 中运行有状态分布式应用的一个出色方案。像 [Operator SDK](https://sdk.operatorframework.io/) 这样的开源工具提供了构建可靠、可维护 operator 的方法，让扩展 Kubernetes、实现自定义调度变得更容易。

Kubernetes operator 在你的集群里运行复杂的软件。开源社区已经为 Prometheus、Elasticsearch、Argo CD 这类分布式应用构建了[许多 operator](https://operatorhub.io/)。即使在开源之外，operator 也能帮助为你的 Kubernetes 集群带来新功能。

一个 operator 由一组[自定义资源](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)和一组[控制器](https://kubernetes.io/docs/concepts/architecture/controller/)构成。控制器会监视 Kubernetes API 中特定资源的变化，并通过创建、更新或删除资源来做出反应。

Operator SDK 最适合用来构建功能完备的 operator。不过，你也可以用它来写单个控制器。这篇文章会带你用 Go 写一个 Kubernetes 控制器，给带有特定 annotation 的 Pod 添加一个 `pod-name` label。

## 为什么这件事需要一个控制器？

我最近参与的一个项目里，需要创建一个 Service，把流量路由到 ReplicaSet 中某个特定的 Pod。问题在于 Service 只能按 label 选择 Pod，而 ReplicaSet 里所有 Pod 的 label 都一样。解决这个问题有两条路：

1. 创建一个不带 selector 的 Service，直接管理该 Service 的 Endpoints 或 EndpointSlices。这样我们就需要写一个自定义控制器，把 Pod 的 IP 地址插进这些资源里。
2. 给 Pod 加一个取值唯一的 label，然后在 Service 的 selector 里使用这个 label。同样，我们需要写一个自定义控制器来添加这个 label。

控制器是一个跟踪一种或多种 Kubernetes 资源类型的控制循环。上面第 2 种方案里的控制器只需要跟踪 Pod，因此实现起来更简单。这就是我们要走的路线：写一个 Kubernetes 控制器，给 Pod 加上 `pod-name` label。

StatefulSet [原生就支持这件事](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#pod-name-label)：它给集合里每个 Pod 都加上 `pod-name` label。但如果我们不想用、或者不能用 StatefulSet 呢？

我们很少直接创建 Pod；多数时候用的是 Deployment、ReplicaSet 或其他高层资源。我们可以在 PodSpec 里指定要加到每个 Pod 上的 label，但只能写静态值，因此无法复制 StatefulSet 那种 `pod-name` label。

我们试过 [mutating admission webhook](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#mutatingadmissionwebhook)。任何人创建 Pod 时，webhook 就给这个 Pod 打上一个包含 Pod 名字的 label。令人失望的是，这行不通：并非所有 Pod 在被创建之前就已有名字。举例来说，ReplicaSet 控制器创建 Pod 时，发给 Kubernetes API server 的是 `namePrefix` 而不是 `name`。API server 会在把新 Pod 持久化到 etcd 之前生成一个唯一名字，但这个时机在调用我们的 admission webhook **之后**。所以在大多数情况下，mutating webhook 里拿不到 Pod 的名字。

下图是这段请求链路里各步骤的先后顺序，也是这个方案失败的原因：

{{< figure src="/images/posts/kubernetes/382-writing-a-controller-for-pod-labels/01-webhook-ordering.svg"
    caption="ReplicaSet 只发 namePrefix；admission 链在名字生成之前执行，所以 webhook 里 pod.Name 为空——只能等对象落盘之后再去补 label。" >}}

一旦 Pod 存在于 Kubernetes API 中，它基本就是不可变的，但我们仍然可以添加 label。甚至可以直接在命令行上做：

```
kubectl label my-pod my-label-key=my-label-value
```

我们需要 watch Kubernetes API 中所有 Pod 的变化，然后加上想要的 label。与其手动做，不如写一个控制器替我们完成。

> 💡 **译注**：为什么这个「只有名字」的 label 值得单独写一个 controller？因为它是把「不可变对象」变成「可被稳定寻址的个体」的最小手段。Service 的 selector、NetworkPolicy 的 podSelector、Prometheus 的 relabel 都只认 label；一旦某个 Pod 有了独一无二的 label，你就能在不引入 Service Mesh 或固定 IP 的前提下，把流量、策略、监控精确地钉在这一个 Pod 上。

## 用 Operator SDK 引导一个控制器

控制器是一个 reconciliation（调谐）循环：它从 Kubernetes API 读取资源的期望状态，并采取行动让集群的实际状态更接近期望状态。

为了尽可能快地写出这个控制器，我们使用 Operator SDK。如果你还没安装，请按照[官方文档](https://sdk.operatorframework.io/docs/installation/)操作。

```
$ operator-sdk version
operator-sdk version: "v1.4.2", commit: "4b083393be65589358b3e0416573df04f4ae8d9b", kubernetes version: "v1.19.4", go version: "go1.15.8", GOOS: "darwin", GOARCH: "amd64"
```

我们新建一个目录来写控制器：

```
mkdir label-operator && cd label-operator
```

接下来初始化一个新的 operator，之后往里面加一个控制器。为此需要指定一个 domain 和一个 repository。domain 作为自定义 Kubernetes 资源所属 group 的前缀。由于我们不打算定义自定义资源，domain 是什么并不重要。repository 则是我们要写的 Go module 的名字，按惯例就是你存放代码的仓库地址。

作为示例，下面是我执行的命令：

```
# Feel free to change the domain and repo values.
operator-sdk init --domain=padok.fr --repo=github.com/busser/label-operator
```

接下来需要创建一个新的控制器。这个控制器处理 Pod 而不是自定义资源，所以不需要生成资源代码。执行下面这条命令来脚手架出我们需要的代码：

```
operator-sdk create api --group=core --version=v1 --kind=Pod --controller=true --resource=false
```

现在我们有了一个新文件：`controllers/pod_controller.go`。这个文件里有一个 `PodReconciler` 类型，以及两个需要我们实现的方法。第一个是 `Reconcile`，目前长这样：

```
func (r *PodReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
    _ = r.Log.WithValues("pod", req.NamespacedName)

    // your logic here

    return ctrl.Result{}, nil
}
```

每当 Pod 被创建、更新或删除时，`Reconcile` 方法都会被调用。Pod 的名字与命名空间在方法收到的 `ctrl.Request` 参数里。

第二个方法是 `SetupWithManager`，目前长这样：

```
func (r *PodReconciler) SetupWithManager(mgr ctrl.Manager) error {
    return ctrl.NewControllerManagedBy(mgr).
        // Uncomment the following line adding a pointer to an instance of the controlled resource as an argument
        // For().
        Complete(r)
}
```

`SetupWithManager` 方法在 operator 启动时被调用。它的作用是告诉 operator 框架，我们的 `PodReconciler` 需要 watch 哪些类型。要使用 Kubernetes 内部所使用的同一个 `Pod` 类型，我们需要导入它的一部分代码。Kubernetes 的全部源码都是开源的，所以你可以在自己的 Go 代码里导入任意部分。完整的可用包列表可以在 Kubernetes 源码里找到，也可以[在 pkg.go.dev 上查看](https://pkg.go.dev/k8s.io/api)。要用到 Pod，我们需要 `k8s.io/api/core/v1` 包。

```
package controllers

import (
    // other imports...
    corev1 "k8s.io/api/core/v1"
    // other imports...
)
```

我们在 `SetupWithManager` 里使用 `Pod` 类型，告诉 operator 框架我们要 watch Pod：

```
func (r *PodReconciler) SetupWithManager(mgr ctrl.Manager) error {
    return ctrl.NewControllerManagedBy(mgr).
        For(&corev1.Pod{}).
        Complete(r)
}
```

继续之前，我们应该设置控制器所需的 RBAC 权限。在 `Reconcile` 方法上方有一些默认权限：

```
// +kubebuilder:rbac:groups=core,resources=pods,verbs=get;list;watch;create;update;patch;delete
// +kubebuilder:rbac:groups=core,resources=pods/status,verbs=get;update;patch
// +kubebuilder:rbac:groups=core,resources=pods/finalizers,verbs=update
```

我们并不需要所有这些。我们的控制器永远不会碰 Pod 的 status 或 finalizer，它只需要读取和更新 Pod。删掉多余的权限，只保留需要的：

```
// +kubebuilder:rbac:groups=core,resources=pods,verbs=get;list;watch;update;patch
```

现在可以开始写控制器的 reconciliation 逻辑了。

## 实现 reconciliation

下面是我们希望 `Reconcile` 方法做的事：

1. 用 `ctrl.Request` 里的 Pod 名字与命名空间，从 Kubernetes API 取出该 Pod。
2. 如果这个 Pod 带有 `add-pod-name-label` annotation，就给 Pod 加上 `pod-name` label；如果 annotation 不存在，则不加这个 label。
3. 更新 Kubernetes API 中的 Pod，把改动持久化。

先为 annotation 和 label 定义几个常量：

```
const (
    addPodNameLabelAnnotation = "padok.fr/add-pod-name-label"
    podNameLabel              = "padok.fr/pod-name"
)
```

reconciliation 函数的第一步，是从 Kubernetes API 取出我们要处理的 Pod：

```
// Reconcile handles a reconciliation request for a Pod.
// If the Pod has the addPodNameLabelAnnotation annotation, then Reconcile
// will make sure the podNameLabel label is present with the correct value.
// If the annotation is absent, then Reconcile will make sure the label is too.
func (r *PodReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
    log := r.Log.WithValues("pod", req.NamespacedName)

    /*
        Step 0: Fetch the Pod from the Kubernetes API.
    */

    var pod corev1.Pod
    if err := r.Get(ctx, req.NamespacedName, &pod); err != nil {
        log.Error(err, "unable to fetch Pod")
        return ctrl.Result{}, err
    }

    return ctrl.Result{}, nil
}
```

Pod 被创建、更新或删除时，我们的 `Reconcile` 方法都会被调用。在删除的情况下，对 `r.Get` 的调用会返回一个特定的错误。我们来导入定义该错误的包：

```
package controllers

import (
    // other imports...
    apierrors "k8s.io/apimachinery/pkg/api/errors"
    // other imports...
)
```

现在可以处理这个特定错误了——由于我们的控制器不关心已被删除的 Pod，可以显式忽略它：

```
    /*
        Step 0: Fetch the Pod from the Kubernetes API.
    */

    var pod corev1.Pod
    if err := r.Get(ctx, req.NamespacedName, &pod); err != nil {
        if apierrors.IsNotFound(err) {
            // we'll ignore not-found errors, since we can get them on deleted requests.
            return ctrl.Result{}, nil
        }
        log.Error(err, "unable to fetch Pod")
        return ctrl.Result{}, err
    }
```

接下来编辑 Pod，让动态 label 当且仅当 annotation 存在时才存在：

```
    /*
        Step 1: Add or remove the label.
    */

    labelShouldBePresent := pod.Annotations[addPodNameLabelAnnotation] == "true"
    labelIsPresent := pod.Labels[podNameLabel] == pod.Name

    if labelShouldBePresent == labelIsPresent {
        // The desired state and actual state of the Pod are the same.
        // No further action is required by the operator at this moment.
        log.Info("no update required")
        return ctrl.Result{}, nil
    }

    if labelShouldBePresent {
        // If the label should be set but is not, set it.
        if pod.Labels == nil {
            pod.Labels = make(map[string]string)
        }
        pod.Labels[podNameLabel] = pod.Name
        log.Info("adding label")
    } else {
        // If the label should not be set but is, remove it.
        delete(pod.Labels, podNameLabel)
        log.Info("removing label")
    }
```

最后，把更新后的 Pod 推给 Kubernetes API：

```
    /*
        Step 2: Update the Pod in the Kubernetes API.
    */

    if err := r.Update(ctx, &pod); err != nil {
        log.Error(err, "unable to update Pod")
        return ctrl.Result{}, err
    }
```

把更新后的 Pod 写回 Kubernetes API 时，存在一种风险：自我们第一次读取之后，这个 Pod 已经被更新或删除。编写 Kubernetes 控制器时应当记住，我们并不是集群里唯一的参与者。当这种情况发生时，最好的做法是从头开始 reconciliation，也就是重新入队这个事件。我们就这么做：

```
    /*
        Step 2: Update the Pod in the Kubernetes API.
    */

    if err := r.Update(ctx, &pod); err != nil {
        if apierrors.IsConflict(err) {
            // The Pod has been updated since we read it.
            // Requeue the Pod to try to reconciliate again.
            return ctrl.Result{Requeue: true}, nil
        }
        if apierrors.IsNotFound(err) {
            // The Pod has been deleted since we read it.
            // Requeue the Pod to try to reconciliate again.
            return ctrl.Result{Requeue: true}, nil
        }
        log.Error(err, "unable to update Pod")
        return ctrl.Result{}, err
    }
```

别忘了在方法末尾成功返回：

```
    return ctrl.Result{}, nil
}
```

就这样！现在可以在集群上运行这个控制器了。

下图把 `Reconcile` 的完整控制循环画了出来，包括两条重新入队的路径：

{{< figure src="/images/posts/kubernetes/382-writing-a-controller-for-pod-labels/02-reconcile-loop.svg"
    caption="Reconcile 是幂等的：期望状态与实际状态一致就直接返回；写回时遇到 Conflict 或 NotFound 说明世界变了，重新入队比就地重试更安全。" >}}

## 在集群上运行控制器

要在集群上运行我们的控制器，需要把 operator 跑起来。为此你只需要 `kubectl`。如果手头没有 Kubernetes 集群，我建议用 [KinD（Kubernetes in Docker）](https://kind.sigs.k8s.io/docs/user/quick-start/#installation)在本地起一个。

从本机运行 operator 只需要这一条命令：

```
make run
```

几秒之后，你应该能看到 operator 的日志。注意，我们的控制器的 `Reconcile` 方法对集群里已经在运行的所有 Pod 都被调用了一次。

让 operator 继续运行，在另一个终端里创建新的 Pod：

```
kubectl run --image=nginx my-nginx
```

operator 应该很快打印出一些日志，表明它对 Pod 的创建以及后续的状态变更做出了反应：

```
INFO    controllers.Pod no update required  {"pod": "default/my-nginx"}
INFO    controllers.Pod no update required  {"pod": "default/my-nginx"}
INFO    controllers.Pod no update required  {"pod": "default/my-nginx"}
INFO    controllers.Pod no update required  {"pod": "default/my-nginx"}
```

看看 Pod 的 label：

```
$ kubectl get pod my-nginx --show-labels
NAME       READY   STATUS    RESTARTS   AGE   LABELS
my-nginx   1/1     Running   0          11m   run=my-nginx
```

给 Pod 加上 annotation，让控制器知道要给它加我们的动态 label：

```
kubectl annotate pod my-nginx padok.fr/add-pod-name-label=true
```

注意控制器立刻做出了反应，在日志里多输出了一行：

```
INFO    controllers.Pod adding label    {"pod": "default/my-nginx"}
```

```
$ kubectl get pod my-nginx --show-labels
NAME       READY   STATUS    RESTARTS   AGE   LABELS
my-nginx   1/1     Running   0          13m   padok.fr/pod-name=my-nginx,run=my-nginx
```

太棒了！你刚刚成功写出了一个能为集群中资源添加动态值 label 的 Kubernetes 控制器。

控制器与 operator，无论大小，都可以成为你 Kubernetes 之旅的重要部分。现在写 operator 比以往任何时候都容易。可能性是无限的。

## 下一步？

如果你想更进一步，我建议先把你的控制器或 operator 部署到集群里。Operator SDK 生成的 `Makefile` 会完成大部分工作。

把 operator 部署到生产环境时，实现健壮的测试始终是个好主意。朝这个方向的第一步是写单元测试。[这份文档](https://sdk.operatorframework.io/docs/building-operators/golang/testing/)会指导你为自己的 operator 编写测试。我为刚才写的 operator 写了测试；所有代码都可以在[这个 GitHub 仓库](https://github.com/busser/label-operator)里找到。

## 如何了解更多？

[Operator SDK 文档](https://sdk.operatorframework.io/docs/)详细介绍了如何走得更远、实现更复杂的 operator。

在为更复杂的用例建模时，仅靠单个控制器去操作 Kubernetes 内置类型可能不够。你可能需要用[自定义资源定义（CRD）](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)和多个控制器来构建更复杂的 operator。Operator SDK 是帮你做到这一点的绝佳工具。

如果你想讨论 operator 的构建，欢迎加入 [Kubernetes Slack workspace](https://slack.k8s.io/) 里的 [#kubernetes-operator](https://kubernetes.slack.com/messages/kubernetes-operators) 频道！

---

## 总结

- **先判断「对象在什么时候才拥有你需要的信息」。** Pod 名字在 admission 之后才生成，所以任何「按名字打标」的需求都必须在对象落盘之后做，这是 controller 而不是 webhook 的活。
- **`Reconcile` 必须写成幂等的。** 它会被反复调用（创建、更新、状态变化、重新入队），因此每一步都要能基于「当前实际状态」重新得出结果，不能依赖上一次调用的内存状态。
- **`IsNotFound` 要当成正常分支，不是错误。** 删除事件也会触发 `Reconcile`，此时 `r.Get` 必然 404；把它当错误处理会让日志被无意义的失败刷满。
- **写回冲突的正确反应是重新入队。** `Conflict` 意味着你读到的是旧版本，`NotFound` 意味着对象已经消失；就地重试只会立刻再失败一次，`Requeue` 才能让控制器基于最新状态重新决策。
- **RBAC 按最小权限收紧。** 脚手架默认给的 `create;delete`、`pods/status`、`pods/finalizers` 对这个控制器都是无用的，留在那里只是扩大攻击面。
- **`--resource=false` 是这个模式的关键。** 只操作内置类型时不需要生成 CRD 代码，Operator SDK 依然能提供 manager、leader election、metrics 等框架能力。
