# Kubernetes 1.18 特性：Server-side Apply Beta 2

> 原文标题：Kubernetes 1.18 Feature Server-side Apply Beta 2
> 原文链接：https://kubernetes.io/blog/2020/04/01/kubernetes-1.18-feature-server-side-apply-beta-2/
> 发布日期：2020-04-01
> 原文作者：Antoine Pelisse（Google）

---

## 核心要点

- Server-side Apply（SSA）把 `kubectl apply` 的逻辑搬到 apiserver：合并算法与字段所有权追踪都在服务端执行，客户端不再需要依赖 kubectl 的 Go 代码或 shell 调用。
- 1.18 的 Beta 2 补上了关键缺口：从 1.16 起就已是 Beta，但当时不会为「尚未被 apply 过的对象」追踪字段所有者；1.18 起**所有新建对象**都会带上 `managedFields`。
- 实现方式是 diff 每次更新，把「谁改了哪个字段、什么时候改的」写进对象 metadata 里的 `managedFields`；这个字段可能相当大。
- 最常用姿势是 `kubectl apply --server-side`，出现冲突时用 `--force-conflicts` 抢占字段所有权。
- 当时有两个重要限制：以 status 子资源 apply 时 status 会被忽略但仍会尝试获取字段（可能导致假冲突）；部分子资源（含 `scale`）不更新 `managedFields`，因此看不到 HPA 改副本数的记录。
- 后续目标是让 `--server-side` 成为默认，并改善客户端到服务端的迁移体验。

## 导读

客户端 apply 的问题在于「谁拥有哪个字段」这个信息只存在于客户端本地，服务端完全不知道。于是当两个人（或两个工具）同时改同一个对象的同一个字段时，没有任何一方能检测到冲突——后写的覆盖先写的，静默生效。Server-side Apply 的核心动作就是把这份所有权记录搬进对象本身：每次 apply 都在服务端做 diff，把变更字段与操作者写进 `managedFields`。1.18 的 Beta 2 不是一个新特性，而是补齐了 1.16 遗留的缺口——让新对象从一开始就带上这份记录。这篇文章篇幅不长，重点说清了三件事：`managedFields` 是什么、为什么 1.16 的 Beta 不够、以及当时还差在哪。

---

## 什么是 Server-side Apply？

Server-side Apply 是把 "kubectl apply" 迁移到 apiserver 的一项重要工作。它由 Apply 工作组于 2018 年启动。

用 kubectl 声明式地 apply 资源，暴露了以下挑战：

- 调用方要么得使用 kubectl 的 Go 代码，要么得通过 shell 调用 kubectl。
- kubectl 使用的 patch 格式 Strategic merge-patch 是自然生长出来的，在保持与各种 apiserver 版本兼容的前提下很难修正。
- 有些特性很难直接在客户端实现，例如 union（联合类型）。

Server-side Apply 是一种新的合并算法，同时还在 Kubernetes apiserver 上做字段所有权追踪。Server-side Apply 让冲突检测这类新特性成为可能：系统由此知道两个操作者何时在试图编辑同一个字段。

> 💡 **译注**：为什么「字段所有权」是 SSA 的真正难点？客户端 apply 本质上是一份完整的三方合并（last-applied 记录、本地文件、服务端现状），三方数据都在客户端手里，所以它天然知道「哪些字段是我上次设的」。而 SSA 把计算搬到了服务端，服务端只看到这一次的请求体，无法区分「用户想删除这个字段」和「用户根本没提这个字段」。`managedFields` 就是为此存在的：它以「字段路径 → 管理者」的映射，让服务端能还原出「这次请求里没出现的字段，是因为它从来就不归你管」。这也解释了为什么这个字段会很大——每个对象的每个字段都要记一笔。

## 它是怎么工作的，managedFields 是什么？

Server-side Apply 的工作方式是：追踪系统中的哪个操作者改动了对象的哪个字段。它通过 diff 对象的所有更新来做到这一点，并记录所有发生变化的字段以及操作发生的时间。所有这些信息都存储在对象 metadata 的 `managedFields` 里。由于对象可能有很多字段，这个字段可能相当大。

当有人执行 apply 时，我们就可以利用 `managedFields` 里存的信息来报告相关冲突，并帮助合并算法做出正确的处理。

{{< figure src="/images/posts/kubernetes/326-kubernetes-1.18-feature-server-side-apply-beta-2/01-managed-fields-flow.svg"
    caption="一次 server-side apply 的路径：apiserver 把请求体与现状 diff，合并后把「字段 → 管理者」写进对象 metadata 的 managedFields；与其他操作者撞车时返回冲突，可用 --force-conflicts 重新 apply 夺取所有权。" >}}

## 1.18 之前它不就已经是 Beta 了吗？

是的，Server-side Apply 从 1.16 起就是 Beta，但它不会为「尚未被 apply 过的对象」追踪字段的所有者。这意味着大多数对象都没有存储 `managedFields` metadata，这些对象的冲突也就无法解决。在 Kubernetes 1.18 中，所有新建对象都会附上 `managedFields`，从而提供准确的冲突信息。

## 我该怎么用它？

最常用的方式是通过 kubectl：`kubectl apply --server-side`。这很可能会显示出与其他操作者的冲突，包括客户端 apply。当这种情况发生时，可以用 `--force-conflicts` flag 强制解决冲突——它会夺取已变更字段的所有权。

## 当前限制

目前我们有两个重要限制，尤其是关于子资源的。第一，如果你带着 status 执行 apply，status 会被忽略。但我们仍然会尝试获取这些字段，这可能导致无效的冲突。第二，我们不会更新某些子资源上的 `managedFields`，包括 `scale`，因此你可能看不到 Horizontal Pod Autoscaler 修改副本数的那条信息。

## 接下来做什么？

我们正在努力改善用 kubectl 使用 server-side apply 的体验，并试图让它成为默认行为。作为其中的一部分，我们想改善从客户端 apply 到服务端 apply 的迁移。

## 我能帮忙吗？

当然可以！apply 工作组在 slack 的 #wg-apply 频道，也可以通过[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-wg-apply)参与，我们还每隔一个周二在 PT 时间 9:30 于 Zoom 上开会。我们有很多令人兴奋的特性要构建，需要各种各样的帮助。

我们也想借这个机会，感谢所有为促成这个新 Beta 而付出辛勤努力的贡献者：

- Daniel Smith
- Jenny Buckley
- Joe Betz
- Julian Modesto
- Kevin Wiesmüller
- Maria Ntalla

---

## 总结

- **SSA 解决的是「所有权不明」**：客户端 apply 的所有权信息留在本地，服务端无法检测冲突；SSA 把这份记录变成对象上的 `managedFields`，冲突检测才有依据。
- **Beta 2 的实质变化**：从「只有被 apply 过的对象才有 `managedFields`」变成「所有新对象都有」，覆盖面从局部扩大到全量——这才是它值得单独一个 Beta 版本号的原因。
- **迁移路径**：`kubectl apply --server-side` 可以先在非生产环境验证，遇到冲突用 `--force-conflicts` 抢占；注意它会真的夺取所有权，不要在多人协作的字段上随手加这个 flag。
- **两个必须知道的坑**：带 status 的 apply 会忽略 status 却仍尝试获取字段（假冲突）；`scale` 等子资源不写 `managedFields`，HPA 的副本数变更在审计视角里是隐形的。
- **一句话**：SSA 把 `apply` 从一个纯客户端技巧变成了 apiserver 的一等能力，代价是 `managedFields` 的存储开销与一段迁移期。
