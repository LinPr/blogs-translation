# 25 个 Graphite、Grafana 与 statsd 的坑

> 原文标题：25 Graphite, Grafana and Statsd gotchas
> 原文链接：https://grafana.com/blog/25-graphite-grafana-and-statsd-gotchas/
> 发布日期：2016-03-03

---

## 核心要点

- Graphite 的 `sumSeries()` 把 null 当 0 参与求和：`100 + 150 + null + null = 250`，只有当某个时间点上所有序列都是 null 时才返回 null；拿它做「存储总容量」来驱动调度决策，生产上会做出荒谬判断。
- 指标要经过四层互相不知情的聚合：storage rollup、runtime consolidation、Grafana 的 min/max/avg、statsd 聚合；rollup 里配 `max` 而 runtime 默认走 `average`，是「图看着对、结论全错」的头号来源。
- `derivative()` 不是导数、`integral()` 也不是积分，两者都只做值的差/和；要真正的每秒速率必须用 `perSecond()`。
- statsd 丢包的大头常常不是网络，而是 flush 期间（约 50ms 到数秒）进程读不动 socket，内核 UDP 接收缓冲区溢出；调大 `net.core.rmem_max`，用 `netstat -s --udp` 看丢包计数。
- statsd 的 flush 相位取决于进程启动时刻：`10:02:00` 启动落在 `:10/:20`，`10:02:09` 启动落在 `:19/:29`；再叠上 Graphite「时间戳向下取整」，指标会被挪进过去最多 9 秒。
- 让 statsd 开启 `deleteIdleStats`、永不用 gauge 的 incr/decr，并在启动时把每个指标先发一次 0，才分得清「没流量」和「服务已死」。

## 导读

这篇是一位长期在生产里跑 Graphite + Grafana + statsd 的人写下的「坑清单」：三个工具本身都很好用，但它们的默认语义彼此错位，于是同一份数据在看板上可以被读出完全不同的结论。作者按「数据从客户端发出、经 statsd、进 carbon/whisper、被 rollup、被渲染、被 Grafana 统计」这条链路，把 25 个陷阱逐个拆开，重点在 null 的处理、聚合函数的选择、时间戳的归属和 UDP 的可靠性。读完你会拿到一张可以照着排查的清单：哪一层在悄悄改数值、哪个函数名在骗人、以及为什么「网络没打满」并不能保证 statsd 的图是准的。

---

很多年来我每天都在用 Graphite、Grafana 和 statsd，也一直在参与社区。这三样都是极好的工具，解决的是非常真实的问题——这也是我持续使用并推荐它们的原因。但在同事之间、IRC 上的陌生人之间，以及自己的经验里，我见过大量往往相当隐蔽的问题、坑和心得，今天想拿出来分享。

希望这些对使用者有用，同时也让我们这些做开源监控的开发者能把这些毛刺一点点磨平。在 raintank 我们也正在处理其中的一批，但前面的路还很长。

正式开始之前：当你想搞清楚指标到底出了什么问题时（不管是写进这些工具，还是从里面读出来），别害怕直接钻进网络抓包或 whisper 文件。它们对理解现状往往价值巨大。

网络抓包我几乎总是用这两条命令：

```
ngrep -d any -W byline port 2003   # carbon traffic
ngrep -d any -W byline port 8125   # statsd traffic
```

让 Graphite 直接吐 JSON（在请求后追加 `&format=json`）也非常有帮助。包括 [Grafana](/?pg=25-graphite-grafana-and-statsd-gotchas&plcmt=in-text) 在内的很多看板本来就是这么做的，所以你可以直接用浏览器的网络面板分析请求。至于 whisper 文件，Graphite 自带一批有用的工具，比如 whisper-info、whisper-dump、whisper-fetch 等。

*我们开始吧：*

1. 我的天！我们的流量是不是刚刚全掉了？
2. 数学函数里的 null 处理。
3. runtime consolidation 期间的 null 处理。
4. 对写入的数据不做 consolidation 也不做聚合。
5. 存储聚合的选项很有限。
6. runtime consolidation 与 storage aggregation 是脱钩的。
7. Grafana 的 consolidation 与 storage aggregation、runtime consolidation 都脱钩。
8. 聚合百分位数。
9. Graphite 里的求导与积分。
10. Graphite 的量化（quantization）。
11. statsd 的 flush 相位取决于它是什么时候启动的。
12. 时间归属错误的指标。
13. 时间戳与它所描述的时间区间之间的关系。
14. statsd 的 timing 类型不只是用来记耗时。
15. 指标键的选择取决于你怎么部署 statsd。
16. statsd 是「fire and forget」「non-blocking」，而且 UDP 发送「没有开销」。
17. statsd 采样。
18. 只要网络没打满，statsd 的图就应该是准的。
19. 对 gauge 做自增/自减。
20. 你没见过的指标画不出来。
21. 别被数据骗了：null 与 deleteIdleStats 选项。
22. keepLastValue 几乎总是有效。
23. statsd 的 counter 不是传统意义上的 counter。
24. 我能把什么当作输入发进去？
25. 指标键里的主机名与 IP 地址。

