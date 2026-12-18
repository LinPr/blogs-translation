# 从自研到托管：The Trade Desk 如何用 Grafana Cloud 迁移到现代监控系统

> 原文标题：From Homegrown to Hosted: How The Trade Desk Migrated to a Modern Monitoring System with Grafana Cloud
> 原文链接：https://grafana.com/blog/from-homegrown-to-hosted-how-the-trade-desk-migrated-to-a-modern-monitoring-system-with-grafana-cloud/
> 发布日期：2019-09-17

---

## 核心要点

- The Trade Desk 是一家 2009 年成立、2019 年已有 1100 多名员工、市值 88.9 亿美元的 DSP 公司，其请求速率「常常以每秒数百万计」，监控系统必须扛住这个量级。
- 旧的监控存储是自研 + 自托管的：所有主机直连若干 EC2 实例，靠磁盘存储层硬扛；节点经常写满，或因技术栈单线程而被打爆，查询超时和指标缺失成了常态。
- 迁移到 Grafana Cloud 的效果是「零个存储节点」：原来最贵的那一层没了，主机侧只剩三台节点，「一切都回传 Grafana Labs」。
- 迁移收益的主要部分不是账单，而是人力：告警与查询投诉几乎一夜之间消失，原本整理系统的时间被释放出来做下一代监控。
- 2018 年被 O'Brien 称为「Prometheus 之年」，选择它的理由是 dashboard 与告警共用同一门查询语言，且告警本身能携带大量上下文。
- 第二阶段的难点来自两侧：他们向 Cortex 后端推送了「该后端见过的最高的每秒指标量」，而公司内部则要为新的栈重新建立指标结构、命名与采集的流程规范。

## 导读

这是一篇客户案例访谈，讲的是 The Trade Desk 的监控系统从自建存储迁到 Grafana Cloud 的过程，两位受访者是基础设施与 SRE 总监 Carl Johnson 和站点可靠性工程师 Patrick O'Brien。它回答的问题很具体：当监控后端成为瓶颈、并且成为工程师日常抱怨的来源时，一家高吞吐公司会怎么换掉它，换掉之后又会腾出什么。文中的关键判断是三点——先用「打开水龙头一周」的方式做 POC 再决定；迁移的真实 ROI 主要来自人力而非费用；把存储交给托管之后，团队才有余力把采集与告警重做成 Prometheus 体系。读完你能拿到一份可操作的迁移节奏参考，以及一份容易被忽略的清单：换栈之后真正的工作量在于指标该如何组织，而不在于把数据搬过去。

---

Patrick O'Brien 来 The Trade Desk™ 面试站点可靠性工程师（SRE）时，有一点已经很明确：把公司的监控系统提升一个档次是优先事项。

「我面试里有相当一部分时间在聊 The Trade Desk 之前的监控系统，以及怎么把它扩展起来」，两年多前加入 The Trade Desk 的 O'Brien 说。「我当时就感觉这会是我最早接手的任务之一。」

「这是我们基础设施里我一眼就认定需要额外投入去解决的领域」，Carl Johnson 补充道。他比 O'Brien 早六个月加入工程部门，任基础设施与 SRE 总监。「招 Patrick 进来时，改善这块就是他的核心目标之一。」

