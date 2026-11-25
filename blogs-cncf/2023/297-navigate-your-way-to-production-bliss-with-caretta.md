# 用 Caretta 画出集群网络地图：一场基于 eBPF 的可观测性实践

> 原文标题：Navigate your way to production bliss with Caretta
> 原文链接：https://www.cncf.io/blog/2023/01/23/navigate-your-way-to-production-bliss-with-caretta/
> 发布日期：2023-01-23

---

## 核心要点

- Caretta 只用两个 eBPF 内核探针——`tcp_set_state` 跟踪连接生命周期、`tcp_data_queue` 覆盖已建立连接的持续流量——就把节点的 socket 活动变成可聚合的链路数据，无需抓包（tcpdump）也不需要改应用代码。
- 判断「谁是服务端」不靠猜测：读 `struct sock` 的 `sk_max_ack_backlog` 字段，非零即说明该 socket 经历过 `listen()`，因此是 server 侧。
- 数据被归一到 **Link**（client、server、server-port 三元组）并累加吞吐，再由每节点的 daemonset agent 以 Prometheus 指标形式暴露，集中式 scraper 拉取后交给 Grafana 的 Node Graph 面板绘制。
- 用 Kubernetes API 逐个对象查询会产生大量 REST 请求，Caretta 的解法是每轮轮询开始时批量取快照，并缓存 IP → 工作负载（乃至 DaemonSet / Deployment）的映射。
- 已知盲区：host 网络的 Pod 和经 NAT 的外部来源无法只凭源 IP 归因到具体工作负载；这类问题需要端口与进程的绑定关系才能解。
- 副产品是「背景流量」：kubelet 与云厂商 agent 的非容器通信、控制面实际不在集群内、`kubernetes` Service 背后没有真实 Pod，这些原本透明的行为被这张图直接照了出来。

## 导读

在一个几百个微服务的集群里，谁在调谁？出故障时哪个服务是关键节点？这类问题通常要靠 APM 或服务网格才能回答，而 Caretta 选择了一条更轻的路：直接用 eBPF 观察内核的 TCP 栈，把 socket 统计聚合成「链路」，再丢给 Prometheus 与 Grafana 渲染成网络图。这篇文章完整记录了这条路线的设计取舍——选哪个探针、怎么判断连接方向、怎么避免 socket 复用导致的误判、以及 Kubernetes API 查询开销怎么压。对想理解 eBPF 可观测性到底能做什么、不能做什么的读者，它是一份很好的工程手记。

---

科学家早就知道，海龟和许多动物一样，靠感知看不见的磁力线在海洋中导航，就像水手用经纬度定位。

但普通海龟做的事远不止于此。海龟还依赖地球磁场找到回家的路，用出生海岸线独有的磁特征当作内置罗盘。

海龟实际上驯服了开阔大洋的荒野。对某些动物来说是无尽的未知，在海龟的脑子里却被映射到了最精细的细节。

从海洋到云，在一个典型的 Kubernetes 集群里迷路实在太容易了。想比较清楚地理解集群内不同工作负载之间的相互依赖关系是件复杂的事，团队得费很大劲才能拿到有影响力的可操作洞察，比如识别关键的单点故障，或者定位安全异常。

应对这个问题的一条路径是可视化：在很多方面，一个 K8s 集群可以被看作一片地理区域，不同工作负载之间的通信踩出了道路与小径。就像地图能帮你熟悉自己的街区、搞清怎么在其中穿行，它也能帮你「走通」你的 K8s 集群。