### 1) 我的天！我们的流量是不是刚刚全掉了？

这大概是出现频率最高的坑，我自己也会周期性地踩到。Graphite 会沿着当前时间返回数据，具体到什么时刻由你的 schema 决定。

> **例子**：如果你的数据以 10 秒为分辨率存储，那么在 10:02:35 时，它会一直显示到 10:02:30 的数据。等时钟走到 10:02:40，它也会把 10:02:40 这个点包含进响应里。

> 而你的服务把那个时间戳的数据发过来、并被 Graphite 处理完，通常是要花一点时间的，所以 Graphite 往往会对这个时间戳返回 null。这会不会看起来像掉坑，取决于你怎么画图（比如 grafana 里的 "null as null/zero" 选项），或者你有没有用 `sumSeries` 之类的函数（见下文）——两者都可能让图上出现一个骤降，引发恐慌。

你可以用 Grafana 的 "null as null"、Graphite 的 `transformNull()` 或 `keepLastValue()`，或者干脆只画到几秒前而不是「现在」，来绕开这个问题。其他相关问题见下文。

### 2) 数学函数里的 null 处理

Graphite 的函数并不严格遵循逻辑规则（这是有意为之的）。当你请求 `sumSeries(diskspace.server_*.bytes_free)` 这样的表达式时，Graphite 会返回所有服务器 `bytes_free` 在每个时间点上的和。如果某个时间戳上所有服务器都是 null，那这个时间点的结果也是 null；但如果只有一部分——不是全部——项是 null，它们会被当作 0 计入。

> **例子**：某个时间点的求和，100 + 150 + null + null = 250。

> 所以当部分序列偶尔出现 null 时，求和后的序列看上去就像是掉了下去。每个时间点的最后一个点特别容易出现这种情况，因为你的服务器并不是在同一毫秒提交指标。

现在假设你在一家大型视频分享网站工作，全球跑着很多上传与转码集群。再假设你做了一个很酷的流量路由系统：根据网络速度、转码队列等待时间、存储集群容量（对所有服务器求和）、基础设施成本等，把用户上传的视频分派到最合适的集群。把这件事建在 Graphite 之上非常合理，测试阶段一切正常，但上了生产，算法做出的决策看起来毫无道理，因为存储容量似乎到处乱跳。这么说吧：某位比利时工程师就是这样把 Graphite 里 `sumSeries` 一类函数的实现摸得一清二楚的。教训学到了。没有视频受到伤害。

Graphite 当然可以改成严格遵循逻辑规则：等式里一出现 null，输出就是 null。但一个大求和里出现少量 null 通常不是什么大问题，把 null 当 0 得到的「有结果」往往比「没结果」更有用；求平均尤其如此，因为这些点通常可以安全排除、不影响输出。Graphite 在 `storage-aggregation.conf` 里有个 `xFilesFactor` 选项，让你配置非 null 值的最小比例：存储聚合（rollup）时用它判断「输入是否足够已知」，不够就让输出为 null。

如果这些按需的数学请求也能接受一个 xFilesFactor 参数来做同样的事，那就好了。但眼下，知道有这回事就行：如果你只看最近的数据，不用最后一个点通常就够了；或者把 agent 的时序卡紧一点，只向 Graphite 请求到 `now=-5s` 左右为止。

