# KubeVirt：用 CRD 为虚拟化工作负载扩展 Kubernetes

> 原文标题：KubeVirt: Extending Kubernetes with CRDs for Virtualized Workloads
> 原文链接：https://kubernetes.io/blog/2018/07/27/kubevirt-extending-kubernetes-with-crds-for-virtualized-workloads/
> 发布日期：2018-07-27

---

## 核心要点

- KubeVirt 把 `VirtualMachineInstance`、`VirtualMachine`、`VirtualMachineInstanceReplicaSet` 三个对象注册为 CRD，因此 `kubectl`、RBAC、watch 等原生工具直接可用，无需另建一套 API。
- 2017 年中团队在 aggregated API server 与 CRD 之间选了 CRD，决定性理由是 etcd：前者要么自带一套 etcd、要么共享 Kubernetes 的 etcd，两者都让安装与运维变复杂。
- 分层与核心 API 一一对齐：VMI 是一次性负载（类比 Pod），VM 是有状态、可关机再开机的那台机器（类比 size=1 的 StatefulSet），VMIRS 负责横向扩展（类比 ReplicaSet）。
- 校验分两层：CRD 的 OpenAPIv3 schema 管必填、长度、正则这类静态规则；1.9 引入的 Dynamic Admission Control 用 HTTPS webhook 管跨字段语义，mutating webhook 先注入 VMPreset，validating webhook 再拒绝非法 spec。
- CRD 当时不支持子资源，KubeVirt 用一个**无状态**的 aggregated API server 专门服务 VNC / console / SPICE，代价是 API 要注册两个 GroupName：`kubevirt.io` 与 `subresources.kubevirt.io`。
- Kubernetes 1.11 起 CRD 支持多版本，但当时还不含版本间转换，`v1alpha1` 到 `v1beta1` 的迁移仍得备份、删除、重注册、回填。

## 导读

虚拟机和容器跑在同一套集群里，听起来只是多了一种工作负载，实际却要回答一个 API 层面的问题：VM 该是 Kubernetes 的一等公民，还是一个外挂组件？KubeVirt 选了前者——用 CRD 把 VM 塞进 API server，让 `kubectl get vm` 和 `kubectl get pod` 平起平坐。这篇文章由项目参与者写成，讲的全是设计取舍：为什么放弃 aggregated API server、怎么用 webhook 补上准入控制、子资源在 CRD 上不支持时怎么绕过去、多版本 CRD 又卡在哪一步。读完你能看懂 KubeVirt 的 API 表面之下那些「为什么长这样」，也能判断自己要在 CRD 上造平台时，哪些坑是 2018 年就已经踩过的。

---

## 什么是 KubeVirt？