这是云原生可观测性工具使命的一部分——没有哪种 APM 产品能在缺少某种网络追踪能力的情况下算完整，而这些追踪产生的数据能帮人回答前面那些问题。但延续我们上一篇关于 [*Murre*](https://www.groundcover.com/blog/murre) 的思路：如果我只想要一个极简、高效的方案呢？

那么，映射集群最省事的办法是什么？

介绍一下 Caretta——一个做这件事的独立 OSS 工具。我们来看看它如何工作、如何借助 eBPF 做到轻量且无摩擦，以及我们在构建过程中遇到的障碍与挑战。最终结果既可以直接当作原始 Prometheus 指标消费，也可以配合我们预制的一些面板集成进你的 Grafana。

## 探索地形

首先要弄清的是怎么拿到网络数据。天真的做法是用 *tcpdump* 之类的抓包工具来获得网络可观测性。但那可能用力过猛——我们并不需要真的捕获网络流量，我们只想知道它存在。正如前面提示的，我们可以用 eBPF 只探测我们需要的那些数据。

eBPF 是什么？

如果你还没听说过 eBPF，我可以告诉你，Brendan Gregg 这样的人称它为「无价的技术」，并把它比作 JavaScript：

> 所以，与其只有一个静态 HTML 网站，JavaScript 让你能定义在鼠标点击这类事件上运行的小程序，这些程序在浏览器里一个安全的虚拟机中运行。而有了 eBPF，不再是固定的内核，你现在可以写在磁盘 I/O 这类事件上运行的小程序，它们在核内一个安全的虚拟机中运行。

[eBPF](https://www.groundcover.com/blog/what-is-ebpf) 于 2014 年初被引入，在 BPF 原有架构之上扩展，提供了让复杂程序直接在 Linux 内核空间运行的工具。

好，现在你可能会问：在内核空间运行到底意味着什么？基本上，它指的是以更高权限运行的代码，与标准应用所在的「用户空间」相对。它让代码能非常高效地运行，访问那些从用户空间访问起来既复杂又昂贵（就资源开销而言）的底层内核资源；但最重要的是：它让你能观察用户空间中运行的所有程序——而当你依赖本身也在用户空间运行的可观测性工具时，这件事很难做到。

这是件大事。它基本上是用一个可编程、极高效的虚拟机给 Linux 内核装上了新装备，让程序员得以进入此前只属于内核开发者的领域。

可观测性正是 eBPF 发光的地方。它让团队能用一种完全带外的方式监控运行中的应用，不需要任何代码改动或研发投入。eBPF 通过提供更快、资源开销更低、更整体的高精度数据采集方式，为可观测性应用带来强大优势。

eBPF 有很多从运行中的系统里捕获数据的方式。内核允许使用 eBPF 的开发者把程序挂到各种类型的 **probe** 上——probe 是内核或应用代码中的位置，执行到这里时，挂在它上面的程序会在原有代码执行之前或之后运行。下图是 eBPF 常用的一些挂载点：

{{< figure src="/images/posts/cncf/297-navigate-your-way-to-production-bliss-with-caretta/01-probe-types.svg"
    caption="eBPF 常见挂载点：kprobe/kretprobe 挂在任意内核函数上，tracepoint 是内核预置的稳定埋点，uprobe 面向用户态进程，XDP/tc 则位于网络包进出协议栈的位置。" >}}

### 从基础做起

做这个项目时，我受到了 [*tcplife*](https://www.brendangregg.com/blog/2016-11-30/linux-bcc-tcplife.html) 的启发——那是个用单个 eBPF 探针就统计出 TCP 生命周期信息的小巧工具。问题在于，内核已经替我们做完了一半工作，它为每个 socket 维护了吞吐量之类的信息。通过探测 *tcp_set_state* 内核函数，*tcplife* 就能知道活跃的网络连接，并访问到内核为它们维护的数据。除了占用极小，探测特定内核函数还有一个好处：能覆盖所有可能的数据流——相比之下，探测应用可能用到的一堆 syscall（比如 read() 或 recv()）就做不到这一点。当应用层上下文并不必要时，「坐」在树的根部附近能让你更容易覆盖它的所有分支。

听起来不错——但我们仍然缺了点什么。*tcp_set_state* 顾名思义是在 TCP 连接的状态被设置时被调用。比如服务器开始监听时，服务器–客户端连接建立时，或者连接关闭时。但 TCP 连接可以长时间不改变状态，只依赖 *tcp_set_state* 会让我们对它们视而不见。

我们着手寻找一个额外的探针来补全画面。即便在寻找过程中，我们也发现 eBPF 在探索 Linux TCP 栈时很有用。像 [*stacksnoop*](https://github.com/iovisor/bcc/blob/master/examples/tracing/stacksnoop.py) 或 [*stackcount*](https://github.com/iovisor/bcc/blob/master/tools/stackcount.py) 这样的工具，可以用来理解一个网络包被处理时经过的流程，并比较不同函数的「吵闹」程度。寻找数据探测位置的过程，始终是在「太爱打听」与「什么都看不见」之间做权衡，而我们要找的是中间那个甜点。

在我们的场景里，我们发现 *tcp_data_queue* 函数正好合用——它是在 *tcp_rcv_established* 的最后几步之一被调用的，而 *tcp_rcv_established* 正是 ESTABLISHED 状态下收到数据包时所用的函数。

所以它覆盖了 *tcp_set_state* 的盲区，并且只有在前面所有步骤都成功时才会被调用。

使用这个函数的另一个好处是：和 *tcp_set_state* 以及大多数内核 TCP 函数一样，它的第一个参数是一个 *struct sock* 对象。这是个又大又重要的内核结构体，我们很快就会深入讨论依赖它取数的利弊，但现在只需说：两个探针在数据上采取一致的做法，这很方便。

小结一下采集机制——我们探测 *tcp_data_queue* 来观察网络 socket 在已建立状态下更新统计，探测 *tcp_set_state* 来跟踪它们的生命周期。

### 理解数据

如前所述，我们的数据「供给」来自名为 *sock* 的结构体的内核网络栈内部对象。*Sock* 实际上为 TCP 和 INET 包装了其他数据结构，所以有了它就等于同时有了连接更低层的数据。连接的四元组（源 IP、源端口、目的 IP、目的端口）之类的信息可以很容易从 *sock* 取出，尤其是用 CO-RE 方案。

使用内核内部结构会带来一些问题。例如，内核可能复用已关闭的结构体，而不是每次都分配新的 *sock*。显然 sock 复用可能相当频繁，如果我们不跟踪 *sock* 的结束与开始，就会导致冲突和错误信息。

从 *sock* 里提取数据另一个棘手的问题是理解我们这台主机的角色。*sock* 里有源 IP 和目的 IP，但没有关于这条连接里谁是客户端、谁是服务器的信息。对于新的 *sock*，我们可以在 *tcp_set_state* 里看到它是否经过 TCP_SYN_RECV 或 TCP_SYN_SENT，从而知道自己在方程的哪一侧；但若连接早已建立，我们就看不到它此前经历的状态。

我们找到的解法是检查 *sock* 结构体里一个叫 *sk_max_ack_backlog* 的字段。它保存 accept 队列的最大长度，并在连接调用 listen() 时被赋值。这意味着，如果它被赋予正数，这个 sock 就经历过 listen 状态，因此它是服务端——反之则是客户端。这条信息给了我们链路的方向和需要存储的相关端口。

下图把采集与聚合的链路串起来：

{{< figure src="/images/posts/cncf/297-navigate-your-way-to-production-bliss-with-caretta/02-data-path.svg"
    caption="Caretta 的数据链路：两个内核探针把 socket 活动写入 BPF map，用户态聚合器把 socket 归一为 Link 并累加吞吐，最终以 Prometheus 指标暴露、由 Grafana 渲染成图。" >}}

### 聚合

于是我们搞清了怎么处理那些 *sock* 结构。但我们真正关心的不是它们本身——我们关心更高层的视图。如果一个客户端连续几百次查询同一台服务器，我们希望把它当作图中的一条边来表示。所以下一步是聚合内核探针看到的东西，开始对 **Link**（client、server、server-port 组成的元组）及其 **吞吐量** 计数。eBPF 程序会维护一张它观察到的 socket 的 map，一个能访问这张 map 的用户态程序会轮询它，把每条连接泛化为一条链路，并聚合吞吐量。我们会在集群的每个节点上跑这个程序，每个实例都把结果以**指标**形式发布，供一个中心化的 Pod 抓取。

谈谈数据的结构。我们基本上想为每条链路准备一个计数器，它由更小的计数器——也就是内核维护的那些——聚合而来。socket 会来会走，所以我们还要跟踪那些已经关闭的 socket 过去的吞吐总量。最终，我们的指标会暴露程序启动以来观察到的每条链路的总吞吐量。

这些信息被 Prometheus agent 抓取并汇总之后，用标准查询就能轻松分析，比如排序、计算 rate、按 namespace 和时间范围过滤，当然还有——可视化成网络地图。

在一条由 Caretta agent 发布的 timeseries 里，标识符已经不是裸的 IP 地址，而是解析到了拥有相应通信工作负载的 controllers。比如其中一条链路显示，*checkoutservice* 向名为 *productcatalogservice* 的服务发送了 2537 字节。注意有些 label 纯粹是为了符合 Grafana 显示 Node Graph 所期望的格式而生成的。

### 用 Kubernetes 的语言说话

发布指标之前还剩一件事：把每条链路的源和目的解析成我们想说的语言——集群的语言，用我们 K8s 定义的名字。听起来这应该是小事——用 K8s API 就能轻松取到信息。但又一次出现了障碍。

第一个也简单的一个是 API 请求开销。为我们遇到的每个对象查询 API，尤其在程序刚启动时，会产生大量 REST 消息，耗时实在太高。解法是在每轮轮询开始时用一批大查询，并存储一份集群状态快照。有了快照，我们就能建立集群中对象所用 IP 的映射，并为每个对象拿到它在层级中的祖先，从而把图的节点归并成诸如 DaemonSet 和 Deployment 这样有意义的条目。

另一方面，有些情况非常难解析。例如，Caretta 不支持解析设置为「host」网络的 Pod，因为它们直接使用节点的 IP 地址。跟踪绑定端口及其对应进程可以作为未来的解法，但那会让程序更复杂。同样的问题也出现在源自被 NAT 的服务、又到达集群内其他 Pod 的流量上——仅凭源 IP 无法把它关联到某个工作负载。

我们也可以加入反向 DNS 查询，尝试解析外部 IP 地址。

### 把它们拼起来

有了已解析、已聚合的指标，剩下的就是在集群里以 daemonset 形式运行一个 agent Pod，外加一个指标 scraper。要可视化地图，我们会用 Grafana 的 Node Graph 特性——一个相当新的、处于 beta 版本的面板。当然，把关系描述画成地图有无数库可用，但我们想用一个很可能已经装在你集群里的工具。

Caretta 自带一个 Grafana dashboard，由一个 Node Graph 面板和一些 PromQL「巫术」查询组成，用来把数据调整成 Node Graph 的规格。在 Grafana 里把 Caretta 设为 Prometheus 数据源之后，dashboard 就会显示你集群的地图。

不过，与其用文字解释 Caretta 的架构，不如直接用…… Caretta 自己。让一个 Caretta 实例只观察它自己所在的 namespace，这张图就变成了它自己的架构图：有一个 Grafana 实例在查询一个 VictoriaMetrics（*caretta-vm*）agent（并在它的 Web UI 上显示这张图）；Victoria agent 从 caretta daemonset 抓取指标；而 Victoria agent 和 Caretta 都使用 Kubernetes service 暴露的 kubernetes API。除此之外，还能看到 Kubernetes Node 本身在探测 Grafana 和 Victoria 的健康检查，以及 Grafana 从网上拉取外部资源。

下图把这种部署形态抽象出来：

{{< figure src="/images/posts/cncf/297-navigate-your-way-to-production-bliss-with-caretta/03-deployment.svg"
    caption="部署形态：每个节点一个 eBPF agent（DaemonSet），各自暴露 Prometheus 指标，由中心 scraper 拉取汇总后交给 Grafana 的 Node Graph 面板渲染。" >}}

## 获得全局洞察

一路走来，分析（以及调试 :））Caretta agent 采集的数据，揭示了开发集群里一些令人意外的行为。虽然这个工具的主要目的是理解不同服务之间的通信，但那些「背景」流量吸引了我们的注意，也启发了我们。以下是几例通常透明的流量：

- 非容器网络：Caretta 观察到的大量流量根本不来自 Pod，而来自节点上运行的「普通」进程。在我们的例子里，是 *kubelet* 进程本身以及 AWS 特有的 agent。这种通信不该让人惊讶，因为它是控制和运行集群所必需的，但看到它的强度，多少能驱散一些围绕它的迷雾。
- 控制面网络：就像 *kubelet* 在节点里是个「透明」组件一样，控制面是整个集群范围的「透明」组件。我们都知道控制面及其角色，但你是否想过它究竟驻留在哪里？这个问题的答案是厂商相关的，但对 AWS 和 GCP 来说，控制面实际上托管在集群之外、由厂商自己管理的服务器上，通过专用接口桥接到集群。
- 没有后端的 Endpoint：继续讲控制面，API server 是通过 default namespace 里的 *kubernetes* service 暴露的。但因为前面提到的，API server 实际上并不驻留在集群内任何工作负载里，这个 endpoint 只是把流量转发到集群外的控制面。

## 结语

映射集群内不同服务之间的相互依赖是件复杂但关键的事。解锁这类稀有信息能帮助开发者、DevOps 和 SRE 团队更清晰地了解他们的生产 K8s 集群。

eBPF 正在撼动我们对可观测性的理解与体验的根基。曾经几乎不可能拿到的东西，如今在跑着数百个不同微服务的大型复杂集群上，几分钟就能得到，而 Caretta 实现的正是这种现代轻量路线。

未来统治 K8s 生态的工具会是高效、专用且快速的。团队盘子里的东西实在太多了，没法为关键数据付出艰苦劳动。

***Caretta 是开源的，我们很乐意听到你的反馈与贡献。到我们的***[***GitHub***](https://github.com/groundcover-com/caretta)***去，提一个 bug 或功能需求的 issue，或者在社区***[***slack***](http://www.groundcover.com/join-slack)***里说说你的想法。***

> 💡 **译注**：为什么 `sk_max_ack_backlog` 能判断连接方向？因为它是 `listen()` 的副产品：只有调用过 `listen(backlog)` 的 socket 才会被设置这个字段，而 `listen()` 只发生在服务端。反过来，如果只靠 `tcp_set_state` 里看到的 `TCP_SYN_SENT` / `TCP_SYN_RECV`，就只能对「刚建立」的连接有效；对程序启动前就已经存在的长连接，探针挂上去时状态早已是 ESTABLISHED，那段历史无从回溯。这也是 eBPF 可观测性的一个共性约束：**你只能看到探针挂载之后发生的事件**，历史状态必须从内核结构体里的「残留痕迹」反推。

---

## 总结

- **探针选择决定覆盖面**：`tcp_set_state` 给生命周期，`tcp_data_queue` 给持续流量，两个探针合起来才既不漏长连接、又不重复计数；只挑一个都会留下盲区。
- **内核结构体是数据源，也是坑源**：`struct sock` 能一次给到四元组和更低层信息，但 socket 复用会造成 ID 冲突，必须显式跟踪开始与结束。
- **聚合发生在用户态，指标语义要稳定**：eBPF 程序只管往 map 里写，轮询者负责把连接折叠成 Link 并累加吞吐；最终暴露的是「程序启动以来的总吞吐」，这决定了查询侧要用 `rate()` 而不是直接读累计值。
- **Kubernetes 侧的开销要用快照压平**：逐对象查询 API 在启动阶段会打爆 apiserver，批量拉取 + 本地快照 + 祖先映射是这套方案的必需件。
- **边界要说清楚**：host 网络 Pod、NAT 后的来源、以及控制面这类「不在集群里」的流量，仅凭 IP 无法归因；这类限制应写进文档而不是假装没有。
- **一句话**：Caretta 的价值不在于又画了一张图，而在于证明了「只看 TCP 元数据、不看 payload」就足以还原服务依赖——代价是放弃 L7 语义。
