# 动态 Kubelet 配置

> 原文标题：Dynamic Kubelet Configuration
> 原文链接：https://kubernetes.io/blog/2018/07/11/dynamic-kubelet-configuration/
> 发布日期：2018-07-11

---

## 核心要点

- **Dynamic Kubelet Configuration**（随 Kubernetes 1.11 发布）把 Kubelet 的配置文件放进 ConfigMap，再让 Node 对象通过 `Node.Spec.ConfigSource.ConfigMap` 引用它，从而用 Kubernetes API 改动线上节点的 Kubelet 参数，不必 ssh 登录逐台改。
- 一次更新是「先落盘、再重启」的两段式：Kubelet watch 到引用的 ConfigMap 变化后，把文件 checkpoint 到本地磁盘，然后进程退出，由 OS 层的进程管理器拉起。
- 本地 checkpoint 让 Kubelet 在**无法访问 API server** 时也能重启并恢复配置，这是它能在节点故障场景下存活的前提。
- 回退是内建行为：新配置没过 Kubelet 内部校验就退回 **last-known-good**（默认是命令行 flag + 本地配置文件），并在 `Node.Status.Config` 里报错，不会把节点卡死。
- 命令行 flag 与配置文件重叠时，**flag 永远优先**，这是为向后兼容保留的硬规则。
- 该特性在 1.22 被弃用、1.24 被移除，本篇记录的是它在 1.11 的设计与操作方式。

## 导读

这篇文章要回答的是「为什么改一个 Kubelet 参数会这么麻烦」：Kubelet 跑在每台宿主机上，长期处在 Kubernetes API 的管理范围之外，于是调参只能靠 ssh、第三方配置管理工具，或者重装机器再迁移负载。动态 Kubelet 配置的做法很朴素——把配置文件变成 ConfigMap 里的一份数据，把「用哪份配置」变成 Node 对象上的一个引用，剩下的一致性、校验、回退交给 Kubelet 自己完成。读完你能理解它的四步状态机（分配、checkpoint、重启、校验）、为什么回退规则必须存在，以及它后来为什么被移除。

---

**编者注：该特性在 1.22 弃用后，已于 1.24 版本中移除。**

