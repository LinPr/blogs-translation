# 借助 kubectl 插件，把你的想法带给全世界

> 原文标题：Bring your ideas to the world with kubectl plugins
> 原文链接：https://kubernetes.io/blog/2020/02/28/bring-your-ideas-to-the-world-with-kubectl-plugins/
> 发布日期：2020-02-28
> 原文作者：Cornelius Weig（TNG Technology Consulting GmbH）

---

## 核心要点

- `kubectl` 自 v1.12 起支持插件：把符合 `kubectl-<name>` 命名的可执行文件放进 `PATH`，就能用 `kubectl <name>` 调用，体验和内置子命令一致。
- 把功能做进 `kubectl` 的成本很高：要走 KEP 讨论、适应代码库风格、通过多轮评审，且只能随 Kubernetes 版本发布——运气不好要多等 3 个月。
- 插件不受 `kubectl` 观感约束，可以做终端 UI、彩色输出等实验性交互；它同时是向 `kubectl` 提案新命令的试验场，`kubectl-debug` 就是先做插件、再走 KEP 转内置的例子。
- 技术选型按复杂度分档：简单封装写成 shell 脚本（体积小、跨平台、未编译更易被信任），逻辑复杂则用 Go + `client-go`，以 `sample-cli-plugin` 为模板。
- 分发推荐交给 `krew` 插件管理器，安装体验与可发现性最好。

## 导读

`kubectl` 要同时服务多种用户角色，而把每个想法都做进 `kubectl` 既不现实也不合适：KEP、评审、代码风格、发布周期，任何一环都可能让一个小工具等上几个月，甚至直接被拒。这篇文章给出的替代路径是插件机制——一个约定俗成的命名规则，让 `kubectl` 在遇到未知子命令时把控制权交给一个独立可执行文件。作者是 `kubectl` 插件的长期维护者，他把「为什么走插件」和「怎么写插件」讲清楚了：什么场景该用 shell、什么场景该用 Go，以及怎么分发。读完之后，你应该能判断自己的下一个想法该做成插件、还是该去写 KEP。

---

`kubectl` 是与 Kubernetes 交互最关键的工具，它要服务多种用户角色，而每种角色都有自己的需求和偏好。让 `kubectl` 做你需要的事，一种办法就是把新功能直接做进 `kubectl`。

## 把命令内置到 kubectl 的挑战

但这事说起来容易做起来难。作为 Kubernetes 如此重要的基石，对 `kubectl` 做任何有意义的改动都要先走 Kubernetes Enhancement Proposal（KEP）流程，在动手实现之前把打算做的改动讨论清楚。

到了实现阶段你会发现，`kubectl` 是一套设计精巧、同时也相当复杂的工程。你可能要花很长时间才能熟悉代码库的流程与风格，把想做的事真正做出来。接下来是评审环节，可能来回好几轮才能满足 Kubernetes 维护者的全部要求——毕竟从合并的那天起，他们就要接手这个功能的所有权，并长期维护它。

如果一切顺利，你终于可以庆祝了：代码会随下一个 Kubernetes 版本发布。嗯，运气不好的话，这也意味着你要再等 3 个月，才能让自己的想法出现在 `kubectl` 里。

以上还是「一切顺利」的理想路径。但也有充分理由说明，你的新功能可能永远进不了 `kubectl`。其一，`kubectl` 有自己特定的观感（look and feel），破坏这种风格不会被维护者接受。比如一个产生彩色输出的交互式命令，就和 `kubectl` 其余部分格格不入。其二，如果某个工具或命令只对极小比例的用户有用，维护者可能直接拒绝你的提案——`kubectl` 需要解决的是普遍需求。

但这并不意味着你没法把自己的想法交付给 `kubectl` 用户。

## 如果不必修改 kubectl 就能增加功能呢？

这正是 `kubectl` [插件](https://kubernetes.io/docs/tasks/extend-kubectl/kubectl-plugins/)的用武之地。从 `kubectl` v1.12 开始，你只要把可执行文件丢进 `PATH`，并遵循 `kubectl-myplugin` 的命名模式，就可以用 `kubectl myplugin` 执行它，感觉上就像 `kubectl` 的一个普通子命令。

插件让你有机会尝试新的体验：终端 UI、彩色输出、专门的功能，或者其他创新想法。你完全可以放开手脚，因为插件的所有者是你自己。

进一步说，对于那些你想提给 `kubectl` 的命令，插件提供了一个安全的试验空间。先以插件形式预发布，你就能更快把功能推给终端用户，并迅速收集反馈。例如 [kubectl-debug](https://github.com/verb/kubectl-debug) 插件正通过一份 [KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cli/20190805-kubectl-debug.md) 提议成为 `kubectl` 的内置命令。在此之前，插件作者可以先借助插件机制交付功能、收集反馈。

{{< figure src="/images/posts/kubernetes/319-bring-your-ideas-to-the-world-with-kubectl-plugins/01-plugin-dispatch.svg"
    caption="kubectl 插件的分发路径：kubectl 只按命名约定在 PATH 中找到同名可执行文件并启动子进程，插件自己用 client-go 与 API Server 通信。" >}}

> 💡 **译注**：插件机制之所以能做到「不改 `kubectl` 就扩展 `kubectl`」，关键在于它压根不是一套 API：`kubectl` 遇到不认识的子命令时，只是按 `kubectl-<子命令名>` 的约定去 `PATH` 里找一个可执行文件，找到就 exec 它。因此插件的权限边界、语言、依赖、发布节奏都归作者自己，代价是 `kubectl` 无法对插件做任何校验，装了什么插件就等于授予了什么权限。

## 如何开始开发插件

如果你已经有一个插件的想法，怎么把它最好地实现出来？先问自己：能不能把它写成对现有 `kubectl` 功能的封装？如果可以，把插件写成 shell 脚本通常是最好的做法——产物体积小、跨平台可用，而且因为不需要编译，信任成本更低。

反过来说，如果插件逻辑比较复杂，通用编程语言通常更合适。这里的标准选择是 Go，因为你可以用出色的 `client-go` 库与 Kubernetes API 交互。Kubernetes 维护的 [sample-cli-plugin](https://github.com/kubernetes/sample-cli-plugin) 演示了一些最佳实践，可以直接当作新插件项目的模板。

开发完成后，你只需要把插件交付给 Kubernetes 用户。为了获得最好的安装体验与可发现性，你应该考虑通过 [krew](https://github.com/kubernetes-sigs/krew) 插件管理器来分发。关于 `kubectl` 插件技术细节的深入讨论，请参阅 [kubernetes.io](https://kubernetes.io/docs/tasks/extend-kubectl/kubectl-plugins/) 上的文档。

---

## 总结

- **插件解决的是「分发」问题，不是「能力」问题。** 它能做的任何事，本质上都是调 `client-go` 或 `kubectl`，真正的收益是绕开了 KEP 与版本发布节奏。
- **判断标准很直接：** 功能只对少数人有用、或风格与 `kubectl` 不一致、或还在验证阶段，就做插件；反过来才值得走内置。
- **选型分两档：** 能靠现有 `kubectl` 命令拼出来的，用 shell 脚本；需要直接访问 API 或处理复杂逻辑的，用 Go + `client-go`。
- **插件是通向内置的跳板。** `kubectl-debug` 的路径（先发插件收反馈 → 再写 KEP 转正）值得复制。
- **分发别自己发明。** 交给 `krew`，才能同时拿到安装体验和被发现的机会。
