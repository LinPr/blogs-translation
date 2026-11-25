# 如何用 Grafana 做好 Linux 基础设施监控

> 原文标题：How to Do Effective Infrastructure Monitoring for Linux with Grafana
> 原文链接：https://grafana.com/blog/how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana/
> 发布日期：2019-10-10

---

## 核心要点

- Grafana Labs 当时在 GKE 上有 8 个以上集群、共 270 个不同规格的节点，托管指标与托管日志全部跑在 16 核 64G 的机器上。
- 监控思路是「只靠告警，不靠盯盘」：dashboard 存在的意义是收到 page 的人能立刻下钻，而不是让人整天看。
- 采集侧统一用 Prometheus 的 node exporter，指标名规则是 `node_` 加模块名；能用 PSI（`node_pressure`）就不要用 load average 衡量 CPU 饱和度。
- 磁盘将满的告警按「轨迹」判定：可用空间低于 40% 且按最近 6 小时趋势推算 24 小时内归零则触发，代价是条件需要持续一小时才成立。
- 两个实操技巧：每台机器跑最小集和全集两个 node exporter 以压低时序量；用 textfile collector 把「上次备份时间」这类外部状态变成可告警的指标。

## 导读

这是一篇讲原理少、讲取舍多的运维实战记录：Grafana Labs 的 David Kaltschmidt 在柏林 All Systems Go! 大会上讲了他们怎么监控自己的集群和服务器。文章回答的是「一台 Linux 机器到底该采哪些指标、该怎么告警」这个看着简单但很容易做错的问题，并逐项过了一遍 CPU 利用率与饱和度、内存、磁盘、网络的口径选择。结论很清楚：优先告警而非看板，优先 PSI 而非 load average，磁盘满要靠趋势预测而不是阈值。读完你能拿到一套可直接照搬的 node exporter 指标口径、一段真实的 conntrack 告警表达式，以及两条降低时序基数的工程技巧。

---

