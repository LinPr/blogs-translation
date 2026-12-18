# StatefulSet 的最小就绪秒数（minReadySeconds）

> 原文标题：Minimum Ready Seconds for StatefulSets
> 原文链接：https://kubernetes.io/blog/2021/08/27/minreadyseconds-statefulsets/
> 发布日期：2021-08-27

---

## 核心要点

- Kubernetes 1.22 为 `StatefulSet` 新增 `.spec.minReadySeconds`（alpha，受 `StatefulSetMinReadySeconds` feature gate 控制），补齐了 `Deployment`、`DaemonSet` 早已有的同一能力。
- 语义是「Pod 进入 `Running` 状态满 N 秒后才算 `Available`」，控制器据此更新状态里的 `status.availableReplicas` 计数器；默认值 0，即行为与旧版本一致。
- 它解决的是 `Ready` 不等于 `Available` 的场景：如 Prometheus + Alertmanager 这类需要完成状态转移的实例，以及云厂商 `LoadBalancer` 需要 10–15 秒传播规则的场景。
- 使用前提是 `kube-apiserver` 与 `kube-controller-manager` 同时打开 `--feature-gates=StatefulSetMinReadySeconds=true`，并用 v1.22 以上的 kubectl 观察。
- 该字段只影响 `Available` 判定与滚动更新的推进节奏，不改变 `Ready` 的定义，也不会延迟 Pod 接入流量。

## 导读

对 `Deployment` 和 `DaemonSet` 来说，`minReadySeconds` 早已是标准配置；`StatefulSet` 却一直缺席，导致「Pod Ready 就算 Available」这个假设在有状态服务上经常不成立。这篇文章讲清了两者的差别：Ready 是就绪探针的判断，Available 才是编排层认为「可以放心继续」的信号。文中用一个 Alertmanager 状态转移的例子和一个云负载均衡的例子说明为什么需要这段缓冲，然后给出控制器的实现逻辑和具体的开启步骤。读者读完能给自己的有状态负载加上这段安全余量。

---

本文介绍 `StatefulSet` 工作负载的「可用性（Availability）」概念，以及 Kubernetes 1.22 中为 `StatefulSet` 增加 `minReadySeconds` 配置的一项新 alpha 特性。

## 它解决了什么问题？

在 Kubernetes 1.22 发布之前，`StatefulSet` 的 `Pod` 一旦进入 `Ready` 状态，就被认为 `Available`、可以接收流量。对某些 `StatefulSet` 工作负载来说，情况并非如此。例如像 Prometheus 这样带多个 Alertmanager 实例的工作负载：只有当 Alertmanager 的状态转移完成后，它才应该被视为 `Available`，而不是在 `Pod` 处于 `Ready` 状态时就算。由于 `minReadySeconds` 增加了一段缓冲，状态转移有可能在 `Pod` 变为 `Available` 之前就已完成。虽然这并不是判断状态转移是否完成的万无一失的办法，但它给最终用户提供了一种途径，用来表达「希望在 `Pod` 被视为 `Available`、准备好服务请求之前再等一会儿」的意图。

`minReadySeconds` 的另一个用武之地是在云厂商上使用 `LoadBalancer` 类型的 `Services`。因为 `minReadySeconds` 在 `Pod` 变为 `Ready` 之后额外增加了延迟，它提供了缓冲时间，避免在轮换中过早杀掉旧 Pod、而新 Pod 还没真正出现在负载均衡后端。想象一下负载均衡在不健康路径下需要 10–15 秒来传播规则：如果你有 2 个副本，你会在第一个副本起来之后才去杀第二个副本，但实际上第一个副本此时还不可见，因为它尚未准备好服务请求。

所以总的来说，`StatefulSet` 中的「可用性」概念相当有用，这个特性有助于解决上述问题。`Deployments` 和 `DaemonSets` 早已具备这一特性，现在我们让 `StatefulSets` 也有了，从而给用户一致的工作负载体验。

下图示意了 `Ready` 与 `Available` 之间新增的那段缓冲：

