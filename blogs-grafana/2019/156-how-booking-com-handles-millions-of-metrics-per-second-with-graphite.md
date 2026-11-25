# Booking.com 如何用 Graphite 扛住每秒数百万指标

> 原文标题：How Booking.com handles millions of metrics per second with Graphite
> 原文链接：https://grafana.com/blog/how-booking-com-handles-millions-of-metrics-per-second-with-graphite/
> 发布日期：2019-03-22

---

## 核心要点

- Booking.com 的 Graphite 集群扩张到数百台服务器、数百 TB 数据、数亿条唯一指标，写入峰值超过每秒 1000 万个唯一点，前后端合计每秒数万次请求。
- 最初的 `carbon-relay` 是单点故障，团队用 C 重写为 carbon-c-relay 并前置到每台指标生产端：两个 CPU 核就能消费超过每秒 100 万个数据点。
- 一致性哈希（consistent hashing）在 bulk stream 下最坏会出现约 20% 的倾斜，换成 Google 论文里的 jump hashing 后差异小于 1%。
- 把 carbon cache 换成 Go 写的 go-carbon 后，每个后端的查询能力从约每秒 80 次提升到接近每秒 3000 次；再把 CarbonAPI 作为 Grafana 的主数据源后，平均响应时间从约 15 秒降到 1 秒以内。
- 副本策略上他们放弃 Replication Factor 2、改用两组各 RF=1 的服务器：两台同时故障时丢失数据的概率只有 15%，而 RF=2 在双机故障时必然有一小部分数据永久不可用。
- 每点 12 字节且无压缩的 whisper 格式是磁盘占用的主要瓶颈——大部分容量告警是磁盘打满，而不是 CPU、内存或网络打满。

## 导读

这篇整理自 Booking.com 系统管理员 Vladimir Smirnov 在 GrafanaCon EU 2018 的演讲，回答的是一个很具体的问题：当指标量大到「每秒一千万个唯一点」这个量级，Graphite 这条老技术栈会在哪里塌，怎么补。他们踩过的坑几乎覆盖了时序系统所有经典问题——relay 单点、哈希倾斜、后端数据不一致、查询太慢、副本策略选错、指标被意外滥用。结论是一套极简的部署形态：前端只放 Grafana + CarbonAPI + Carbon Zipper 三件套，后端只跑一个开了 carbonserver 的 go-carbon 进程，扩容就加机器再用 buckytools 再平衡。读完你能拿到一份「大规模 Graphite 运维实录」，也能明白为什么这些经验后来会沉淀成 Grafana 生态里 CarbonAPI 这类独立项目。

---

