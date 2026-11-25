# 云原生可观测性必知的 Kubernetes API，第三部分：Events API 与 API Watcher

> 原文标题：The top Kubernetes APIs for cloud-native observability, part 3: the Kubernetes Events API and API Watchers
> 原文链接：https://www.cncf.io/blog/2020/12/10/the-top-kubernetes-apis-for-cloud-native-observability-part-1-the-kubernetes-metrics-service-container-apis-3/
> 发布日期：2020-12-10
> 原文作者：Caleb Hailey（Sensu CEO）

---

## 核心要点

- Events 是 Kubernetes 的一等资源，带完整的 metadata 与 status；`kubectl describe pod` 输出底部那一段就是它，所以「命令行里能看到的」理论上都能用观测工具采集。
- Events API 的主要麻烦不是拿不到，而是**太多**：Normal 事件会随规模迅速淹没信号，必须用 field selector 按 type 或 involved object 过滤。
- 一次 Deployment 扩缩容会在 ReplicaSet、Pod、Service 上产生大量 Normal 事件，这些不代表故障；真正的信号集中在 Warning（如 `ImagePullFailure`、`CrashLoopBackOff`）。
- Watcher 严格说不是 API，而是 API 的一种能力：对任意资源（单个实例或集合）返回 `ADDED` / `MODIFIED` / `DELETED` 变更通知。
- list 是带版本号的资源，`resourceVersion` 参数让 Watcher 能续接上一次看到的状态，从而做增量而不是全量轮询。
- 结论：如果你的可观测性方案里还没有采集 Kubernetes Events，这是优先级最高的一项补课——因为 kubectl 拿到的和 API 拿到的，本来就是同一份数据。

## 导读

这是该系列五篇的收尾篇，专讲两个最容易被忽略却又最实用的入口：Events API 与 API Watcher。作者先论证「events 是一等资源」，所以 kubectl 能看到的故障线索（镜像拉取失败、反复崩溃）在 API 层面同样可得，只是默认混在大量 Normal 事件里。接着他把 Watcher 定位成「变更通知机制」而非独立 API，并解释 `resourceVersion` 如何让增量观察成立。结尾回到一个观点：当你依赖 kubectl 命令来排障时，那恰恰说明你的可观测性策略有缺口。读完之后，你应该能把 kubectl 的排障路径翻译成可自动化的采集路径。

---

欢迎来到 Kubernetes 可观测性 API 系列第三部分！到目前为止，我们讲过了 Kubernetes metrics、Service、容器、Pod 与 Downward API。在这最后一篇里，我会讲 Kubernetes Events API 与 API Watcher，并在收尾时重申一件事：做任何操作都需要可见性——以及哪些线索说明你的可观测性策略存在缺口。

### Kubernetes Events API

- Kubernetes 的一等资源
- 记录资源状态变更、错误与其他系统消息
- 就是 `kubectl describe` 输出里你看到的那部分

