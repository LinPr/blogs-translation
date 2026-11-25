# GSoC 2020：为集群 addon 构建 operator

> 原文标题：GSoC 2020 - Building operators for cluster addons
> 原文链接：https://kubernetes.io/blog/2020/09/16/gsoc20-building-operators-for-cluster-addons/
> 发布日期：2020-09-16
> 原文作者：Somtochi Onyekwere

---

## 核心要点

- GSoC 2020 期间，作者在 `kubernetes-sigs/cluster-addons` 把 addon operator 从「概念验证」补成可用工具链，重点补的是 RBAC、manifest 来源与版本校验这三块短板。
- `kubebuilder-declarative-pattern`（KDP）是 `kubebuilder` SDK 之上的一层 addon 专用工具：给 `kubebuilder create` 传 `--pattern=addon` 即可生成 operator 骨架。
- operator 版本检查读 CR 上的 `addons.k8s.io/min-operator-version` annotation，低于最低版本就暂停 reconcile 并报错，避免旧 operator 处理它不认识的 addon 版本。
- manifest 来源从「本地目录 / HTTPS」扩到 Git 仓库；channels 目录按版本存放 manifest，升级 addon 只是让 CR 指向另一个版本。
- 新增 `addons.k8s.io/ignore` annotation 可临时跳过 reconcile，否则手工改动会被 reconcile 循环立刻回滚，没法在集群里做实验。
- 配套 CLI 补齐了 RBAC generator、kubectl-ownerref 与 generic-addon，其中 generic controller 让多个无需额外配置的 addon 共用一个控制器，减少常驻 controller 数量。

## 导读

这是一篇 GSoC 结项报告，但它记下的问题很具体：addon operator 当年能用，却不好用——RBAC 要手写、manifest 只能从本地或 HTTP 拉、改集群会被立刻回滚、每个简单 addon 都在重复生成同一份代码。作者的解法是把这些「脏活」逐个工具化：版本校验 annotation、Git 源、`ignore` annotation、unstructured 支持、RBAC 生成器，外加一个能同时管多个 addon 的通用控制器。文中反复出现的一个设计取向值得注意：operator 里不写死 addon 知识，而是把「某个版本该用什么 manifest」交给一个可版本化的 channels 目录。

---

## 引言

