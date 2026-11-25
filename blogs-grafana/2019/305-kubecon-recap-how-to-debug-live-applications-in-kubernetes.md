# \[KubeCon 回顾\] 如何在 Kubernetes 中调试运行中的应用

> 原文标题：\[KubeCon Recap\] How to Debug Live Applications in Kubernetes
> 原文链接：https://grafana.com/blog/kubecon-recap-how-to-debug-live-applications-in-kubernetes/
> 发布日期：2019-11-27

---

## 核心要点

- 核心思路是别 SSH 进节点装工具，而是把调试工具打进一个 sidecar 容器，用 `kubectl` 走 Kubernetes API 完成所有操作。
- sidecar 方案有五个好处：删 pod 即清理、不需要节点 SSH 权限、构建门槛低、镜像不可变可跨环境复用、各团队可自建。
- 真正的门槛在 `shareProcessNamespace: true`——不开启它，sidecar 里的 `ps x` 看不到主应用进程，后面所有 perf/BCC 手段都无从下手。
- perf 的坑是版本与内核绑定：`apt-get perf` 安装的是构建时宿主内核对应的版本，拷到内核版本不同的节点上会出问题；三种解法是烘焙进镜像、从宿主挂载、部署后再拉取。
- 三种手段按侵入性递增：perf 采样做 CPU profile（每秒采 1000 次栈）、LTTng 静态 tracepoint（需预先插桩、不需 privileged）、BCC + uprobes 动态追踪（无需插桩但最难，需要磁盘上的机器码二进制和内核头文件）。
- Kubernetes 1.16 的 ephemeral containers 进入 alpha，一旦可用就不必再从节点的 Docker 里「作弊」注入工具。

## 导读

这篇是 KubeCon 现场演讲的整理稿，回答一个很实际的问题：线上 pod 出了问题，怎么在不重启、不改镜像、不登录节点的前提下拿到 CPU profile 和函数级的调用细节。作者给出的答案是把工具装进 sidecar，然后靠共享 PID namespace 让它「看见」主应用。文章真正的价值在于把三种 Linux 追踪手段的准入条件摊开了：谁需要 `privileged`、谁需要预先插桩、谁需要内核头文件。读完之后你能判断自己的集群里哪些手法可用，也能理解为什么「perf 装不上」往往不是工具的问题而是内核版本的问题。

---

Grafana Labs 的后端工程师 Joe Elliott 在圣地亚哥 KubeCon + CloudNativeCon 上面对满场听众登台，演示了几个他在 Kubernetes 中实时调试应用时惯用的技巧。

目标是为了加深你对生产环境中应用的了解。Elliott 的这些技巧与框架无关、只针对 Linux，而且最适合「已经知道问题类型和应用类型」的场景。它们的侵入性也很低，可以在负载下大规模运行。他主要通过 Kubernetes API、以 Kubernetes 原生方式完成所有操作。