**编者注：本文是 [Kubernetes 1.11 新特性深度系列](https://kubernetes.io/blog/2018/06/27/kubernetes-1.11-release-announcement/)中的一篇。**

## 为什么需要动态 Kubelet 配置？

Kubernetes 提供的是一套以 API 为中心的工具链，它显著改善了应用与基础设施的管理工作流。然而，大多数 Kubernetes 安装都把 Kubelet 作为每台宿主机上的原生进程运行，处在标准 Kubernetes API 的管理范围之外。

在过去，这意味着集群管理员和服务提供商无法依靠 Kubernetes API 来重新配置运行中集群里的 Kubelet。实践中，运维人员只能 ssh 登录机器手工改配置、使用第三方配置管理自动化工具，或者干脆用目标配置装好新虚拟机再把负载迁移过去。这些做法都与具体环境强绑定，成本也可能很高。

动态 Kubelet 配置让集群管理员和服务提供商可以通过 Kubernetes API，重新配置运行中集群里的 Kubelet。

## 什么是动态 Kubelet 配置？

Kubernetes v1.10 已经可以通过 beta 阶段的[配置文件](/docs/tasks/administer-cluster/kubelet-config-file/) API 来配置 Kubelet。而 Kubernetes 早就有 ConfigMap 这层抽象，用来在 API server 中存放任意文件数据。

动态 Kubelet 配置扩展了 Node 对象：Node 可以引用一个 ConfigMap，而这个 ConfigMap 里装的就是同一类型的配置文件。当某个 Node 被更新为引用新的 ConfigMap 时，与之关联的 Kubelet 会尝试使用新的配置。

> 💡 **译注**：这里的关键设计是把「配置文件内容」和「这份配置该给谁」拆成两件事——前者是 ConfigMap 里的普通数据，后者只是 Node 对象上的一个字段。这样滚动发布、灰度、回滚都变成了对 Node 对象的普通写操作，可以复用已有的 API 权限与审计链路；代价是 Kubelet 必须先能读到 ConfigMap 才能完成一次收敛，这一点后面的 checkpoint 机制就是补上的。

## 它是怎么工作的？

动态 Kubelet 配置提供以下核心能力：

- Kubelet 尝试使用被动态分配的配置。
- Kubelet 把配置「checkpoint」到本地磁盘，使得在没有 API server 访问权限的情况下也能重启。
- Kubelet 在 Node 状态中报告**已分配**、**当前生效**和**最后一次已知良好**（last-known-good）的配置来源。
- 当被动态分配的配置无效时，Kubelet 自动回退到 last-known-good 配置，并在 Node 状态中报告错误。

要使用动态 Kubelet 配置，集群管理员或服务提供商首先要提交一个包含目标配置的 ConfigMap，然后逐个把 `Node.Spec.ConfigSource.ConfigMap` 引用指向这个新 ConfigMap。运维人员可以按自己期望的节奏更新这些引用，于是就有能力对新配置做受控的滚动发布。

每个 Kubelet 都在 watch 自己关联的那个 Node 对象，等待变化。当 `Node.Spec.ConfigSource.ConfigMap` 引用被更新时，Kubelet 会把这批文件写到本地磁盘，完成对新 ConfigMap 的「checkpoint」。随后 Kubelet 退出，由操作系统层面的进程管理器把它重新拉起。注意：如果 `Node.Spec.ConfigSource.ConfigMap` 引用没有被设置，Kubelet 就使用本机的 flag 加本地配置文件。

重启之后，Kubelet 会尝试使用新 checkpoint 里的配置。如果新配置通过了 Kubelet 的内部校验，Kubelet 就更新 `Node.Status.Config`，表明自己正在使用新配置；如果新配置无效，Kubelet 会回退到 last-known-good 配置，并在 `Node.Status.Config` 中报告错误。

需要注意，默认的 last-known-good 配置是 Kubelet 命令行 flag 与本地配置文件的组合。为了向后兼容，与配置文件有重叠的命令行 flag 永远优先于本地配置文件，也优先于动态配置。

下图是单个 Node 上一次配置更新的高层概览：

{{< figure src="/images/posts/kubernetes/224-dynamic-kubelet-configuration/01-config-update-flow.svg"
    caption="管理员只改 Node 对象里的引用，Kubelet 自己 watch 到变更、把 ConfigMap 内容 checkpoint 到本地磁盘，再重启生效。" >}}

校验失败时的路径则是一条回流：

{{< figure src="/images/posts/kubernetes/224-dynamic-kubelet-configuration/02-fallback.svg"
    caption="新配置未通过内部校验时不会强行应用，而是回到 last-known-good，并把失败原因写进 Node.Status.Config。" >}}

## 我可以在哪里了解更多？

请参阅官方教程 /docs/tasks/administer-cluster/reconfigure-kubelet/，其中有更深入的用户工作流细节，包括一份配置如何成为 last-known-good、Kubelet 如何 checkpoint 配置，以及可能出现的失败模式。

> 💡 **译注**：把「用哪份配置」寄存在 API server、把「配置内容」寄存在节点磁盘的设计，在真实集群里会带来一个运维上的麻烦：节点上实际生效的配置，取决于最后一次成功 checkpoint 与最后一次校验结果的叠加，而这个叠加结果只体现在 `Node.Status.Config` 的三个字段里。一旦节点长期离线、ConfigMap 被删除、或者有人在滚动过程中把引用指错，排查就必须登机看磁盘上的 checkpoint 而不是看集群状态。这也是后来社区宁可保留静态配置文件、把改动放到节点换镜像的流程里的原因之一——可观测性比「能远程改」更值钱。

---

## 总结

- **解决什么**：Kubelet 长期在 API 之外，改一个参数要么 ssh、要么换机器；动态配置把这件事变成对 Node 对象的一次写操作。
- **四步状态机**：提交 ConfigMap → 更新 `Node.Spec.ConfigSource.ConfigMap` → Kubelet checkpoint 到本地磁盘并重启 → 校验通过则生效、失败则回退。
- **为什么要有本地 checkpoint**：没有它，Kubelet 一旦在 API server 不可达时重启，就不知道该用哪份配置；checkpoint 让节点的启动不依赖控制面。
- **优先级规则**：命令行 flag 高于本地配置文件，也高于动态配置，这是为兼容老集群保留的。
- **容易踩的坑**：它不是「开了开关就全集群生效」——每个 Node 都要被显式指过去，漏掉一台就还是老配置；而且生效与否只能从 `Node.Status.Config` 的三个字段读出来。
- **它的结局**：1.22 弃用、1.24 移除。理解这段设计仍然有价值，因为它把「配置分发 + 校验 + 回退」这三个问题摆得很清楚，这三个问题在任何远程配置系统里都会重现。
