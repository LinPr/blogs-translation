# 打造 ClickCannon——一个用于基准测试 ClickHouse 的工具

> 原文标题：Building ClickCannon - a tool for benchmarking ClickHouse
> 原文链接：https://clickhouse.com/blog/building-clickcannon-a-tool-for-benchmark-clickhouse
> 发布日期：2026-06-12
> 原文作者：Spencer Torres

---

## 核心要点

- ClickHouse 开源了 **ClickCannon**，一个通用基准测试工具，能对插入与查询负载做细粒度的吞吐、并发与用户行为控制。
- 工具用约 **2 TiB** 真实 OpenTelemetry trace 数据做回放，输入格式选 **Native + ZSTD**，因为它能给出最高摄取吞吐与最低开销。
- 单线程会被磁盘与 ZSTD 解压卡住，因此必须多 worker；把**读与插解耦**（disk worker 与 insert worker 各自独立调度）才可能同时扩展两侧。
- 限速必须发生在**解压之后**，因为吞吐目标按未压缩字节数计算；实现上用滑动窗口 + 令牌桶的反馈回路贴住目标值。
- 块（block）在池中复用可大幅减少分配，但长期运行会出现内存缓慢增长，为此加了**块退役（block retirement）**机制，此后内存可平坦保持 **30 天以上**。
- 工具记录 **45 个指标**（counter / gauge / sample），写入独立的 ClickHouse 库，再由 Grafana 面板实时观察，并用 ClickHouse MCP + Claude 分析对比多次运行。

## 导读

这是一篇工具构建过程的自述，作者是 ClickCannon 的主要作者，也是 `ch-go`、`clickhouse-go` 与 OpenTelemetry ClickHouse exporter 的前维护者。文章从一个很实际的问题出发——「跑 ClickHouse 到底需要多少硬件」——最后做出来的却是一个通用的负载回放框架。真正值得读的是三处工程判断：为什么放弃改客户端参数、转去自写多线程读写器；为什么限速器必须放在解压之后；以及为什么块池需要「退役」而不是无限复用。如果你也在为可观测性负载做容量规划，或者想把生产流量按目标速率回放到测试集群，这篇能给出可直接照搬的骨架。

---

## 摘要 {#tldr}

今天，我们发布 ClickCannon，一个面向 ClickHouse 的开源基准测试工具。它最初只是一个内部项目，用来对可观测性负载做基准测试、并为 ClickStack 构建容量规划建议，最终长成了一个用于回放数据、模拟用户、按规模测量负载性能的通用框架。这篇文章会讲：

- 对真实的可观测性负载做基准测试难在哪里
- 我们如何按受控吞吐回放真实生产数据
- 支撑高吞吐负载生成的并发架构
- 我们如何模拟真实的用户行为与查询模式
- 我们如何收集、分析并比较基准测试结果

ClickCannon 地址：https://github.com/ClickHouse/ClickCannon。

## 引言 {#intro}

过去一年 ClickStack 的采用[不断增长](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)，有一个问题反复出现：

**跑 ClickHouse 到底需要多少硬件？**