[Google Summer of Code](https://summerofcode.withgoogle.com/) 是一个全球性项目，旨在把学生引入开源世界。学生会与开源组织配对，在暑期与这些组织共事三个月。

我叫 Somtochi Onyekwere，来自尼日利亚的联邦理工大学（Federal University of Technology, Owerri）。今年我获得了与 Kubernetes（隶属 CNCF 组织）合作的机会，于是度过了一个充实的夏天：学习、贡献、并与社区互动。

具体来说，我参与的是 *Cluster Addons: Package all the things!* 项目。这个项目专注于为更好地管理各类集群 addon 构建 operator，扩展用于构建这些 operator 的工具，并让创建 operator 的过程顺畅起来。

## 背景

过去几年 Kubernetes 进步巨大，社区繁荣，贡献者众多。代码库正逐渐走出所有代码都躺在 [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) 仓库里的单体结构，拆分成多个子项目。cluster-addons 的部分关注点，就是让其中一些子项目以易于组装、自监控、自愈、Kubernetes 原生的方式协同工作，使它们无需人工干预即可无缝运行。

社区正在探索用 operator 作为监控集群内各类资源并妥善管理这些资源的机制。除此之外，它还提供自愈能力，并且是一种 Kubernetes 原生模式，可以把「这些 addon 最好该怎么用」编码下来并妥善管理。

什么是集群 addon？集群 addon 是一组资源（比如 Service 和 Deployment），用来给 Kubernetes 集群补充额外功能。它们从很简单的东西——比如 Kubernetes dashboard（用于可视化）——一直到更复杂的家伙，比如 Calico（用于网络）。这些 addon 对集群里运行的不同应用、以及集群本身都至关重要。addon operator 提供了一种更好的方式来管理这些 addon，并理解组成该 addon 的各类资源的健康状况与状态。更深入的概览可以看[这篇文章](https://kubernetes.io/docs/concepts/overview/components/#addons)。

operator 是带有自定义资源定义的 custom controller，它编码了应用相关的知识，用于管理复杂的有状态应用。这是一个被广泛接受的模式。用 operator 管理 addon，并让这些 operator 编码「addon 最好该怎么工作」的知识，会带来很多好处，同时确立易于遵循和扩展的标准。这篇[文章](https://kubernetes.io/docs/concepts/extend-kubernetes/operator)对 operator 解释得很好。

addon operator 能解决很多问题，但它们自身也有挑战。[cluster-addons 项目](https://github.com/kubernetes-sigs/cluster-addons)下的那些还缺零件，仍停留在概念验证阶段。为 operator 生成 RBAC 配置是件痛苦的事，而且有时 operator 被授予了过大的权限。operator 的可扩展性也不好，它只从本地文件系统或 HTTP(S) 服务器拉取 manifest，而许多简单的 addon 都在生成同样的代码。

这个夏天我就在处理这些问题，用新的眼光去看它们，并为已知和未知的问题想出解法。

## 对 kubebuilder-declarative-pattern 的多项增强

[kubebuilder-declarative-pattern](https://github.com/kubernetes-sigs/kubebuilder-declarative-pattern)（下文简称 KDP）仓库是在 [kubebuilder](https://github.com/kubernetes-sigs/kubebuilder) SDK 之上加的一层 addon 专用工具。给 `kubebuilder create` 命令传入实验性的 `--pattern=addon` 参数即可启用它。两者一起生成 addon operator 的基础代码。实习期间，我在 KDP 和 cluster-addons 里做了若干功能。

{{< figure src="/images/posts/kubernetes/352-gsoc20-building-operators-for-cluster-addons/01-build-stack.svg"
    caption="addon operator 的构建栈：kubebuilder 生成骨架，KDP 以 --pattern=addon 在其上补 addon 专用工具，最终产出带 CRD 与 controller 的 operator。" >}}

### operator 版本检查

为 operator 启用版本检查，有助于让 addon 在不同版本之间的升级/降级更安全，即使 operator 本身的逻辑很复杂。它是一种把 addon 版本与「知道如何妥善管理该版本的 operator 版本」对应起来的方式。多数 addon 有多个版本，而这些版本可能需要以不同方式管理。该功能会检查自定义资源上的 `addons.k8s.io/min-operator-version` annotation——它声明管理这个版本所需的最低 operator 版本——并与当前 operator 的版本比对。如果 operator 版本低于要求的最低版本，operator 会暂停并报错，告诉用户 operator 版本太低。这有助于确保用正确的 operator 来管理对应的 addon。

### 用 Git 仓库存放 manifest

此前只支持用本地文件目录和 HTTPS 仓库存放 manifest。让 addon operator 的创建者能够把 manifest 存进 GitHub 仓库，可以加快开发并获得版本控制能力。启动 controller 时，你可以传一个 flag 来指定 channels 目录的位置。channels 目录里存放着不同版本的 manifest，controller 从这个目录拉取 manifest 并应用到集群。实习期间，我把它扩展到了 Git 仓库。

{{< figure src="/images/posts/kubernetes/352-gsoc20-building-operators-for-cluster-addons/02-reconcile-loop.svg"
    caption="reconcile 循环：CR 声明期望的 addon 版本，controller 从 channels 目录取出对应版本的 manifest 并 apply 到集群，变更事件再把 CR 送回队列。" >}}

> 💡 **译注**：为什么要把 manifest 放进一个可版本化的 channels 目录，而不是写进 operator？因为 addon 的升级在 Kubernetes 里应该只是「改一个字段」——把 CR 指到新版本，由 controller 找到该版本的 manifest 并 apply。这样 operator 代码里不需要内置任何 addon 知识，新增版本只是往目录里加一个子目录，回滚也只是把字段改回去。

### 用于临时关闭 reconcile 的 annotation

reconcile 循环负责确保期望状态与实际状态一致，这同时也会阻止对集群中对象的修改。这让实验、或者排查集群里可能出了什么问题变得困难，因为任何改动都会被迅速回滚。我的解决办法是允许用户在不想被 controller reconcile 的资源上放置 `addons.k8s.io/ignore` annotation。controller 会检查这个 annotation，并跳过该对象的 reconcile。要恢复 reconcile，把 annotation 从资源上移除即可。

### kubebuilder-declarative-pattern 对 unstructured 的支持

我做过的一个 operator 是一个通用 controller，它可以管理多个不需要额外配置的集群 addon。为此，operator 不能使用某个特定类型，而需要 kubebuilder-declarative-repo 支持 [unstructured.Unstructured](https://godoc.org/k8s.io/apimachinery/pkg/apis/meta/v1/unstructured#Unstructured) 类型。KDP 里有若干函数处理不了这个类型，如果传入的对象不是 `addonsv1alpha1.CommonObject` 类型就会返回错误。这些函数被改造为同时支持 `unstructured.Unstructured` 与 `addonsv1alpha.CommonObject`。

## 工具与 CLI 程序

我还写了一些命令行程序，用来让 addon operator 相关的工作更轻松。它们大多在 addon operator 之外也有用处，因为它们试图解决的是在 Kubernetes 里工作时任何地方都可能出现的具体问题。有机会的话，欢迎[去看看它们](https://github.com/kubernetes-sigs/cluster-addons/tree/master/tools)！

### RBAC 生成器

operator 最大的顾虑之一就是 RBAC。你得手动翻遍 manifest，为每个资源补上 RBAC 规则，因为 operator 在集群内运行时需要拥有创建、读取、更新、删除 manifest 中资源的权限。构建 [RBAC generator](https://github.com/kubernetes-sigs/cluster-addons/blob/master/tools/rbac-gen) 把编写 RBAC role 与 rolebinding 的过程自动化了。RBAC generator 的功能很简单：它接受 manifest 的文件名作为 flag，然后解析 manifest，取出资源的 API group 与 resource name，把它们加进一个 role。它把 role 与 rolebinding 输出到 stdout，如果解析到 `--out` flag，则输出到文件。

此外，这个工具还允许你把 manifest 中的 cluster role 分离出来，从而把 RBAC 拆开。这减轻了 operator 权限过大的安全顾虑——operator 原本需要拥有 clusterrole 的全部权限。如果你想自己应用这个 clusterrole、不把这些权限给 operator，可以传入 `--supervisory` 布尔 flag，这样生成器就不会把这些权限加进 role。这个 CLI 程序在[这里](https://github.com/kubernetes-sigs/cluster-addons/blob/master/tools/rbac-gen)。

### Kubectl Ownerref

一眼看出哪些对象是由某个 addon 自定义资源创建的，是件很难的事。这个 kubectl 插件缓解了这个痛点：它显示集群里某个资源通过 ownerref 拥有的所有对象。你只需把资源的 kind 和 name 作为参数传给程序，它就会在集群里查找这些对象，并给出该对象的 kind、name 和 namespace。传入自定义资源的 name 与 kind，就能得到 controller 正在 reconcile 的所有对象的总体概览，这可能会很有用。这个 CLI 程序在[这里](https://github.com/kubernetes-sigs/cluster-addons/tree/master/tools/kubectl-ownerref)。

## addon operator

要完整理解 addon operator，并改变它们被创建的方式，你必须试着创建并使用它们。这个夏天的一部分时间花在为一些流行 addon 构建 operator 上，比如 Kubernetes dashboard、flannel、NodeLocalDNS 等等。请查看 [cluster-addons](https://github.com/kubernetes-sigs/cluster-addons) 仓库了解不同的 addon operator。这一节里，我只重点介绍一个与其他略有不同的。

### Generic Controller

通用 controller 可以在不需要太多配置的 addon 之间共享。这减少了集群的资源消耗，因为它减少了需要运行的 controller 数量。此外，你不必自己构建 operator，直接用通用 controller 即可；当你觉得需求已经增长、需要一个更复杂的 operator 时，随时可以用 kubebuilder 脚手架生成代码，从通用 operator 停下的地方继续。要使用通用 controller，你可以用这个工具（[generic-addon](https://github.com/kubernetes-sigs/cluster-addons/blob/master/tools/generic-addon/README.md)）生成 CustomResourceDefinition（CRD）。你传入 kind、group，以及 channels 目录的位置（它也可以是 Git 仓库！）。这个工具会为你生成 CRD、RBAC manifest 以及两个自定义资源。

{{< figure src="/images/posts/kubernetes/352-gsoc20-building-operators-for-cluster-addons/03-generic-controller.svg"
    caption="共享的通用 controller：一个 controller 按 CR 里的 objectKind 找到各自的 channels 目录，从而同时管理多个无需额外配置的 addon。" >}}

流程如下：

- 创建 Generic CRD
- 用 [`generic-addon` 工具](https://github.com/kubernetes-sigs/cluster-addons/blob/master/tools/generic-addon/README.md)生成所有需要的 manifest

这个工具会创建：

1. 你的 addon 的 CRD
2. CustomResourceDefinition 的 RBAC 规则
3. 应用 manifest 所需的 RBAC 规则
4. 你的 addon 的自定义资源
5. 一个 Generic 自定义资源

Generic 自定义资源长这样：

```
apiVersion: addons.x-k8s.io/v1alpha1
kind: Generic
metadata:
 	name: generic-sample
spec:
  objectKind:
  kind: NodeLocalDNS
  version: "v1alpha1"
  group: addons.x-k8s.io
channel: "../nodelocaldns/channels"
```

应用这些 manifest，但务必先应用 CRD 再应用 CR。
然后运行 Generic controller，无论是跑在你自己的机器上还是集群内都可以。

如果你有兴趣构建一个 operator，请看[这份指南](https://github.com/kubernetes-sigs/cluster-addons/blob/master/dashboard/README.md)。

## 相关链接

- [实习期间工作内容的详细拆解](https://github.com/SomtochiAma/gsoc-2020-meta-k8s)
- [Addon Operator 的 KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cluster-lifecycle/addons/0035-20190128-addons-via-operators.md)
- [最初的 GSoC issue](https://github.com/kubernetes-sigs/cluster-addons/issues/39)
- [提交给 GSoC 的提案](https://github.com/SomtochiAma/gsoc-2020-meta-k8s/blob/master/GSoC%202020%20PROPOSAL%20-%20PACKAGE%20ALL%20THINGS.pdf)
- [对 kubernetes-sigs/cluster-addons 的所有提交](https://github.com/kubernetes-sigs/cluster-addons/commits?author=SomtochiAma)
- [对 kubernetes-sigs/kubebuilder-declarative-pattern 的所有提交](https://github.com/kubernetes-sigs/kubebuilder-declarative-pattern/commits?author=SomtochiAma)

## 后续工作

GSoC 期间在 cluster addons 上确实做了大量工作，但我们需要更多人来构建 operator 并在集群中使用它们。我们需要社区更广泛的采用。为你喜欢的 addon 构建 operator，然后告诉我们进展如何、有没有遇到问题。从这个 [README.md](https://github.com/kubernetes-sigs/cluster-addons/blob/master/dashboard/README.md) 开始吧。

## 致谢

我非常想感谢我的导师 [Justin Santa Barbara](https://github.com/justinsb)（Google）和 [Leigh Capili](https://github.com/stealthybox)（Weaveworks）。我的实习之所以棒，是因为他们很棒。他们为「指导应该是什么样」立下了黄金标准。他们随叫随到，总是愿意澄清任何困惑。我想我最喜欢的一点是，他们不只是甩任务，而是我们会开放地讨论哪里不对、哪里可以改进。他们真的是最棒的，我希望还能和他们再次合作！

另外，我要向 [Lubomir I. Ivanov](https://github.com/neolit123) 致以巨大谢意，感谢他评审了这篇博客文章！

## 结语

到目前为止，我对 Go、Kubernetes 的内部机制以及 operator 都学到了很多。最后我想鼓励大家参与开源（尤其是 Kubernetes :）），无论你的经验水平如何。对我来说这是一段很全面的经历，我也爱上了这个社区。这是一个很好的倡议，也是学习和结识很棒的人的好方式。特别感谢 Google 组织了这个项目。

如果你对集群 addon 感兴趣、想进一步了解 addon operator，欢迎加入我们在 Kubernetes Slack 上的 [#cluster-addons](https://kubernetes.slack.com/messages/cluster-addons) 频道。

---

*[Somtochi Onyekwere](https://twitter.com/SomtochiAma) 是一名软件工程师，热爱参与开源、探索云原生方案。*

---

## 总结

- **这次 GSoC 的产出是「补短板」，不是「造新东西」**：addon operator 的骨架早就在了，缺的是 RBAC 生成、可版本化的 manifest 来源、版本兼容校验这些让它能真正上集群的零件。
- **`channels` 目录是整套设计的关键抽象**：addon 的每个版本对应一个子目录，operator 只负责「按 CR 指的版本取 manifest 并 apply」，于是升级与回滚都退化成改一个字段。
- **`addons.k8s.io/ignore` 承认了 reconcile 的副作用**：控制器越有用，手改越难，这个 annotation 是给运维留的逃生口，用完记得删。
- **RBAC 生成器的 `--supervisory` 是权限收敛的具体手段**：默认把 clusterrole 权限也塞给 operator 会违背最小权限，拆分后权限留在集群侧。
- **通用 controller 是成本与灵活性的折中**：不需要配置的 addon 共用一个控制器省资源，但需求变复杂时要能用 kubebuilder 脚手架接着往下写，而不是把通用控制器改造成万能控制器。
- 一句话：把 addon 管理从「每个 addon 一套 operator」推向「一套模式 + 可版本化的数据」。
