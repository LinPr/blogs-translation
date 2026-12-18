# Kambi 如何从自建 Graphite 方案迁移到 Grafana Cloud

> 原文标题：How Kambi migrated from an in-house Graphite solution to Grafana Cloud
> 原文链接：https://grafana.com/blog/how-kambi-migrated-from-an-in-house-graphite-solution-to-grafana-cloud/
> 发布日期：2021-11-27

---

## 核心要点

- Kambi 生产环境约有 500 个微服务、每秒约 200,000 条入站指标消息；自建 Graphite 在碳链路上开始丢指标，磁盘、CPU、内存先后告急，维持这套系统的投入约等于半个全职人力。
- 他们把 carbon-cache 换成 go-carbon 后问题依旧，还多了磁盘 I/O 耗尽；由于跑在自有数据中心且没有扩容资源，「平滑扩出一个经典 Graphite 集群」在 50 多个研发团队在跑的前提下并不现实。
- 自研的开源工具 Hadrianus 是一个 application-aware 的防火墙 / 负载均衡器：先按 Graphite line protocol 校验并丢弃不合规、过快或无意义的指标，再把流量镜像给多个 Graphite 集群，用 allow list 保证关键指标不被误杀。
- Hadrianus 上线后整体负载下降 80%，磁盘 I/O 与内存占用仍然偏高但变得可控，重要的是不再出现「因为 OOM 而随机挂掉」的情况。
- 最终方案是让 Hadrianus 把同一份数据再镜像一份给 Grafana Cloud：先用全量生产流量验证对方能吃下，再逐步迁移；之所以选 Grafana Cloud，是因为它同时支持 Graphite 和通往 Prometheus 的渐进迁移路径，且研发团队原本就在用 Grafana，体验几乎不变。
- 迁移之后 Kambi 的 SRE 团队还计划把 AWS 上的 Elasticsearch 换成 Grafana Loki。

## 导读

这是一篇典型的「被规模逼出来的迁移」案例：一支 SRE 团队眼看着自建的 Graphite 从偶尔丢点数据，走到磁盘 I/O 耗尽、节点连 SSH 都敲不进去，而横向扩容又因为跑在自有数据中心、上面挂着 50 多个研发团队而不可行。他们的解法不是一步换掉监控后端，而是先造一个中间层 Hadrianus，把「什么样的指标值得写」这件事从存储层挪到入口层，顺手获得丢弃坏数据和镜像流量给两家后端的能力。文章的价值在于给出了一个可以照做的迁移节奏：先降负载 → 再镜像到新后端 → 用全量生产流量验证 → 最后切换。读完你能判断自己该先修数据质量还是先换后端，也能看清 Graphite 到 Prometheus 之间那条「渐进迁移」的路是怎么走的。

---

当一家体育博彩技术公司发现，自家那套部署在本地的 Graphite 监控方案不再稳妥时，该怎么办？这就是 [Kambi](https://www.kambi.com/) 当初面对的困境：这家公司增长很快，热衷于使用开源技术，生产环境里跑着约 500 个不同的微服务，每秒有约 200,000 条指标消息涌入。

在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 的一场演讲中，Kambi 的站点可靠性工程师 Frank Stengård 讲述了这段经历：公司如何长得比 Graphite 更大、如何造出一个叫 Hadrianus（以那位著名的皇帝命名）的小型开源 Graphite 防火墙来对付一些棘手问题，以及如何把「海量的数据」成功迁移到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)。

