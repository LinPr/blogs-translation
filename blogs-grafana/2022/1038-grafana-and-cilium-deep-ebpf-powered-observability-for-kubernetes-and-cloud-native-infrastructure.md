# Grafana 与 Cilium：为 Kubernetes 和云原生基础设施带来深度 eBPF 可观测性

> 原文标题：Grafana and Cilium: Deep eBPF-powered observability for Kubernetes and cloud native infrastructure
> 原文链接：https://grafana.com/blog/grafana-and-cilium-deep-ebpf-powered-observability-for-kubernetes-and-cloud-native-infrastructure/
> 发布日期：2022-10-25

---

## 核心要点

- Grafana Labs 与 Cilium 背后的公司 Isovalent 达成战略合作，把 Grafana 开源可观测性栈接到 Cilium 的连接性数据上；Grafana Labs 此前已参与 Isovalent 的 B 轮融资。
- 连接性可观测性难在两点：**「甩锅问题」**——网络分层天生把下层故障对上层隐藏，只看单层或只看应用都看不到全貌；**「信噪比问题」**——Kubernetes 中 IP 是临时的，无法作为服务身份，必须用 label 元数据或 DNS 名做长期标识。
- Cilium 基于 eBPF 原生实现，在**不改应用、不用 sidecar** 的前提下，为每条连接打上双向的 service identity，并输出 HTTP Golden Signals（请求速率、延迟、响应码）与 TCP Golden Signals（收发字节、重传、RTT）。
- 三个示例分别覆盖：定位 API 层错误（HTTP 500 激增指向应用团队）、定位瞬时网络层问题（只有在访问 `api.twilio.com` 时才出现 TCP 重传）、以及用 exemplar 从延迟毛刺指标跳到 Tempo 里的具体 trace。
- Cilium 已被 Google Cloud、AWS、Azure 的 Kubernetes 产品选为默认 CNI，2021 年捐赠给 CNCF；配套的动手 demo 用 Kind 在笔记本上跑通整套栈。

## 导读

现代应用是一个「一次点击背后几十上百次 API 调用」的网状结构，而 Kubernetes 又把这些调用打散到随时创建销毁的容器里——结果是：连接性可观测性比以往任何时候都更重要，却也比以往任何时候都更难做到。这篇文章先解释难在哪（网络分层带来的甩锅、临时 IP 带来的信噪比），再逐个拆解传统手段（网络探针、VPC flow log、主机统计、改代码、sidecar mesh）的短板，然后说明 Cilium 如何在 Linux 内核层用 eBPF 拿到「带服务身份」的 L3/L4/L7 数据，最后用三个具体场景演示 Cilium + LGTM 栈（Loki、Grafana、Tempo、Mimir）怎么把「谁的锅」变成「一眼看得出来」。

---

*Isovalent 联合创始人兼 CEO Dan Wendlandt 长期参与并领导开源社区。Dan 曾帮助启动并主导 Nicira 的社区与产品策略——这家公司打造了 Open vSwitch（OVS），推动了软件定义网络运动，Nicira 被收购后成为 VMware NSX 的基础。Dan 与 Linux 内核开发者、Cilium 联合创造者 Thomas Graf 共同创办了 Isovalent，他们的信念是：eBPF 是那项关键创新，能让 Linux 网络与安全跨入微服务与 Kubernetes 时代。*