> **插叙（INTERMEZZO）**：这里需要先把 consolidation 的几种形态讲清楚，后面几条都要依赖这个概念。
>
> - **storage consolidation，又叫 aggregation，又叫 rollups**：对数据做聚合，以优化历史归档的存储成本，并让大时间跨度的查询返回得更快。由 `storage-aggregation.conf` 驱动。
> - **runtime consolidation**：当你想渲染一张图，但数据点比图上的像素还多，或者超过了 `maxDataPoints` 设置时，Graphite 会在 HTTP 响应里先把数据缩减。默认取平均，可以用 `consolidateBy()` 覆盖。
> - **Grafana consolidation**：Grafana 可以在你的时序系统返回的数据之上，计算出 min/max/avg 这类统计值来可视化。
> - **statsd consolidation**：statsd 也常被用来把通常频率极高、间隔不规则的输入数据，在进入 Graphite 之前先聚合成对齐好时间窗的数据。
> - 与上面所有机制不同——它们都作用在单条序列上——[sumSeries()](http://graphite.readthedocs.org/en/1.0/functions.html#graphite.render.functions.sumSeries)、[saverageSeries()](http://graphite.readthedocs.org/en/1.0/functions.html#graphite.render.functions.averageSeries)、[groupByNode()](http://graphite.readthedocs.org/en/1.0/functions.html#graphite.render.functions.groupByNode) 这些 Graphite 函数是**跨序列**的：把多条序列在同一个时间点上的值聚合起来，合并成一条或更少的序列。
> - 此外还有 [carbon-aggregator](http://graphite.readthedocs.org/en/latest/carbon-daemons.html#carbon-aggregator-py) 和 [carbon-relay-ng](https://github.com/grafana/carbon-relay-ng)，它们作用在你的指标流上，既能按序列聚合，也能跨序列聚合，还能两者组合。

> 💡 **译注**：这四层聚合是这篇文章的骨架——它们各自独立运行，彼此完全不知道对方选了哪个聚合函数。`storage-aggregation.conf` 只影响落盘时的 rollup；`consolidateBy()` 只影响这一次渲染；Grafana 的 min/max/avg 只是对「已经被改过两道的数据」再算一遍。所以同一条原始数据，在「1 分钟视图」和「1 天视图」里可能经历了完全不同的函数，数值不可比。理解这一点，后面第 6、7、8 条就都是它的推论。

{{< figure src="/images/posts/grafana/021-25-graphite-grafana-and-statsd-gotchas/01-pipeline.svg" caption="指标从客户端到看板要穿过 statsd → carbon/whisper → render → Grafana 四段，每段都按自己的规则改一次数值，问题也就分散落在这条链路上。" >}}

### 3) runtime consolidation 期间的 null 处理

与上一条类似：Graphite 做 runtime consolidation 时会直接忽略 null 值。设想一条度量吞吐的序列，点是 10、12、11、null、null、10、11、12、10。假设它需要每 3 个点用 sum 聚合一次，那会得到 33、10、33。从图上看，这就像吞吐掉下去了，尽管实际大概并没有。

对 avg 这类函数来说，若干个有效值中缺一个通常不要紧，但 null 越多、出问题的概率越大，求和尤其如此。对 runtime consolidation，Graphite 需要一个类似 rollup 里 `xFilesFactor` 的设置。

### 4) 对写入的数据不做 consolidation 也不做聚合

如果你对同一个时间区间向 Graphite 提交了多个值，最后一个会覆盖之前的所有值——这种场景下既没有 consolidation 也没有聚合。

永远不要对同一个区间发送多个值。不过 `carbon-aggregator` 或 `carbon-relay-ng` 可能帮上忙（见上文）。

### 5) 存储聚合的选项很有限

在 `storage-aggregation.conf` 里，你配置历史 rollup 用哪个函数。只能选一个，这一点很有局限：你常常既想保留最大值又想保留平均值（对吞吐尤其有用）。[RRDtool](http://oss.oetiker.ch/rrdtool/) 里是有这个能力的。

另一个问题是，这些函数经常被配错。务必想清楚你将来会发送的所有指标（比如通过 statsd 发过来的 min 和 max 值），并为它们配好正确的设置。

[商业系统往往更灵活](http://blog.librato.com/posts/time-series-data)，我相信这个能力也会回到 Graphite 栈里。（后面再细说。）

### 6) runtime consolidation 与 storage aggregation 是脱钩的

`storage-aggregation.conf` 里选定的函数**只用于 rollup**。

如果 Graphite 执行了任何 runtime consolidation，除非你用 `consolidateBy` 另行指定，否则它**永远用 average**。这意味着很容易掉进这样的坑：数据在 whisper 里是按 `max` 或 `count` rollup 的，但在做可视化时不小心用了 average，于是得到错误的信息和毫无意义的图。当心！

如果配置好的 rollup 函数也能在这里生效（还有上文的 `xFilesFactor`）就好了。眼下，自己小心吧 :)

### 7) Grafana 的 consolidation 与 storage aggregation、runtime consolidation 都脱钩

如前所述，Grafana 可以从收到的数据里给出 min/max/avg/... 之类的值。目前它只是对着收到的数据算，而这份数据可能已经被（两道：storage 一道、runtime 一道）不同的函数改过了，所以这些结果未必总有代表性。（[更多信息](https://play.grafana.org/dashboard/db/ultimate-graphite-query-guide)）我们会让这个机制更强、更准。

### 8) 聚合百分位数

这是很多人最介意的一点，也已经被人写过很多次：如果你有百分位数（比如 statsd 采到的、每台服务器 95 分位响应时间），理论上**没有**正确的方法把它们聚合起来。

这个问题在存储层做 rollup 时会出现，做 runtime consolidation 时会出现，把多台服务器的数据（多条序列）合在一起时也会出现。背后的数学是真实存在的，但我不打算展开，因为在实践中它似乎并不太要紧。如果你的目的是发现异常或对离群值告警，把数据平均一下或者取见过的最大值，通常已经够用。当每次延迟测量所代表的请求量处于同一数量级时，尤其如此：比如你在平均各服务器的延迟百分位数，而各服务器负载相近；或者你在平均同一台服务器多个时间点的值，而每个时间点的负载相近。你随时可以为负载不均衡的服务器或吞吐下降单独设一条告警规则。就像我们在后面几条里会看到的：与其纠结数学，不如做一个合理的近似，这往往才是完成「把基础设施或软件运维好」这件事的更好方式。

### 9) Graphite 里的求导与积分

Graphite 关于 [derivative()](http://graphite.readthedocs.org/en/0.9.15/functions.html#graphite.render.functions.derivative) 的文档其实已经暗示了这一点（"This function does not normalize for periods of time, as a true derivative would."），但这里要说得更清楚：

- Graphite 的 [derivative](http://graphite.readthedocs.org/en/0.9.15/functions.html#graphite.render.functions.derivative) 不是导数。真正的[导数](https://en.wikipedia.org/wiki/Derivative)是「值的变化量除以时间的变化量」，而 Graphite 的 derivative 只返回值的差。`nonNegativeDerivative()` 同理。如果你要真正的导数，请用名字有点别扭的 [perSecond()](http://graphite.readthedocs.org/en/0.9.15/functions.html#graphite.render.functions.perSecond) 函数。
- Graphite 的 integral 也不是积分。[积分](https://en.wikipedia.org/wiki/Integral)是把「值 × 时间跨度」累加起来，而 [Graphite 的 integral](http://graphite.readthedocs.org/en/0.9.15/functions.html#graphite.render.functions.integral) 只是把值的差累加。据我所知没有正确做真正积分的方法，好在这是个不常用的操作。另外注意，Graphite 的 integral 会直接跳过 null，所以某个时间点的值可能因为前面有 null 而偏低。

也许将来的某个稳定版 Graphite 会把这块重做。眼下，知道有这回事就好。

### 10) Graphite 的量化（quantization）

在讲 consolidation 的那段我们已经看到：一个区间内有多个点时，最后写入的赢。但你还应该知道，**任何提交上来的数据点，时间戳都会被向下取整**。

> **例子**：你每 10 秒记录一个点，但提交了一个时间戳为 10:02:59 的点，在 Graphite 里它会被存到 10:02:50。更精确地说：如果你在 10:02:52、10:02:55、10:02:59 各提交一个点，而分辨率是 10s，Graphite 会取 10:02:59 那个点的值，但把它存到 10:02:50。所以务必以一致的间隔、并且对齐到 Graphite 的 retention 区间来提交点（比如每 10s 一次，就只在能被 10 整除的时间戳上提交）。

### 11) statsd 的 flush 相位取决于它是什么时候启动的

statsd 允许你配置 `flushInterval`，也就是它多久计算一次输出统计值并提交给后端。然而，具体的时间点相当随意，取决于 statsd 是什么时候启动的。

> **例子**：如果你在 10:02:00 启动 statsd、`flushInterval` 设为 10，那它会发出时间戳为 10:02:10、10:02:20……的值（这是你想要的）；但如果你恰好在 10:02:09 启动，它提交的时间戳就会是 10:02:19、10:02:29……所以通常来说，statsd 发出的值会被 Graphite 的量化影响、被往过去挪。后一个例子里是挪了 9 秒。这会让排障变难，尤其是在把 statsd 指标和别的服务的指标对比时。

*注：[vimeo/statsdaemon](https://github.com/vimeo/statsdaemon)（可能还有其他服务端）总是按量化后的间隔提交值，因此只要间隔设置正确，就能保证精确映射到 Graphite 的时间戳。*

### 12) 时间归属错误的指标

你不会告诉 statsd 事情真正发生在哪个时间戳上。statsd 在 flush 数据时套用自己的时间戳。所以这容易受各种（主要是网络的）延迟影响。结果就是：某个时间区间内产生的指标，可能直到下一个区间都开始了才到达 statsd。更糟的还在后面。假设你在测量某台数据库服务器上执行一次查询要多久。通常它耗时 100ms，但现在假设很多查询要 60s，而你的 `flushInterval` 是 10s。注意，指标只有在整个查询完成后才会被发送。于是在查询变慢的那整整一分钟里，没有任何指标（或者只有一些看起来还不错的指标，因为它们来自那些恰好及时执行完的查询组），而整整一分钟之后你才收到反映「一分钟前发起的查询」的统计。耗时值越大，归属误差越大，它代表的就越靠过去，问题也就越久不被发现、越看不见。

还要记住，其他东西也可能延迟你的指标上报，比如垃圾回收周期，或者 CPU 饱和时被暂停的 goroutine。同时也要当心查询整体被中断的情况：那会导致指标永远发不出去，这些故障就彻底隐形了！请确保你从客户端视角好好监控了服务的吞吐和健康状况（超时、错误等），才能得到更准确的图景。

*注意，很多 instrumentation 库也有类似问题。*

### 13) 时间戳与它所描述的时间区间之间的关系

当我看到图上一个代表延迟尖峰、吞吐骤降或任何有趣现象的点时，我总会想：它描述的是它**之前**那段时间，还是**之后**那段时间？

> **例子**：点间隔为 1 分钟，10:17:00 有一个尖峰，那这个尖峰发生在 10:16 到 10:17 之间，还是 10:17 到 10:18 之间？

我不知道这个现象是不是已经有术语了，但我打算把前者叫 ***premarking***（用落在观测区间之前的时间戳来描述数据），把后者叫 ***postmarking***（用落在末尾的时间戳来描述数据）。如前所述，statsd 是 postmarking，很多工具似乎也这么做；但另一些工具——包括 Graphite——是 premarking。

我们在前面看到，Graphite 收到落在区间中间的数据点时，会把它调整成区间**起点**的时间戳。更进一步，在聚合时（比如把 10 个 1 分钟的点聚成 1 个 10 分钟的点），这 10 分钟被合并后，会赋予「这 10 个区间之前」的那个时间戳（也就是第一个点的时间戳）。

所以本质上，Graphite 喜欢在指标真正发生**之前**就把它显示出来，聚合之后尤其明显；而其他工具宁愿用「事件之后」而不是「事件之前」的时间戳。作为监控社区，我们大概应该统一做法。我个人更倾向 postmarking：测量结果迟到是很直观的，预测未来就不是了。

> 💡 **译注**：为什么这件事要紧？因为 premarking 会让「聚合后的点」在时间轴上整体左移一个区间宽度——1 分钟粒度聚合到 10 分钟粒度后，那个点落在 10 分钟窗口的**开头**，但它实际覆盖的是这 10 分钟里的全部数据。于是看图的人会拿「10:00 这个点」去和机器日志里 10:00 之后发生的事件对齐，永远对不上。跨系统做事故复盘时，这类几秒到几分钟的错位足以让人得出错误结论。

{{< figure src="/images/posts/grafana/021-25-graphite-grafana-and-statsd-gotchas/02-timestamp.svg" caption="同一个观测窗口，premarking 把标签打在窗口起点、postmarking 打在终点；Graphite 还叠加了「时间戳向下取整到区间起点」，两层错位会累积成十几秒的偏差。" >}}

### 14) statsd 的 timing 类型不只是用来记耗时

这个命名有点让人困惑，但任何你想算摘要统计（min、max、mean、百分位数等）的东西（比如消息或数据包的大小）都可以按 timing 指标提交，你会正常拿到摘要统计。它之所以叫 "timing"，只是因为那是最初（也仍然最常见）的用途。注意：如果你想给一个以固定间隔发生的操作计时，其实也可以用 statsd 的 gauge 来做（或者直接写进 Graphite）。

### 15) 指标键的选择取决于你怎么部署 statsd

按机器或按集群部署一个 statsd 服务端是很常见的做法，这也方便你保证足够的处理能力。但如果多个 statsd 服务端收到同一个指标，它们会各自独立计算并发出同名的输出指标，彼此覆盖。所以如果你每台主机跑一个 statsd，就应该把你发送进 statsd 的指标里带上主机名，或者把它放进 statsd 服务端的 `prefixStats`（或类似选项），让 statsd 自己把指标区分开。

*注：statsd 还有一些别的选项可以给指标加区分度，但全局 prefix 是最简单也最常用的那个。*

### 16) statsd 是「fire and forget」「non-blocking」，而且 UDP 发送「没有开销」

这大概是源自[最初的 statsd 公告](https://codeascraft.com/2011/02/15/measure-anything-measure-everything/)里的这段话：

> [UDP is] fast — you don’t want to slow your application down in order to track its performance — but also sending a UDP packet is fire-and-forget.

UDP 发送**确实**有开销，而且能拖慢你的应用。我认为更准确的说法是：要么你运气好，要么你花了大量精力抠细节，这个开销才不显著。具体来说，它取决于以下因素：

- **你的网络栈**。UDP 发送并不是异步的——这是个常见的误解（也就是说，它们不是 "non-blocking"）。从用户态发起的 UDP 写调用会阻塞，直到内核把数据走完网络栈、防火墙规则、网络驱动，最终发到网络上。我曾在这上面吃过苦头：有一次在笔记本上测试的应用比预期慢得多，原因就是我那块消费级 WiFi 网卡卡住了 statsd 调用，把我的程序拖住了。用[这个简单的 go 程序](http://play.golang.org/p/1YOZ1oxB-d)我发现，向 localhost 发 UDP 能做到 115k/s（内核可以绕过部分网络栈），但向远程主机只有 2k/s（要穿过所有层，包括你的网卡）。
- **同时运行的其他代码及其性能**。如果你的 PHP 代码库里，statsd 调用混在生成复杂页面的慢速/数据密集型代码之间，那差别不大——这是 statsd instrumentation 常见的、也是最初的场景。但我对 Vimeo 和 raintank 的高性能 Golang 应用做过 CPU profiling，用了 statsd 的那些应用，往往大部分时间都花在 statsd 调用引发的 UDP 写上。它们通常用的是简单的 statsd 客户端，每次 statsd 调用对应一次 UDP 写。有些 statsd 客户端会把消息缓冲起来、批量发送，从而减少 UDP 写，效率高得多（见下文）。你也可以用采样来降低量，但那会带来一些问题，见下面的坑。
- **客户端代码本身的性能也可能差异巨大**。除了它如何把指标更新映射成 UDP 写（见上），调用本身也会带开销。[这些 benchmark](https://github.com/Dieterbe/statsdbench) 覆盖了我所知道的所有 Go statsd 客户端，可以看到开销在 15 微秒到 0.4 微秒之间不等。看到这个之后，[Alex Cesaro 的 statsd 客户端](https://github.com/alexcesaro/statsd)立刻成了我最喜欢的 Go statsd 库：它有零分配的逻辑和各种性能优化，比如非常必要的客户端缓冲。另一个有意思的是 [quipo 的](https://github.com/quipo/statsd)，它把一部分计算下放到客户端，减少服务端的流量和负载。
- **最后要注意：发往没有在监听的目的地，可能让你的应用变慢。** 因为收到某个已关闭 socket 的 UDP 流量的目的主机会向发送方回 ICMP 拒绝报文，发送方就得处理它。我没亲眼见过，但 #go-nuts 频道上帮我的那几位显然很懂。有时人们「关闭」statsd 发送的做法，就是指向一个随机的不监听的主机或端口（我也干过），这显然不是个好主意！

*要点：如果你在高性能场景里用 statsd，就用优化过的客户端库；或者用 go-metrics 这类库，但要做好在所有服务器上付一笔处理开销的准备。并且记住：慢网卡和发往不监听的目的地都会拖慢你的应用。*

### 17) statsd 采样

采样功能是最初的 statsd 就有的，所以几乎每个客户端和服务端替代品里都能看到。想法听起来很简单：如果某次 statsd 调用造成了太多 statsd 网络流量或压垮了服务端，那就对消息降采样。但这儿有好几个坑。用典型 statsd 客户端的一次常见调用长这样：

```
statsd.Increment("requests.$backend.$http_response")
```

这段代码里只有一条语句，它给一个 counter 自增，用来跟踪不同 backend 的 HTTP 响应码。它对 `backend` 和 `http_response` 的不同取值都有效，分别跟踪各自的计数。可是假设 `backend` 为 "default"、`http_response` 为 200 的那一项造成了太多 statsd 流量，很容易就顺手降采样，把行改成：

```
statsd.Increment("requests.$backend.$http_response", 0.1)
```

但这儿有三个问题：

1. 你怎么选一个好的采样比例？通常靠直觉，运气好一点的话靠几句快速心算，得出一个看起来合理的数字，完全不考虑它对统计显著性的影响——于是你可能在损伤数据质量。
2. 你主要想针对的是流量最高的那个指标（类似 "requests.default.200"），可你的采样设置影响了 `backend` 和 `http_response` 所有取值的指标。那些出现频率较低的组合（很少用的 backend，或不常见的响应码）会被过度采样，导致对这些情况的认识不准确。最坏情况下，你在很长一段时间里一点数据都看不到，尽管每个区间其实都有点。你可以写点代码，按变量的取值走不同的调用、用不同的采样率，但那会变得很笨拙。
3. 指标调用的量本身会不断演化。持续手工调整采样率根本不现实；而且鉴于上面两点，它本来也不是个好方案。

我在 https://github.com/vimeo/statsdaemon 里想实现的一个想法是反馈机制：服务端维护每个 key 收到消息的计数，基于性能指标和标准差测量，周期性地为每一个 key 更新「推荐采样率」，再反馈给客户端（比如编译进一个 PHP 配置文件，或通过 TCP 连接下发）。最终我觉得这太复杂了，改为在每台机器上都部署一个 statsdaemon 服务端，这样就能尽可能温和地采样。

*要点：采样可以用来降低负载，但要知道其中的取舍。*

### 18) 只要网络没打满，statsd 的图就应该是准的

我们都知道 statsd 出来的图不保证准确，因为它用 UDP，容易丢数据、图也就不准。我们接受这个取舍，因为便利性值这个准确性损失。然而，人们普遍认为图不准的唯一或主要原因是网络上的 UDP 丢包。以我的经验，我见过的丢消息更多是因为 **statsd 服务端的 UDP 缓冲区溢出**。

一个典型的 statsd 服务端一直在接收洪水般的指标。对网络 socket，Linux 内核维护一个缓冲区，存放新收到的网络包，监听的应用（statsd）再从缓冲区里把它们读走。但如果因为任何原因应用读得不够快、缓冲区被填满，内核就只能丢弃进来的流量。最常见的情况是 statsd 的 flush：它要算出所有摘要统计并在每个 `flushInterval` 提交一次。这个操作通常要 50ms 到几秒，主要取决于收到了多少 timing 指标，因为那是最耗计算的部分。flush 期间 statsd 的 CPU 通常打满，但你在 CPU 图上看不到，因为你的 CPU 测量是按区间取平均的，而那个区间一般不会正好与 statsd flush 引起的尖峰重合。在这段时间里，它暂时读不了 UDP 缓冲区，而缓冲区很快就会塞满新包——此时 Linux 内核被迫丢弃这个 UDP socket 的入站网络包。以我的经验，这非常常见，而且往往无人察觉，因为只有一部分指标丢了，图也不会明显出错。不用说，除了 statsd flush 之外，缓冲区填满导致流量丢失的场景还有很多。

这里有两件事可以做：

1. 幸运的是，我们可以用 `net.core.rmem_max` 和 `net.core.rmem_default` 这两个 sysctl 调整入站 UDP 缓冲区的大小。我建议设为[最大值](http://stackoverflow.com/questions/2090850/specifying-udp-receive-buffer-size-at-runtime-in-linux)。
2. 内核每丢弃一个 UDP 包就会自增一个计数器。你可以在命令行用 `netstat -s --udp` 看到 UDP 丢包。

*另外注意，你需要的缓冲区越大，「收到指标」到「把指标算进输出数据」之间的延迟就越大，可能把数据往未来偏。*

> **插叙（INTERMEZZO）**：外面有很多功能各异的优秀 statsd 服务端。大多数都提供了更好的性能（上游 statsd 是单线程 JavaScript），有些还带来额外的好玩特性。我喜欢的包括 [statsite](https://github.com/armon/statsite)、[brubeck](http://githubengineering.com/brubeck/)，当然还有 [vimeo 的 statsdaemon 版本](https://github.com/vimeo/statsdaemon)。

> 💡 **译注**：这里的关键在于「非阻塞」是个误解。`sendto()` 对 UDP 来说通常不会阻塞在接收方，但会阻塞在**本机**的三件事上：socket 发送缓冲区满、ARP/路由解析、以及网卡队列。丢包同理：网络上那一跳通常不是瓶颈，真正的瓶颈是接收端统计进程在 flush 时暂停读取，内核缓冲区被填满后只能丢弃。所以调大 `rmem_max` 是缓解手段，但它只是把「丢包」换成「延迟」——缓冲区越深，指标从进来到被算进输出的滞留时间越长。

### 19) 对 gauge 做自增/自减

statsd 支持一种[对 gauge 自增和自减](https://github.com/etsy/statsd/blob/master/docs/metric_types.md#gauges)的语法。但如我们所见，任何消息都可能丢。如果你这么做而某条消息被丢掉，你的 gauge 值就会永远错下去（直到你再显式设一次）。另外，发送自增/自减值还可能让刚启动的 statsd 服务端困惑。因为这个原因，我强烈建议不要用这个特性，总是显式地设置 gauge 值。事实上，有些 statsd 服务端正因为这个原因不支持该语法。

### 20) 你没见过的指标画不出来

再拿前面的例子：

```
statsd.Increment("requests.$backend.$http_response")
```

只有值被发送过之后，指标才会被创建。听起来很显然，但这会变得出奇地烦人。比如你想画一张 HTTP 500 的图，可它们还没发生过。指标不存在，而在很多看板工具里你就没法创建这张图，或者至少要多费些功夫。

我在各种各样的错误指标上非常常见地遇到这一点。我想随着时间推移，Grafana 应对这种情况会变得更容易，但眼下我会写代码在启动时把每个指标先发一次。对 count 直接发个 0 就行；对 gauge 和 timer 来说，编一个假值当然更难、也更怪，但这仍然是个合理的做法。

### 21) 别被数据骗了：null 与 deleteIdleStats 选项

statsd 有 `deleteIdleStats`、`deleteGauges` 之类的选项。默认它们是关闭的，意味着 statsd 会继续为那些已经不再收到的指标发送数据。比如，即使某个 gauge 没有收到更新，它也会继续发最后那个值。我对这点有三个意见：

- **你的图会误导人。** 你的服务可能已经死了，但从 gauge 图上看不出来，因为图「看起来还挺好」。如果你有「已处理请求数」这类 counter，你没法区分服务是死了，还是活着但没有入站请求。我宁愿没有数据就显示没有数据，再配合别的东西（告警、另一张图）去推断服务是否活着。
- **定义在这些指标上的告警规则和人一样，也没法可靠地完成工作。**
- **淘汰指标更困难。** 如果你下线了服务器或服务，指标停止更新是件好事，方便你之后清理。

我的建议是：开启 `deleteIdleStats`。我甚至在 [vimeo/statsdaemon](https://github.com/vimeo/statsdaemon) 里把这个行为硬编码了，不提供配置项。可视化时，确保在 Grafana 里设置 "null as null" 选项，不过对 counter 来说 "null as zero" 也可能有道理。对那些你确实想显式得到 0 而不是 null 的场景，也可以用 Graphite 的 [transformNull()](http://graphite.readthedocs.org/en/0.9.15/functions.html#graphite.render.functions.transformNull) 或 [drawNullAsZero](http://graphite.readthedocs.org/en/0.9.15/render_api.html#drawnullaszero)——我在自己的一些 bosun 告警规则里就常这么做，这样可以把 null 计数当作「没收到流量」，同时另有一条基于不同指标的告警规则来确认服务在跑，而可视化上仍然用 null as null。

### 22) keepLastValue 几乎总是有效

另一个改变 null 语义的 Graphite 函数是 [keepLastValue](http://graphite.readthedocs.org/en/latest/functions.html#graphite.render.functions.keepLastValue)，它让 null 值由紧邻其前的最后一个已知值来代表。然而，那个已知值必须落在请求的时间范围内。这大概是个你可能永远碰不到的罕见情况，但如果你有脚本会不频繁地更新某个指标、又用了这个函数，那么一旦最后一个已知值太老，图有时就会完全不显示数据。对新人尤其困惑：毕竟同一张图在别的时候是「能用」的。

### 23) statsd 的 counter 不是传统意义上的 counter

你可能熟悉交换机流量/包计数这类 counter，它们随时间只增不减，对数据做一次求导就能得到每秒速率。但 statsd 的 counter 通常被存成「每个 `flushInterval` 的命中数」，或者「每秒的命中数」，或者两者都存（也许正是因为 Graphite 那个 derivative 问题？）。这本身不算大问题，但它更容易受数据丢失影响。如果你的 statsd 服务端往 Graphite 刷数据时出了岔子、丢了一部分，若用的是传统 counter，你还能求导并在 null 之间把缺口平均掉；但在这个情况下你做不到，你根本不知道那些数字是多少。实践中这并不常发生。很多 statsd 实现能缓冲一个 write queue，或者用 [carbon-relay-ng](https://github.com/grafana/carbon-relay-ng) 当写队列。这种做法的其他缺点是：你得知道 `flushInterval` 的值才能理解 count 数值的含义；还有计算每秒速率时的取整，也是有损的。

### 24) 我能把什么当作输入发进去？

[Graphite](http://graphite.readthedocs.org/en/latest/feeding-carbon.html) 和 [statsd](https://github.com/etsy/statsd/blob/master/docs/metric_types.md) 都没能把「到底允许输入什么」讲清楚，这让人挺沮丧。Graphite 的时间戳是 32 位 Unix 时间戳整数，而 Graphite 和 statsd 的值都可以是整数或浮点数，精度最高到 64 位浮点。关于 statsd，更多细节见 [statsd_spec](https://github.com/b/statsd_spec) 项目。

至于指标键里可以包含哪些字符：总体而言 Graphite 比较宽容，但它可能会改动你的指标键——它会把斜杠转换成点（这很容易让人困惑），连续的点会合并成一个点，前缀点会被去掉，而后缀点则会让它有点糊涂：如果你用的是 whisper，它会在末尾创建一个带空节点的额外层级。像[括号](https://github.com/graphite-project/graphite-web/issues/242)、[冒号](https://github.com/graphite-project/graphite%20web/issues/604)、[等号](https://github.com/brutasse/graphite-api/issues/57) 这类非字母数字字符，通常不能好好工作，甚至完全不行。

Graphite 在策略上并不怎么校验传入的数据，理由是在大吞吐系统里性能更重要。发什么格式的数据、用单个点分隔非空节点（点与点之间的词），责任在发送方。你可以用字母数字、连字符和下划线，但偏离这些大概不会有好结果。你也许想用 [carbon-relay-ng](https://github.com/grafana/carbon-relay-ng)，它提供了指标校验。另见 [这个 issue](https://github.com/graphite-project/carbon/issues/417)，目标是规范化「什么允许、什么不允许」。

### 25) 指标键里的主机名与 IP 地址

最后一个坑和上一条有关，但它太常见了，值得单独占一条。主机名——尤其是 FQDN——和 IP 地址（因为里面带点），一旦写进指标键，就会被 Graphite 解释成不同的层级。通常人们的做法是把主机名和 IP 地址里的点全部替换成连字符或下划线来应对。

### 结语

Graphite、Grafana 和 statsd 都是很好的工具，但有些地方要当心。搭建的时候，务必让 Graphite 和 statsd 配合好：把 rollup 函数和数据保留（retention）配正确；不管你决定用哪个 statsd 版本，都要确保它的 flush 间隔与你的 Graphite schema 配置一致。[如果你用 nodejs 版本，这里还有更多技巧](https://github.com/etsy/statsd/blob/master/docs/graphite.md)。此外，我希望这份清单足够全面，能先改善我们的实践，进而改善工具本身。我们肯定在努力把事情做得更好，还有一些东西即将公布……

---

## 总结

- **先问「这份数据被改过几道」再看图**：storage rollup、runtime consolidation、Grafana 统计、跨序列函数各有各的函数选择，默认值还不一致（rollup 听配置、runtime 默认 average）。图不对时，按这四层逐层回推，比怀疑采集端有效得多。
- **null 的语义是最大的坑源**：`sumSeries` 把 null 当 0、runtime consolidation 直接跳过 null、`keepLastValue` 依赖时间窗内有历史值、`deleteIdleStats` 关闭时 statsd 会持续重发旧值。四条规则叠在一起，「掉零」和「服务已死」在图上几乎无法区分，必须靠显式配置和配套告警来消歧。
- **函数名会骗人**：`derivative()` 只做差分、`integral()` 只做累加，真正的速率要用 `perSecond()`；百分位数在数学上就无法正确聚合，接受近似（平均或取 max）并额外用告警兜住不均衡场景，比追求精确更实用。
- **时间戳有两层错位**：Graphite 把时间戳向下取整到区间起点（最多差一个分辨率），聚合时又把标签打在窗口开头（premarking）；statsd 则是 postmarking，且 flush 相位随启动时刻漂移。跨系统做事故复盘前，先把这几秒到十几秒的偏差算进去。
- **可靠性瓶颈常在接收端而非网络**：flush 期间 socket 无人读取，内核 UDP 缓冲区溢出丢包，调大 `net.core.rmem_max` 并用 `netstat -s --udp` 验证；但缓冲区越深，数据滞留越久，是用延迟换完整性的取舍。
- 一句话：这三个工具的单点行为都说得通，坑几乎全部出在「层与层之间的约定」上——把每层的聚合函数、null 语义和时间戳归属显式对齐，图才可信。