[KubeVirt](https://github.com/kubevirt/kubevirt) 是一个 Kubernetes addon，让用户可以把传统虚拟机工作负载与容器工作负载并排调度。借助 [Custom Resource Definitions](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)（CRD）和其他 Kubernetes 特性，KubeVirt 无缝扩展既有的 Kubernetes 集群，提供一整套可用于管理虚拟机的虚拟化 API。

## 为什么用 CRD 而不是 aggregated API server？

2017 年年中，参与 KubeVirt 的我们站在一个岔路口上：扩展 Kubernetes，是用 aggregated API server，还是用当时还很新的 Custom Resource Definitions（CRD）特性？

那时 CRD 缺少很多我们交付功能集所需要的能力。自建 aggregated API server 给了我们所需的全部灵活性，但它有一个重大缺陷：**aggregated API server 显著增加了安装与运维 KubeVirt 的复杂度。**

问题的症结在于，aggregated API server 需要访问 etcd 来持久化对象。这意味着集群管理员要么接受「KubeVirt 需要一套独立的 etcd 部署」，而这增加了复杂度；要么给 KubeVirt 共享访问 Kubernetes etcd 存储的权限，而这引入了风险。

我们不接受这个权衡。我们的目标不只是把 Kubernetes 扩展到能跑虚拟化负载，而是用尽可能无缝、尽可能省力的方式做到这一点。我们觉得 aggregated API server 带来的额外复杂度，牺牲掉的恰恰是「安装与运维 KubeVirt」这部分用户体验。

> 💡 **译注**：为什么「共享 etcd」会被视为风险而不只是省事？因为 etcd 里存的不只是数据，还隐含了版本、容量与故障域的耦合。让第三方 API server 直接读写同一个 etcd，等于把它和 kube-apiserver 的数据模型、etcd 版本、备份恢复流程绑在一起：任一方升级都得同步，任一方写入放大都会影响整个控制面，而且 etcd 快照里会混进不可解释的键。KubeVirt 团队选择用 CRD 把这个耦合彻底切断，宁可承受 CRD 当时的功能缺口——后面的每一节，基本都是在还这笔债。

**最终我们选择 CRD，并相信 Kubernetes 生态会随我们一起成长，满足我们用例的需求。** 这个赌注押对了。到写这篇文章时，无论是已经落地的方案还是仍在讨论中的方案，都已经把我们 2017 年评估 CRD 与 aggregated API server 时遇到的每一个功能缺口补上了。

## 用 CRD 构建分层的「类 Kubernetes」API

我们把 KubeVirt 的 API 设计成遵循用户已经熟悉的 Kubernetes 核心 API 模式。

例如在 Kubernetes 中，用户为完成工作而创建的最低层单元是 Pod。Pod 确实可以有多个容器，但逻辑上 Pod 是栈底的那个单元。一个 Pod 代表一次性的工作负载：Pod 被调度，最终 Pod 的工作负载终止，Pod 的生命周期就此结束。

像 ReplicaSet 和 StatefulSet 这样的工作负载控制器叠加在 Pod 抽象之上，帮助管理横向扩展与有状态应用。再往上，还有一个更高层的控制器叫 Deployment，它叠加在 ReplicaSet 之上，帮助管理滚动更新之类的事情。

在 KubeVirt 中，这种控制器分层的思想处在设计的正中央。KubeVirt 的 VirtualMachineInstance（VMI）对象是 KubeVirt 栈最底部的最低层单元。概念上类似 Pod，一个 VMI 代表一个一次性的虚拟化工作负载，执行一次直到完成（关机）。

叠加在 VMI 之上的是一个叫 VirtualMachine（VM）的工作负载控制器。VM 控制器正是我们开始看到「管理虚拟化工作负载」与「管理容器化工作负载」差异的地方。在既有 Kubernetes 功能的语境下，描述 VM 控制器行为的最好方式，是把它比作一个 size 为 1 的 StatefulSet。因为 VM 控制器代表一台有状态（不灭）的虚拟机，能够在节点故障与底层 VMI 的多次重启之间保持状态。这个对象的行为，对在 AWS、GCE、OpenStack 或任何其他类似 IaaS 云平台上管理过虚拟机的用户来说都很熟悉：用户可以关掉一台 VM，然后选择在之后某个时间点把同一台 VM 再启动起来。

除了 VM，我们还有一个 VirtualMachineInstanceReplicaSet（VMIRS）工作负载控制器，负责管理相同 VMI 对象的横向扩展。这个控制器的行为与 Kubernetes 的 ReplicaSet 控制器几乎完全一致，主要区别是 VMIRS 管理 VMI 对象、而 ReplicaSet 管理 Pod。要是能想出一个办法，[让 Kubernetes 的 ReplicaSet 控制器来扩展 CRD](https://github.com/kubernetes/kubernetes/issues/65622) 就好了。

这些 KubeVirt 对象（VMI、VM、VMIRS）中的每一个，都会在 KubeVirt 安装 manifest 提交到集群时作为 CRD 注册进 Kubernetes。通过把我们的 API 作为 CRD 注册给 Kubernetes，所有与管理 Kubernetes 集群相关的工具（比如 kubectl）都能访问 KubeVirt API，就像它们是原生 Kubernetes 对象一样。

![KubeVirt 的三层对象与核心 API 一一对齐：Pod↔VMI、ReplicaSet↔VMIRS、StatefulSet(size=1)↔VM，左下是最底层的一次性负载，越往上是越「像宠物」的控制器。](/images/posts/kubernetes/231-kubevirt-extending-kubernetes-with-crds-for-virtualized-workloads/01-object-layers.svg)

## 用于 API 校验的动态 Webhook

Kubernetes API server 的职责之一，是在允许对象持久化进 etcd 之前拦截并校验请求。例如，如果有人用格式错误的 Pod 规格尝试创建 Pod，Kubernetes API server 会立刻捕获错误并拒绝该 POST 请求。这一切都发生在对象持久化进 etcd 之前，从而防止格式错误的 Pod 规格进入集群。

这个校验发生在称为准入控制（admission control）的过程中。直到不久前，若不修改代码并编译、部署一个全新的 Kubernetes API server，是无法扩展默认 Kubernetes 准入控制器的。这意味着，如果我们想在 KubeVirt 的 CRD 对象提交到集群时对它们执行准入控制，就得构建自己的 Kubernetes API server 版本，并说服用户改用那个版本。这对我们不是可行方案。

借助最早在 Kubernetes 1.9 落地的 [Dynamic Admission Control](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/) 特性，我们现在有了一条路径：通过 [ValidatingAdmissionWebhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#external-admission-webhooks) 对 KubeVirt API 执行自定义校验。这个特性允许 KubeVirt 在安装时动态向 Kubernetes 注册一个 HTTPS webhook。注册自定义 webhook 之后，所有与 KubeVirt API 对象相关的请求都会从 Kubernetes API server 转发到我们的 HTTPS 端点做校验。如果我们的端点因任何原因拒绝请求，对象就不会被持久化进 etcd，客户端会收到我们给出的拒绝原因。

例如，如果有人提交了一个格式错误的 VirtualMachine 对象，他会收到一个指出问题所在的错误：

```
$ kubectl create -f my-vm.yaml 
Error from server: error when creating "my-vm.yaml": admission webhook "virtualmachine-validator.kubevirt.io" denied the request: spec.template.spec.domain.devices.disks[0].volumeName 'registryvolume' not found.
```

上面这个示例输出里的错误响应，直接来自 KubeVirt 的准入控制 webhook。

## CRD 的 OpenAPIv3 校验

除了 validating webhook，KubeVirt 还使用了在向集群注册 CRD 时提供 [OpenAPIv3 校验 schema](https://kubernetes.io/docs/tasks/access-kubernetes-API/extend-api-custom-resource-definitions/#advanced-topics) 的能力。虽然 OpenAPIv3 schema 无法表达校验 webhook 所提供的某些更高级的校验检查，但它确实能强制执行简单的校验，比如必填字段、最大/最小值长度，以及验证值的格式是否匹配某个正则表达式字符串。

## 用于「类 PodPreset」行为的动态 Webhook

Kubernetes 的 Dynamic Admission Control 特性并不局限于校验逻辑，它还能让 KubeVirt 这样的应用在请求进入集群时拦截并修改请求。这是通过 **MutatingAdmissionWebhook** 对象实现的。在 KubeVirt 中，我们正打算用 mutating webhook 来支持我们的 VirtualMachinePreset（VMPreset）特性。

VMPreset 的作用方式类似 PodPreset。正如 PodPreset 允许用户定义应在创建时自动注入 Pod 的值，VMPreset 允许用户定义应在创建时注入 VM 的值。借助 mutating webhook，KubeVirt 可以拦截创建 VM 的请求、把 VMPreset 应用到 VM spec，然后校验由此产生的 VM 对象。这一切都发生在 VM 对象被持久化进 etcd 之前，使得 KubeVirt 能在请求发起的那一刻就把任何冲突通知给用户。

## CRD 的子资源

把 CRD 的用法与 aggregated API server 相比，CRD 缺少的特性之一是对子资源的支持。子资源用于提供额外的资源功能。例如 `pod/logs` 和 `pod/exec` 这两个子资源端点，就在幕后为 `kubectl logs` 和 `kubectl exec` 命令提供功能。

就像 Kubernetes 用 `pod/exec` 子资源来提供对 Pod 环境的访问，在 KubeVirt 里我们希望子资源能提供对虚拟机的串口控制台、VNC 和 SPICE 访问。通过子资源为虚拟机客户机提供访问，我们就能利用 RBAC 为这些功能提供访问控制。

那么问题来了：既然 KubeVirt 团队决定用 CRD 而不是 aggregated API server 来支持自定义资源，在 CRD 明确不支持子资源的前提下，我们要怎么给 CRD 加子资源？

我们为这个限制造了一个变通方案：实现一个无状态的 aggregated API server，它存在的唯一目的就是服务子资源请求。因为没有状态，我们就不必担心之前识别出的那些关于 etcd 访问的问题。这意味着 KubeVirt API 实际上是由「CRD 提供资源」与「aggregated API server 提供无状态子资源」两者组合支持的。

这对我们并不是完美方案。aggregated API server 和 CRD 都要求我们向 Kubernetes 注册一个 API GroupName。这个 API GroupName 字段本质上为 API 的 REST 路径划定了命名空间，从而防止与其他第三方应用产生 API 命名冲突。由于 CRD 与 aggregated API server 不能共用同一个 GroupName，我们必须注册两个独立的 GroupName：一个给我们的 CRD 用，另一个给 aggregated API server 用于子资源请求。

API 里有两个 GroupName 稍有不便，因为这意味着服务 KubeVirt 子资源请求的端点，其 REST 路径的基础路径与资源略有不同。

例如，创建 VMI 对象的端点如下：

**/apis/kubevirt.io/v1alpha2/namespaces/my-namespace/virtualmachineinstances/my-vm**

而访问图形界面 VNC 的子资源端点长这样：

**/apis/subresources.kubevirt.io/v1alpha2/namespaces/my-namespace/virtualmachineinstances/my-vm/vnc**

注意第一个请求用的是 **kubevirt.io**，第二个请求用的是 **subresource.kubevirt.io**。我们不喜欢这样，但这就是我们把 CRD 与无状态 aggregated API server 组合起来支持子资源的方式。

![KubeVirt 的两条 API 路径：资源请求经 CRD 与准入 webhook 最终写入 etcd；VNC / console / SPICE 子资源请求由一个无状态的 aggregated API server 承接，不碰 etcd，因此需要第二个 GroupName。](/images/posts/kubernetes/231-kubevirt-extending-kubernetes-with-crds-for-virtualized-workloads/02-api-paths.svg)

值得一提的是，Kubernetes 1.10 增加了一种非常基础的 CRD 子资源支持形式，即 `/status` 和 `/scale` 子资源。这种支持无助于我们交付想要子资源的那些虚拟化特性。不过已经有人在讨论，在未来某个 Kubernetes 版本中把自定义 CRD 子资源以 webhook 的形式暴露出来。如果这个功能落地，我们会很乐意放弃无状态 aggregated API server 这个变通方案，转而使用子资源 webhook 特性。

## CRD 的 Finalizer

[CRD finalizer](https://kubernetes.io/docs/tasks/access-kubernetes-API/extend-api-custom-resource-definitions/#advanced-topics) 是一个让我们提供删除前钩子（pre-delete hook）的特性，用来在允许 CRD 对象从持久化存储中移除之前执行一些动作。在 KubeVirt 中，我们用 finalizer 来保证虚拟机已完全终止，然后才允许对应的 VMI 对象从 etcd 中移除。

## CRD 的 API 版本管理

Kubernetes 核心 API 支持单个对象类型的多个版本，并在这些版本之间执行转换。这给核心 API 提供了一条把对象的 `v1alpha1` 推进到 `v1beta1`、再继续往前的路径。

在 Kubernetes 1.11 之前，CRD 不支持多版本。这意味着当我们想把一个 CRD 从 `kubevirt.io/v1alpha1` 推进到 `kubevirt.io/v1beta1` 时，唯一可用的路径是：备份 CRD 对象、从 Kubernetes 删除已注册的 CRD、注册一个带更新版本的新 CRD、把备份的 CRD 对象转换为新版本、最后把迁移后的 CRD 对象重新提交回集群。

这个策略对我们来说算不上可行选项。

幸运的是，多亏了最近一些[修复这个问题的 Kubernetes 工作](https://github.com/kubernetes/features/issues/544)，最新的 Kubernetes v1.11 现在支持 [CRD 多版本](https://github.com/kubernetes/kubernetes/pull/63830)。但要注意，这个初始的多版本支持是有限的：CRD 现在可以有多个版本，但该特性目前还不包含在版本之间执行转换的路径。在 KubeVirt 中，缺少转换让我们在推进版本时很难演进 API。幸运的是，版本间转换的支持已经在路上了，我们期待它在未来某个 Kubernetes 版本落地后加以利用。

---

## 总结

- **选 CRD 的核心是 etcd 解耦**：不带状态、不需要独立 etcd 部署，安装 KubeVirt 就只是 `kubectl apply` 一份 manifest；代价是当时 CRD 缺功能，得靠后续逐项补齐。
- **分层就是「照抄核心 API」**：VMI↔Pod、VMIRS↔ReplicaSet、VM↔size=1 的 StatefulSet。理解这套映射，就理解了为什么关掉一台 VM 再开机还是同一台，而删掉一个 VMI 就真的结束了。
- **校验是两套机制叠加**：OpenAPIv3 schema 处理必填、长度、正则这类静态约束（在写入前由 API server 本地完成）；webhook 处理跨字段语义（比如引用的 volume 是否存在），因此它能报出带上下文的人话错误。
- **准入 webhook 有可用性代价**：它在请求路径上，KubeVirt 的 webhook 挂掉会直接让 VM 的创建/更新失败。这是用「可扩展」换「耦合」的典型交易，生产环境要考虑 webhook 自身的高可用。
- **子资源与多版本是同一类债**：前者靠无状态 aggregated API server 绕路（两个 GroupName，REST 路径不统一），后者在 1.11 只能存多版本、不能转换，升级仍要「备份—删除—重注册—回填」。两者都得等上游补能力。
- 一句话：这篇文章的价值不在「VM 能跑在 K8s 里」，而在它把「在 CRD 上造一个平台级 API」要付的账逐条摊开了。