今天，Grafana Labs [宣布与 Isovalent 达成战略合作](https://grafana.com/about/press/2022/10/24/grafana-labs-partners-with-isovalent-to-bring-best-in-class-grafana-observability-to-ciliums-service-connectivity-on-kubernetes/?pg=blog&plcmt=body-txt)。Isovalent 是 Cilium 的创造者，这次合作要解决的问题是：让平台团队和应用团队能够借助 Grafana 开源可观测性栈，深入理解运行在 Kubernetes 上的应用在连接性、安全性和性能方面的表现。Grafana Labs 近期参与了 [Isovalent 的 B 轮融资](https://www.prnewswire.com/news-releases/isovalent-raises-40m-series-b-as-cilium-and-ebpf-transform-cloud-native-service-connectivity-and-security-301619134.html)，由此启动了一系列联合工程计划，我们很乐意分享为什么决定合作，以及这项协作的一些早期成果。

两家公司有一个共同信念：在 API 驱动的现代应用时代，连接性可观测性至关重要；同时，建设繁荣的开源社区，才能更有效地与最终用户和生态伙伴互动、向他们学习。

本文聚焦于一个具体问题：观测云原生应用之间连接的健康状况与性能。我们会讲讲为什么为现代云原生工作负载获得丰富的连接性可观测性历来极其困难，以及 eBPF——这项由 Isovalent 团队主导的 Linux 内核创新——如何带来了根本性更好的方法。我们还会讲 [eBPF 驱动的 Cilium 项目](https://github.com/cilium/cilium) 如何成为 [Kubernetes 环境](https://grafana.com/solutions/kubernetes/kubernetes-monitoring-introduction/?pg=blog&plcmt=body-txt) 内安全、可观测连接的新事实标准，并深入几个具体例子，说明把 Cilium 丰富的连接性可观测性数据与 Grafana Labs 的 LGTM（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 做日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 做追踪、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 做指标）开源可观测性栈结合起来，对应用所有者和 Kubernetes 平台团队而言，在能力和简洁性上都是重大进步。我们开始吧！

## 问题：Kubernetes 上应用的连接性可观测性

把现代应用构建成一组 API 驱动的服务，好处很多，但说实话，**简化监控与排障**并不在其中。在这样一个世界里，用户的一次「点击」在底层可能引发几十甚至几百次 API 调用；底层连接中的任何故障、过载或延迟，都可能（而且常常会）以极其隐蔽的方式影响应用行为，让人难以察觉、难以定位根因。

更麻烦的是，像 Kubernetes 这样的现代基础设施平台，会把每个服务的不同副本当作容器，动态调度到一个大型多租户 Linux 机器集群上。这种架构让人几乎无法确定：某个正在遭遇连接问题的负载，此刻究竟跑在哪台机器上。即便定位到了节点，容器的多租户特性也意味着应用开发者不再拥有对底层网络计数器和工具（例如 `netstat`、`tcpdump`）的直接访问权限——这些在以 VM 为基础的基础设施里，曾经是可以用来应急的。

这让应用团队和 Kubernetes 平台团队陷入一个尴尬处境：连接性可观测性比以往任何时候都关键，实现它却比以往任何时候都难。

## 全面的连接性可观测性：为什么这么难？

我们每天都能看到客户在这个挑战上挣扎。要深入观测 Kubernetes 中应用之间连接的健康与性能之所以格外困难，有两个关键原因。

### 挑战一：连接性本身是分层的（「甩锅问题」）

我们常听到的场景是：应用团队收到用户反馈说应用失败或变慢，他们认为底层网络有问题；平台团队在自己管理的基础设施组件里看不到任何异常，于是暗示问题可能出在应用层；又或者，问题出在底层物理网络或云厂商网络？接下来该怎么办？这就是经典的「甩锅问题」。

这个挑战的核心在于：网络连接被设计成一组「层」，正式名称是「OSI 网络模型」。模型的细节并不重要，但你大概听过懂网络的同事谈论「第二层」（以太网）、「第三层」（IP）、「第四层」（TCP）和「第七层」（HTTP 之类的 API 协议）。这里的关键洞察是：**每一层都有一个明确目标——把下层的细节抽象掉**。事情正常时这很棒，但它同时意味着，分层是**有意地**把下层故障对上层隐藏起来。

最终结果是：全面的连接性可观测性根本无法只靠观测单一层来实现，也无法只从应用侧完成（应用只能看到最高的 L7 层）。全面的连接性可观测性必须能看到所有层，并且能够在层与层之间做关联。

下图示意这种「分层遮蔽」的结构，以及各层上可用的观测手段能看到什么：

```
        应用/API 层（L7）       ← 应用自身的 metric / log / trace 只看到这一层
        ───────────────────
        TCP 层（L4）            ← sidecar mesh 的代理通常也只到这一层附近
        ───────────────────
        IP 层（L3）             ← VPC flow log 只能看到这一层
        ───────────────────
        以太网层（L2）          ← 传统网络探针 / 主机网卡统计
        ───────────────────
        物理 / 云厂商网络        ← 应用与平台团队都无法直接观测

  每层都主动向上层隐藏下层细节 ⇒ 故障被「分层遮蔽」，只能靠跨层关联还原来定位
```

### 挑战二：应用身份（「信噪比问题」）

即便是一个中等规模的多租户 Kubernetes 集群，也很容易同时运行数千个不同服务，每个服务有多个副本，散布在数百台 Linux 工作节点上（大规模集群还会**大得多**）。结果就是：对于一个只想观测某个应用连接性的人来说，底层连接数据「噪声」极大。

在静态应用服务器时代——物理机、或者跑在专用 VLAN 和子网上的 VM——工作负载的 IP 地址或子网常常是长期有效的应用标识，这意味着基于 IP 的网络日志或计数器可以被分析，从而对应用行为作出有意义的判断。但在 Kubernetes 这类现代基础设施平台上，容器化工作负载不断被创建和销毁，平台因此把 IP 地址当作与「应用身份」无关的临时标识。即便在 Kubernetes 集群之外，当应用开发者调用云厂商（如 AWS）或其他第三方（如 Twilio）的外部 API 时，这些目标关联的 IP 也常常在每次连接时变化，用基于 IP 的日志很难解释。

结论是：对现代应用的连接性可观测性而言，**IP 既不是有意义的源标识，也不是有意义的目的标识**。所有可观测性工作都必须放在一个长期有效的「服务身份」上下文中完成。对于运行在 Kubernetes 中的工作负载，这个服务身份可以从应用关联的元数据 label 推导（例如 `namespace=tenant-jobs`、`service=core-api`）。对于 Kubernetes 之外的服务，我们没有干净的 label 元数据，但访问外部服务时解析出的 DNS 名（例如 [api.twilio.com](http://api.twilio.com) 或 [mybucket.s3.aws.amazon.com](http://mybucket.s3.aws.amazon.com)）通常是最好的服务身份形式。

> 💡 **译注**：这两个挑战其实是一体两面。分层遮蔽让「故障在哪一层」说不清，临时 IP 让「这是谁的流量」说不清，而排障恰恰要同时回答这两个问题。Cilium 的思路不是再叠一层代理，而是回到内核：在网络栈的每个层级上挂钩子，把「这个 socket 属于哪个 pod、这个 pod 属于哪个 service」这条信息在各层数据上统一打标——于是分层观测不再割裂，IP 噪声也不再是问题。

### 现有机制为何不足

把「甩锅问题」和「信噪比问题」都记在心里，就更容易理解现有观测连接性的机制为何不够用。

- **传统网络监控设备**在多方面受限。作为集中式设备，它们很快会成为瓶颈，而且它们的可观测性通常缺少对连接源与目的的有意义服务身份概念。
- **云厂商的网络流日志**（如 VPC flow log）不是集中式瓶颈，但只局限在网络层可见性上，因此既缺少服务身份，也缺少 API 层可见性。它们还与底层基础设施绑定，在不同云厂商之间不一致。
- **Linux 主机统计**包含一些网络故障数据，但在 Kubernetes 集群中，单靠操作系统无法区分同一节点上以容器形式运行的多个服务身份。此外，OS 不了解远端目的的服务身份，也没有 API 层的可见性。
- **修改应用代码**为每条连接输出 metric、log 或 trace，能提供有意义的应用层和 API 层可见性，但对发生在网络层（即 TCP、IP 或以太网层）的故障或瓶颈毫无可见性，也无法获知入向连接的服务身份。而且这一层的可见性需要改动应用代码，往好了说是繁琐，对于第三方软件和第三方 API SDK 来说则近乎不可能。
- **基于 sidecar 的服务网格**（如 Istio）承诺在无需修改应用代码的前提下提供丰富的 API 层可观测性，但代价是资源消耗、性能影响和运维复杂度都很高。服务网格对进出网格「外部」的连接可见性有限；又因为代理只在 API 层工作，sidecar 网格同样看不到网络层的故障或瓶颈。

## eBPF 与 Cilium：无需改动应用即可获得服务身份感知的网络层与 API 层可观测性

eBPF 是一项革命性的 Linux 内核新技术，由 Isovalent 参与上游共同维护。eBPF 目前已被所有主流 Linux 发行版支持，它提供了一种安全、高效的方式，以内核级智能「eBPF 程序」的形式注入逻辑——当应用调用标准的 Linux 系统功能（网络访问、文件访问、程序执行等）时，这些程序会以非侵入方式执行。

Cilium 没有沿用 iptables 之类的传统内核网络功能，而是用 eBPF 原生方式构建，从而获得了一个高效而强大的连接与安全底座，并把可观测性当作一等公民内置其中。因此，Cilium 被领先的企业和电信运营商选用，如今已是 Google Cloud、AWS 和 Microsoft Azure 的 Kubernetes 产品中的默认选项。去年，Isovalent 把 Cilium 捐赠给了云原生计算基金会（[CNCF](https://www.cncf.io/blog/2021/10/13/cilium-joins-cncf-as-an-incubating-project/)）——托管 Kubernetes 社区的那个开源基金会。

Cilium 利用 eBPF 确保所有连接性可观测性数据不仅关联 IP 地址，还关联连接两端应用的高层服务身份。而因为 eBPF 工作在 Linux 内核层，这种附加的可观测性既不需要改动应用本身，也不需要重量级、复杂的 sidecar 代理。Cilium 透明地插在现有工作负载之下，随着 Kubernetes 集群增长而水平扩展。

Cilium 会产生一条丰富的、带服务身份的连接性 metric 与事件流，这让 Grafana LGTM 栈或 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 这类后端可观测性系统成为 Cilium 强大连接性可观测能力的天然补充。下面我们用三个具体例子，说明这个组合如何帮助解决 Kubernetes 平台团队与应用团队协作监控、排障连接健康时的常见挑战。

下图示意数据的走向：Cilium 在内核层采集，按信号类型分流到 LGTM 各组件，最后在 Grafana 里以同一套服务身份标签聚合呈现：

![Cilium 通过 eBPF 在内核层提取网络层与 API 层数据，打上两端 service identity 后分别输出为 metrics、traces 与事件，进入 Mimir/Prometheus、Tempo、Loki，最终在 Grafana 中按同一套标签关联展示。](/images/posts/grafana/1038-grafana-and-cilium-deep-ebpf-powered-observability-for-kubernetes-and-cloud-native-infrastructure/01-cilium-lgtm-flow.svg)

## 例一：HTTP Golden Signals 指标，无需改应用、无需 sidecar

理解 HTTP（即 API 层）连接健康的三个关键指标，通常被称为「HTTP Golden Signals」：

- HTTP 请求速率
- HTTP 请求延迟
- HTTP 请求响应码 / 错误数

Cilium 能够在不改动应用的前提下提取这些数据，并且聚合这些指标时**不是**基于 IP（在 Kubernetes 环境里 IP 没有意义），而是基于长期有效的服务身份。

回到「甩锅问题」：如果应用团队的应用连接出现故障，这些 HTTP Golden Signals 能清楚地指出根因是在 API 层（即应用团队自己要处理的事情），还是在网络栈中更低的层（即需要把基础设施团队拉进来）。

再回到「信噪比问题」：所有指标都带有有意义的服务身份标签，这使得平台团队或应用团队都能用 Grafana 的过滤功能，忽略掉与其它应用相关的大量可观测性信息，快速聚焦到只属于自己团队名下的服务，甚至某个特定服务上——而完全不需要知道这个服务的容器在哪里、曾经在哪里运行。

例如，下面的 Grafana dashboard 展示了 `tenant-jobs` namespace 中某个 `core-api` 应用服务的所有入向连接的错误码。我们可以很容易看到，它只被另一个服务 `resumes` 访问；连接一开始是健康的，但在 11:55 左右开始出现局部的 API 层问题——表现为 HTTP 500 错误码上升。这清楚地表明问题出在 API 层，必须由负责 `core-api` 和 `resumes` 这两个服务的应用团队来解决。

## 例二：发现瞬时的网络层问题

但故障也可能出现在网络栈的任何一层。当连接问题来自网络栈中非 API 层的组件（如 DNS 失败、防火墙丢包、网络延迟 / 拥塞等）时，应用团队通常很难确凿地判断「底层网络确实出过问题」，更别说清楚该找谁处理了。

设想一个应用，用户在几小时前的一个短暂窗口里反馈变慢、应用层超时。应用日志看不出明显问题，应用的 CPU 负载也没有异常偏高。会不会是网络问题？

Isovalent 在商业版中扩展了 Cilium，用内核级可观测性提取可称为「TCP Golden Signals」的数据：

- TCP 层发送 / 接收字节数
- TCP 层重传次数，用于度量网络层丢包 / 拥塞
- TCP「往返时间」（RTT），用于指示网络层延迟

和上一个例子一样，指标附带的服务身份元数据，让应用或平台团队能快速锁定与问题应用相关的网络层信号。在下面的例子里，我们看到 `tenant-jobs` namespace 中的 `notifications` 服务出现了 TCP 重传增加（即网络层丢包），但**只**发生在与 `api.twilio.com` 的外部通信上。考虑到错误的时间窗口与用户反馈的问题时间吻合，应用团队可能通过 Twilio 的服务状态页确认那段时间确实有一次已知的服务中断，从而安全地判定问题在其应用代码之外。

## 例三：用透明追踪定位有问题的 API 请求

上文所述的自动提取的网络层与 API 层可观测性数据，还可以与「通过 HTTP header 传播标准追踪标识」的应用配合，实现多跳网络追踪。

单凭海量 HTTP 追踪数据本身就足以让人淹没。它就像一座「全是针的草堆」，却不告诉你哪根针能帮你解决问题。为缓解这一点，Grafana 支持一个强大的概念——[exemplar](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=grafana-and-cilium-deep-ebpf-powered-observability-for-kubernetes-and-cloud-native-infrastructure&plcmt=in-text)：与指标结合使用时，它能帮你判断哪些 trace 更可能为你观察到的整体趋势提供更细致的线索。

> 💡 **译注**：exemplar 是挂在指标时间序列采样点上的一个「例子」——通常是一个 trace ID（外加当时的原始延迟值）。它解决的问题是：指标告诉你「99 分位延迟涨了」，但你不知道是哪类请求涨的。有了 exemplar，你可以直接从那个异常数据点跳到对应的那条 trace，把「指标发现问题」和「追踪定位原因」这两步之间的手工搜索省掉。

例如，回到例一中的同一个应用，设想我们的 `core-api` 服务在升级到新版本之后，请求延迟出现了尖峰。这在下图中可以看到：

图中注意那些小的绿色方块——它们是「`resumes` 服务」与「`core-api`」之间单次 HTTP 请求对应的 Grafana exemplar。点击某个延迟值较高的 exemplar，会弹出一个窗口，提供 **Query with [Tempo](https://grafana.com/oss/tempo?pg=grafana-and-cilium-deep-ebpf-powered-observability-for-kubernetes-and-cloud-native-infrastructure&plcmt=in-text)** 的选项——Tempo 是 LGTM 栈中负责查询和可视化追踪的组件。

点击这个按钮，就会把用户带到 Tempo 中的完整 trace 详情。在这个例子里，详情显示底层的失败与重试很可能是延迟升高的原因。

## 下一步？还有非常非常多！

希望这些例子对你有用，也希望你像我们一样，对 eBPF、Cilium，以及把这两项技术与 Grafana Labs 的 LGTM 栈、Grafana Cloud 结合能给应用团队和平台团队带来的便利感到兴奋。

Grafana Labs 与 Isovalent 的这项合作才进行了几个月，我们只是刚刚触及可能性的表面。未来几周和几个月里，会有更多博客介绍新的用例，以及关于与 Grafana Cloud 进一步集成的消息。除了探索更多连接性可观测性用例，我们还会深入探讨 LGTM 栈与 Cilium Tetragon（Isovalent 的开源安全可观测性项目）结合后，如何为取证、威胁检测和合规监控提供深度的运行时与网络安全可观测性。

如果你想自己动手试试上面提到的例子，欢迎看看[这个动手 demo](https://github.com/isovalent/cilium-grafana-observability-demo)，它用 Kind 在你的笔记本上跑起一个小型 Kubernetes 集群、Cilium、Grafana、Prometheus 和 Grafana Tempo。如果有问题或想法，欢迎到 [Cilium Slack](http://slack.cilium.io/) 的 `#grafana` 频道一起讨论。

想了解更多关于在企业规模下使用 Cilium 与 Grafana 的信息？可以申请 Cilium Enterprise 与 Grafana 集成的[早期访问](https://share.hsforms.com/1gCGa5blHTOiS2ICYSm1ecg5h4kh)。

## 总结

- 连接性可观测性的两个根本困难是**分层遮蔽**和**临时 IP**，任何只在单层、只靠 IP、或只在应用侧采集的方案都会同时踩中这两个坑。
- Cilium 的差异点不在于「能看见网络」，而在于「能看见网络并知道这是谁的网络」——service identity 是从内核层直接关联到每条连接上的，而不是事后凭 IP 猜。
- 三个例子其实对应三种排障路径：HTTP Golden Signals 回答「API 层还是网络层的锅」，TCP Golden Signals 回答「是不是外部依赖抖了」，exemplar → Tempo 回答「具体是哪一次请求坏了」。
- 不改应用、不加 sidecar 是这套方案的现实价值所在：对存量应用和第三方 SDK 来说，「改代码」这条路的成本往往高到不可行。
- 需要注意边界：TCP Golden Signals 是 Isovalent 商业版（Cilium Enterprise）的能力，OSS 版 Cilium 主要提供 HTTP 层的 L7 可观测性与网络事件；评估方案时要把这一点算清楚。
