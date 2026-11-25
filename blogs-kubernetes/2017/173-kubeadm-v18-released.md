# kubeadm v1.8 发布：为 Kubernetes 集群带来简便升级

> 原文标题：kubeadm v1.8 Released: Introducing Easy Upgrades for Kubernetes Clusters
> 原文链接：https://kubernetes.io/blog/2017/10/kubeadm-v18-released/
> 发布日期：2017-10-25
> 原文作者：Lucas Käldström（Weaveworks）

---

## 核心要点

- kubeadm v1.8.0 与 Kubernetes v1.8.0 同步发布，最重要的新能力是控制平面的**一条命令升级**：`kubeadm upgrade plan` 检查、`apply` 执行。
- `--dry-run` 让升级从「盲操作」变成可预演，升级前能看到确切影响。
- Self-hosting（控制平面自身作为集群内负载）以 alpha 特性门控 `SelfHosting=true` 提供，计划到 v1.9.0 才设为默认。
- `kubeadm alpha phase` 把 bootstrap 拆成可单独调用的原子步骤，让工具链能只借用其中几步。
- Bootstrap Token 从 alpha 升到 beta；v1.8 起 kubeadm 把配置存入集群内 ConfigMap，升级时自动读取，不再要求用户记住手工改动。
- kubeadm 只负责「bootstrap 出一个最小可用集群」，不负责装机器、也不默认装 Dashboard 等附加组件。

## 导读

kubeadm 从 2016 年 9 月首次亮相，到 v1.8 这一步的重心从「安全」转到了「可升级、可扩展」。这篇文章由 SIG Cluster Lifecycle 的维护者执笔，逐版回顾了 v1.6 的安全加固、v1.7 的 Node Authorizer，然后重点讲 v1.8 的三件事：升级体验、self-hosting、模块化。它同时也清楚划定了 kubeadm 的边界——哪些事它做、哪些事它有意不做。读完这篇你能判断自己该不该用 kubeadm 升级、self-hosting 在当时能不能上生产，以及参与这个 SIG 的入口在哪。

---

***编者按：**本文是 [Kubernetes 1.8 新特性深度系列](/blog/2017/10/five-days-of-kubernetes-18) 中的一篇。*

