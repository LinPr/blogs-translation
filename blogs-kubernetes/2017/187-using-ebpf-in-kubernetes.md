# 在 Kubernetes 中使用 eBPF

> 原文标题：Using eBPF in Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/12/using-ebpf-in-kubernetes/
> 发布日期：2017-12-07

---

## 核心要点

- eBPF 是内核里的一个虚拟机：程序加载时由 verifier 静态校验（查循环、查代码长度），挂载到内核对象后，事件发生时才执行。
- 与只能挂在 socket 上的 classic BPF 相比，eBPF 新增了 kprobe/uprobe、tracepoint、tc、XDP 等挂载点，以及可与用户态通信的 map。
- 2017 年已在生产的 Kubernetes 用例有三类：Cilium 用 tc/XDP 做网络策略，Weave Scope 用 kprobe 追 TCP 连接，seccomp-bpf 在 Docker/rkt/Kubernetes 里限制系统调用。
- Linux 4.10 引入的 cgroup-bpf 让「按 Pod / 按容器」的网络统计成为可能，但当时受限于 Docker 与 Kubernetes 尚未支持 cgroup v2，只能停在原型阶段。
- Landlock 让非特权应用给自己建沙箱：它能拿到内核对象引用而非裸指针，因而可以做 seccomp-bpf 做不到的「基于文件」的决策。
- 审计层面，`kubectl exec` 的审计事件只能记录「有人进过容器」，eBPF 可以补齐「在里面执行了哪些命令」。

## 导读

Kubernetes 把节点上的细节都藏起来了：应用开发者不需要懂 iptables、cgroup、namespace、seccomp，甚至不必知道容器运行时是什么。但这些能力并没有消失，它们只是被下沉到了内核，而 eBPF 正是把内核能力变成「可编程接口」的那层机制。这篇文章写于 2017 年底，是 Kinvolk 团队给 Kubernetes 社区的一份 eBPF 导览：先解释 BPF/eBPF 到底是什么，再逐个数清当时的落地项目（Cilium、Weave Scope、seccomp-bpf），最后展望尚未实现的用例（cgroup 级网络统计、Landlock、exec 会话审计）。读完之后你能判断：某个可观测性或安全需求，是否值得用 eBPF 去做，以及当时的瓶颈究竟在**内核能力**还是在**上层编排系统还没跟上**。

---

## 引言

Kubernetes 提供了一套高层 API 和一组组件，几乎把系统层面发生的所有复杂（以及对某些人来说相当有趣）的细节都隐藏了起来。应用开发者不再需要了解机器的 IP tables、cgroups、namespaces、seccomp，如今甚至不需要知道自己的应用跑在哪个[容器运行时](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes)之上。但在底层，Kubernetes 以及它所依赖的技术（例如容器运行时）大量利用了 Linux 的核心功能。