每天有超过 155 万个房晚在 [Booking.com](https://www.booking.com/) 平台上被预订。这是一个惊人的流量规模，毫不奇怪，这家总部位于阿姆斯特丹的旅行电商公司关于如何大规模处理指标积累了相当多的知识。

在 GrafanaCon EU 2018 上，[Booking.com](http://Booking.com) 的系统管理员 Vladimir Smirnov 做了一场[演讲](https://www.youtube.com/watch?v=RzO2tmrPRfo)，讲公司为什么在大约五年前开始使用 [Graphite](https://graphiteapp.org/)，以及他和团队如何把它扩容到能处理每秒数百万条指标。「按照 [graphiteapp.org](http://graphiteapp.org) 的说法，Graphite 把三件事做得特别好：它能打、能嚼泡泡糖，」他打趣道，「以及它让存储和绘制指标变得很简单。」通过 HTTP API 带来的易用性，以及它的模块化设计，是吸引 [Booking.com](http://Booking.com) 的重要因素。

在组织内部，Graphite 最常见的用途是容量规划与排障。「做容量规划时，我们真的需要把数据存很久，理想情况下是永久保存，」他说。「另外，我们想把它作为排障和复盘（postmortem）的数据来源。我们决定把业务指标也存下来并可视化，所以开发者认为跟应用相关的任何东西，也都会往这里发。」

## Graphite 规模化后的挑战

这些年间，[Booking.com](http://Booking.com) 的 Graphite 增长到由数百台服务器组成。「这是数百 TB 的数据、数亿条唯一指标，」Smirnov 说。「它每秒摄入超过 1000 万个唯一点，而被监控栈的前端和后端上，我们每秒有数万次请求。所有这些请求每秒要从磁盘上的存储里取出 1000 万个点——这还不包括从缓存里取的部分。」

2014 年搭建的原始技术栈，需要在多个数据中心里各部署一套完全相同的结构。「最终你会有一个 Graphite web，加上一堆服务器、容器或虚拟机去跟存储服务器通信，」Smirnov 说。「在写入链路上还会有某种负载均衡器，服务器和设备把指标发到那里。」

这套结构有一些固有的问题：「carbon-relay 对我们来说真的是单点故障，」他说。「第二个问题是，在我们的场景里后端扩展性实在不好。carbon cache 会吃掉大量 CPU。我们不喜欢它的磁盘使用模式。而且如果出现存储故障，也没有简单的办法同步数据。比如一台存储挂了、第二台也下线，然后第二台又回来，用户每次刷新都会拿到不同结果，取决于谁先响应。所以对我们来说渲染请求非常慢。」

下图是写入侧：指标从应用一直流到 whisper 文件，每一跳都在做「校验 + 分发」。

{{< figure src="/images/posts/grafana/156-how-booking-com-handles-millions-of-metrics-per-second-with-graphite/01-ingest-flow.svg" caption="写入链路：应用以 line protocol 推到本地 relay，本地 relay 再转发到中心 relay 做分片与改写，最终由内嵌 carbonserver 的 go-carbon 落到 whisper 文件；故障时 relay 负责缓冲，避免丢点。" >}}

## 重写 relay

为了解决单点故障，[Booking.com](http://Booking.com) 的一支 Graphite 团队[用 C 重写了 relay](https://github.com/grobian/carbon-c-relay)。「我们决定把 relay 放到尽可能靠近指标生产者的位置，这样每台服务器都有一个小小的 relay，它知道若干个更大的端点——基本上每个数据中心里都有好几个 relay，」他说。中心 relay 知道所有存储的位置、知道如何均衡指标，还有规则可以丢弃某些东西或把它们改写成别的东西。

这个 relay 同时带来了冗余和速度。「它只用了两个 CPU 核就能消费每秒超过 100 万个数据点，这在当时对我们来说是个非常想要的能力，」Smirnov 说。

借助 [Graphite line protocol](https://graphite.readthedocs.io/en/latest/feeding-carbon.html)，relay 读取指标、校验它们，再决定发往哪里。重要的是，如果出现网络或节点故障，它可以把数据缓冲一段时间，在多数故障场景下都不会丢数据。

但公司的 Graphite 之旅并未到此结束。「指标越多，我们开始注意到越多奇怪的东西，」Smirnov 说。「首先，我们发现用 bulk stream 的一致性哈希算法时，指标分布并不太好。最坏情况下差异有大约 20%，也就是说一台服务器磁盘或容量用尽时，其他服务器还很空闲。」

团队找到了[一篇 Google 关于 jump hashing 算法的论文](https://arxiv.org/pdf/1406.2294.pdf)，在 relay 里实现了它，从而得到近乎均匀的分布。新算法下的差异不到 1%。

更近一些时候，他们意识到这套实现不容易维护，于是开始[用 Go 重写 relay](https://github.com/go-graphite/gorelka)。他们还尝试把传统的明文 carbon 协议输入输出，改成用 Kafka。

## 处理指标之间的差异

在 2014 年的原始栈里，「当一台服务器挂掉、过一会儿又起来，人们就会开始看到差异。」他补充说：「他们每次刷新图都会看到不同结果，因为两台服务器拿到的数据量不一样。」

他们解决这个问题的办法很简单：写了一个小 proxy 放在前端前面，模拟 graphite-web 的行为，从所有已知包含该指标的后端取数据。「如果中间有空洞，它会尽力填补，然后把完整的数据集呈现给用户，」他说。这个修补几乎把问题降到了零。「仍有一些罕见的场景会发生，但普通人基本注意不到，」他说。

查询方向正好相反：一次查询必须打到所有可能持有该指标的后端，再把碎片拼回完整序列。

{{< figure src="/images/posts/grafana/156-how-booking-com-handles-millions-of-metrics-per-second-with-graphite/02-query-fanout.svg" caption="查询链路：CarbonAPI（含 Carbon Zipper）把一次渲染请求扇出到所有后端，缺失的空洞用其他副本补齐——这就是「两台服务器数据量不同、刷新结果就不同」被治好的原因。" >}}

他们还决定替换掉那个不好维护的 carbon cache，换成一个叫 [Go Carbon](https://github.com/lomik/go-carbon) 的开源项目。「我们给它贡献了一些代码，让它能读取指标并以 Graphite web 期望的方式呈现，」Smirnov 说。「这也解决了部分查询速度问题：在我们的测试里，Graphite web 查 carbon cache 大概能做到每秒 80 次请求，而用 Go 重写之后，每个后端接近每秒 3000 次请求。」

## 启用 Grafana

Smirnov 的团队装了 Grafana，而「大家真的很喜欢它，因为它比 Graphite web 好用太多了，」Smirnov 说。「用它之后，人们开始做越来越复杂的查询、越来越复杂的 dashboard，从速度和其它方面看，这又成了问题。」他们决定把 Graphite web 的一部分用 Go 重写。「这让前端的平均响应时间显著下降，」他报告说。「基本上，这就是我们把 [Carbon API](https://github.com/bookingcom/carbonapi) 作为 Grafana 主数据源推上去的时刻。平均响应时间从大约 15 秒降到了不到 1 秒。」

[Booking.com](http://Booking.com) 在函数与解析特性上做的所有工作，都以 Go 库的形式开放了出来。

## 改进后端

为后端存数据寻找一种有韧性、抗故障的方案时，Replication Factor 2 是一个选择。然而团队当时用来对 Graphite 做运维操作的后端工具并不支持 Replication Factor 2。他们试验过 Replication Factor 1，外加发送两次，手动把服务器集群切成两半、分别发往不同的部分。

为了决定用哪种方案，他们做了一个[副本因子测试](https://github.com/Civil/graphite-rf-test)，用来计算服务器故障时可能的数据丢失率。对一组八台服务器，团队发现 RF=2 时丢失的数据量比 RF=1 少。但 RF=2 下两台服务器同时故障时，总有一小部分数据是确定不可用的。而 RF=1 下两台服务器故障导致数据丢失的概率只有 15%。团队最终选择把服务器分成两组各用 RF=1，以降低丢数据的概率。

## 还有更多问题要解

面对数百台服务器和大量人员，[Booking.com](http://Booking.com) 有些特别的麻烦。「有时你会收到这样的告警：磁盘空间只剩 10%，请提供新服务器，」Smirnov 说。「可问题是，你五分钟前刚查过，还剩 20%，那到底是哪个鬼东西造出了这些新奇的玩意儿？」

真相是，「因为往 Graphite 发数据真的很容易，所以滥用起来也真的很容易，」Smirnov 说。「比如，你本来想发变量名，却可能不小心把变量地址发出去了。应用每个实例都会造出一堆名字奇怪的指标。你不真正撞上这种事，就永远不知道。」

为了找出解法，团队开始收集后端的各种统计信息、文件的所有元信息：最后访问时间、创建时间、大小。借助 GitHub 上找到的一个库，他们把磁盘占用画成了[火焰图](https://github.com/Civil/ch-flamegraphs)。

「当你手上有一个可以算作好数据点的东西，切到下一个、看差异就很容易，于是你能轻松定位问题发生的位置，判断某个指标是合法的、还是有人不小心造出来的，」Smirnov 说。「这也让我们能对整个数据集做大量分析型查询：人们怎么用我们的栈、哪些指标被请求最多，等等。大约 99% 的指标没人在乎，但最后那 1% 非常热门，我们可以基于此做优化。」

## 下一步

团队还有一份可观的待办清单，用来继续改进 [Booking.com](http://Booking.com) 的 Graphite 栈。1. 为 whisper 找替代品，因为它没有任何压缩。「每个点 12 字节，占用的磁盘空间实在太多，而我们的容量大多受限于磁盘，而不是 CPU、内存或网络。」2. 替换组件之间的 Graphite line protocol。「我们很想迁移到 streaming gRPC，但就写入而言，整条栈上还都是 line protocol。做完第一步之后你其实并不需要它。你可以用压缩过的、甚至二进制的东西，从而不用在后端上花 CPU 时间。」3. 让火焰图或多或少达到可用于其他场景的生产就绪程度，也许甚至做出差分火焰图。4. 开始在生产环境收集 Graphite 栈的堆栈信息，以便在遇到问题时了解底层究竟发生了什么。

## TL/DR

虽然团队认为这套 Graphite 栈仍在施工中，Smirnov 可以推荐他们经过五年实验与排障后形成的基础部署形态。「让我们挺意外的是，不仅我们在用这套栈，栈的一部分还被 eBay Classified 和 Slack 用着，」他说。

总结一下：「每个前端正好三件软件——[Grafana](https://github.com/grafana/grafana)、[Carbon API](https://github.com/bookingcom/carbonapi)，以及 Carbon Zipper（它包含在 Carbon API 里）——只要前端出问题，我们就部一台新服务器，装这三件东西，」Smirnov 说。「后端这边，永远是[开了 carbonserver 的 Go Carbon](https://github.com/lomik/go-carbon)。它永远是单进程。每当磁盘用尽，或者像少数情况那样在容量上碰到上限——比如存储侧每秒能接收的指标数量到顶——我们就部一批新服务器，然后用 [buckytools](http://github.com/go-graphite/buckytools) 做再平衡。」

Smirnov 现在已经离开 [Booking.com](http://Booking.com)，他维护着自己当年在职时开始动手的原始 [Carbon API 项目](https://github.com/go-graphite/carbonapi)。Booking 当前的栈可以在其 [GitHub 账号](https://github.com/bookingcom) 上找到。更多细节可以看他演讲的[幻灯片](https://www.grafanacon.org/2018/presentations/Vladimir_Smirnov_GrafanaCon_EU_2018.pdf)。

> 💡 **译注**：为什么这里换哈希算法能带来这么大的收益？一致性哈希把 key 映射到一个环上，节点增减只影响相邻区段，这个性质适合缓存，但对「必须严格均匀分片」的时序存储并不理想——如果 key 的数量级远大于节点数、且分布本身有偏，某些节点就会长期多拿 20% 的写入，先撞上磁盘上限。jump hashing（Lamping & Veach, 2014）则是一个只有几行代码的哈希函数，能在不维护环结构的前提下把 key 近似均匀地映射到 n 个桶，且增减桶时只迁移约 1/n 的数据。代价是它假定桶编号连续、桶数量变化时迁移行为确定——所以后面他们才需要「再平衡工具」而不是靠哈希本身。对时序系统来说，把倾斜从 20% 压到 1% 直接等于把最慢那台机器的扩容时间点往后推，收益远超算法本身的复杂度。

## 总结

- 大规模 Graphite 的第一道坎不是存储，而是写入链路上的单点：relay 必须前置到生产者附近、可缓冲、可水平扩展，否则再好的后端也白搭。
- 分片算法的倾斜是隐性故障源。一致性哈希在 bulk stream 下最坏 20% 的偏差，会让某一台机器提前撞到磁盘上限，而 jump hashing 把它压到 1% 以内。
- 「同一指标在不同后端数据量不同 → 每次刷新结果不同」这类问题，靠副本很难根治，靠查询侧扇出合并在大多数场景下更划算——前提是有一个能补齐空洞的 proxy。
- 副本策略不是「越高越安全」：RF=2 在双机故障时必然丢失一小部分数据且不可恢复，而两组 RF=1 在同样故障下的丢失概率只有 15%，Team 选了后者。
- whisper 每点 12 字节且无压缩，是磁盘瓶颈的根因；这类格式级限制只能在存储层替换（如换压缩格式），调参解决不了。
- 最容易被忽略的成本是「误发指标」：因为写入太容易，一个变量名写错就能造出海量垃圾序列，所以必须能按文件元信息做火焰图式的归因分析。