自 [2016 年 9 月](https://kubernetes.io/blog/2016/09/how-we-made-kubernetes-easy-to-install)首次亮相以来，Cluster Lifecycle Special Interest Group（SIG）已经把 kubeadm 打造为最简单的 Kubernetes bootstrap 方式。现在，我们与 [Kubernetes v1.8.0](https://kubernetes.io/blog/2017/09/kubernetes-18-security-workloads-and) 同步发布 kubeadm v1.8.0。本文会带你走过自上次更新以来我们对 kubeadm 所做的改动、kubeadm 的适用范围，以及你可以如何参与这项工作。

## 安全优先：kubeadm v1.6 与 v1.7

此前我们讨论过 [kubeadm v1.6 的更新计划](https://kubernetes.io/blog/2017/01/stronger-foundation-for-creating-and-managing-kubernetes-clusters)。v1.6 的首要关注点是安全。随着 RBAC 进入 beta，我们开始强制执行基于角色的访问控制；为集群内不同的系统组件赋予唯一身份并锁定权限；关闭不安全的 `localhost:8080` API server 端口；开始对发往 kubelet 的所有 API 调用做鉴权；并[改进了 token discovery](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/cluster-lifecycle/bootstrap-discovery.md) 方式——这是 v1.5 里用的老办法。Token discovery（也就是 Bootstrap Tokens）在 v1.8 进入 beta。

就特性数量而言，kubeadm v1.7.0 相比 v1.6.0 和 v1.8.0 是个小得多的发布。主要新增是强制执行 [Node Authorizer](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/node/kubelet-authorizer.md)——它显著缩小了 Kubernetes 集群的攻击面——以及对 v1.6 集群初步的、有限的升级支持。

## v1.8 中更简便的升级、可扩展性与稳定化

在 Kubernetes v1.7.0 与我们的稳定期（code freeze）之间有八周时间，用来实现新特性并稳定即将发布的 v1.8.0。kubeadm v1.8.0 的目标是让它更具可扩展性。我们希望在这个周期里加入大量新特性和改进，而我们做到了。

### 升级，以及更好的可观察性

kubeadm v1.8.0 中最重要的更新（也是我最喜欢的新特性）是控制平面的**一条命令升级**。虽然 v1.7.0 已有升级集群的能力，但用户体验远不理想，过程也有风险。

现在，你可以通过输入下面的命令轻松检查系统能否执行升级：

```
$ kubeadm upgrade plan
```

它会告诉你可升级到哪些版本，以及集群的健康状况。

你可以通过指定 `--dry-run` 标志来检视升级会对系统造成什么影响。在 kubeadm 的早前版本中，升级本质上是盲操作——你只能猜测升级会对集群产生什么影响。有了新的 dry run 特性，不再有未知数。在真正执行之前，你能确切看到应用这次升级会做什么。

确认升级将如何影响集群之后，你可以输入下面的命令应用升级：

```
$ kubeadm upgrade apply v1.8.0
```

相比之前的版本，这是更干净、更安全的升级方式。与任何升级或降级一样，建议先用你惯用的方案备份集群。

## Self-hosting

这里的 self-hosting 指一种特定的控制平面搭建方式。self-hosting 概念最初由 CoreOS 在其 [bootkube](https://github.com/kubernetes-incubator/bootkube) 项目中提出。长期目标是把这项功能（当前处于 alpha 阶段）并入通用的 kubeadm 工具箱。Self-hosting 意味着控制平面组件——API Server、Controller Manager 和 Scheduler——本身就是它们所运行的那个集群里的工作负载。这意味着控制平面组件可以用 Kubernetes 原语来管理，这带来诸多好处。例如，scheduler 和 controller-manager 这类需要 leader election 的组件，如果以 DaemonSet 方式运行，在实现 HA 时会自动在所有 master 上运行。Kubernetes 的滚动升级可以用于控制平面组件的升级，而为使这一点生效几乎不需要写额外的代码——它本身就是 Kubernetes 的内置原语之一！

Self-hosting 要到 v1.9.0 才会成为默认，但用户可以在实验性集群里轻松测试这项功能。如果你测试了，我们非常希望听到你的反馈！

你可以通过启用它的特性门控来测试 self-hosting：

```
$ kubeadm init --feature-gates=SelfHosting=true
```

{{< figure src="/images/posts/kubernetes/173-kubeadm-v18-released/01-self-hosting.svg"
    caption="self-hosting 前后控制平面的位置差异：从宿主机上的 systemd unit / 静态 Pod，变成集群内由 DaemonSet 管理的工作负载，从而复用滚动升级与 leader election 等原语。" >}}

## 可扩展性

我们加入了一些新的可扩展性特性。你可以把某些任务——比如生成证书、写入控制平面参数——委托给 kubeadm，同时仍然自己驱动控制平面的 bootstrap 过程。基本上，你可以让 kubeadm 做其中一部分，在需要定制的地方自己补上。此前，你只能用 kubeadm init 完成「全套套餐」。`kubeadm alpha phase` 命令的加入支撑了我们让 kubeadm 更模块化的目标，让你能调用 bootstrap 过程中的原子子步骤。

在 v1.8.0 中，`kubeadm alpha phase` 就只是这样：一个 alpha 预览。我们希望在 v1.9.0 中能把这个命令以 `kubeadm phase` 的名字升到 beta。我们迫不及待想听到社区关于如何更好地改进这项特性的反馈！

## 各项改进

除了新的 kubeadm 特性，我们也对既有特性做了改进。让 `kubeadm join` 如此简短好用的 Bootstrap Token 特性已从 alpha 升到 beta，并获得了更多安全能力。

如果你在 v1.6 或 v1.7 中对系统做过定制，升级集群时你得自己记住那些定制是什么。现在不用了：从 v1.8.0 开始，kubeadm 会把你的配置上传到集群内的一个 ConfigMap 中，之后在升级时读回这份配置，带来无缝的用户体验。

首个证书轮换特性在 v1.8 进入 beta，这很令人欣慰。多亏 [Auth Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-auth)，Kubernetes 的节点组件 kubelet 现在可以[自动轮换它的客户端证书](https://github.com/kubernetes/features/issues/266)。我们预期这一领域会持续改进，并继续作为这项跨 SIG 工作的一部分，让任意集群里所有证书都能轻松轮换。

最后但同样重要的是，kubeadm 现在更有韧性了。`kubeadm init` 会更早发现更多有问题的环境，并超时退出，而不是永远等待预期条件成立。

## kubeadm 的适用范围

由于 Kubernetes 有太多不同的端到端安装器，生态里存在一定程度的碎片化。随着 Kubernetes 每个新版本的发布，这些安装器自然会越发分化。如果用户依赖安装器特有的、完全没有标准化的变体和钩子，日后就会出问题。我们从一开始的目标，就是让 kubeadm 成为部署 Kubernetes 集群的构建块，并把 `kubeadm init` 和 `kubeadm join` 作为面向 Kubernetes 新用户的最佳实践「快速路径」。理想情况下，以 kubeadm 作为所有部署方式的基础，会让创建符合规范的集群变得更容易。

kubeadm 执行的是把最小可用集群跑起来所必需的操作。按设计，它只关心 bootstrap，不关心机器供给。同理，默认安装各种锦上添花的附加组件——比如 [Kubernetes Dashboard](https://github.com/kubernetes/dashboard)、某些监控方案、云厂商特有的 addon 等——也不在它的范围内。相反，我们期望更高层、更贴合场景的工具构建在 kubeadm 之上，由它们安装最终用户需要的软件。

## v1.9.0 及以后

kubeadm 的未来里有什么？

#### 计划中的特性

我们计划在 v1.9.0 中把高可用（复制的 etcd、多个冗余的 API server 以及其他控制平面组件）作为 alpha 特性来解决。这一直是用户群体反复提出的需求。

另外，我们希望让 self-hosting 成为部署控制平面的默认方式：如果我们可以依靠 Kubernetes 自己的工具来管理集群组件，Kubernetes 会变得容易管理得多。

#### 推动 kubeadm 采用与参与方式

[kubeadm adoption working group](https://github.com/kubernetes/community/tree/master/wg-kubeadm-adoption) 是 SIG Cluster Lifecycle 与 Kubernetes 生态其他参与方之间持续进行的协作。这个工作组专注于让 kubeadm 更具可扩展性，以推动社区里其他端到端安装器采用它。欢迎所有人加入。到目前为止，我们很高兴地宣布 [kubespray](https://github.com/kubernetes-incubator/kubespray) 已开始在底层使用 kubeadm，并同时获得了新特性！我们很期待看到其他项目跟进，让生态更强壮。

kubeadm 是了解 Kubernetes 的好途径：它把 Kubernetes 的所有组件捆绑进一个包。想进一步了解 kubeadm 底层到底做了什么，[这份文档](https://github.com/kubernetes/kubeadm/blob/master/docs/design/design_v1.8.md)描述了 v1.8.0 中 kubeadm 的各项功能。

如果你想参与这些工作，加入 SIG Cluster Lifecycle。我们每周二 16:00 UTC [在 Zoom 上开会](https://github.com/kubernetes/community/tree/master/sig-cluster-lifecycle)。关于周会讨论内容的更多信息，[请看我们的会议记录](https://docs.google.com/document/d/1deJYPIF4LmhGjDVaqrswErIrV7mtwJgovtLnPCDxP7U/edit)。即使你不想马上跳出来讲自己的想法，会议也是很好的学习机会。你也可以订阅我们的[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-cluster-lifecycle)、加入 [Slack 频道](https://kubernetes.slack.com/messages/sig-cluster-lifecycle)，或者查看我们过往会议的[视频存档](https://www.youtube.com/playlist?list=PL69nYSiGNLP29D0nYgAGWt1ZFqS9Z7lw4&disable_polymer=true)。即使你一开始只想看看视频会议，我们也很高兴欢迎你成为 SIG Cluster Lifecycle 的新成员！

如果你想知道 kubeadm 开发者在 Kubernetes 发布周期中的某个时间点在做什么，请看[这份文档](https://github.com/kubernetes/kubeadm/blob/master/docs/release-cycle.md)。最后，如果我们即将开展的任何项目让你感兴趣，别犹豫，加入进来！

> 💡 **译注**：self-hosting 的价值不在「少装几个二进制」，而在于让控制平面的升级走和应用一样的路径：滚动升级、health check、自动重启都是 Kubernetes 现成的原语。传统上控制平面跑在宿主机上，升级 kubeadm 集群意味着重新执行 init/join 并承担停机风险；self-hosting 之后，升级一个 master 就是一次 DaemonSet 的滚动更新。这也是为什么文中说「几乎不需要写额外代码」——省掉的是每个发行版各自实现的那套控制平面升级逻辑。代价是 bootstrap 阶段的先有鸡还是先有蛋问题：集群还没起来时，谁来跑这些 Pod？这也是它长期停留在 alpha、直到后续版本才逐步推进的原因。

---

## 总结

1. **v1.8 的核心变化是升级体验**。`kubeadm upgrade plan` 负责检查和预演，`upgrade apply` 负责执行，`--dry-run` 让升级从盲操作变成可验证的操作。
2. **self-hosting 在 v1.8 仍是 alpha**，要用 `--feature-gates=SelfHosting=true` 显式开启；官方口径是 v1.9.0 才设为默认，所以当时不该上生产。
3. **配置落到 ConfigMap 是容易被忽略的一处改进**。它让「升级时忘掉当初改过什么」这个高频事故消失，升级从需要人肉记忆变成工具可复现。
4. **kubeadm 的边界要记清**：负责 bootstrap，不负责机器供给，也不默认装 Dashboard 或监控。附加能力交给构建在它之上的工具（如 kubespray）。
5. **模块化的方向是 `phase` 子命令**。v1.8 里它是 `kubeadm alpha phase`，把 bootstrap 拆成原子步骤，让别的安装器能只复用其中几步而不是整个 init。
6. **需要提前规划的是 HA**。v1.8 的 kubeadm 还不解决多 master 与复制 etcd，这项能力被明确排进 v1.9.0。
