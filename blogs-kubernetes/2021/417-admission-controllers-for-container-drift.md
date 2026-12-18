# 用准入控制器在运行时检测容器漂移

> 原文标题：Using Admission Controllers to Detect Container Drift at Runtime
> 原文链接：https://kubernetes.io/blog/2021/12/21/admission-controllers-for-container-drift/
> 发布日期：2021-12-21
> 原文作者：Saifuding Diliyaer (Box)

---

## 核心要点

- Box 用 GitOps（kube-applier）+ 代码评审 + CI 检查来保证集群状态，但 `kubectl exec` / `attach` 能绕过这条链路直接改动运行中的容器，并且这些容器会长期继续接流量。
- 解决方案是自研的 `kube-exec-controller`：用 **ValidatingAdmissionWebhook** 拦截 `resources: [pods/exec, pods/attach]`、`operations: [CONNECT]` 的请求。
- 准入响应**无法**直接给 Pod 打标签（`pods/exec` 属于子资源，其 kind 是 `PodExecOptions`），因此控制器总是先放行，再以 API 客户端身份**异步**打标签并写 Event。
- 标签记录三个关键信息：`box.com/podInitialInteractionTimestamp`、`box.com/podInteractorUsername`、`box.com/podTTLDuration`；TTL 按环境区分，dev 集群给得长、生产集群给得短。
- 到期后用 **eviction 而不是 delete**，从而遵守 `PodDisruptionBudget`（PDB）——PDB 声明「至少 x 个可用」时，驱逐会等待而不是硬删。
- 配套的 kubectl 插件 `kubectl pi`（pod-interaction）提供 `get` 与 `extend` 两个子命令，`extend` 通过修改 annotation 触发第二个 webhook 来重置驱逐计时器。

## 导读

声明式 GitOps 有一个没被覆盖的角落：所有变更都走 Git，但 `kubectl exec` 不进 Git。它在运行时把容器改掉，不受评审约束，而 Pod 依然健康、依然接流量——Box 把这叫「容器漂移」。他们的做法不是在运行时做完整性校验，而是把「交互」这个事件本身当成信号：拦截 exec/attach，给 Pod 打上「被谁在何时碰过」的标签，然后给一个 TTL，到期温和驱逐。这篇文章完整讲了 webhook 怎么配、为什么标签是异步打的、为什么用 eviction、以及 `kubectl pi` 插件如何让开发者自助延长 TTL，最后也坦诚列了这套方案的局限（no-op 命令也会导致驱逐、进了 shell 之后的命令看不见）。

---