![ObservabilityCON 2021 演讲：从 Graphite 迁移到 Grafana Cloud](https://a-us.storyblok.com/f/1022730/72c68e9817/obscon21_wednesday10_session4_ondemand.png)

## 过去与问题

Stengård 首先介绍了 Kambi 历史上那套「相当标准」的 Graphite 架构。它是基于 Python 的：约 500 个服务把数据送进一个 HAProxy，由 HAProxy 把负载分摊到 6 个 carbon-relay 实例上（选 6 个是为了 CPU 的可扩展性）。carbon-relay 节点再把数据转发给 carbon-cache 节点，由后者把真正的数据存成 whisper 文件。

下图是这条写入链路：

![Kambi 原先的 Graphite 写入链路：500 个服务 → HAProxy 分流 → 6 个 carbon-relay → carbon-cache → 本地 whisper 文件，每一跳都意味着一次可能的丢点与一份独立的资源压力。](/images/posts/grafana/800-how-kambi-migrated-from-an-in-house-graphite-solution-to-grafana-cloud/01-graphite-pipeline.svg)

过了一段时间，问题开始冒出来。Kambi 不只是丢指标，磁盘空间、CPU、甚至还有一点内存都在被耗尽。「有时候我基本上没法登录到 carbon-cache 节点，因为它们已经反应不过来了。」他说。

即便把 carbon-cache 换成了 go-carbon（原文写作 carbon-cash，应为 carbon-cache 的笔误），多数问题依然存在，还多出了一些新问题，包括磁盘 I/O 被耗尽。维持整套系统运行所要投入的时间和精力，基本相当于半个全职岗位。

Stengård 的团队还发现，在 Graphite 里，许多指标的发送间隔比它们的实际存储间隔更密，而这些指标的值是零或者基本全是零。

> 💡 **译注**：这一段其实点出了自建 Graphite 最典型的死法——不是「存不下」，而是「存了太多不值得存的东西」。指标发送频率高于存储精度，多出来的样本会被 Graphite 按精度聚合后丢掉，但抓取、传输、relay 转发、cache 写入这几个环节的 CPU 与 I/O 一分都不会少花。再加上大量恒为零的序列（通常是服务下线后没人清理的老指标），存储层就被无效数据占满，最后表现为「磁盘 I/O 耗尽、节点连不上」这类看起来是容量问题的症状。所以后面 Hadrianus 的做法——在入口处按规则丢弃——才显得顺理成章：先治数据质量，再谈扩容。

## 寻找解法

横向扩容 Graphite 不是一个选项，因为 Kambi 把它跑在自己的数据中心里，没有那么多资源。「而且，想在不引入长时间停机的前提下扩展一个经典 Graphite 集群是很难的，尤其当你的集群已经严重超载时。」Stengård 说，「我们找不到一种简单办法能在不影响 50 多个研发团队的情况下把它做掉。」

但他们也不能就此放弃，因为这个问题影响的正是 Kambi 查看自己系统状态和环境健康状况的能力。用 Stengård 的话说：「当时房子已经着火了，我们必须把它修好。」

于是 Kambi 造了自己的软件方案：Hadrianus，一个开源的「application-aware 防火墙负载均衡器」。它的关键特性之一是可以把流量镜像到多个 Graphite 集群，并且带一个 allow list——即使某些关键指标违反了 Kambi 的判定逻辑，也能被放行通过。

不过 Hadrianus 最重要的能力是：它可以丢弃那些不符合 Graphite line protocol 的入站指标，并处理那些来得太快、或者在某种意义上毫无意义的 Graphite 端点。

> 💡 **译注**：为什么「在入口丢弃」比「在后端清理」更有效？因为 Graphite 的写入链路上每一跳都是无状态的转发器：carbon-relay 不知道哪些指标值得存，carbon-cache 也不知道上游为什么发了两倍于存储精度的样本。只有把判定逻辑放到最前面——也就是所有服务与存储之间的那一层——才能一次性省掉后面每一跳的 CPU 与 I/O。这也是 Hadrianus 被称作「防火墙」的原因：它挡在写入路径最前端，做的事情和网络防火墙对流量做的事情是同一类。

新软件上线后，Stengård 说 Kambi 的整体负载下降了 80%。磁盘 I/O 依然偏高，但已经比较可控；内存利用率依然偏高，但关键在于，正如他指出的，「东西不会再因为内存耗尽而随机死掉了」。

![Hadrianus 处在所有服务与存储之间：校验通过的指标被复制成两份，一份继续喂给本地 Graphite 保留历史查询，另一份镜像到 Grafana Cloud，用真实生产流量验证新后端能否承接。](/images/posts/grafana/800-how-kambi-migrated-from-an-in-house-graphite-solution-to-grafana-cloud/02-hadrianus-mirror.svg)

然而 Kambi 还在持续增长——意味着每时每刻都有更多指标被生成——现有的本地方案虽然是个不错的权宜之计，但未来肯定不够用。

既然公司没法扩展 Graphite，Stengård 和团队决定改造 Hadrianus，让它能把数据以镜像副本的形式发给第三方服务商，比如 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)。他说，公司同时还想开始用 Prometheus 而不是 Graphite，因为 Prometheus 有更广泛的社区支持，在 Kubernetes 里也跑得稍微更好一些。

Kambi 是这样测试 Grafana Cloud 指标能力的：基本上就是把整个生产环境的全量数据直接发给 Grafana Cloud，确认它能不能扛住——结果它扛住了！

## 在 Grafana Cloud 上的成功

Stengård 解释说，Grafana Cloud 最终很适合 Kambi，因为它既支持 Graphite，又提供了一条通往 Prometheus 的、可以循序渐进完成的迁移路径。这家公司本来就在用 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text)，「所以把它搬到云上，对我们研发团队来说几乎是完全相同的使用体验」，他指出。他还补充说，未来 Kambi 的站点可靠性工程团队希望能用 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 替掉他们在 AWS 上现有的 Elasticsearch 方案。

*想进一步了解 Kambi 如何使用 Hadrianus 与 Grafana Cloud，请观看完整的 [ObservabilityCON 专场](https://grafana.com/go/observabilitycon/2021/migrating-from-graphite-to-grafana-cloud/?pg=blog&plcmt=in-text)。我们在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 的所有专场现已可点播观看。*

*想进一步了解 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)？[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，看看我们慷慨的永久免费套餐以及面向各种使用场景的方案。*

---

## 总结

- **先治数据质量，再谈扩容**：Kambi 的转折点不是买了更大的机器，而是承认「大量指标发送频率高于存储精度、且值恒为零」才是负载的来源。入口层的校验与丢弃一次性把负载砍掉 80%，这比任何容量规划都便宜。
- **中间层是迁移的杠杆点**：Hadrianus 同时承担了「过滤」和「镜像」两件事，因此迁移不需要改动 500 个服务的上报配置，也不需要停机。要做后端替换时，先看看写入路径上有没有一个可以插入逻辑的位置。
- **镜像 + 全量验证是低风险切换方式**：他们没有先切一小部分流量试水，而是把全量生产负载镜像过去验证对方能否承接。代价是短期的双份写入成本，收益是切完之后几乎不存在「没验证过的负载形态」。
- **选型要看迁移路径，不只看功能**：Grafana Cloud 胜出的关键之一是同时支持 Graphite 与 Prometheus，允许「先能跑、再慢慢换」。如果新后端要求一次性全量改写上报协议，这个项目的政治成本会高得多。
- **要留意的边界**：文中「负载下降 80%」指的是 Hadrianus 过滤后的整体负载，而不是迁移到 Grafana Cloud 带来的收益；磁盘 I/O 与内存也只是「变得可控」，并没有被解决。这套方案解决的是写入路径的可控性，不是存量的历史数据清理。
- 一句话：与其硬扩一个已经超载的 Graphite 集群，不如在它前面放一层能判定的防火墙，顺手把迁移通道一起铺好。