本文聚焦其中一项正越来越多地用于网络、安全与审计、追踪与监控工具的核心 Linux 功能，它叫[扩展伯克利包过滤器](http://man7.org/linux/man-pages/man2/bpf.2.html)（extended Berkeley Packet Filter，eBPF）。

**注意：** *本文中两个缩写都会出现：eBPF 和 BPF。前者指扩展后的 BPF 功能，后者指「经典」BPF 功能。*

## 什么是 BPF？

BPF 是驻留在 Linux 内核里的一个小型虚拟机，用来运行 BPF 程序。运行之前，BPF 程序通过 [`bpf()`](http://man7.org/linux/man-pages/man2/bpf.2.html) 系统调用加载，并做安全检查：检查是否有循环、检查代码长度等等。BPF 程序被挂载到内核对象上，当这些对象上发生事件时（例如某个网络接口收到一个数据包）被执行。

下图示意一次加载与执行：

{{< figure src="/images/posts/kubernetes/187-using-ebpf-in-kubernetes/01-bpf-lifecycle.svg"
    caption="eBPF 程序的生命周期：用户态编译出字节码，经 bpf() 进入内核，verifier 在加载阶段做静态校验，挂载后由事件驱动执行。" >}}

## BPF 的超能力

BPF 程序天生是事件驱动的——这是一个极其强大的概念：事件发生时，在内核里执行代码。[Netflix 的 Brendan Gregg](http://www.brendangregg.com/bio.html) 把 BPF 称作一种 [Linux 超能力](http://www.brendangregg.com/blog/2016-03-05/linux-bpf-superpowers.html)。

## eBPF 里的那个「e」

传统上，BPF 只能挂到 socket 上做 socket 过滤。BPF 的第一个用例就在 `tcpdump` 里：运行 `tcpdump` 时，过滤条件被编译成一个 BPF 程序，挂到原始的 `AF_PACKET` socket 上，从而打印出被过滤后的数据包。

但这些年来，eBPF 增加了挂载到[其他内核对象](https://github.com/torvalds/linux/blob/v4.14/include/uapi/linux/bpf.h#L117-L133)的能力。除 socket 过滤外，当时已支持的挂载点包括：

- Kprobes（以及用户态对应物 uprobes）
- Tracepoints
- 网络调度器或 qdisc，用于分类或执行动作（tc）
- XDP（eXpress Data Path）

这些能力，加上内核内 helper 函数、可与用户态通信的共享数据结构（map）等更新的特性，共同扩展了 BPF 的能力边界。

> 💡 **译注**：理解 eBPF 的关键，是意识到它把「内核改代码」变成了「内核加载程序」。传统做法要在内核里加一段 C 代码、重编模块、重启机器；eBPF 则是把一段受限字节码交给内核，由 verifier 在加载前证明它不会死循环、不会越界访问。正是这个「先证明再执行」的约束，才让 eBPF 能在生产内核上被安全地动态加载——这也是它能在短短几年里替代掉大量 `iptables` 规则和内核模块的原因。

## eBPF 在 Kubernetes 中的现有用例

已有若干开源 Kubernetes 工具在使用 eBPF，其中不少用例值得细看，尤其是在网络、监控和安全工具领域。

## 用 Cilium 做动态网络控制与可见性

[Cilium](https://github.com/cilium/cilium) 是一个网络项目，大量使用 eBPF 的超能力为容器化系统路由和过滤网络流量。借助 eBPF，Cilium 可以动态生成并应用规则——甚至能落到设备层的 XDP——而无需修改 Linux 内核本身。

Cilium Agent 运行在每台主机上。它不去管理 IP tables，而是把网络策略定义转换成 BPF 程序，加载进内核并挂载到容器的虚拟以太网设备上。这些程序在每一个发出或收到的数据包上执行——也就是逐包应用规则。

下图展示了 Cilium 项目的工作方式：

{{< figure src="/images/posts/kubernetes/187-using-ebpf-in-kubernetes/02-cilium-datapath.svg"
    caption="Cilium 的数据路径：NetworkPolicy 被 Agent 翻译成 BPF 程序后挂在容器 veth 上，每个数据包收发时逐包匹配，而不是生成 iptables 规则链。" >}}

取决于所应用的网络规则，BPF 程序可能通过 [tc](http://man7.org/linux/man-pages/man8/tc.8.html) 或 [XDP](https://www.iovisor.org/technology/xdp) 挂载。通过 XDP，Cilium 可以把 BPF 程序挂到尽可能低的位置，而这也是整个网络软件栈中性能最高的位置。

如果你想深入了解 Cilium 如何使用 eBPF，可以看该项目的 [BPF 与 XDP 参考指南](http://cilium.readthedocs.io/en/latest/bpf/)。

## 在 Weave Scope 中追踪 TCP 连接

[Weave Scope](https://github.com/weaveworks/scope) 是一个用于监控、可视化容器化系统并与之交互的工具。这里我们只关注 Weave Scope 是如何拿到 TCP 连接的。

Weave Scope 采用一个运行在集群每个节点上的 agent。agent 监控系统、生成报告并发送给 app server；app server 汇总收到的报告，把结果呈现在 Weave Scope UI 里。

为了准确画出容器之间的连接，agent 把 BPF 程序挂载到 kprobes 上，以追踪 socket 事件：连接的打开与关闭。这个 BPF 程序 [tcptracer-bpf](https://github.com/weaveworks/tcptracer-bpf) 被编译成 ELF 目标文件，并通过 [gobpf](https://github.com/iovisor/gobpf) 加载。

（顺带一提，Weave Scope 还有一个利用 eBPF 的插件：[HTTP statistics](https://github.com/weaveworks-plugins/scope-http-statistics)。）

想了解它如何工作、以及为什么这么设计，可以读 [Kinvolk](https://kinvolk.io/) 团队为 [Weaveworks Blog](https://www.weave.works/blog/) 写的[这篇详尽的文章](https://www.weave.works/blog/improving-performance-reliability-weave-scope-ebpf/)，也可以看[最近的一次演讲](https://www.youtube.com/watch?v=uTTFUpT0Sfw&list=PLWYdJViL9Eio5o5j4Uth_-Mt0FPrYXNwx)。

## 用 seccomp-bpf 限制系统调用

Linux 有 300 多个系统调用（read、write、open、close 等）可供使用——或者滥用。大多数应用只需要其中很小一部分就能正常工作。[seccomp](https://en.wikipedia.org/wiki/Seccomp) 是 Linux 的一项安全设施，用来限制应用可用的系统调用集合，从而限制潜在的滥用。

seccomp 的原始实现限制得非常死。一旦启用，如果应用试图做任何超出「读写已经打开的文件」范围的事，seccomp 就会发出 `SIGKILL` 信号。

[seccomp-bpf](https://blog.yadutaf.fr/2014/05/29/introduction-to-seccomp-bpf-linux-syscall-filter/) 支持更复杂的过滤器和更丰富的动作范围。seccomp-bpf 又称 seccomp mode 2，允许以 BPF 程序的形式施加自定义过滤器。BPF 程序加载后，过滤器作用于每一次系统调用，并采取相应的动作（Allow、Kill、Trap 等）。

seccomp-bpf 在 Kubernetes 工具中被广泛使用，也直接暴露在 Kubernetes 中。例如，Docker 用它施加自定义的 [seccomp 安全 profile](https://docs.docker.com/engine/security/seccomp/)，rkt 用它施加 [seccomp isolators](https://github.com/rkt/rkt/blob/5fadf0f1f444cdfde40d57e1d199b6dd6371594c/Documentation/seccomp-guide.md)，Kubernetes 自己则在 [Security Context](/docs/tasks/configure-pod-container/security-context/) 中用到了它。

但在所有这些场景中，BPF 的使用都被隐藏在 [libseccomp](https://github.com/seccomp/libseccomp) 之后。在幕后，libseccomp 根据提供给它的规则生成 BPF 代码；程序生成后即被加载，规则随之生效。

## eBPF 在 Kubernetes 中的潜在用例

eBPF 是一项相对较新的 Linux 技术，因此还有许多用途尚未被探索。eBPF 本身也在演进：新特性不断被加入，从而让当前还做不到的用例成为可能。接下来的几节，我们会看一些最近才变得可行、以及尚在地平线上的用例。我们希望这些特性会被开源工具所利用。

## Pod 与容器级别的网络统计

BPF 的 socket 过滤并不新鲜，但**按 cgroup** 做 BPF socket 过滤是新的。Linux 4.10 引入的 [cgroup-bpf](https://lwn.net/Articles/698073/) 允许把 eBPF 程序挂到 cgroup 上。挂载之后，进入或离开该 cgroup 中任一进程的所有数据包都会触发这个程序。

[cgroup](http://man7.org/linux/man-pages/man7/cgroups.7.html) 的用途之一是对进程做层级化分组。在 Kubernetes 里，这种分组正好落在容器这一层。利用 cgroup-bpf 的一个想法，是安装收集详细的按 Pod / 按容器网络统计的 BPF 程序。

通常这类统计是通过周期性读取 Linux `/sys` 目录下的相关文件，或使用 Netlink 来收集的。改用挂在 cgroup 上的 BPF 程序后，我们能拿到细节丰富得多的统计数据：比如 TCP 443 端口上有多少包/字节，或者来自 IP 10.2.3.4 的有多少包/字节。总的来说，因为 BPF 程序拥有内核上下文，它们可以安全、高效地把更详细的信息送到用户态。

为验证这个想法，Kinvolk 团队实现了一个概念验证项目：<https://github.com/kinvolk/cgnet>。它给每个 cgroup 挂一个 BPF 程序，并把信息导出到 [Prometheus](https://prometheus.io/)。

当然还有其他有趣的可能，比如真正做数据包过滤。但当时挡在这条路前面的障碍是：cgroup-bpf 所需的 cgroup v2 支持，在 [Docker](https://github.com/opencontainers/runc/issues/654) 和 Kubernetes 里还没有。

> 💡 **译注**：这条「内核已就绪、编排层还没跟上」的错位值得记住。cgroup-bpf 在 4.10 就有了，但只有当容器运行时真正把容器进程放进 cgroup v2 层级、并且 Pod 的 cgroup 路径可被稳定推导时，按 Pod 统计才落地。这也是为什么这类能力的普及速度，往往取决于容器运行时和 kubelet 的节奏，而不是内核版本。

## 应用自施加的 LSM

[Linux Security Modules](https://en.wikipedia.org/wiki/Linux_Security_Modules)（LSM）为 Linux 内核中的安全策略实现了一套通用框架，[SELinux](https://wiki.centos.org/HowTos/SELinux) 和 [AppArmor](https://wiki.ubuntu.com/AppArmor) 就是其中两例。这两者都在系统全局范围内实现规则，把配置安全策略的责任压在管理员身上。

[Landlock](https://landlock.io/) 是另一个正在开发中的 LSM，将会与 SELinux 和 AppArmor 共存。最初的补丁集已提交给 Linux 内核，当时处于早期开发阶段。它与其他 LSM 的主要区别在于：Landlock 的设计目标是让**非特权应用**构建自己的沙箱，也就是让应用约束它自己，而不是依赖全局配置。有了 Landlock，应用可以加载一个 BPF 程序，并在进程执行特定动作时让它运行。例如，当应用用 `open()` 系统调用打开文件时，内核会执行该 BPF 程序，并根据其返回值决定接受还是拒绝这个动作。

某种程度上它与 seccomp-bpf 相似：seccomp-bpf 也是用 BPF 程序让非特权进程限制自己能执行哪些系统调用。但 Landlock 会更强大、更灵活。考虑下面这个系统调用：

```c
fd = open("myfile.txt", O_RDWR);
```

第一个参数是 `char *`，一个指向内存地址的指针，比如 `0xab004718`。

使用 seccomp 时，BPF 程序只能访问系统调用的参数，无法解引用指针，因此不可能基于「文件」做出安全决策。seccomp 用的还是 classic BPF，意味着它无法使用 eBPF map——也就是与用户态交互的机制。这一限制导致基于 seccomp-bpf 的安全策略无法通过 eBPF map 里的配置来变更。

而在 Landlock 中，BPF 程序拿到的不是系统调用的参数，而是内核对象的引用。在上面的例子里，它拿到的是文件的引用，因此不需要解引用指针，不需要考虑相对路径，也不需要做 chroot。

{{< figure src="/images/posts/kubernetes/187-using-ebpf-in-kubernetes/03-seccomp-vs-landlock.svg"
    caption="seccomp-bpf 与 Landlock 的差别：前者只能看到系统调用号与裸参数，后者直接拿到内核对象引用，因此能做出「这个文件能不能开」这类判断。" >}}

## 用例：Kubernetes 无服务器框架中的 Landlock

在 Kubernetes 中，部署单元是 Pod。Pod 和容器是隔离的主要单位。但在无服务器框架里，部署单元是**函数**。理想情况下，部署单元应当等于隔离单元。这就把 [Kubeless](https://github.com/kubeless/kubeless)、[OpenFaaS](https://github.com/openfaas/faas) 之类的框架逼进了两难：该为隔离单元优化，还是为部署单元优化？

要实现尽可能好的隔离，每次函数调用都得在自己的容器里发生——但对隔离有利的做法未必对性能有利。反过来，如果在同一个容器里跑多次函数调用，发生冲突的概率就会上升。

借助 Landlock，我们可以在同一个容器内把函数调用彼此隔离：比如让某次函数调用创建的临时文件，对下一次函数调用不可见。Landlock 与 Kubernetes 上无服务器框架这类技术的结合，是一片值得深入探索的沃土。

## 用 eBPF 审计 kubectl-exec

Kubernetes 1.7 中，[审计提案](/docs/tasks/debug/debug-cluster/audit/)开始进入主线。当时它还处于稳定之前的状态，计划在 1.10 发布时转为 stable。顾名思义，它让管理员可以记录并审计集群中发生的事件。

这些事件记录的是 Kubernetes 事件，但当时还提供不了某些人需要的那一层可见性。例如，我们能看到有人用 `kubectl exec` 进入了某个容器，却看不到那次会话里执行了哪些命令。用 eBPF，可以挂一个 BPF 程序来记录 `kubectl exec` 会话中执行的所有命令，再把这些命令交给用户态程序写进日志。之后我们就能回放那次会话，知道确切的事件顺序。

## 进一步了解 eBPF

如果你有兴趣深入了解 eBPF，这里有一些资源：

- 一份做这件事的[关于 eBPF 的全面阅读清单](https://qmonnet.github.io/whirl-offload/2016/09/01/dive-into-bpf/)
- [BCC](https://github.com/iovisor/bcc)（BPF Compiler Collection）提供了使用 eBPF 的工具，以及大量基于 BCC 的示例工具。
- 一些视频

  - [BPF: Tracing and More](https://www.youtube.com/watch?v=JRFNIKUROPE)，Brendan Gregg
  - [Cilium - Container Security and Networking Using BPF and XDP](https://www.youtube.com/watch?v=CcGtDMm1SJA)，Thomas Graf
  - [Using BPF in Kubernetes](https://www.youtube.com/watch?v=T3Wcuj8fy5o)，Alban Crequy

## 结语

我们才刚刚开始看到 eBPF 的 Linux 超能力被用在 Kubernetes 工具与技术里。毫无疑问，eBPF 的使用会越来越多。本文提到的只是未来可能发生之事的一点尝鲜。真正令人兴奋的，是看到这些技术被用在连我们都还没想到的地方。敬请关注！

Kinvolk 团队会在奥斯汀 KubeCon 的 Kinvolk 展台。欢迎过来和我们聊 Kubernetes、Linux、容器运行时，当然还有 eBPF。

---

## 总结

- **先分清「能不能做」和「值不值得做」。** eBPF 的代价是把逻辑从用户态搬进内核，换来的是逐包、逐系统调用的执行位置优势。网络策略（Cilium）、连接追踪（Weave Scope）这类高频、低延迟路径上的事值得搬；一次性配置任务不值得。
- **挂载点决定能力上限。** XDP 在驱动层、位置最低性能最好，但只能在收包早期做有限处理；tc 在协议栈里，功能更全；kprobe 是观测点而非拦截点。选错挂载点，写再多代码也补不回来。
- **verifier 是硬约束，不是建议。** 循环、代码长度、内存访问都在加载前被证明。这解释了为什么很多 eBPF 程序要写成有界循环、要靠 map 传递状态，而不是像普通用户态程序那样随手 for 到底。
- **classic BPF 与 eBPF 的能力差距会直接影响设计。** 文章里 seccomp-bpf 做不了「基于文件」的决策，根本原因有两个：拿不到对象引用，以及用不了 map。一旦设计依赖动态策略，就得先确认底层用的是哪种 BPF。
- **注意「内核就绪、编排层未就绪」的时滞。** cgroup-bpf 早在 Linux 4.10 就有，但要靠 Docker/Kubernetes 支持 cgroup v2 才真正可用。评估一项内核新特性时，先查清容器运行时那一侧是否跟上。

一句话概括：eBPF 把内核从「只能通过固定接口驱动」变成了「可以按事件加载验证过的程序」，而 Kubernetes 生态里最先受益的，永远是那些需要逐包、逐调用、逐事件做决策的组件。