在 Box，我们用 Kubernetes（K8s）管理数以百计的微服务，支撑 Box 以 PB 级规模传输数据。在部署流程上，我们把 [kube-applier](https://github.com/box/kube-applier) 作为 GitOps 工作流的一部分来运行，配合声明式配置与自动化部署。开发者把 K8s 应用的 manifest 声明在 Git 仓库里，必须通过代码评审和自动检查，变更才能被合并并应用到我们的 K8s 集群中。然而，借助 `kubectl exec` 以及类似命令，开发者可以直接与运行中的容器交互，把它们从部署时的状态改动掉。这种交互随后可能绕开我们在 CI/CD 流水线中强制执行的变更管控与代码评审流程。更进一步，它让这些被影响的容器可以长期在生产环境继续接收流量。

为了解决这个问题，我们开发了自己的 K8s 组件 [kube-exec-controller](https://github.com/box/kube-exec-controller)，以及配套的 [kubectl 插件](https://github.com/box/kube-exec-controller#kubectl-pi)。两者配合工作，用于检测并终止可能被改动的容器（由交互式 kubectl 命令引起），同时把这些交互事件直接暴露到目标 Pod 上，以获得更好的可见性。

下图是整条链路的时序：

![exec/attach 请求先被 ValidatingWebhook 拦下；控制器放行后异步给 Pod 打标签并记录 Event，TTL 到期再用 Eviction 走 PDB 检查，而不是直接删除。](/images/posts/kubernetes/417-admission-controllers-for-container-drift/01-exec-sequence.svg)

## 为交互式 kubectl 命令做准入控制

一旦请求发送到 K8s，它需要先通过 API server 的认证与鉴权才能继续。此外，K8s 还有一层独立的防护机制，称为[准入控制器](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/)，它可以在对象被持久化到 *etcd* 之前拦截请求。API server 二进制里编译进了多种预定义的准入控制（例如 ResourceQuota，用于强制每个 namespace 的硬性资源用量上限）。除此之外，还有两种动态准入控制，分别是 [MutatingAdmissionWebhook](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#mutatingadmissionwebhook) 和 [ValidatingAdmissionWebhook](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#validatingadmissionwebhook)，它们分别用于变更和校验 K8s 请求。我们采用的是后者，用来在运行时检测由交互式 kubectl 命令引起的容器漂移。整个过程可以分为三步，下面详细说明。

### 1. 受理交互式 kubectl 命令请求

首先，我们需要启用一个 validating webhook，把符合条件的请求送到 *kube-exec-controller*。为了新增一个专门作用于交互式 kubectl 命令的校验机制，我们把 webhook 的规则配置为：resources 取 `[pods/exec, pods/attach]`，operations 取 `CONNECT`。这些规则告诉集群的 API server：所有 `exec` 和 `attach` 请求都应受我们的准入控制 webhook 约束。在我们配置的 ValidatingAdmissionWebhook 中，我们在 `clientConfig` 段下指定了 `service` 引用（也可以替换成给出 webhook 位置的 `url`）以及 `caBundle`，以便校验它的 X.509 证书。

下面是我们 ValidatingWebhookConfiguration 对象的一个简短示例：

```
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingWebhookConfiguration
metadata:
  name: example-validating-webhook-config
webhooks:
  - name: validate-pod-interaction.example.com
    sideEffects: None
    rules:
      - apiGroups: ["*"]
        apiVersions: ["*"]
        operations: ["CONNECT"]
        resources: ["pods/exec", "pods/attach"]
    failurePolicy: Fail
    clientConfig:
      service:
        # reference to kube-exec-controller service deployed inside the K8s cluster
        name: example-service
        namespace: kube-exec-controller
        path: "/admit-pod-interaction"
      caBundle: "{{VALUE}}" # PEM encoded CA bundle to validate kube-exec-controller's certificate
    admissionReviewVersions: ["v1", "v1beta1"]
```

> 💡 **译注**：`failurePolicy: Fail` 是个需要权衡的选择。它意味着 webhook 挂掉时 `kubectl exec` 会被直接拒绝（fail closed），安全上是保守的，代价是控制器不可用时连排障都排不了——生产里通常要给它配好好的副本数与 PDB，否则一个组件故障会连带禁掉所有交互式排障手段。

### 2. 给目标 Pod 打上「可能被改动」的标签

一旦有 `kubectl exec` 请求进来，*kube-exec-controller* 会在内部记录下来，给关联的 Pod 打标签。加上这些标签之后，我们不仅能查询所有受影响的 Pod，还能让安全机制在控制器服务重启后依然能找回之前已识别的 Pod。

准入控制过程**无法**在它的准入响应里直接修改目标对象。这是因为 `pods/exec` 请求针对的是 Pod API 的子资源，而该子资源对应的 API kind 是 `PodExecOptions`。因此，*kube-exec-controller* 里有一个独立的流程负责异步地打补丁修改标签。准入控制始终放行 `exec` 请求，之后它作为 K8s API 的客户端去给目标 Pod 打标签，并记录相关事件。开发者可以用 `kubectl` 或类似工具查看自己的 Pod 是否受影响。例如：

```
$ kubectl get pod --show-labels
NAME      READY  STATUS   RESTARTS  AGE  LABELS
test-pod  1/1    Running  0         2s   box.com/podInitialInteractionTimestamp=1632524400,box.com/podInteractorUsername=username-1,box.com/podTTLDuration=1h0m0s

$ kubectl describe pod test-pod
...
Events:
Type       Reason            Age    From                            Message
----       ------            ----   ----                            -------
Warning    PodInteraction    5s     admission-controller-service    Pod was interacted with 'kubectl exec' command by user 'username-1' initially at time 2021-09-24 16:00:00 -0800 PST
Warning    PodInteraction    5s     admission-controller-service    Pod will be evicted at time 2021-09-24 17:00:00 -0800 PST (in about 1h0m0s).
```

> 💡 **译注**：为什么非要异步？因为准入 webhook 的响应报文只能对**当前请求所操作的那个对象**做 patch，而 `pods/exec` 的请求对象是 `PodExecOptions`——一个描述「怎么 exec」的参数集，patch 它完全改不到 Pod。所以这里只能「先放行、后补动作」，代价是从 exec 发生到标签生效之间有一个短暂窗口。

### 3. 在预定义时长之后驱逐目标 Pod

从上面的 Event 消息可以看到，受影响的 Pod 并不是立刻被驱逐的。有时开发者确实必须进入运行中的容器去调试线上问题。因此，我们根据集群所处的环境，为受影响的 Pod 定义了一个存活时间（TTL）。具体来说，在 dev 集群里我们允许更长的时间，因为那里的 `kubectl exec` 或其他交互式命令是日常开发的一部分。

对于生产集群，我们设定了更短的时间上限，以避免受影响的 Pod 一直提供服务。*kube-exec-controller* 内部会为每个 Pod 设置并跟踪一个与其 TTL 对应的定时器。定时器到期后，控制器通过 K8s API 驱逐该 Pod。采用驱逐（而不是删除）是为了保证服务可用性，因为集群会遵守任何已配置的 [PodDisruptionBudget](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)（PDB）。假设用户在 PDB 中把 *x* 个 Pod 定义为关键，那么当目标工作负载的运行 Pod 数少于 *x* 个时，驱逐（由 *kube-exec-controller* 请求）就不会继续。

上面这三步就是我们整个工作流的骨架：准入层只负责「看到」，控制器负责「记账」，定时器负责「收尾」。

## 一个体验更好的 kubectl 插件

我们的准入控制器组件很好地解决了平台上存在的容器漂移问题。它还能把所有相关 Event 提交到受影响的 Pod 上。然而，K8s 集群对 Event 的保留时间并不长（默认保留期限是一小时）。我们需要提供其他方式，让开发者获取自己的 Pod 交互活动。[kubectl 插件](https://kubernetes.io/docs/tasks/extend-kubectl/kubectl-plugins/)对我们来说是暴露这些信息的绝佳选择。我们把插件命名为 `kubectl pi`（`pod-interaction` 的缩写），提供两个子命令：`get` 和 `extend`。

调用 `get` 子命令时，插件会检查准入控制器附加的元数据，并将其转换为人类可读的信息。下面是运行 `kubectl pi get` 的一个示例输出：

```
$ kubectl pi get test-pod
POD-NAME  INTERACTOR  POD-TTL  EXTENSION  EXTENSION-REQUESTER  EVICTION-TIME
test-pod  username-1  1h0m0s   /          /                    2021-09-24 17:00:00 -0800 PST
```

该插件还可以用来为标记为将来驱逐的 Pod 延长 TTL。当开发者需要额外时间调试正在进行的问题时，这很有用。为此，开发者使用 `kubectl pi extend` 子命令，插件会为指定 Pod 打补丁修改相关的 *annotation*。这些 *annotation* 中包含延长时长以及发起延长请求的用户名，以保证透明度（它们会显示在 `kubectl pi get` 命令返回的表格中）。

相应地，*kube-exec-controller* 中定义了另一个 webhook 来受理合法的 annotation 更新。一旦被受理，这些更新就会按请求重置目标 Pod 的驱逐计时器。开发者侧请求延长的一个示例是：

```
$ kubectl pi extend test-pod --duration=30m
Successfully extended the termination time of pod/test-pod with a duration=30m
 
$ kubectl pi get test-pod
POD-NAME  INTERACTOR  POD-TTL  EXTENSION  EXTENSION-REQUESTER  EVICTION-TIME
test-pod  username-1  1h0m0s   30m        username-2           2021-09-24 17:30:00 -0800 PST
```

## 未来的改进

尽管我们的准入控制器服务在处理对 Pod 的交互式请求方面工作得很好，但当请求中的实际命令是 no-op 时，它同样会驱逐 Pod。例如，开发者有时运行 `kubectl exec` 只是为了查看存放在宿主机上的服务日志。尽管如此，目标 Pod 仍然会被重启，即便容器状态完全没变。这里的改进之一可以是增加区分交互式请求中所传命令的能力，这样 no-op 命令就不该总是触发 Pod 驱逐。然而，当开发者获取一个到运行中容器的 shell 并在 shell 里执行命令时，这件事就变得很有挑战性了，因为那些命令将不再对我们的准入控制器服务可见。

另一点值得指出的是使用 K8s *label* 与 *annotation* 的选择。在我们的设计中，我们决定把所有不可变元数据都作为 *label* 附加，以便在准入控制中更好地保证不可变性。然而其中一些元数据其实更适合作为 *annotation*。例如，我们曾用一个 key 为 `box.com/podInitialInteractionTimestamp` 的 label 在 *kube-exec-controller* 代码中列出所有受影响的 Pod，尽管它的值几乎不会被用于查询。更符合 K8s 世界理想设计的做法是：在我们的场景下只用一个 *label* 做标识，其他元数据则作为 *annotation*。

## 小结

借助准入控制器的能力，我们得以在运行时检测可能被改动的容器，并在不影响服务可用性的前提下驱逐它们的 Pod，从而保障 K8s 集群的安全。我们还利用 kubectl 插件提供了驱逐时间的灵活性，从而为服务负责人带来更好、更自主的体验。我们很高兴地宣布，我们已经把整个项目开源，供社区在自己的 K8s 集群中复用。任何贡献都非常欢迎和感谢。你可以在 GitHub 上找到这个项目：<https://github.com/box/kube-exec-controller>

*特别感谢 Ayush Sobti 和 Ethan Goldblum 在本项目上的技术指导。*

---

## 总结

- **漂移检测的对象不是文件，而是「交互」这一事件。** 与其在运行时对比容器文件系统是否被改动，不如在入口处记录「有人在何时以什么身份 exec 过」——事件比状态便宜，也比状态更早可观测。
- **准入层能拦住请求，但不能改 Pod。** `pods/exec` 的子资源 kind 是 `PodExecOptions`，所以真正打标签必须由控制器在放行后异步完成；这也意味着从 exec 到标签生效之间存在窗口，安全性依赖「最终会驱逐」而不是「当场拦截」。
- **驱逐而非删除，是这套方案能被生产接受的关键。** 走 eviction 子资源才会触发 PDB 检查，控制器不会因为一次调试把某个服务的可用副本数压到 SLA 之下。
- **TTL 是策略旋钮，不是固定值。** dev 集群给长 TTL（允许高频调试），生产集群给短 TTL（不允许长期带病运行），环境差异直接编码在集群配置里。
- **自助化靠插件补齐。** Event 默认只保留一小时，`kubectl pi get` 把标签翻译成人能看懂的表，`kubectl pi extend` 让开发者自己申请延时并留痕（谁延的、延了多久）。
- **已知边界要提前知道：** no-op 的 `kubectl exec`（例如只为看宿主机上的日志）同样会触发驱逐；拿到 shell 之后在 shell 内部执行的命令对控制器不可见，因此这条链路无法覆盖「进了 shell 再乱来」的场景。

一句话概括：Box 把 `kubectl exec` 从「看不见的例外」变成了「带 TTL 的显式事件」，用驱逐而不是阻断来平衡安全与排障自由。
