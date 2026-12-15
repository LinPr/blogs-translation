# 开源 kubenetmon：我们如何在 ClickHouse Cloud 中监控数据传输

> 原文标题：Open sourcing kubenetmon: how we monitor data transfer in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/kubenetmon-open-sourced
> 发布日期：2026-06-01
> 原文作者：Ilya Andreev

---

## 核心要点

- ClickHouse Cloud 运行在 AWS、GCP、Azure 三家云、几十个 region 上，每个 region 通常有多个 Kubernetes 集群，数据传输（网络）费用是仅次于计算和存储的第三大账单项，却最常被忽略。
- 自研工具 **kubenetmon** 已开源（[github.com/ClickHouse/kubenetmon](https://github.com/ClickHouse/kubenetmon)）：用 Linux 的 conntrack 采集 L3/L4 连接，用 Kubernetes informer 补上工作负载标签，最后把记录写进 ClickHouse。
- 采集侧靠开启 netfilter 的 **accounting** 功能拿到每条连接的双向字节数/包数，并在每次抓取时原子清零计数器，于是抓到的值就是两次抓取间隔内的吞吐，而不是累计值。
- 架构是 hub-and-spoke：`kubenetmon-agent` 以 DaemonSet 跑在每台节点上，只负责抓 conntrack 再通过 gRPC 转发，内存占用 **5–20 MB**；`kubenetmon-server` 无状态、可水平扩展，负责打 Kubernetes 元数据标签并批量写入。
- 存储表 `network_flows_0` 用 **SummingMergeTree** + `toStartOfMinute()`，在合并时自动按分钟汇总 bytes/packets；`PRIMARY KEY` 与 `ORDER BY` 刻意分开定义，留出后续新增分组列时修改排序键的余地。
- 单 region 存了约 **3990 亿行**，未压缩 86.69 TiB 压到 **2.66 TiB**，压缩比约 **3%**；TTL 设为 90 天，`ttl_only_drop_parts = 1`，过期数据整 part 丢弃。

## 导读

这篇文章回答一个很具体的问题：当你的基础设施横跨三家云、几十个 region、每个 region 又有多个 Kubernetes 集群时，怎么把「谁跟谁传了多少数据、花了多少钱」这件事量清楚。ClickHouse 团队先列了三个目标——取证（单条连接的时间序列）、归因（连接属于哪个工作负载）、计量（按工作负载和业务分类的累计用量），然后把 Cilium、云厂商 flow logs、FinOps 工具、ClickHouse 自身 system 表、非 Cilium 的 eBPF 方案挨个否掉，最后用 conntrack + informer + ClickHouse 拼出一个极简实现。读完你能拿到的不只是一个开源项目，还有一套「为什么不用现成方案」的取舍推理，以及 SummingMergeTree 做分钟级吞吐汇总的具体建表思路。

---

这篇博客我们宣布开源 kubenetmon：一个我们用来监控 ClickHouse Cloud 数据传输的工具。项目地址在这里：[https://github.com/ClickHouse/kubenetmon](https://github.com/ClickHouse/kubenetmon)。

云为想构建现代软件产品的团队解锁了很多好处：现成的基础设施组件、无限的伸缩性、很高的成本效率，等等。在考虑云成本时，很多组织会审慎规划它们的计算和存储用量；然而，在云账单条目里经常排在第三位的那一类——网络——在预测云成本时却同样经常被完全忽略。部分原因是网络本身就既难理解又难计量。

我们在 ClickHouse Cloud 也遇到了这个问题。我们运行在全部三家主流云厂商上——AWS、GCP、Azure。对每一家厂商我们都在很多 region 运营，把有基础设施的 region 数量推到了几十个，这还没算我们的 staging 和开发环境。每个 region 通常还托管着多个 Kubernetes 集群。

理解这样一个系统的网络行为是项艰巨的挑战。与这种网络架构相关的数据传输费用的复杂度还要更高。

说到数据传输，云厂商通常会向你收取：

* NAT Gateway 的费用；
* Load Balancer 的费用；
* 跨可用区（Cross-Availability Zone）流量的费用；
* 出口（Egress）流量的费用，其计价基准取决于你从哪个 region 出去、去往哪里；
* 入口（Ingress）流量的费用，其计价基准同样取决于你进入哪个 region、对端在哪里。

我们着手理清这团乱麻，这篇博客就来讲我们是怎么做的。

## 目标

在界定我们想要达到什么样的数据传输可见性时，我们确定了三个独立目标：

1. **取证（Forensics）：** 我们希望把基础设施中打开的每一条 L3/L4 连接都记录成时间序列，覆盖连接的整个持续期。这样我们就能理解即便单条长时间运行的连接，其吞吐也是如何波动的。举例来说，我们不只想知道「有一条连接在某个时刻开始、持续了多久、传了多少数据」，还想以更高粒度知道这条连接的数据传输速率——比方说每分钟一条带宽记录。有了这些信息，我们就能回答*这条连接随时间的行为是怎样的*这类问题。
2. **归因（Attribution）：** 我们的基础设施是多租户的，也就是在同一批硬件上运行多个客户的工作负载。这意味着要理解我们的数据传输，就需要看清一条连接属于哪些工作负载，以及这些工作负载运行在哪些可用区和 Pod 里。当连接的一端在我们基础设施之外时，我们希望尽可能多地了解它——它是否在同一家云厂商的同一个 region 里，等等。有了这些信息，我们就能回答*是哪个工作负载打开了这条连接、它的远端是谁*这类问题。
3. **计量（Metering）：** 我们希望按工作负载核算那些对成本特别敏感的数据传输场景（比如花钱很多的公网出口）。这意味着需要一套长保留期的存储，按工作负载、按数据传输的「业务」分类聚合累计用量。有了这些信息，我们就能回答*对于某个特定的数据传输支出类别，我们随时间的变化趋势如何、内部或客户用量上的哪些变化可以解释这些波动*这类问题。

围绕网络监控你还能想出并搭出多得多的东西，但我们觉得上面这几个目标很好地涵盖了我们*自己*当时真正头疼的问题。比如，在某些场景下，看到应用层连接和请求的细节（如 DNS 或 HTTP），或者了解特定连接上的 TCP 重传水平，可能都是有价值的，但采集这类信息不在我们的范围内。我们专注于 L3/L4 的纵向连接记录、工作负载连接归因，以及聚合的数据传输计量。

![Open Sourcing Kubenetmon Diagram Jan 2025 (1).png](https://clickhouse.com/uploads/Open_Sourcing_Kubenetmon_Diagram_Jan_2025_1_e74ca6cdf3.png)

_我们的云中可能出现的主要流量路径示意图。它没有描绘 ClickHouse Server 副本之间、Server 与 Keeper 之间，以及我们运行的其他工作负载之间的东西向流量。_

## 我们考虑过的方案

我们确信自己的需求并不特殊，于是深入调研了采集这类数据的现有方案。上面描述的这些听起来都不是什么火箭科学，所以我们天真地以为能找到很多满足需求的现成方案。出乎意料的是，我们评估的所有选项没有一个合格！

我们想逐条讲讲考虑过哪些方案，以及在决定是否采用它们时的思考过程。

### Cilium CNI

我们在 ClickHouse Cloud 里用 Cilium，大家都知道它不仅网络能力强大，还通过 Cilium Hubble 提供了先进的观测能力。然而结果发现，用 Cilium Hubble 通常要么能拿到体量（volumetric）数据但上下文很少，要么能拿到上下文很丰富的数据但不含体量信息。比如 Cilium 的 `forward_bytes`、`forward_count` 这类指标能给出我们想要的体量信息，但它们缺少连接端点的信息；Cilium 另外还有关于连接及其端点的非常细粒度的信息，但带这类标签的指标不是体量型的——它们能让你计量*flow* 的数量，可 Cilium 术语里 *flow* 的定义与连接带宽毫无关系（对某个连接四元组，每当看到一个新的 TCP 标志、以及每 N 秒，*flow* 计数就会加一）。

不用说，包括我们自己在内的很多人都对这一点感到意外。在 Cilium 这一侧让这个问题难以解决背后的技术约束非常有意思，我们推荐读一读 Cilium GitHub 项目里链接的评论和 issue：[https://github.com/cilium/cilium/issues/32193](https://github.com/cilium/cilium/issues/32193)。

### 云厂商的 flow logs

云厂商当然已经有能力追踪数据传输并给出洞察。然而，这些功能本身就可能变得昂贵。此外，它们的能力在各家厂商之间不一致，某些情况下也提供不了我们需要的数据。举例来说，在 AWS 和 Azure 上，我们发现很难给 flow logs 打上自定义的 Kubernetes 工作负载标签。最后，为了*计量*目标而搭建的任何后处理架构，都得针对每家厂商分别实现，而无法用一套统一的数据采集系统和 schema 来工作。

### 成本计量方案

市面上也有很多项目和公司在帮企业监控和理解云支出，包括数据传输支出。其中一些方案有开源内核组件，比如 OpenCost。在评估这些方案时，我们发现它们在任务的 FinOps 那一部分做得非常好，但它们的数据表示方式，对理解单条连接及其随时间的行为（我们目标集里的*取证*部分）所能提供的洞察有限。

### 直接在 ClickHouse 里做！

当然，我们也考虑过在 ClickHouse 应用内部实现简单的用户态功能，来追踪进出 ClickHouse 的连接。ClickHouse 已经有大量 [system 表](https://clickhouse.com/docs/en/operations/system-tables)，各种有用的信息都收集在里面；事实上 ClickHouse 已经在 system.metrics 里收集了一些与网络相关的信息，例如 TCPConnection、NetworkReceive、NetworkSend 等等。更妙的是，在 ClickHouse Cloud 里我们已经有一套系统，会持续从客户实例上抓取并导出匿名化的 system 表数据，我们称之为 SysEx，因此任何数据传输记录的导出都能开箱即用。

然而这个方案有它的难处。首先，按定义我们就无法看到非 ClickHouse 工作负载之间的任何流量，而这类工作负载在我们这里越来越多。其次，在用户态应用里系统性地追踪 L3/L4 层面的全部网络很复杂，且容易引入过于冗长的代码，因为（入站和出站的）请求处理通常实现在更高的抽象层上，并且散落在整个代码库中。最后，这个方案没有为任务中*归因*那部分留出优雅的落点，而归因显然不属于 ClickHouse 代码库。

### 非 Cilium 的 eBPF 方案

我们考虑过的最后一类选项是 Cilium 之外的 eBPF 工具。我们评估了像 [Retina](https://github.com/microsoft/retina) 这样的项目，它是为云上网络可观测性量身定制的，事实上还被用在 Azure 的高级产品底层。得益于 eBPF，这类方案对能访问哪些数据一般几乎没有限制；而且既然它们就是为云网络可观测性而设计的，它们已经完成了给连接信息打工作负载标签这项强大的工作，正是我们想要的。复用 Datadog system-probe agent 的开源组件也属于这一类。

不幸的是，我们最终决定不走这条路，原因是担心在同一处混跑不同厂商的 eBPF 工作负载——我们对它们之间的互操作性测试情况了解有限（提醒一下，我们已经在跑基于 eBPF 的 Cilium，也依赖 GKE 里同样基于 Cilium 的 dataplane v2）。我们觉得两个由外部团队开发的这类系统相互误作用的潜在爆炸半径太宽，更愿意把数据传输路径上的 eBPF 暴露面限制在只有 Cilium 工作负载。我们觉得要用上这个方案，所需的测试与集成脚手架本身的工程量会超过直接解决问题。

使用其中一些方案时还得应付另一个限制：Prometheus。它是这个生态里记录观测数据的首选方式（而且理由充分！）。然而，连接携带的高信息量也带来了高基数，而 Prometheus 处理高基数是出了名的昂贵。理想情况下，我们希望尽可能避免依赖指标模型。

## 我们的方案

评估完上面所有选项后，我们决定自研实现，但希望它非常简单。我们需要回答三个问题：

1. 怎么采集连接数据？
2. 怎么把连接归因到端点？
3. 怎么存储这些连接记录？

下面是我们想出来的答案。

### 怎么采集连接数据？

登场吧，conntrack！并不意外，标准的 Linux 网络栈会跟踪系统所处理连接的状态。这个信息通过名字起得很贴切的 conntrack 表方便地暴露给用户。conntrack 是 Linux netfilter 框架里的经典组件，有很好的访问 API，Go 和 Rust 都有成熟的库。

conntrack 里的条目（再说一遍，这只是一张连接跟踪表）长什么样？看个例子：

```
# conntrack -L
tcp      6 35 TIME_WAIT src=10.1.1.42 dst=10.1.2.228 sport=41442 dport=5555 src=10.1.2.228 dst=10.1.1.42 sport=5555 dport=41442 [ASSURED] mark=0 use=1
tcp      6 431999 ESTABLISHED src=10.1.0.27 dst=10.1.131.55 sport=37670 dport=10249 src=10.1.131.55 dst=10.1.0.27 sport=10249 dport=37670 [ASSURED] mark=0 use=1
```

我们能看到连接协议、端点 IP 和端口、当前连接状态，以及其他一些东西。不过这些都没有告诉我们数据传输量。然而，一旦我们在 netfilter 里打开「accounting」功能，就能开始拿到每条连接每个方向的字节数和包数：

```
# echo "1" > /proc/sys/net/netfilter/nf_conntrack_acct
# conntrack -L
tcp      6 35 TIME_WAIT src=10.1.1.42 dst=10.1.2.228 sport=41442 dport=5555  packets=334368 bytes=106591692 src=10.1.2.228 dst=10.1.1.42 sport=5555 dport=41442 packets=280371 bytes=692287110 [ASSURED] mark=0 use=1
tcp      6 431999 ESTABLISHED src=10.1.0.27 dst=10.1.131.55 sport=37670 dport=10249 packets=20 bytes=21564 src=10.1.131.55 dst=10.1.0.27 sport=10249 dport=37670 packets=11 bytes=2011 [ASSURED] mark=0 use=1
```

众所周知 conntrack 有它的危险，尤其是表被填满的时候——例如可以看 [Cloudflare](https://blog.cloudflare.com/conntrack-tales-one-thousand-and-one-flows/) 和 [Tigera](https://www.tigera.io/blog/when-linux-conntrack-is-no-longer-your-friend/) 的这两篇博文。这一点很重要，要记在心里，但它对规划这个项目并不起决定作用，因为我们此前就在用 conntrack，它并不是为这个项目才被启用的。此外，我们的基础设施分散在多个用途不同的 Kubernetes 集群上，承担单机连接密度最高的那些前线「proxy」集群*不是*我们要监控流量的集群——我们最想监控数据传输（并因此引入这个对 conntrack 的新依赖）的是跑客户工作负载的那些集群，它们分布得足够散，在那些集群的机器上 conntrack 表相对其允许的容量几乎从来都只被填了一点点。

内核为了统计字节和包数所做的额外[工作](https://elixir.bootlin.com/linux/v6.12.1/source/net/netfilter/nf_conntrack_core.c#L953-L959)极小，对我们来说完全不是性能问题。计数器本身是 8 字节长，绰绰有余。

总结一下，我们得出的想法是：在跑客户工作负载的集群上，为本来就已启用的 conntrack 打开 accounting 功能，然后以一定周期抓取这张表来开始监控连接；可能的情况是，短命连接不会被我们的「抓取器」看到（刚刚关闭的连接的「尾部」同理）——我们可以配置连接关闭后其残留状态在表里保留多久，但我们没做到那么细，因为这样丢掉的信息微不足道。抓取 conntrack 时，我们通过 conntrack API 里的一个特殊[设置](https://pkg.go.dev/github.com/ti-mo/conntrack#DumpOptions)请求内核把计数器原子地清零（这是安全的，因为我们知道没有其他系统依赖这个信息）；这样我们就能认定抓到的值不是累计值，而是反映了两次抓取之间的时间区间内的吞吐。

云是个迷人的抽象，但说到底你依然可以依靠更底层的 Linux 原语！

### 怎么把连接归因到端点？

假设我们现在有一个守护进程，能每隔几秒抓取一次 conntrack 条目。下一步呢？我们有端点 IP、端口、字节和包数，差不多就这些。是时候解决*归因*问题了。

下一步，我们在守护进程里实现打标签逻辑——此时我们已经把它命名为 *kubenetmon*。原则上任务非常简单：抓取 conntrack 时，我们需要向 Kubernetes API 查询某个 IP 分配给了哪个 Pod，拉取我们想要的这个 Pod 的信息，然后收工。事实上它确实很简单——我们很快实现了这个概念验证，而且跑通了。正如你可以在[开源项目](https://github.com/ClickHouse/kubenetmon/tree/main)里看到的，我们不得不在识别连接方向和绕过 NAT 上多做了些工作，但总体上事情都如预期。最后我们还实现了针对集群之外端点的标签，比如我们跟踪 AWS 服务的地址段，从而能识别远端是否属于 AWS，如果是，它跑在哪个 region。这让我们得以区分跨 region 和同 region 流量。

不过这个概念验证性能并不好。它吃掉了大量内存，更糟的是，给 Kubernetes API 造成了很高的负载。为了应对后者，我们选择用 Kubernetes [informer](https://pkg.go.dev/k8s.io/client-go/informers)，而不是每次需要信息时都去轮询 Kubernetes API——informer 的方式让我们通过监听 Kubernetes 事件在内部构建一份集群状态映射，于是每当需要给连接打标签时，我们用的是内存里对集群的认知，而不必去访问 API。

但内存问题还没解决。事实上，迁到 informer 模型之后它只是变得更糟，因为我们现在在内存里保留了更多状态（废话）。很明显，我们无法让一个跑在每台节点上的守护进程去跟踪整个（相当大的）集群的状态。

此时，我们把 *kubenetmon* 拆成两个组件：*kubenetmon-agent* 和 *kubenetmon-server*。kubenetmon-agent 是个守护进程，被保持得极其简单——它现在只做一件事：周期性抓取 conntrack，并通过 gRPC 把记录转发给 kubenetmon-server。kubenetmon-server 则承载了所有逻辑：给从 kubenetmon-agent 收到的连接记录打上 Kubernetes 元数据标签。由于 kubenetmon-server 是无状态的（它没有身份，也没有任何必须跨重启保留的信息），我们可以很容易地把 kubenetmon-server 扩成多副本。

配合 informer 的使用和对端点打标签逻辑的细致实现，这个 hub-and-spoke 架构让我们非常满意。kubenetmon-agent 的内存占用通常在 5–20 MB 区间。

至此，只剩一件事：把我们采集到的所有连接信息的数据存储建起来。

### 怎么存储这些连接记录？

幸运的是，我们不用想太久就决定了数据的最终去向——ClickHouse。ClickHouse 令人着迷的一点是它处理高基数数据的能力有多好。我们从没担心过采集这么多连接属性会多到过分。我们可以随意切片切块地分析采集到的数据，而不用担心性能问题。

而且我们已经在每个环境内部都跑着 ClickHouse 集群，用来采集系统的指标、日志和其他信息。我们把这些集群叫做 LogHouse。

![Open Sourcing Kubenetmon Diagram Jan 2025.png](https://clickhouse.com/uploads/Open_Sourcing_Kubenetmon_Diagram_Jan_2025_a6caa06fdc.png)

_kubenetmon 示意图。kubenetmon-agent 以极小占用作为 DaemonSet 跑在每台节点上，抓取 conntrack，并通过 gRPC 把 conntrack 数据转发给 kubenetmon-server。kubenetmon-server 为观测数据标注 Kubernetes 集群元数据，将它们攒批，然后推送到 LogHouse——我们内部的 ClickHouse 分析集群。_

{{< figure src="/images/posts/clickhouse/blog-0610-kubenetmon-open-sourced/01-flow.svg" caption="kubenetmon 的四段链路：agent 从内核 conntrack 抓取并原子清零计数器，经 gRPC 交给无状态的 server 打 Kubernetes 标签，再以 async insert 攒批写入 LogHouse 的 SummingMergeTree。" >}}

这是我们在 LogHouse 里为网络数据创建的表定义：

```sql
CREATE TABLE default.network_flows_0
(
    `date` Date CODEC(Delta(2), ZSTD(1)),
    `intervalStartTime` DateTime CODEC(Delta(4), ZSTD(1)),
    `intervalSeconds` UInt16 CODEC(Delta(2), ZSTD(1)),
    `environment` LowCardinality(String) CODEC(ZSTD(1)),
    `proto` LowCardinality(String) CODEC(ZSTD(1)),
    `connectionClass` LowCardinality(String) CODEC(ZSTD(1)),
    `connectionFlags` Map(LowCardinality(String), Bool) CODEC(ZSTD(1)),
    `direction` Enum('out' = 1, 'in' = 2) CODEC(ZSTD(1)),
    `localCloud` LowCardinality(String) CODEC(ZSTD(1)),
    `localRegion` LowCardinality(String) CODEC(ZSTD(1)),
    `localCluster` LowCardinality(String) CODEC(ZSTD(1)),
    `localCell` LowCardinality(String) CODEC(ZSTD(1)),
    `localAvailabilityZone` LowCardinality(String) CODEC(ZSTD(1)),
    `localNode` String CODEC(ZSTD(1)),
    `localInstanceID` String CODEC(ZSTD(1)),
    `localNamespace` LowCardinality(String) CODEC(ZSTD(1)),
    `localPod` String CODEC(ZSTD(1)),
    `localIPv4` IPv4 CODEC(Delta(4), ZSTD(1)),
    `localPort` UInt16 CODEC(Delta(2), ZSTD(1)),
    `localApp` String CODEC(ZSTD(1)),
    `remoteCloud` LowCardinality(String) CODEC(ZSTD(1)),
    `remoteRegion` LowCardinality(String) CODEC(ZSTD(1)),
    `remoteCluster` LowCardinality(String) CODEC(ZSTD(1)),
    `remoteCell` LowCardinality(String) CODEC(ZSTD(1)),
    `remoteAvailabilityZone` LowCardinality(String) CODEC(ZSTD(1)),
    `remoteNode` String CODEC(ZSTD(1)),
    `remoteInstanceID` String CODEC(ZSTD(1)),
    `remoteNamespace` LowCardinality(String) CODEC(ZSTD(1)),
    `remotePod` String CODEC(ZSTD(1)),
    `remoteIPv4` IPv4 CODEC(Delta(4), ZSTD(1)),
    `remotePort` UInt16 CODEC(Delta(2), ZSTD(1)),
    `remoteApp` String CODEC(ZSTD(1)),
    `remoteCloudService` LowCardinality(String) CODEC(ZSTD(1)),
    `bytes` UInt64 CODEC(Delta(8), ZSTD(1)),
    `packets` UInt64 CODEC(Delta(8), ZSTD(1))
)
ENGINE = SummingMergeTree((bytes, packets))
PARTITION BY date
PRIMARY KEY (date, intervalStartTime, direction, proto, localApp, remoteApp, localPod, remotePod)
ORDER BY (date, intervalStartTime, direction, proto, localApp, remoteApp, localPod, remotePod, intervalSeconds, environment, connectionClass, connectionFlags, localCloud, localRegion, localCluster, localCell, localAvailabilityZone, localNode, localInstanceID, localNamespace, localIPv4, localPort, remoteCloud, remoteRegion, remoteCluster, remoteCell, remoteAvailabilityZone, remoteNode, remoteInstanceID, remoteNamespace, remoteIPv4, remotePort, remoteCloudService)
TTL intervalStartTime + toIntervalDay(90)
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1
```

那么，这张表怎么用？举个例子，要看 ClickHouse Server 打向外部目的地的连接中「出」这个方向的情况，我们会这么做：

```sql
SELECT intervalStartTime, sum(bytes)
FROM loghouse.network_flows_0
WHERE direction = 'out' AND localApp = 'clickhouse-server' AND connectionClass != 'INTRA_VPC'
GROUP BY intervalStartTime
ORDER BY intervalStartTime DESC
```

在设计这张表、并在 Go 写的 kubenetmon-server 里实现插入逻辑时，我们发现几件事挺有意思，值得在这里点出来：

1. **SummingMergeTree 家族。** 还记得我们提过，为了方便，每次抓取时都会把 conntrack 计数器清零吗？假设我们每 5 秒（带点抖动）抓一次 conntrack，想把吞吐算到分钟粒度，怎么做？我们当然可以把原始数据直接插进普通 MergeTree，再在 SELECT 里揉来揉去地处理；但我们用了 ClickHouse 提供的一个技巧——创建一张 [SummingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/summingmergetree) 表，它会在所有其他键的每个唯一取值组合上自动累加 bytes 和 packets。由于 intervalStartTime 始终就是 `toStartOfMinute(timestamp)`，这实际上就按我们想要的方式算出了分钟粒度的吞吐。我们把 intervalSeconds 一直设为 60，但如果我们想降低分辨率，也可以把 intervalStartTime 改成 `toStartOfFiveMinutes(timestamp)`、intervalSeconds 改成 300。
2. **主键与排序键。** SummingMergeTree 里的键会稍有点讲究。ClickHouse 里默认主键和排序键是同一个东西。但我们希望保留将来给表加新列的能力，而在 SummingMergeTree 里所有「分组」列（树用来*按之*求和的列）都必须在排序键里；由于排序键可以修改而主键永远不可变，我们把二者分开定义，这样将来若要新增需要参与求和的列，我们就能修改排序键。实际效果是，排序键列举了除 bytes 和 packets 之外的所有列。主键始终是排序键的一个前缀。至于排序键的顺序，最佳实践是把低基数的列放在前面；但你希望排序键真正反映各字段在查询里作为过滤条件的用法，所以我们从那些我们预期会在这张表的查询里真正用到的低基数列开始。
3. **异步插入、攒批与刷写。** 在我们的插入器（kubenetmon-server）里，我们在内存中攒批，当批次变得太旧或太大时就刷写（趣事：我们起初有个 bug，只有在有新数据进来时才检查批次的年龄，导致在流量很低的环境比如某些开发环境里，批次没有被按时刷写）。插入方面我们依赖[异步插入](https://clickhouse.com/docs/en/optimize/asynchronous-inserts)，让 ClickHouse 服务端在它认为合适时进一步攒批再刷盘。我们把 `wait_for_async_insert` 设为 true（这也是默认值），以确保数据不丢。为了避免阻塞插入器，我们在 kubenetmon-server 里跑若干个插入「worker」线程，每个都竞争任务并各自累积自己的批次用于插入。
4. **去重。** 虽然几乎不可能，但假设我们的前后批次可能彼此重复——万一有少量连接在几个抓取间隔里传输了完全相同的数据量呢？由于我们用 `toStartOfMinute(timestamp)` 把观测时间戳向下取整到分钟存进 intervalStartTime，这样的批次理论上会被 ClickHouse 视为重复。为了在这种（极小概率的）情形下避免去重，我们把每次插入的 `insert_deduplication_token` 设为一个随机生成的 UUID，让 ClickHouse 服务端相信我们的批次都不应被去重。

## 我们取得了什么成果

实现部分就到这里！在某些环境里，我们每分钟记录多达几百万条连接观测，虽然听起来很多，但 ClickHouse 把这数据压得非常好，检索也几乎不花时间。而且多亏了表定义里的 TTL，90 天保留期被自动执行。来看看我们仅仅一个 region 存了多少数据：

```sql
SELECT
    formatReadableQuantity(sum(rows)),
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    sum(data_compressed_bytes) / sum(data_uncompressed_bytes) AS compression_ratio
FROM system.parts
WHERE (database = 'default') AND (`table` = 'network_flows_0') AND (active = 1);
```

```text
Row 1:
──────
formatReadab⋯(sum(rows)): 399.05 billion
compressed_size:          2.66 TiB
uncompressed_size:        86.69 TiB
compression_ratio:        0.030629224420511452
1 row in set. Elapsed: 0.116 sec.
```

接近 4000 亿行，从 86.69 TiB 压到略高于原始大小的 3%，也就是 2.66 TiB。我们也可以看看单个列的压缩情况：

```sql
SELECT
    name,
    data_compressed_bytes / data_uncompressed_bytes AS compression_ratio,
    formatReadableSize(data_uncompressed_bytes) AS uncompressed_size,
    formatReadableSize(data_compressed_bytes) AS compressed_size
FROM system.columns
WHERE (database = 'default') AND (`table` = 'network_flows_0')
ORDER BY compression_ratio ASC;
```

```text
┌─name───────────────────┬─uncompressed_size─┬─compressed_size─┬─pct───┐
│ localApp               │ 6.46 TiB          │ 3.53 GiB        │ 0.05  │
│ remoteApp              │ 1013.12 GiB       │ 900.22 MiB      │ 0.09  │
│ proto                  │ 376.23 GiB        │ 334.46 MiB      │ 0.09  │
│ localCloud             │ 376.23 GiB        │ 334.46 MiB      │ 0.09  │
│ remoteCell             │ 376.23 GiB        │ 334.46 MiB      │ 0.09  │
│ remoteClusterType      │ 376.23 GiB        │ 334.46 MiB      │ 0.09  │
│ localRegion            │ 376.23 GiB        │ 334.46 MiB      │ 0.09  │
│ environment            │ 376.23 GiB        │ 334.46 MiB      │ 0.09  │
│ localClusterType       │ 376.23 GiB        │ 334.46 MiB      │ 0.09  │
│ direction              │ 376.23 GiB        │ 338.19 MiB      │ 0.09  │
│ intervalSeconds        │ 751.00 GiB        │ 797.95 MiB      │ 0.10  │
│ date                   │ 751.00 GiB        │ 809.68 MiB      │ 0.11  │
│ intervalStartTime      │ 1.47 TiB          │ 1.63 GiB        │ 0.11  │
│ remoteCloud            │ 376.23 GiB        │ 419.42 MiB      │ 0.11  │
│ remoteRegion           │ 376.23 GiB        │ 470.13 MiB      │ 0.12  │
│ localNamespace         │ 5.51 TiB          │ 10.88 GiB       │ 0.19  │
│ localInstanceID        │ 12.91 TiB         │ 27.82 GiB       │ 0.21  │
│ localPod               │ 11.38 TiB         │ 31.84 GiB       │ 0.27  │
│ localNode              │ 10.63 TiB         │ 36.97 GiB       │ 0.34  │
│ connectionClass        │ 376.23 GiB        │ 1.93 GiB        │ 0.51  │
│ localCell              │ 376.23 GiB        │ 2.59 GiB        │ 0.69  │
│ remoteCloudService     │ 376.23 GiB        │ 2.90 GiB        │ 0.77  │
│ connectionFlags        │ 15.58 TiB         │ 124.83 GiB      │ 0.78  │
│ localAvailabilityZone  │ 376.23 GiB        │ 5.26 GiB        │ 1.40  │
│ localIPv4              │ 1.47 TiB          │ 21.26 GiB       │ 1.42  │
│ remoteAvailabilityZone │ 376.23 GiB        │ 7.69 GiB        │ 2.04  │
│ remoteNamespace        │ 920.65 GiB        │ 19.25 GiB       │ 2.09  │
│ remoteNode             │ 1.51 TiB          │ 38.91 GiB       │ 2.52  │
│ remoteInstanceID       │ 1.45 TiB          │ 39.86 GiB       │ 2.68  │
│ remotePod              │ 1.61 TiB          │ 48.38 GiB       │ 2.93  │
│ remotePort             │ 751.00 GiB        │ 68.73 GiB       │ 9.15  │
│ packets                │ 2.93 TiB          │ 607.89 GiB      │ 20.24 │
│ localPort              │ 751.00 GiB        │ 189.61 GiB      │ 25.25 │
│ remoteIPv4             │ 1.47 TiB          │ 429.64 GiB      │ 28.60 │
│ bytes                  │ 2.93 TiB          │ 1.01 TiB        │ 34.29 │
└────────────────────────┴───────────────────┴─────────────────┴───────┘

35 rows in set. Elapsed: 0.004 sec.
```

很不错，不过如果想要，我们大概还能榨出更好的性能。;)

有了这些数据，我们得以追查出一些病态场景：比如我们自己周期性地从 S3 做昂贵的跨 region 下载；识别出基础设施里最活跃的跨可用区通信方；估算工作负载所需的合理保障带宽。我们还发现了这样的配置：每天多次从 ClickHouse 向其他云做数 TB 级的备份，在出口路径上花了很多钱；也得以通过「proxy」表（比如用 [MySQL Engine](https://clickhouse.com/docs/en/engines/table-engines/integrations/mysql)）深入分析那些从远程服务器拉数据的支撑服务的成本。

## 开源 kubenetmon

这是个很棒的项目，而且鉴于我们如此惊讶地发现没有一个工具能帮我们更快地完成它，我们决定开源我们的成果——kubenetmon。你现在可以在我们的 GitHub 上公开找到 kubenetmon 项目：[https://github.com/ClickHouse/kubenetmon](https://github.com/ClickHouse/kubenetmon)，里面有如何上手试用的说明。非常欢迎你拿它玩玩、用在你的场景里，或者从它身上汲取灵感！

如果你有任何问题或反馈，可以联系 [ilya.andreev@clickhouse.com](mailto:ilya.andreev@clickhouse.com)，或者在 GitHub 项目里开一个 issue。

> 💡 **译注**：为什么这套方案要把 conntrack 计数「读后清零」，而不是直接读累计值？因为累计计数器无法表达速率——两次抓取之间差值是吞吐，但差值要自己对每条连接做减法，而连接的 key 会随 NAT、连接重建而变化，减法很容易对不上。原子清零把这个减法交给内核，agent 拿到的每条记录天然就是「本区间内传了多少字节」，下游只需按分钟求和即可。代价是精度依赖抓取周期：周期内关闭的短命连接会漏掉，这也是作者说「丢失的信息微不足道」的原因。

## 总结

- **网络是云账单里最容易被漏掉的一项。** 计算和存储有明确的规划和配额，数据传输却因为「难理解、难计量」被跳过；ClickHouse Cloud 横跨三家云几十个 region 的规模让这个问题必须被正面解决。
- **现成方案各有缺口。** Cilium Hubble 要么有体量没上下文、要么有上下文没体量；云厂商 flow logs 跨云不一致、难打 K8s 标签、还各自要写后处理；FinOps 工具擅长账单分类但不擅长单连接取证；在 ClickHouse 自身里做则看不到非 ClickHouse 工作负载，也没法优雅地做归因。
- **组合拳：conntrack 采集 + informer 归因 + ClickHouse 存储。** 采集用 Linux 现成能力，归因交给 Kubernetes API（且必须用 informer 而不是轮询，否则 API 负载扛不住），存储交给擅长高基数的 ClickHouse。
- **agent/server 拆分是被内存逼出来的。** 让每台节点上的守护进程 hold 整个集群状态不现实；把打标签挪到无状态、可水平扩展的 server 侧后，agent 内存占用降到 5–20 MB。
- **SummingMergeTree 承担了「降采样」这件事。** 原始数据按抓取周期写入，靠 `toStartOfMinute()` 对齐 + 合并时自动求和，得到分钟级吞吐；`PRIMARY KEY` 与 `ORDER BY` 分开定义，是为了将来加分组列时还能改排序键。
- **两个易踩的坑：** 一是低流量环境下要主动按「批次年龄」刷写，不能只在有新数据时检查；二是分钟对齐会让理论上相同的批次被 ClickHouse 去重，需给每次插入一个随机 `insert_deduplication_token` 来关掉去重。