这理由很充分。[The Trade Desk](https://www.thetradedesk.com/) 是一家 SaaS 公司，运营着一个需求方平台（DSP），代表广告主，把他们在互联网上各种形式的数字媒体上投放广告活动的能力卖出去——传统展示广告、移动、音频、联网电视。自 2009 年成立以来，The Trade Desk 已经成长为一家上市公司，员工超过 1100 人，市值 88.9 亿美元。

为了维持这种体量的成功，「我们的全球基础设施同时跑在物理数据中心和云上」，Johnson 说。「我们的运行规模非常大，处理的请求速率常常以每秒数百万计。」

在此之前，The Trade Desk「把我们监控系统的存储层全部自己托管」，O'Brien 说。「我们让所有主机直接指向若干 EC2 实例，而且对磁盘存储层的要求很高。」

「The Trade Desk 之前那套自研、自管理、自托管的存储系统极其耗费人力，而且很难扩展」，Johnson 补充。「经常是单个节点把存储写满，或者由于这项技术的单线程特性而被打爆。开发者和公司里的同事对这种『查询能不能跑完全看运气』和『指标缺失』的状态，只剩恼火和厌烦。」

「系统差不多是定期就会崩一次，所以我们那套老系统需要大量的人工照看」，O'Brien 说。他的目标就是缓解这一点，让 The Trade Desk 的监控变得「更容易、更可靠、更快、更便宜」。

### 打开水龙头

O'Brien 花时间试了各种开源替代方案，也看了其他做后端托管的 SaaS 供应商。但 Grafana Labs 在流程早期就进入了他的视野。

The Trade Desk 当时已经用 Grafana 做数据可视化，因为「我们监控需要的是灵活的可视化，而且不只给 The Trade Desk 的所有工程师看，还要给整个公司看」，Johnson 说。「我们在 Grafana 里不只有传统的技术与工程指标。我们还把各种业务团队用来感知业务日常健康状况的运营数据也放上去。」

「Grafana 让我们能做到的是，在管理这些可视化时保持敏捷——无论范围是某个人在做一个技术项目，还是一块全公司都习惯经常看的 Grafana dashboard」，Johnson 说。

O'Brien 通过会议圈子对 Grafana Labs 已经熟悉，也知道它通过 [Grafana Cloud](https://grafana.com/cloud?pg=from-homegrown-to-hosted-how-the-trade-desk-migrated-to-a-modern-monitoring-system-with-grafana-cloud&plcmt=in-text#features) 提供后端存储——一个完全托管的 SaaS 指标平台。

「我有点担心他们能不能扛住我们发送和查询的指标量」，O'Brien 承认，他也向 Grafana Labs 坦白了自己的犹豫。

作为试跑，O'Brien 说 Grafana 团队同意「让我们把水龙头打开」一周。「这是他们允许我们做的一次非常有吸引力的 POC。」

Grafana 团队协助搭了一个环境，让 The Trade Desk 可以把最初的指标流分叉成两路——一路留在内部，一路发到 Grafana Cloud。「我们在一些代码库里发现了相当多需要调整的地方」，O'Brien 补充，「Grafana Labs 那边每个人都非常乐意帮忙，把改动提交上去，让我们能继续推进 POC。」

Grafana Cloud 带来的好处几乎是立刻显现的。「查询时间马上改善了，而且很多很多开发者似乎都注意到了。另外我们的可靠性也提升了不少」，O'Brien 说。

今天，「我们一个存储节点都没有了，而那本来是整个栈里最贵的一块」，O'Brien 说。「现在我们只有三台节点，一切都回传 Grafana Labs。」

> 💡 **译注**：为什么「存储节点归零」这件事在指标系统里意义特别大？自建时序存储的扩展方式是**按时间分片**：数据量随时间线性增长，你就得不断加节点、做 rebalance，而查询要跨所有分片聚合，任何一个分片慢都会拖垮整条查询——这正是文中「单节点写满」「单线程被打爆」的机制来源。Cortex 换了另一种组织方式：写入先落到 ingester 的内存与 WAL，再按块（block）刷到对象存储，查询时由 querier 去对象存储拉块并聚合。于是「扩容」不再等于「加磁盘分区」，容量问题被转移给了对象存储，客户侧自然就只剩抓取与转发这几台节点。



迁移不只替公司省了钱，也把工程部门从排障的头痛里解救出来。「用了托管平台之后，指标使用上的挫败感几乎一夜之间就改善了」，Johnson 说。「我们知道它成功的原因，是内部那些抱怨和不满停了。」

而且出乎他们意料的是，称赞开始出现。「当初在 The Trade Desk 搭起这套监控栈的人专门发消息给我，说现在一切都快了很多，他对结果满意多了」，O'Brien 说。

「他在管理系统上花了很多时间」，Johnson 补充。「如果把继续走老路要多花的时间累加起来，我认为大部分 ROI 其实来自时间和人力的节省。我们都可以说，那个曾经的『时间黑洞』已经从我们的视野里彻底消失了。」

### The Trade Desk 有了一套全新的栈

既然工程师不必再盯着排障，他们就可以专注于把 The Trade Desk 的监控平台建设起来。

「通过释放项目负载和人手上的容量，我们得以考虑把标准抬高，主动去落一套下一代的监控、指标和告警系统，而不是只维护那套已经用了多年、纯粹靠惯性在跑的系统」，Johnson 解释。

有了新释放出来的资源，O'Brien 在去年把团队重心调整为把公司技术栈梳理成一套更现代的系统。「2018 年是 [Prometheus](https://prometheus.io/docs/visualization/grafana/) 之年」，O'Brien 说。

「我们的目标之一是让指标和告警都更容易上手铺开」，O'Brien 说。「Prometheus 有一点很好：你给 dashboard 写的查询语言，本质上就是你给告警写的查询语言。而且往 Prometheus 告警里塞进大量上下文和有用信息非常容易，这对我们是件大事，因为在老系统里我们得想出一些很巧的办法才能把告警本身丰富起来。」

差不多在 The Trade Desk 决定采用 Prometheus 的时候，O'Brien 在阿姆斯特丹的 [GrafanaCon](https://www.grafanacon.org/) 上与 Grafana Labs 团队见面，讨论了「关于我们未来的一个大问号：指标的长期存储怎么办？」

Grafana Labs 的 CEO 与联合创始人 [Raj Dutt](https://grafana.com/author/raj/?pg=from-homegrown-to-hosted-how-the-trade-desk-migrated-to-a-modern-monitoring-system-with-grafana-cloud&plcmt=in-text) 告诉 O'Brien，Grafana Cloud 很快就能支持 [Prometheus](https://grafana.com/oss/prometheus/?pg=from-homegrown-to-hosted-how-the-trade-desk-migrated-to-a-modern-monitoring-system-with-grafana-cloud&plcmt=in-text) 指标的作为后端存储。

巧的是，The Trade Desk 这个项目正好赶上 Grafana Cloud 在 2018 年发布原生 Prometheus 集成，于是两家公司又合作了一次——只不过这次合作关系「两边都有坎」，O'Brien 说。

从 Grafana 这一侧看，「我们每秒发送的指标量是 [Cortex](https://github.com/cortexproject/cortex) 后端此前从未见过的」，O'Brien 说。「我们大概用一个『水龙头』的压力，让产品副总裁 [Tom Wilkie](https://grafana.com/author/tom/?pg=from-homegrown-to-hosted-how-the-trade-desk-migrated-to-a-modern-monitoring-system-with-grafana-cloud&plcmt=in-text) 少活了一年！」

从 The Trade Desk 的角度看，他们挣扎的是新公司常见的那个问题：如何围绕一套新栈建立流程。「学习曲线相当陡，关于指标该怎么组织、怎么写、怎么采集，我们有很多教训要学」，O'Brien 说。

在 GrafanaCon 2019 上，O'Brien [做了一场演讲](https://www.youtube.com/watch?v=uAIZ6AsqWL8&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=18)，梳理了 The Trade Desk 把自研监控迁移到 Grafana Cloud 托管 Prometheus 过程中学到的六条关键教训。（更多内容见这篇[博客文章](https://grafana.com/blog/2019/04/24/the-trade-desk-lessons-we-learned-migrating-from-homegrown-monitoring-to-prometheus/?pg=from-homegrown-to-hosted-how-the-trade-desk-migrated-to-a-modern-monitoring-system-with-grafana-cloud&plcmt=in-text)。）

总体而言，「The Trade Desk 和 Grafana Labs 都在并行地努力，帮助对方达到我们的预期」，O'Brien 说。「Grafana Labs 的人在长期后端存储之外给了我们各种帮助。他们在 Prometheus 本身也非常帮忙，经常回答我们的问题、一起讨论并帮我们修碰到的 bug，或者帮我们分级排查问题。」

现在，得益于 Prometheus 和 Grafana 的模板能力，所有告警都必须包含一个指向 dashboard 的链接，用来提供上下文，这样「如果 30 台主机同时在某件事上告警，直接链到一块展示这 30 台主机和过去 24 小时历史的 dashboard 上看有没有怪事，就容易多了」，O'Brien 解释。「我们也开始把发布（deploy）发生的时间点画进图里，这样我们对它也有上下文。」

现在 The Trade Desk 已经能强制每条告警都关联一份 runbook，排障也变得更统一。过去，「那份 runbook 里有时会带一个 Grafana dashboard 的链接以提供更多上下文，有时则没有」，O'Brien 说。「现在每条告警都要求挂上 runbook，我们就能更好地强制告警有文字记录，这对所有人都有帮助。」

### 打造一个开心的团队

在团队继续退役旧栈、迭代新栈的同时，这次 [Grafana Cloud](https://grafana.com/cloud?pg=from-homegrown-to-hosted-how-the-trade-desk-migrated-to-a-modern-monitoring-system-with-grafana-cloud&plcmt=in-text) 迁移最大的收获，是工程团队的效能与热情的提升。

「我们的工程师过去花太多时间扑灭那套遗留平台引发的火。把时间还给每个人，是巨大的胜利。」O'Brien 说。

「我可以说一个成功的指标是，我听到不少人说『我们在做 Prometheus』并做了介绍，对方的反应是『这也太酷了！』。我觉得这种反应不常听到，尤其是在基础设施团队里」，O'Brien 补充。

「让工程师满意是很难的」，Johnson 说，「而我们的工程师相当满意。」

「我必须向所有参与进来把事情做成的 The Trade Desk 工程师致敬。这需要一群人一起使劲，而总体来看，每个人对我们前进的方向都很兴奋」，O'Brien 说。「人们真的注意到性能提升了，而且不用你追问，人们就会主动告诉你某件事变好了——这是一个很好的胜利信号。」

迁移前后的链路差异可以这样看：

![主机侧改用 Prometheus 抓取并通过 remote_write 推到 Grafana Cloud 的 Cortex，长期存储不再由自己维护；Grafana 只负责查询与展示。](/images/posts/grafana/261-from-homegrown-to-hosted-how-the-trade-desk-migrated-to-a-modern-monitoring-system-with-grafana-cloud/01-flow.svg)

## 总结

- 迁移的直接收益可以量化到「存储节点从若干台变成零台」，但当事人自己把 ROI 归因于人力节省——这类项目如果只拿账单做立项依据，往往算不过账，真正的成本在「定期崩一次」带来的日常损耗。
- POC 的做法值得抄：不先迁移，而是把同一份指标流分叉成两路并行一周，用真实流量验证后端能不能扛；这比压测更接近真实，也能顺带暴露采集侧代码里的问题。
- 「先换存储、再换采集」是这次的两段式路径：2018 年搞定托管长期存储，团队才有余力在同一年推进 Prometheus，把告警与 dashboard 统一到一门查询语言。
- 换栈之后真正的工作量在指标治理上：如何结构化、如何命名、如何采集——技术选型只解决工具问题，不解决「指标该长什么样」。
- 两个容易被忽略的运维实践：告警必须带 dashboard 链接（用模板把上下文带进去），以及每条告警必须挂 runbook。这两条把「排障依赖某个人的记忆」变成了系统约束。
- 边界要说清：这是 Grafana Labs 自己的客户案例，其中的收益描述来自受访者自述，没有独立的第三方数据；「每秒数百万请求」指的是业务请求速率，不是指标写入速率，两者不要混为一谈。