无论用户是使用 [Managed ClickStack](https://clickhouse.com/cloud/clickstack) 还是自行部署开源版本，他们都想知道处理自己的可观测性负载需要多少 CPU、内存和磁盘。

要回答这个问题，我们必须建立一个容量模型，而这又变成了一次基准测试的练习。我们需要理解不同的表结构、摄取速率、查询模式与硬件配置，在真实可观测性负载下会如何表现。

现有工具能解决其中一部分问题，但没有一个能对插入和查询同时提供我们需要的控制力度。最初只是一个为准可观测性部署做容量规划的内部工具，最终长成了灵活得多的东西。

随着项目演进，我们意识到自己并不只是在构建一个可观测性基准测试框架。我们无意中做出了一个面向 ClickHouse 的通用负载测试工具。

那些让我们得以回放 OpenTelemetry 数据、模拟用户、按规模度量性能的基础构件，几乎可以套用到任何插入与查询负载上。这就是我们决定开源它的原因。

今天，我们很高兴发布 ClickCannon——一个面向 ClickHouse 的通用基准测试工具，让你能对自定义的插入与查询负载做基准测试，并在吞吐、并发与用户行为上获得细粒度控制。

## 基准测试可观测性的挑战 {#the-challenges-of-benchmarking-observability}

你该怎么对可观测性做基准测试？可观测性系统的性能由三者交互决定：表结构、数据摄取速率，以及用户产生的查询负载。

因此，任何容量模型都需要一种方式去捕捉这些变量。我们先从摄取吞吐说起，因为它是最重要的输入之一，往往也是用户最容易估算的。

### 基准测试插入 {#benchmarking-inserts}

我们用未压缩吞吐来度量吞吐，因为它是可观测性用户在规划容量或从其他平台迁移时已经理解的指标，而且它能避开不同压缩算法、传输格式和数据特征带来的波动。

> 大多数可观测性负载都是相对平稳的入站数据流，偶有尖峰，同时用户持续在搜索日志、过滤 trace、浏览近期事件。

这里的主要挑战是维持住摄取吞吐，以复现特定规模的负载。假设你想在某套硬件配置上打到 100 MiB/s 的未压缩吞吐。我们不要 50 MiB/s，也不要 200 MiB/s，必须尽可能接近 100 MiB/s。然后你还要把这个能力重复到 1 GiB/s，再一路推到 5 GiB/s（约合每月 12.3 PiB）的受控吞吐。

### 基准测试查询 {#benchmarking-queries}

与此同时，可观测性是一个实时问题。数据在持续写入，而用户在查询近期事件、过滤 trace、检查日志、在不同时间范围之间跳转。因此一个有用的基准测试不能孤立地只测插入，它需要在数据仍在到达的同时模拟真实的查询负载，让我们能对用户活跃度和并发与摄取一同建模。

> 底层的 ClickHouse 表结构也可以用不同方式调优，每种选择都会影响存储、摄取和查询性能。我们会在本文第二部分讨论这个问题，那里我们用 ClickCannon 优化 ClickStack 的默认表结构。

### 使用有代表性的数据并选择格式 {#using-representative-data-and-choosing-formats}

在能基准测试任何东西之前，我们首先需要有代表性的数据。项目的核心原则之一是：我们想用真实的可观测性负载来测，而不是纯合成数据。合成数据集适合隔离特定行为，但它们往往抓不住生产系统里的基数、分布和访问模式。

幸运的是，我们能访问到约 2 TiB 来自内部环境的真实 OpenTelemetry trace 数据，可以作为基准测试的基础。

我们把这些数据转换成带 ZSTD 压缩的 [ClickHouse Native 格式](https://clickhouse.com/docs/interfaces/formats/Native)，并选定它作为输入数据格式。

[此前的基准测试](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient)已经表明，这是把数据发给 ClickHouse 最高效的格式，能以最低开销获得最高摄取吞吐。也正因如此，OpenTelemetry collector 写入 ClickHouse 时用的就是这个格式，从而保证我们的测试能代表真实负载。把它保持用 ZSTD 压缩是合理的：既省磁盘空间，又提升插入效率，还确保原始负载对真实生产环境有代表性。

> 想使用 ClickCannon 的用户可以用 clickhouse-local 把[已有数据集转换成这个格式](https://pastila.nl/?02c6454b/2e33665e9a09d29508691cd0466f2359#2hcPLobPAYQ/JU/z46zarQ==GCM)。

## 基准测试插入与限制吞吐 {#benchmarking-inserts-and-limiting-throughput}

有了真实数据，第一个挑战是控制摄取吞吐。不同用户在完全不同的量级上运行，所以我们的基准测试覆盖了很宽的吞吐与硬件配置范围，从每月 1 TiB 一直延伸到每月 20 PiB 的未压缩数据。

我们最初的想法是用 ClickHouse 客户端。它本身已经非常强大，而且能让我们除了一个 shell 脚本之外什么都不用写。

然而在试过多种客户端设置之后，我们找不到可靠的办法在网络层或磁盘层限制每秒的未压缩字节数。我下一个想法是在 TCP 层用自写代理来限速。ClickHouse 仍然负责 Native 数据快速的多线程解码/插入，我只需要写一个 TCP 限速器。这个方案确实有效，但我们仍然需要编排 ClickHouse 客户端，才能对发送出去的单个数据块获得更多控制（后面会讲）。

如果要达到顶端的吞吐目标、同时还要操作数据本身，我们就需要一个比折腾 ClickHouse 客户端 CLI 参数更定制化的方案。

由于我手上已经有 TCP 限速器的 Go 代码，而且我是 `ch-go` 与 `clickhouse-go` 的前首席维护者之一，我决定给自己的多线程读取器/写入器写一个原型。

这也让我们能从流里取到更精确的指标，比如压缩/未压缩字节数、行数、块数等——这些指标在给出最终容量建议时很有用。

作为 OpenTelemetry ClickHouse exporter 的维护者，我此前也已经用 `ch-go` 做过一些实验，为我们主要的日志/trace 循环搭过一个零分配的摄取管线，在并发与内存分配优化上比较有把握。

> 如果你不熟悉 `ch-go` 与 `clickhouse-go` 的区别：`ch-go` 是极度精简的底层客户端，为性能而优化；`clickhouse-go` 是高层客户端，凭它暴露的接口为开发者体验而优化。两者都很快，但 `ch-go` 给了我们所需的内存控制能力。

![](https://clickhouse.com/uploads/clickcannon_jun2026_image1_bde680ca68.png)

最终成形的管线是用标准 Go reader 接口搭出来的。磁盘侧的管线按这个顺序工作：文件、压缩字节计数器、带缓冲的 reader、ZSTD 解压器、未压缩字节计数器（同时充当速度限制器），最后是 `ch-go` 的块解码器。

> 注意这里必须解压。由于我们的吞吐上限是按未压缩字节算的，限速必须发生在解压之后。

{{< figure src="/images/posts/clickhouse/blog-0137-building-clickcannon-a-tool-for-benchmark-clickhouse/01-pipeline.svg" caption="ClickCannon 的单条读入管线：限速器夹在解压器之后，因为吞吐目标以未压缩字节计；解出的块进入池中供插入侧复用。" >}}

速度限制器本身是一个 reader，接收一个 bytes/s 目标值并用反馈回路贴住它。滑动窗口度量实际吞吐，一个轻量控制器把工作上限往目标值推动，令牌桶闸门在每次读取时执行该上限。

![](https://clickhouse.com/uploads/clickcannon_jun2026_image10_be05ecea22.png)

管线的基础就位之后，接下来是驱动 ClickCannon、并交付我们所需要吞吐的并发管线。

---

## 立即开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-871-get-started-today-sign-up&utm_blogctaid=871)

---

## 用并发达成性能 {#achieving-performance-with-concurrency}

并发既是这个项目里许多问题的解决方案，也是许多问题的成因。最终的 ClickCannon 配置文件能看出我们不得不加的一些旋钮，用来调优工具的并发度，包括 goroutine 数量、块退役、带缓冲 channel 的大小。

```yaml
user:
  enabled: true
  duration: 1h
  threads: 10
  ramp_duration: 30s
  clickhouse_dsn: tcp://localhost:9000
  connections_per_thread: 2
  database: otel
  table: otel_traces

  dataset_unix_start: 1758585600
  dataset_unix_end: 1758631499

  workflows:
    - type: queries
      name: "Example workload"
      random: false

      think_time:
        min: 1s
        max: 5s

      time_anchor: now

      default_time_range:
        type: uniform
        round: 1m
        min: 15m
        max: 4h

      default_settings:
        max_execution_time: "60"

      time_range_cadence: per_query

      vars:
        Example: "value"
        Env: "prod"

      preflight_cadence: once

      preflight_queries:
        - sql: |
            SELECT max(Timestamp) AS DatasetMaxTS
            FROM {database:Identifier}.{table:Identifier}
          binds: [DatasetMaxTS]
          settings:
            max_execution_time: "30"

      queries:
        - name: "Trace count"
          sql: |
            SELECT count()
            FROM {database:Identifier}.{table:Identifier}
            WHERE Timestamp >= {time_start:DateTime64(3)}
              AND Timestamp <= {time_end:DateTime64(3)}

          settings:
            max_execution_time: "30"

          perf:
            p50: 500ms
            p90: 3s
            p95: 2s
            p99: 5s
```

> 好奇的用户可以在[这里](https://github.com/ClickHouse/ClickCannon/blob/main/example.yaml)找到配置项的完整说明。

我应该先说明一下我们为什么需要并发：一个线程不够用。我们很快发现，单线程很容易被磁盘和 ZSTD 解压卡成瓶颈。在带 NVMe 存储的 EC2 实例上测试时，我们只看到不到 1 GB/s 的吞吐——远低于磁盘本身的吞吐能力。

最初这个问题只是靠多扔 goroutine 解决，每个 goroutine 处理自己的文件、负责自己的插入。从架构上看，这种简单的端到端管线很容易理解，但它把读取吞吐和插入吞吐耦合在了一起。解压慢，插入就停；插入慢，读取就停。我们需要能独立扩缩读取和插入，这迫使我们重新设计架构。

### 引入 worker {#introducing-workers}

为解决这个问题，ClickCannon 里有两类「worker」——disk worker 与 insert worker，两者使用同一套模式。它们各自还有一个调度器，从而可以独立扩缩、独立工作。比如我们可以配置一个 20 个 disk worker 加 20 个 insert worker 的池。

![](https://clickhouse.com/uploads/clickcannon_jun2026_image2_1b1059ed3b.png)

disk worker 会一直读到块池为空为止，insert worker 会一直插到插入队列为空为止。只要 disk worker 持续读块，insert worker 就能持续插入；只要 insert worker 持续插入并把块还回池里，disk worker 就有空间继续读。

借助 Go channel 的魔力，一切都能正确阻塞，让数据流持续运转。参数按每个基准测试配置来调，以确保每一类 worker 都有足够的 goroutine，匹配我们的吞吐目标。

disk 调度器确保针对给定文件集有足够的 worker，并下发每个 worker 的速度上限。insert 调度器确保始终有 N 个 worker 在跑。

> 注意 `ch-go` 只提供单线程连接，所以我们必须自己管理每个 insert worker 的重连。

把读取与插入解耦，让我们能灵活地独立扩缩每个阶段，但吞吐仍然取决于单个 worker 的效率。worker 必须被仔细设计，否则自己就会成为瓶颈。

#### 可复用的块队列 {#reusable-block-queue}

连接 disk worker 与 insert worker、并保证管线效率的关键抽象是块（block）。

与其在各阶段之间传递原始字节流，disk worker 把数据解码成可复用的 `ch-go` 块，再通过共享队列交给 insert worker。这样我们在读取与插入之间划出了干净的边界，同时把分配和内存拷贝降到最低。

![](https://clickhouse.com/uploads/clickcannon_jun2026_image9_e0795309f6.png)

`ch-go` 的每次 read 调用都需要一个块作为解码目标。可以按已知的列类型和对行数的合理预估，在内存里预分配一个块，以减少分配开销。块被放进池（底层就是一个 Go channel），从而可以复用。

每次 read 调用先从块池取一个块、解码，然后推进插入队列（另一个持有块指针的 channel）。

在插入侧，`ch-go` 允许我们在内存中复用完全相同的块结构，并把插入完的块还回池里。

> 注意，在 `ch-go` 里这么做是完全安全的，这也是它比 clickhouse-go 模块性能更好的原因之一。

这意味着我们可以从磁盘读一个块、按需操作它（比如把时间戳平移到当前时间），然后直接插入，完全不对列数据做新的分配。

虽然块在每次使用前后都会被干净地重置，但它们占用的内存是被有意保留并复用的。不过在长时间运行的基准测试里，我们观察到内存会逐渐上升：内部数组为了容纳超出预期的块而扩容，之后就一直保持在扩展后的大小供后续复用。由于一次基准测试运行可能持续数天甚至数周，这种缓慢累积最终成了问题。

为解决它，我们加了块退役逻辑。在可配置的使用次数之后，块被彻底释放，池会分配全新的替补。同样的原则也用在连接上，因为连接的内部缓冲区也会随时间增长。加上这些保护之后，我们在同一进程上跑了 30 天以上，观察到内存保持平坦。

## 真实的插入 {#realistic-inserts}

基准测试插入并不只是跑一条 insert 命令、然后从服务端读响应延迟。我们需要确保 part 按正确（可配置）的批大小写入磁盘，并且数据在长时间内保持目标吞吐到达。

更重要的是，数据的时间分布必须与吞吐匹配。可观测性数据本质上是基于时间的，如果事件时间戳之间的间隔不反映数据被插入的速率，最终得到的存储布局、[ClickHouse 合并行为](https://clickhouse.com/docs/merges)和查询模式就不再能代表真实系统。

![](https://clickhouse.com/uploads/clickcannon_jun2026_image3_fe19c595c5.png)

举例来说，如果我们尽可能快地回放数据，它未必会以数据最初被采集时的速率到达。

这就是我们需要速度限制器的原因，也是我们要平移时间戳的原因。我们可以拿那 2 TiB 数据，平移时间戳，让每一行都像是按配置吞吐到达的实时流那样被插入。这确保数据随时间的密度仍能代表目标负载，同时让 part 的创建与压缩行为保持得足够真实，从而让基准测试有意义（关于压缩，后面讲生成数据时还要回来提）。

## 模拟用户 {#simulating-users}

和第一次尝试插入基准测试很像，用户查询一开始也很简单，是硬编码的查询。我们想确保 OTel 表结构面对的是 ClickStack UI 在真实世界里会发出的那些查询。为此我们抓取了其中一些最常见的查询，排成顺序列表，让它们像真实的调查流程那样流转。

在反复调整查询顺序很多轮之后，我们清楚需要更先进的东西。虽然可选工具不少，但没有一个正好做到我们需要的程度。既然我们已经自己做了插入工具，把能力扩展到支撑查询负载需求也是很自然的。

沿用 disk/insert 角色的那套调度器/worker 模式，我们为用户又加了一套。

每个 goroutine 代表一个用户——扩缩用户就是加更多 goroutine。每条路由/用户会按随机或顺序的方式遍历列表并执行查询，同时带随机预热时间来模拟用户逐步上量，并避免[「惊群」（thundering herd）](https://en.wikipedia.org/wiki/Thundering_herd_problem)问题。

在每次查询之前（或在整段序列之前），我们还可以跑一组「pre-flight」查询。这些是由 ClickHouse 执行的参数化查询，可以串联起来取出上下文，供后续查询使用。

![](https://clickhouse.com/uploads/clickcannon_jun2026_image5_64662bb2d6.png)

举例来说，如果我们想按服务名过滤 trace，但又不想把服务名硬编码，一个 pre-flight 查询可以从同一时间范围的数据里随机挑出一个服务名，再把结果绑定到变量。之后任何依赖服务名的查询都可以引用这个参数，让值被注入进来。

这个机制，再加上时间范围采样选项、随机延迟配置和带种子的随机数生成，为我们跑真实的查询工作流打下了扎实基础。

最后，用户查询还会以当前时间戳向前回溯的方式生成，这意味着我们既能正确采样新写入磁盘的数据，也能采到已经合并的老 part。这为可观测性提供了有代表性的查询模式，复现了用户查询最新数据这一常见访问模式。

生成真实的查询负载是有用的，但没有好的度量，它们不过是昂贵的压力测试。我们想理解表结构、索引、设置和硬件配置的改动如何影响真实的用户体验。这意味着要从基准测试的每个阶段收集指标，并且从应用而不是数据库的视角来度量延迟。ClickHouse 提供了 query log，但由于我们关心的是用户感知到的端到端延迟，我们测量的是查询调用本身的起止时间。

那么这些指标都去哪儿了？

## 指标 {#metrics}

你猜到了，ClickHouse！

监控这样的基准测试有两侧。第一，我们需要理解 ClickCannon 自身的表现：worker 跟不跟得上、队列有没有堆积、吞吐是否稳定、查询延迟是否如预期。第二，我们需要把 ClickHouse 作为目标数据库来监控，因为基准测试的全部意义就是理解服务端在给定负载下的行为。

对 ClickCannon 管线，工具以 counter、gauge、sample 三种形式采集 45 个不同指标。一个 Go channel 缓冲这些指标，另有 worker 定期把它们刷到独立的 ClickHouse 数据库。

![](https://clickhouse.com/uploads/clickcannon_jun2026_image4_93ea0c4642.png)

![](https://clickhouse.com/uploads/clickcannon_jun2026_image8_cfa679b6fd.png)

我们用 Grafana 面板实时监控运行，然后用 ClickHouse MCP 配合 Claude 来分析和对比结果。我们最好的一些洞察就来自 MCP server 对原始指标数据的分析。

![](https://clickhouse.com/uploads/clickcannon_jun2026_image7_eadc940ee1.png)
*为评估表结构变更和查询负载，我们用 Claude 配合 ClickHouse MCP server 对比多次基准运行，找出性能差异。*

ClickHouse 服务的指标则在另一个 Grafana 面板上观察。ClickHouse 本身已经暴露了大量内部指标，还有一个[内置面板](https://clickhouse.com/docs/operations/monitoring#built-in-advanced-observability-dashboard)，让人很容易理解基准测试期间服务端的行为。与其重复实现这些能力，我们直接依赖那些现成指标，只是把开箱即用的面板复刻到 Grafana，让 ClickCannon 专注于负载生成与度量。程序有意不自行抓取服务端指标，从而确保「监控」这个动作不会影响到被基准测试的系统性能。

## 生成数据 {#generated-data}

发布一个工具，然后要求别人为了跑它先去搞 2 TiB 数据，这挺不方便的。因此我们还加了用代码定义 profile 来生成数据的能力。service name 和属性 map 键的唯一值会按权重采样，生成看起来像真实应用的日志和 trace。它给不出回放真实数据那样的真实负载和漂亮的 span，但可以用来模拟边界场景负载，而且往往够用。

> ClickHouse 的压缩非常好，并且受益于重复的数据序列。如果不仔细考虑数据分布，就反复回放或循环一个小样本数据集，很容易导致误导性的基准结果。某些情况下，合成数据反而是更好的选择，因为它让基数、值分布和事件模式可以被显式控制。

我们自己就利用了这些生成能力来复现某些没有样本数据的用户负载。比如，我们可以控制一条 trace 瀑布图的 span 数和键的数量，这有助于测试「大海捞针」式查询（尤其是针对 map 键）以及大 trace（数千个 span）的索引性能。它也有助于缩小合成基准与真实观测之间的差距。生成的数据可以被有意做得更难预测，让我们能复现一些可观测性环境里常见的混乱负载、变化的基数和并不均匀的访问模式。

## 一个通用的 ClickHouse 基准测试工具 {#a-generic-benchmarking-tool-for-clickhouse}

等我们做完可观测性负载的基准测试时，我们意识到自己造出了通用得多的东西。

那些让我们能按受控吞吐回放遥测数据、模拟并发用户、执行真实查询负载、并收集详细性能指标的构件，几乎可以套用到任何 ClickHouse 负载上。无论基准测试的是实时分析、可观测性还是数据仓库，核心需求都相似。

与其把工具留在内部，我们决定把 ClickCannon 作为面向 ClickHouse 的通用基准测试工具开源。

## 结论 {#conclusion}

当然，还有一些其他基准测试工具早已解决的缺口，但 ClickCannon 非常适合我们的需求和我们所在意的那类负载。它给了我们灵活性：既能对真实可观测性负载建模、定制管线的每个阶段，也能试验那些用常规工具很难实现的点子，同时还达成吞吐目标。在解决了那些古怪的内存 bug、并学会如何平衡各项测试参数之后，我们能用单台机器推出惊人的吞吐量。如果你想自己试试，ClickCannon 在 [https://github.com/ClickHouse/ClickCannon](https://github.com/ClickHouse/ClickCannon)。

这个系列的下篇文章里，我们会看如何用 ClickCannon 对默认 ClickStack 表结构做基准测试并改进。我们会探讨度量改动的方法论、如何持续打磨开箱即用的配置，以及一路上取得的性能收益。最重要的是，我们会展示这些基准测试如何让我们为 ClickStack 建立实用的容量建议——让用户指定摄取速率和保留期，就能得到运行其负载所需资源的现实估算。

> 💡 **译注**：这套工具真正的价值不在「压测」本身，而在「可控性」——把吞吐、并发、用户行为、数据时间分布拆成四个独立旋钮，才能回答「换一个 schema 会快多少」这种单变量问题。如果只做流量回放而不平移时间戳，插入会挤在几秒钟内完成，生成大量小 part 并触发频繁合并，测出来的写入性能与真实系统完全不是一回事；同样，查询若不带时间回溯，就永远命中不了刚写进来、还没合并的热数据。这也是为什么作者反复强调限速要放在解压之后、块要能退役——前者的目的是让「未压缩字节」这个口径真实可信，后者是为了让跑几周的测试不因内存缓慢增长而失真。

---

## 立即开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-872-get-started-today-sign-up&utm_blogctaid=872)

---

## 总结

- **自写读写器的触发点很具体**：改客户端参数无法在网络或磁盘层限制「未压缩字节/秒」，这是从 CLI 转向 `ch-go` 多线程原型的直接原因。
- **限速必须在解压之后**：口径决定位置，按未压缩字节计量就得在解压器下游插限速器，否则数字不可信。
- **读插解耦是架构上的必须**：端到端单管线会把解压慢与插入慢互相拖累，拆成 disk worker / insert worker 两套调度器才能独立扩缩。
- **块池要能退役**：复用块省分配，但内部数组只涨不缩，长期跑会漏内存；按使用次数彻底释放并换新，才有 30 天内存平坦的结果。
- **时间戳平移不能省**：只回放不平移会破坏数据的时间密度，从而让存储布局、合并行为与查询模式全部失真。
- **监控者不能干扰被测者**：ClickCannon 刻意不自己抓取服务端指标，避免监控开销污染基准结果——做容量测试时这条纪律值得照抄。