Grafana Labs 在 GKE 上有 8 个以上集群，运行着 270 个不同规格的节点，所有托管指标与托管日志的 [Grafana Cloud](/products/cloud?pg=how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana&plcmt=in-text) 产品都跑在 16 核 64G 的机器上。在柏林最近的 [All Systems Go! 大会](https://all-systems-go.io/)上，用户体验总监 David Kaltschmidt 做了一场演讲，讲 Grafana Labs 内部怎么监控这些集群和服务器，并分享了一些最佳实践。

这套基础设施监控涉及用 [Prometheus](https://prometheus.io/) 采指标、用 [Loki](https://github.com/grafana/loki) 收日志、用 [Jaeger](https://github.com/jaegertracing/jaeger) 做分布式追踪，另外还用了[监控 mixin](/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?pg=how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana&plcmt=in-text)。

## 告警

在 Grafana Labs，「我们做的是 dashboard 软件，但我们并不想整天盯着 dashboard 看，」Kaltschmidt 说。「所以我们尽量把监控做成基于告警的：用我们自己产出的时序数据写告警，只在真的有事发生时通知我们。」

这就要求团队确保：任何收到 page 的人，手里都有能用的 dashboard 和靠谱的处置流程。这件事靠 [Prometheus](/oss/prometheus/?pg=how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana&plcmt=in-text) 配合 [node exporter](https://github.com/prometheus/node_exporter) 完成——后者是跑在主机上的服务，采集 \*NIX 内核暴露的硬件与操作系统指标。它用 Go 写成，指标采集器是可插拔的。

下图示意这条「只靠告警」的回路里各环节的分工：

{{< figure src="/images/posts/grafana/274-how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana/01-flow.svg" caption="采集与规则评估是全天候在跑的；dashboard 不在日常路径上，它只在有人被 page 叫起来之后才被打开，用来把告警指向的问题定位到具体节点与时间点。" >}}

采集模块这么多，Kaltschmidt 说他去请教了 GitLab 的 [Ben Kochie](https://gitlab.com/bjk-gitlab)，对方给他指了这张图：

「Ben 在日常工作里一直在用其中一堆，但对他来说更大的课题始终是：怎么把工具提供的这些信息也变成时序，」Kaltschmidt 说。「幸运的是，它和 node exporter 给你的东西有一些重叠，而对我们来说这就成了一个挑战：怎么把 node exporter 的指标映射到我们需要覆盖的 Linux 系统各个部分？」

最终那张图把 node exporter 导出的指标映射到了 Linux 系统的各个部分。（图上的词是模块名；指标名是 `node_` 后面接模块名。）

下图按同样的映射关系，把后面几节要逐个讲的口径放到一起对照：

{{< figure src="/images/posts/grafana/274-how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana/02-fanout.svg" caption="一个 node exporter 进程合并了多个可插拔 collector，每个模块对应一组以模块名命名的 node_ 前缀指标；后面几节按「利用率、饱和度」两类口径分别挑用它们。" >}}

## 用到的指标

### CPU 利用率

这是一个用来监控基础设施的经典指标示例。「`node_cpu_seconds_total` 这个时序给你的，是在 CPU 支持的各种模式下、以挂钟时间计花掉的 CPU 秒数，」Kaltschmidt 说。「所以你会有 system、user、idle、guest 等等这些模式。我们就是利用这个指标画利用率图：100% 意味着没有任何进程跑在 idle 模式，CPU 的 100% 都被非 idle 模式的进程用掉了。」

### CPU 饱和度

衡量饱和度时，一个类似的指标是平均负载，但它「并不太理想，因为它并不只受 CPU 约束——它现在还会跟踪大量不可中断的任务代码路径，而这些并不一定反映你的 CPU 有多受资源约束，」Kaltschmidt 说。另外，「我们总得按 CPU 核数把它归一化，才能得到 0 到 100% 的饱和度刻度。」

所以他们转而希望使用 `node_pressure`，也就是压力停顿指标（pressure stall indicator，PSI）：一种从 CPU 视角监控系统承受多少需求的新方式。「我们不再只跟踪有多少线程在等处理器，」他说，「而是真正跟踪等待时间，这样就能更好地感知这个资源有多争抢。」注意：这个指标只在较新的内核上可用。

### 内存指标

内存利用率是用 1 减去空闲占比得到的，也就是已用空间。至于饱和度，Grafana Labs 用了另一个代理指标：每秒换页次数。

### 磁盘利用率

磁盘利用率通过每秒的 IO 时间跟踪。「我们有很多指标其实对应着 iostat 直接给你的那些东西，」Kaltschmidt 说。「两者的重叠相当大，Brian Brazil 有一篇[非常好的文章](https://www.robustperception.io/mapping-iostat-to-the-node-exporters-node_disk_-metrics)，专门讲 iostat 的各个字段里哪些能用指标表示出来。」

针对「磁盘会不会被写满」这个担心，「你可以用 Prometheus 查询来设置告警：当你的磁盘正走在一个会被写满的轨迹上时触发，」Kaltschmidt 说。举例来说，下面幻灯片里的告警设置为：可用磁盘空间低于 40%，并且根据最近六小时的填充速度，推算未来 24 小时内可用空间会趋近于零时触发。缺点是条件必须持续成立一小时；为了覆盖「一小时内就可能写满」的情况，你需要把它与其他跟踪更激进填充速度的告警规则组合，并把那些告警路由到 paging 服务。

这些告警有很多都定义在 [node mixin](https://github.com/prometheus/node_exporter/tree/master/docs/node-mixin) 里，那是一个基于 Jsonnet 的告警、记录规则与 dashboard 库。「即使你的组织不用 Jsonnet，我也认为看看这里的告警规则是值得的，」Kaltschmidt 说。「你完全可以把它们抄出来；如果你觉得还能改进，也可以到同一个仓库开 GitHub issue，这样别人也能从你的建议里受益。」

### 网络指标

Grafana Labs 用了一些网络指标查询，可以借助负的 y 轴来作图，方便地把入向和出向流量放在一起对比。

最近，Grafana Labs 一些跑在 GKE 上的节点撞到了 conntrack 上限，导致无法建立任何新连接。当时并没有为这种情况写过告警，但 Kaltschmidt 演示了如何在 Grafana Explore 里快速写出一条 conntrack 告警。

```
(node_nf_conntrack_entries / node_nf_conntrack_entries_limit)
> 0.5
> 1.5 * scalar(avg(node_nf_conntrack_entries / node_nf_conntrack_entries_limit))
> (scalar(avg(node_nf_conntrack_entries / node_nf_conntrack_entries_limit)) + 2 * scalar(stddev(node_nf_conntrack_entries / node_nf_conntrack_entries_limit)))
```

## 高手技巧

Kaltschmidt 提醒听众：跑 node exporter 时，一定要清楚自己产出了多少条时序。「接下来就得由你决定要启用哪些采集器，以免时序太多，」他说。「有些历史遗留的采集器还会跑脚本或执行程序，那会按时序体量给系统带来额外负担。」

为了减少存储的时序数量，他补充说，「你可以写 relabeling 规则把其中几个丢掉，但也许那有点太麻烦了。」

来自 [Richard Hartmann](https://github.com/RichiH) 的一个高手技巧是：在每台机器上跑两个 node exporter，一个只开最小模块集，一个开全集。「被常规抓取的东西只去访问开了最小集的那个 node exporter 进程，」Kaltschmidt 解释说。「如果他们需要进一步排查，或者要看一些你本来得登录机器去看生产文件系统的信息，那就去访问第二个开了全集模块的 node exporter，看它在那暴露的指标。据说这样能省下很多。」

这个技巧的本质是把「日常抓取」和「深度排查」两种负载隔离开：

{{< figure src="/images/posts/grafana/274-how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana/03-compare.svg" caption="两个实例共享同一台主机，但被抓取的频率与模块范围不同：常规路径只碰最小集，排障时才轮到全集，因此高频抓取不再为全量指标付出存储代价。" >}}

另一位 Grafana Labs 成员 [Björn Rabenstein](https://github.com/beorn7) 推荐 [textfile collector](https://github.com/prometheus-community/node-exporter-textfile-collector-scripts)。「它会把指定目录下文件里的小段文本，加到 Prometheus 正在抓取的导出指标文本里，」Kaltschmidt 说。「举个例子，如果你有备份、推送系统更新这类维护作业，你可以写一行小文件记录上一轮是什么时候跑的，然后创建一个告警，检查这个时间戳并与当前时间比较。如果你的备份已经三天没跑了，那大概该告警了。」

另一个用例是：如果你有大量应用软件跑在裸金属上，整个机队里有些机器开了某些特性、有些没开。「能有一个总体视图，看到机队里有多大比例开了某个特性，是件好事，」Kaltschmidt 说。「像 `my_feature_enabled` 这样设为 0 或 1 的指标能帮你跟踪它。」

Kaltschmidt 还建议研究 [GitLab 的基础设施监控 dashboard](https://dashboards.gitlab.com/d/RZmbBr7mk/gitlab-triage?orgId=1&refresh=30s)，GitLab 已经把[它公开了](/blog/2019/06/24/a-look-inside-gitlabs-public-dashboards/?pg=how-to-do-effective-infrastructure-monitoring-for-linux-with-grafana&plcmt=in-text)。

## 如何组织这一切

在「怎么把全机队总览做得好」这件事上，GitLab 提供了一个好例子。「他们在机队总览里做了一件很漂亮的事：每一行放比如 CPU 利用率，第二行放平均负载，但他们按应用层把这一切分成了列，」Kaltschmidt 说。「左边是 web worker，然后是 API，然后是 git worker。这大致就是 GitLab 在你脑子里应该长成的样子。而在这里你一眼就能看出这些系统现在各自有多忙。我觉得这对容量规划之类的事情真的很有帮助。」

Grafana Labs 内部监控机队的方案是用 [node exporter mixin](https://github.com/prometheus/node_exporter/tree/master/docs/node-mixin)，「因为它能立刻把 dashboard 作为代码给你，其中有一个 cluster dashboard，是整个集群里每个节点的聚合，」Kaltschmidt 说。「然后我们有一个由模板查询驱动的 node dashboard，它基本就是跑一个 node exporter 的 build query，返回你所有的实例名。这就是我们做服务发现、或者说节点发现的方式。」

*你用过什么有意思的告警规则吗？分享给我们！*

> 💡 **译注**：为什么文章在 CPU 这一节要专门否定平均负载、转而推荐 PSI？因为 load average 在 Linux 上统计的是「可运行 + 不可中断」两类任务，其中不可中断的那部分主要是卡在 IO 上的进程——磁盘慢了，load 一样会飙升，于是你无法判断到底是 CPU 不够还是盘不够。而 PSI 直接统计「有多少时间有任务因为等这个资源而 stall」，并且按 CPU、memory、IO 分开上报，得到的是「资源争抢的时长比例」而不是「排队的任务数」，天然就在 0–100% 的刻度上，不需要再除以核数。这也是为什么原文强调它「只在较新的内核上可用」——PSI 需要内核开启 `CONFIG_PSI`，老内核上你只能退回 load average 加核数归一化。同理，内存饱和度用「每秒换页次数」而不是「已用内存百分比」，是因为占用高不等于有压力：page cache 占满内存是健康的，一旦开始频繁 swap 才是真的不够用。这套口径背后的方法论就是 USE（Utilization / Saturation / Errors）：每个资源都同时看利用率和饱和度，前者回答「忙不忙」，后者回答「排队排得多严重」。

## 总结

- 「只靠告警、不看板」是个组织承诺而非技术选择：它逼着团队为每条 page 配好 dashboard 和处置流程，否则告警就是噪音。反过来说，没有配套 runbook 的告警比没有告警更糟。
- 口径比指标更重要。CPU 用 `node_cpu_seconds_total` 算利用率、用 PSI 算饱和度；内存用 `1 - free` 算利用率、用 swap 速率算饱和度。混用口径（比如拿 load average 当 CPU 饱和度）会得出错误结论。
- 磁盘满要按趋势预测，而不是设一个静态阈值：文中那条规则同时要求「低于 40%」和「按 6 小时趋势 24 小时内归零」，但代价是需要持续一小时才触发，所以必须再配一条更激进的快速填充告警。
- 时序基数是 node exporter 的隐性成本：可插拔采集器和会执行脚本的历史采集器都会放大开销，因此要用最小集/全集双实例、relabeling 丢弃、以及谨慎选择启用哪些 collector 来控制。
- 把外部状态写成指标（textfile collector）是性价比最高的一招：备份时间、特性开关这类「不属于内核但在运维上关键」的事实，一旦变成时序就能复用同一套告警体系。