在 Kubernetes 里，[events 是一等资源](https://kubernetes.io/docs/tasks/debug-application-cluster/events-stackdriver/)。它告诉你集群或某个 namespace 内部正在发生什么，例如调度器做了什么决定、某些 Pod 为什么被从节点上驱逐。

如果你在 Kubernetes 环境里已经有监控或可观测性方案，你可能已经见过这个 API 的数据；如果你在 Kubernetes 里排查过部署问题，那你肯定见过。只要你用过 `kubectl describe pod`，输出底部就有相关事件，这些信息正是从 Events API 取的。

与所有其他一等资源一样，events 也有**metadata**与**status**信息。Events 为其他资源记录状态变更、错误与其他系统消息。这些 API 里的消息与属性可以回答「这次失败的原因是什么」「为什么会坏」这类问题——而这恰恰是我们在 Kubernetes 上运营服务所需要的信息！从 Events API 能拿到的可观测性数据中，比较简单的例子包括 `ImagePullFailure` 与 `CrashLoopBackOff` 事件。

与 Kubernetes 的大多数 API 一样，我们可以用 kubectl 访问 Event API 的数据。你可以用 `kubectl get events` 请求当前 namespace 里的全部事件。你大概会立刻注意到一件事：Events API 会同时返回 “Normal” 与 “Warning” 两类事件。哪怕规模很小，Normal 事件的输出也能把人淹掉，因为正常事件实在太多。

举个例子，假设你想扩缩一个 Deployment。回忆一下，这里涉及好几个活动部件，而*controller*（在这个例子里是 Kubernetes Deployment）与 Pod 之间隔着好几层。为了满足一次 Deployment 扩缩请求，Kubernetes 会执行*好几个*动作，包括：创建或更新 ReplicaSet、调度并决定每个 Pod 应该跑在哪个 Kubelet 上、确认对应的容器镜像在这些 Kubelet 上已缓存或可用、*最后*才启动容器……哦对了，Kubernetes 之后还会更新相关的 Service（例如负载均衡器），让它们把流量发到新的 Pod 上。步骤真不少！其中每一个动作（如果成功）都会产生一个 “Normal” 事件，所以从 Events API 会涌出**大量**数据。那怎么让它变有用？你可以用 field selector 过滤结果！field selector 让你能只选 Warning 事件，或者只选某个资源类型（例如 “Deployment” 或 “Service”）的事件。

在这个例子中你可以看到，管理单个 Deployment 资源（创建并扩缩这个 deployment）仅仅在底层的 “Pod” 资源上就产生了好几个 “Normal” 事件（还不算相关的 Deployment 与 ReplicaSet 资源上产生的另外几个事件）。

现在看看把 Normal 事件排除掉会发生什么。

在这个例子里我在管理另一个 Deployment 资源，但这次我的 Deployment 模板配置了一个非法的容器镜像，所以当我在 Kubernetes 里更新这个 Deployment 时，就会产生一些错误。

再强调一次，我们在 kubectl 里看到的这些事件数据，全都来自 Events API，因此我们也可以用编程方式拿到完全相同的信息。下面这个例子就是为了强调这一点：

这个例子对比了从 kubectl 拿到的数据，与从 Events API（通过 curl）拿到的完全相同的数据。

下图示意两种访问方式其实是同一条链路：

{{< figure src="/images/posts/cncf/101-the-top-kubernetes-apis-for-cloud-native-observability-part-1-the-kubernetes-metrics-service-container-apis-3/01-flow.svg" caption="kubectl 并不是特殊通道，它只是 kube-apiserver 的一个客户端；观测工具用同样的端点与 watch 流即可把数据取走，差别只在于谁来过滤、谁来存储。" >}}

*注意：API 返回的资源非常丰富，所以这里数据量很大。我在用 [jq](https://stedolan.github.io/jq/) 过滤 API 输出，只展示我从 kubectl 里看到的那些属性。[Chris Short 在演讲中建议](https://youtu.be/5LjTApwydao?t=2393)，一旦你掌握了想用的所有 kubectl 命令，紧接着就该学 jq——我同意！它是跟 JSON API 打交道的瑞士军刀。*

> 💡 **译注**：为什么强调 jq？因为 kubectl 帮你做了三件事：拼 URL、挑字段、按列对齐打印。走 API 时这三件都没人替你做——Events 对象里 `involvedObject`、`reason`、`message`、`count`、`lastTimestamp` 等字段混在一起，用 jq 把 `reason` 与 `involvedObject.kind` 抽出来，才等价于 `kubectl get events` 的默认视图。换句话说，jq 不是可选的便利工具，而是「从 API 取数据」这条路径上的必需环节。

所以这就是 Kubernetes Events API。它是一个极其丰富的资源，装满监控与可观测性所需的关键数据。如果你还没把 Kubernetes Events 纳入云原生可观测性策略，它应该排在你优先级列表的顶端附近。

### Kubernetes API Watcher

- 所有 Kubernetes 资源的变更通知
- 支持资源实例与资源集合
- 返回 ADDED、MODIFIED 与 DELETED 变更通知

我们的头号 Kubernetes API（[按第一部分列出的清单](https://www.cncf.io/blog/2020/11/11/the-top-kubernetes-apis-for-cloud-native-observability-part-1-the-kubernetes-metrics-service-container-apis/)口径）其实根本不算一个 API，它是 Kubernetes API 的一种功能。Watcher 是任意 Kubernetes 资源的变更通知。

Watcher 支持资源*实例*与资源*集合*。当你运行 `kubectl get pods` 或查询 `/pods` 端点时，你取到的是一个 Pod 资源*集合*（也就是一个 “list”）。

```
GET /api/v1/namespaces/{namespace}/pods
GET /api/v1/watch/namespaces/{namespace}/pods?resourceVersion=123456789
GET /api/v1/watch/namespaces/{namespace}/pods/{name}?resourceVersion=123
```

这些 API 端点返回 Pod 列表，而列表本身在 Kubernetes 里也是一种资源类型。这些列表是有版本号的，所以我们可以记下某个 pod 列表的版本，再与之后的版本对比，看出时间推移中发生了什么变化。

Kubernetes API Watcher 会告诉你某个资源被 ADDED、MODIFIED 或 DELETED。而正如上文所解释的，Kubernetes 松耦合的特性会导致数量惊人的资源变更，这些都可以用 Watcher 追踪。

注意，你可以把 Watcher 用在 Events API 上，把这两个概念组合起来观察状态变更。我在下面演示：

在这个例子里我用 Kubernetes Watcher 配合 Pod API 观察 Pod 资源的变化。当我删掉一个由 controller（这里是 Kubernetes Deployment）管理的 Pod 时，controller 会自动用一个新 Pod 顶替被删的 Pod——于是一次操作又产生了比你预期更多的变更。想更深入了解 Kubernetes Pod 状态变化，请看这份非常出色的 [Kubernetes Pod 生命周期文档](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)。

{{< figure src="/images/posts/cncf/101-the-top-kubernetes-apis-for-cloud-native-observability-part-1-the-kubernetes-metrics-service-container-apis-3/02-compare.svg" caption="Events 是「发生了什么」的叙述流，Watcher 是「哪些对象变了」的增量信号；把 Watcher 挂在 Events 资源上，权限变更、Pod 驱逐这类事件本身也能被实时捕获，而不必轮询全量列表。" >}}

注意：如果你以前没玩过 Kubernetes API，可以用 `kubectl proxy` 拿到访问入口。[更多信息见 Kubernetes 文档](https://kubernetes.io/docs/tasks/extend-kubernetes/http-proxy-access-api/)。

Kubernetes Watcher 是观察集群状态变化的有力工具。它们不仅对观察基础资源（例如 Service 与 Pod）有用——它们可以与*任意* Kubernetes API 组合，包括 Events API。如果你现有可观测性方案在「资源变更影响服务可靠性」这件事上存在缺口，Kubernetes Watcher 也许正好能补上。

## 没有足够可见性，你什么操作都做不好

就像开车时需要真实的视野，就像外科医生在给人做手术时要依靠各种工具获得对病人状况的必要可见性，我们作为系统运维者，若想高效、安全地运行系统，就必须理解系统。我们需要对 Kubernetes 里发生的一切有整体视角——而这里发生的事情确实非常多！

我们搭起工具是为了获得观察，但这些工具是否给了我们所需的全部丰富上下文？如果你在可观测性策略里看到缺口，希望你能从本文学到一些东西去补齐它，并调优现有方案。

反过来说，如果你之所以熟悉我讲的这些 kubectl 命令，是因为你就靠它们来诊断 Kubernetes 上跑的工作负载的问题，那这本身可能就是一条线索：你当前的 Kubernetes 可观测性策略存在缺口。好消息是，这些 kubectl 命令不过是在跟底层的 Kubernetes API 对话，这意味着我们可以用自己的观测工具采集这些数据，把更多时间花在改进系统上（而不是因为缺上下文，在 Kubernetes 里到处摸索）。

## 总结

- 判断一个信号「能不能采」的标准很简单：kubectl 显示得出来的，API 一定给得出。所以排障手段与采集手段之间不该有鸿沟。
- Events 的采集难点是信噪比而不是可达性：默认拉全量会被 Normal 淹没，正确做法是按 `type=Warning` 或 `involvedObject.kind` 过滤后再入库。
- `reason` 字段才是可告警的稳定标识（`ImagePullFailure`、`CrashLoopBackOff`），`message` 是给人看的自由文本，不要拿它做匹配规则。
- Watcher 的核心价值是增量：靠 `resourceVersion` 续接，避免为「有没有变」而反复全量 list，这是大规模集群里控制 apiserver 压力的关键。
- 容易踩的坑：把 Watcher 当成事件流来长期存储。Watcher 通知只说明对象变了、不带历史语义，而且 watch 连接会断，必须自己处理重连与 `resourceVersion` 过期（410 Gone）后的重新 list。
- 两个 API 组合起来才是完整视角：Events 讲叙事，Watcher 讲对象变化；只做其中一个，都会在「谁改了什么」这类问题上留下盲区。