![Pod 通过就绪检查后并不会立刻计入 availableReplicas，要再等 minReadySeconds 秒；StatefulSet 也才据此推进滚动更新。](/images/posts/kubernetes/396-minreadyseconds-statefulsets/01-ready-to-available.svg)

> 💡 **译注**：为什么 `Ready` 和 `Available` 要分成两个概念？`Ready` 回答的是「kubelet 视角下这个容器现在能不能接请求」，由 readinessProbe 决定，粒度是秒级甚至更细；`Available` 回答的是「编排器视角下这个 Pod 已经稳定可用了，可以把它算进副本数、可以继续推进滚动更新」。后者要覆盖就绪检查无法观测的东西——比如进程内的状态同步、外部负载均衡的规则传播、服务注册的生效延迟。`minReadySeconds` 就是让运维把自己的领域知识（「这类应用起来后还要 N 秒才能真干活」）注入到这个判定里。

## 它是怎么工作的？

StatefulSet 控制器同时监听 `StatefulSet` 以及与之关联的 `Pod`。当与该特性关联的 feature gate 打开后，StatefulSet 控制器会判断某个 `StatefulSet` 关联的特定 `Pod` 已经在 `Running` 状态停留了多久。

如果这个时长大于或等于最终用户在 `.spec.minReadySeconds` 字段中指定的时间，StatefulSet 控制器就会把这个 `Pod` 计入 `StatefulSet` 的 status 子资源中一个名为 `availableReplicas` 的字段。`StatefulSet` 状态里的 `status.availableReplicas` 是一个整数字段，跟踪处于 `Available` 状态的 Pod 数量。

## 我该怎么用？

要试用该特性，你需要准备以下内容：

- 下载并安装高于 v1.22.0 版本的 kubectl
- 在 `kube-apiserver` 和 `kube-controller-manager` 上通过命令行参数 `--feature-gates=StatefulSetMinReadySeconds=true` 打开 feature gate

`kube-apiserver` 和 `kube-controller-manager` 成功启动后，你就能在 status 里看到 `AvailableReplicas`，在 spec 里看到 `minReadySeconds`（默认值为 0）。

为任意 StatefulSet 指定 `minReadySeconds` 的值，然后就可以通过查看 `AvailableReplicas` 字段来检查 `Pods` 是否可用，命令是：
`kubectl get statefulset/<name_of_the_statefulset> -o yaml`

## 我如何了解更多？

- 阅读 KEP：[minReadySeconds for StatefulSets](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/2599-minreadyseconds-for-statefulsets#readme)
- 阅读文档：StatefulSet 的[最小就绪秒数](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#minimum-ready-seconds)
- 查阅 StatefulSet 的 [API 定义](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/stateful-set-v1/)

## 我如何参与？

请在 Slack 的 [#sig-apps](https://kubernetes.slack.com/archives/C18NZM5K9) 频道联系我们（如需邀请，请访问 <https://slack.k8s.io/>），或通过 SIG Apps 邮件列表联系：[kubernetes-sig-apps@googlegroups.com](mailto:kubernetes-sig-apps@googlegroups.com)

---

## 总结

- **两者的差别值得记住**：`Ready` 来自就绪探针（能不能接流量），`Available` 是编排层计数（能不能推进编排动作）。对无状态服务两者通常同时发生，对有状态服务往往差着好几秒。
- **典型适用对象**：需要完成内部状态转移的实例（Alertmanager、Prometheus）、启动后有长尾初始化过程的中间件、以及要用云 `LoadBalancer` 暴露的服务。
- **它只是缓冲，不是健康检查**：`minReadySeconds` 不校验任何应用内部信号，只是「时间到了就放行」。真正要确认状态转移完成，还得靠 readinessProbe 或应用自身的信号。
- **默认值 0 保持了向后兼容**：不写这个字段时行为与 1.21 完全一致，升级不会带来意外的滚动更新变慢。
- **打开方式有两个点**：`kube-apiserver` 与 `kube-controller-manager` 都要开同一个 gate，只开一边会看不到预期行为。