Linux 的调试体系容易让人困惑，因此他推荐了[这篇](https://jvns.ca/blog/2017/07/05/linux-tracing-systems/)和[这篇](https://www.joyfulbikeshedding.com/blog/2019-01-31-full-system-dynamic-tracing-on-linux-using-ebpf-and-bpftrace.html)博客作为有用的概览。

## 搭建一套工具集

最初，Elliott 调试应用的方式很直接。他会 SSH 进去，跑 perf，再拉一些工具。这有帮助，但也带来一个问题：等他弄完，节点上已经装了一堆工具，或者装了一套和别人不一样的包，又或者留下了一些小笔记或文件。

他意识到 sidecar 是完美的解决方案——而且它还带来几个好处。

**1. 清理容易。** 把所有工具放进一个容器里，删掉 pod 时它们就一起消失了。也正因如此，不存在影响节点或节点上其他进程的风险。

**2. 不需要宿主访问权限。** 这个技巧让开发者有机会更好地观察自己的应用，而不必给他们直接 SSH 进节点的权限。

**3. 它「容易」。** 好吧，不是那种*容易*，但构建一个包含调试工具的工具集容器并不难，因为它遵守的很多规则和应用容器是一样的。「你可以对它迭代，所以你可以构建一个只有 perf、只做 CPU profiling 的容器，」Elliott 说。「等它能跑起来，你就多了一种观察应用的方式。而且你可以在上面随手写脚本，随着时间推移不断在这个工具集容器上叠加，然后把它部署到任何地方。」

**4. 它是不可变的。** 「它可以落到 dev，可以落到 QA，可以落到 prod，也可以落到我们自己的笔记本上，它具备这种可移植性，」他说。

**5. 它支持开发方式的多样性。** 使用不同技术的团队可以构建自己的容器来调试自己的应用。

### 挑战

Elliott 说，他遇到最大困难的地方是安装那些希望针对特定内核安装的应用——比如 perf。

「如果你现在就 `apt-get perf`，装上的会是针对你当前运行的内核构建的 perf 版本，」他说。「当你把它部署到生产集群里内核版本不同的节点上时，就可能出问题。」

其他问题：sidecar 镜像可能非常大，而且它们也无法被动态编辑。

### 解法

**1. 把所有工具烘焙进去。** 如果你的所有节点都将是完全相同的内核版本，就可以这么做，他说：「让它恰好满足你所运行内核的需要。」

**2. 从宿主挂载。** 这算一点小作弊。通过从宿主挂载资源，你模糊了「是否使用宿主访问权限」的界线。

**3. 在部署***之后***再拉入工具。** 此时内核版本是已知的。「这基本上就是我处理 .NET Core 容器的方式，」他说。这让他能够部署到很多环境，比如带 KOPS 集群的 AWS KOPS 加 DBN，以及 GK Ubuntu。（他补充说，要保持这套东西一直可用非常困难，所以烘焙进镜像仍是更好的选择。）

从 sidecar 对运行中的应用做调试，需要 pod spec 里的以下元素：

- shareProcessNamespace
- 共享挂载的 volume
- 挂载宿主路径
- securityContext.privileged

在上面列出的四项中，shareProcessNamespace 是最重要的。「如果你把它设为 true，」Elliott 说，「那么所有进程和所有容器都能互相看见。」当你的调试工具要伸手去观察真正的应用时，这是必需的前提。

下图对比开启与未开启 `shareProcessNamespace` 两种情况下，sidecar 到底能看到什么：

{{< figure src="/images/posts/grafana/305-kubecon-recap-how-to-debug-live-applications-in-kubernetes/01-compare.svg" caption="容器本身仍是隔离的运行单元，共享的是 PID namespace：开启后 sidecar 里的 ps/perf/BCC 才能按 PID 指到主应用的进程，这是三种调试手段共同的前置条件。" >}}

## 演示

Elliott 介绍了三种原生的 Linux 调试工具与技巧：用 perf 做 CPU profiling；用 LTTng 做用户态静态 tracepoint；用 BCC 做 uprobes/动态追踪。

### CPU Profiling

这是一种采样方法。它帮你理解应用把时间花在哪些函数里，也能帮你弄清应用为什么行为异常。「perf 会以每秒一千次的频率对我们另一个进程的栈进行采样，然后把发生的情况写出来，」Elliott 说。

它把采样结果记录成 flamegraph（火焰图）。

Elliott 解释说，因为必须传一个 PID，所以他跑了 `ps x`。「如果你没有设置 `shareProcessNamespace: true` 就跑 `ps x`，你是看不到主进程的，」他提醒道，「也就没法做这些技巧。」

他说他在这个例子里挂载了 temp，「因为 perf 需要在 temp 里看到 perf map」，它会据此重新符号化栈，从而更容易理解正在发生什么。

> 💡 **译注**：perf 默认在自己的 mount namespace 里看不到目标进程的 `/tmp`，而 JIT 型运行时（.NET Core、JVM、Node）会把「地址 → 函数名」的映射写到 `/tmp/perf-<pid>.map`。共享 temp 之后 perf 才能把采样到的裸地址还原成函数名，否则火焰图上只剩一串十六进制地址——这就是「挂载 temp」这一步的真正原因。

### 静态 Tracepoint

「静态 tracepoint 是那些为极高吞吐设计的框架——你可以在关键路径上写入记录，把这些信息录下来，同时对应用的影响很低甚至没有，」Elliott 解释。

这需要预先插桩，必须构建进应用里。他主要使用 [LTTng](https://lttng.org/)（一个收集 tracepoint 的框架）和 [Babeltrace](https://diamon.org/babeltrace/)。应用和用户态产生事件后把它传给 LTTng 守护进程和用户态。

这个技巧不需要内核访问权限，也不需要把 `securityContext.privileged` 设为 true，因为它只是与用户态的主进程通信。借助 [Trace Compass](https://projects.eclipse.org/projects/tools.tracecompass)，你可以把这些事件全部拉出来，在桌面端查看。

「我们挂载 var/run/lttng 的原因是 LTTng 要通过 Unix socket 通信，而默认它会把 socket 放在 var/run/lttng，」Elliott 说。「所以要让这套东西工作，两个应用本质上都需要能访问同一个目录。」他提到自己用了 .NET Core，因为它对 LTTng 有预先插桩。

通过这个技巧，可以分析垃圾回收、线程创建和死锁这类事件。Babeltrace 支持 Python 扩展，因此可以写 Python 脚本，也可以用 Trace Compass 工具查看直方图。

### 动态追踪

这是 Elliott 演示的所有技巧中最新的一个。它不需要插桩，但也是最难做到的。

「动态追踪是个很酷的技巧：让内核回调你，在应用里某个函数被调用时，随时告诉你，」他说。

在这里，他运行了一个名为 run-native 的脚本，「然后我把这些东西共享出去，它们都和 Uprobes 的某个特定要求有关，而 BCC 正是用 Uprobes，」他说。（为确保它能工作，你需要一个在磁盘上的机器码二进制。）他还跑了一个脚本，把字节码编译结果转成机器码并放到磁盘上。「只有这个特定技巧，才能让我们对这个应用使用 BCC，」他补充道。

作为一点作弊，他挂载了 usersource 和 lib/modules，目的是拿到 Linux 头文件。「要把内核编译时对应的那套精确的 Linux 头文件弄进一个跑在 Kubernetes 里的容器，可能会很困难，」他说。他还从宿主挂载了 /sys，因为它用的是 Ftrace，而 Ftrace 需要 /sys。

在这个技巧的一次演示中，Elliott dump 出了字符串参数值，他说这展示了 BPF 的威力：「BPF 是一门技术，你可以写 C 的一个子集，编译成字节码后在内核里运行。所以它非常快、性能非常好。」他把它挂到一个 Uprobe 上，取出 .NET Core 内部的字符串表示，再把这个字符串提取出来显示在控制台上。

「perf 也支持动态追踪，」他补充说，「但它只支持以 null 结尾的字符串，所以实际上你没法用 perf 做到这个。」

他说，用一些小型的自写程序，就可以做诸如计算直方图、或者取一些数据并以在应用之外更有意义的方式重新呈现这类事情。

> 💡 **译注**：uprobe 的本质是内核在用户态二进制的某条指令处插一个断点（trap），命中时执行你挂上去的 BPF 程序。这也解释了为什么「必须要有磁盘上的机器码二进制」：内核需要能读到并改写目标地址处的指令字节，纯 JIT 在内存里生成的代码没有对应文件，就无从下钩子。

## 最后一些想法

他说，把这些工具注入到已经在运行的 pod 里是可能的，但你得作弊，从节点上的 Docker 里动手：「除此之外，Kubernetes 的 pod 是不可变的。」

至少目前如此。据预期，当时处于 alpha 测试的 Kubernetes 1.16 将支持运行 ephemeral container（临时容器）。

「如果你设置了 feature gate 标志，就可以用上它，」他说，「等它升到 beta，就会普及开来。」

## 总结

- 前提只有一个但不可省：`shareProcessNamespace: true`。没有它，`ps` 看不到主进程，perf 拿不到 PID，BCC 也挂不上 uprobe。
- 三种手段按侵入性选择：只想知道热点函数用 perf；能改代码、需要低开销的长生命周期事件用 LTTng；既不能改代码又要函数级细节才上 BCC。
- perf 的版本必须与目标节点内核匹配，「在本地 apt-get 然后拷进去」是最常见的失败方式，优先把它烘焙进镜像。
- LTTng 不需要 privileged，这是它在受管集群里比 BCC 更容易落地的原因；BCC 则需要内核头文件、`/sys` 和磁盘上的机器码二进制，条件最苛刻。
- 这些手段都是「注入正在运行的 pod」，而 pod 本身不可变，所以要么接受重建 pod，要么等 ephemeral containers 落地。
