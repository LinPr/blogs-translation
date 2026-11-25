# timeShift(GrafanaBuzz, 1w) 第 11 期：GrafanaCon EU 征集演讲、Sidewinder 数据源与一个不显眼的 MySQL 图例 bug

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 11
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-11/
> 发布日期：2017-09-02

---

## 核心要点

- 本期没有新版本发布：团队正在准备即将到来的 **Grafana 4.5**，内容主体是 CFP、社区文章、插件与贡献者致谢。
- **GrafanaCon EU 的 CFP（Call for Papers）已开放**，收三档时长：40 分钟深度演讲、20 分钟常规演讲、10 分钟 lightning talk。
- 插件侧一进一出：新增 **Sidewinder Data Source**（面向实时分析的时序数据库），更新 **Carpet Plot Panel**（新增 Min / Max / First / Last 四个聚合函数、可反转配色、可改 X 轴标签格式、可隐藏 X/Y 轴标签）。
- 本周 MVC 授予两位接力修 bug 的贡献者：**robinsonjj** 提交初版修复，**pdoan017** 补上「保留键被加入的顺序」，修掉 MySQL 数据源图例排序问题（[#8604](https://github.com/grafana/grafana/issues/8604)）。
- 5 篇社区文章覆盖 Zabbix、CloudWatch、Linux 主机、Jenkins 构建结果四条取数链路，共同点仍是那句老话：数据已经在别处，Grafana 只负责把它画出来。

## 导读

这是 2017 年 9 月第一周的 timeShift 周报，回答的是「这一周 Grafana 生态里发生了什么」。产品侧只有预期没有交付：4.5 在路上，因此本周的重心落在社区——一场大会的征稿、五篇把不同数据源接进 Grafana 的实战文章、一个新插件和一个插件更新。真正值得记的是本周的 MVC：一个「不太显眼」的 MySQL 数据源图例排序 bug，被两个人分两步修掉，第一次修好了排序，第二次才把顺序稳定下来。读完你能拿到三件事：GrafanaCon EU 的投稿窗口与时长档位、本周可以照着接的数据源清单，以及为什么「图例顺序」这种小问题在时序可视化里并不小。

---

九月到了，夏天正式走向尾声，但 Grafana 团队一直没闲着。我们正在为即将到来的 Grafana 4.5 发布做准备，有了一些新的插件、也更新了一些插件，还想感谢两位贡献者修掉了一个不太显眼的 bug。另外——GrafanaCon EU 的 CFP 已经开放，我们希望你来讲！

本周的动静可以按四个板块看，其中只有「插件」是能马上用上的东西：

{{< figure src="/images/posts/grafana/047-timeshiftgrafanabuzz-1w-issue-11/01-issue-map.svg" caption="第 11 期的内容结构：4.5 仍在准备中，本周可落地的只有两个插件动作；其余是征稿、社区文章与贡献者致谢。" >}}

## GrafanaCon EU CFP 已开放

有个大想法想分享？有一段更短的演讲、或者一个想拿出来展示的 demo？

我们要找的是 40 分钟的深度演讲、20 分钟的常规演讲，以及 10 分钟的 lightning talk。无论你想讲的是哪一类内容，我们都有合适的时段。

**我想在 GrafanaCon 演讲**

> 💡 **译注**：三档时长不是随意切的，而是会议内容配比的常规做法。40 分钟留给「有完整论证链」的深度主题（架构演进、大规模踩坑复盘）；20 分钟适合一个具体问题的解法；10 分钟的 lightning talk 本质是「钩子」，讲清一个结论、一个技巧或一块好看的 dashboard 即可，不讲背景。投 CFP 时最容易犯的错是把 20 分钟的料塞进 10 分钟——评审看到提纲密度过高，通常直接判为「讲不完」。

## Grafana Labs 正在招人

你相信开源软件吗？和我们一起构建未来，写代码、发版本。

**看看我们的开放职位**

## 博客圈

[**Zabbix、Grafana 与 Python，天作之合**](https://www.linkedin.com/pulse/zabbix-grafana-python-match-made-heaven-david-ribeiro-lopes)：David 这篇文章发表于今年早些时候，其中几个观点很到位——关于开源软件，以及你不必花很多钱（甚至可以不花钱）就能为基础设施拿到有价值的监控。

[**指标民主化这门生意**](https://www.packet.net/customers/grafana/)：我们的朋友 Packet 最近来办公室坐了坐，和 Grafana Labs 的几位联合创始人聊了聊。他们谈了 Grafana 是怎么起步的、监控这些年怎么演变的，以及「指标民主化」。

[**用 Grafana 可视化 CloudWatch**](http://dev.classmethod.jp/cloud/aws/visualizing-cloudwatch-with-grafana/)：Yuzo 写了一篇文章，记录他第一次在 Grafana 里添加 CloudWatch 数据源、导入自己的第一块 dashboard，然后把 Grafana 的图和 CloudWatch 自己的图放在一起对比的经过。

[**用 Grafana 监控 Linux 性能**](https://opensource.com/article/17/8/linux-grafana)：Jim 想监控家里的 CentOS 路由器，拿到网络流量和磁盘使用率，但又不想继续用之前的 cacti。这篇 walkthrough 讲了他如何把采集、存储、可视化搭起来。

> 💡 **译注**：这五个例子里有四个是「把已有监控系统的数据搬到 Grafana 上」，也就是 Grafana 从诞生起最典型的用法——它不做采集、不存数据，只做查询与呈现。所以这些文章的价值往往不在 Grafana 的配置步骤，而在前半段：数据怎么取出来、以什么形式落进一个能被数据源插件查询的地方。CloudWatch 那篇之所以要「对比两边的图」，正是因为同一份指标经过数据源的聚合与对齐后，画出来的形状可能和云厂商控制台里看到的不一样。

[**在 Grafana 中可视化 Jenkins Pipeline 结果**](https://piotrminkowski.wordpress.com/2017/08/29/visualizing-jenkins-pipeline-results-in-grafana/)：Piotr 完整写了他的环境搭建与配置过程，用来在 Grafana 里查看他持续交付环境中的 Jenkins 构建结果。

## Grafana 插件

这一周我们为新的时序数据库 Sidewinder 加了一个插件，另外更新了 Carpet Plot 图表面板。如果你还没装过插件，其实很简单：自建（on-premises）安装交给 `grafana-cli` 就行；如果你用的是 Hosted Grafana，任何插件都是一键安装。

**新插件**

**Sidewinder Data Source** —— 这是给新的 Sidewinder 数据库用的数据源插件。Sidewinder 是一个开源、快速的时序数据库，面向实时分析设计。它适用于多种需要存储指标数据的场景，比如 APM 和 IoT。

**立即安装**

**更新的插件**

**Carpet Plot Panel** —— 这个插件收到一次更新，包含以下新特性和修复：

- 新增聚合函数：Min、Max、First、Last
- 可以反转配色方案
- 可以修改 X 轴标签的格式
- 可以隐藏 X 轴和 Y 轴标签

**立即更新**

> 💡 **译注**：2017 年正是时序数据库最拥挤的一年——InfluxDB、Prometheus、Graphite 之外，一批面向特定场景的专用 TSDB 陆续出现，Sidewinder 是其中之一。对 Grafana 来说，这类数据库能不能被用起来，取决于有没有人写数据源插件：插件要提供查询编辑器（把面板的查询翻译成该库的查询语言）和后端接口适配，缺一个这块库在 Grafana 里就只是一个连不上的地址。反过来，这也解释了为什么当时「Grafana 支持哪些数据源」几乎等价于「这个库有没有生态」。

## 本周的 MVC（Most Valuable Contributor）

这一周我们要感谢两位贡献者，他们合作修掉了新 MySQL 数据源里一个[不太显眼的 bug](https://github.com/grafana/grafana/issues/8604)（图例中数值排序的问题）。

**robinsonjj**

谢谢你 Joe，接手这个问题并提交了带初版修复的 PR。

**pdoan017**

pdoan017 接过 robinsonjj 的贡献，又提了一个新 PR，用来保留键被加入时的顺序。

感谢你们两位花时间排查并修复这个问题，非常感激！

{{< figure src="/images/posts/grafana/047-timeshiftgrafanabuzz-1w-issue-11/02-legend-fix.svg" caption="据原文描述，这个图例 bug 分两步才修完：先修「排序结果不对」，再由第二个 PR 修「顺序不稳定」——即保留键被加入的先后次序。" >}}

> 💡 **译注**：为什么这叫「不显眼的 bug」？因为它只在图例里显形：图是对的，数值也是对的，只是图例条目的先后顺序会变。而人读多序列图时是靠图例顺序做对照的——今天「蓝线=orders、橙线=refunds」，明天刷新一次顺序换过来，读图的人就会得出错误结论，而且很难怀疑到排序上。第二步修复之所以关键，是因为仅做「排序」只是把顺序确定成某个规则，而「保留键被加入的顺序」才是让图例顺序与查询返回的列序一致；Go 里 map 的遍历顺序本身不保证稳定，凡是拿无序结构承载「列序」的地方，都会踩到这一类漂移。

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

不错！在同一块 dashboard 上混用不同面板类型，能给数据补上更多上下文——看起来是一块很实用的仪表盘。

> 进阶版 #KSQL Demo <https://t.co/4ifWJzXhu2>，串起 #Kafka、#Elasticsearch、#Grafana —— @confluentinc 显然不满足于 HelloWorld 👀 [pic.twitter.com/RN4kDkxUuR](http://pic.twitter.com/RN4kDkxUuR)
>
> —— Alex Hafner (@alexhafner) 2017 年 8 月 30 日

## 你觉得怎么样？

告诉我们我们做得如何。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_11&pg=timeshiftgrafanabuzz-1w-issue-11&plcmt=in-text)发帖。帮我们把这份周报做得越来越好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_11&pg=timeshiftgrafanabuzz-1w-issue-11&plcmt=in-text)。

---

## 总结

- **本期没有交付新版本**：Grafana 4.5 只是「正在准备」，能立刻用上的只有 Sidewinder 数据源插件和 Carpet Plot 面板更新，别把周报读成发布公告。
- **GrafanaCon EU 的窗口期到了**：40 / 20 / 10 分钟三档对应深度演讲、单点解法、钩子型分享，投 CFP 前先按档位裁剪内容，而不是写完再砍。
- **Carpet Plot 的更新是「看图自由度」而不是「算得更多」**：Min / Max / First / Last 之外的三项（反转配色、改 X 轴标签格式、隐藏轴标签）都是为了让密集多序列图更可读。
- **图例顺序属于正确性问题，不是美观问题**：MySQL 数据源这个 bug 两步才修完——排序规则修一次、顺序稳定性再修一次，说明「看起来对」和「每次刷新都对」是两件事。
- **社区文章的套路十年不变**：Zabbix、CloudWatch、Linux 主机、Jenkins，数据源换了四轮，链路始终是「已有数据 → 一个可查询的存储 → Grafana 查询渲染」，Grafana 自己既不采集也不存储。
- 一句话：这一周 Grafana 没有发版，但在攒 4.5、攒大会内容，也顺手把一块容易被忽略的图例顺序补严了。
