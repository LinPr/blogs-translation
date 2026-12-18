# Prometheus 的新变化，以及接下来要做什么

> 原文标题：What’s New (and What’s Next) in Prometheus
> 原文链接：https://grafana.com/blog/whats-new-and-whats-next-in-prometheus/
> 发布日期：2019-07-10

---

## 核心要点

- Prometheus 在 2018 年 8 月成为 CNCF 第二个毕业项目，但毕业不等于维护期：DevStats 显示毕业之后活跃度反而上升了，大部分增量发生在 Prometheus 组织下的其他仓库。
- 服务端改为每六周一次的计划性发布；Rabenstein 把重点放在服务端本身的改进，而非外围生态。
- 项目最老的两个 bug 在这一年被关掉：2014 年开的 Issue #422（重启后 `for` 状态丢失）由 Ganesh Vernekar 作为 GSoC 项目修复；2015 年开的 Issue #968（磁盘用量可配置上限）在 Prometheus 2 新存储引擎上实现，前后花了 18 个 commit、273 条评论、7 位 reviewer。
- 两个把服务器搞崩的经典姿势是「摄入过多指标」和「跑昂贵的 PromQL 查询」；后者靠 Brian Brazil 的 PromQL 优化加上 v2.5 引入的 `--query.max-samples`（默认 50,000,000）兜住。
- 子查询支持（Issue #1227）在 v2.7 落地，由同一批 GSoC 学生完成，解决了「range selector 套 range selector 只能拿到天书报错」的问题。
- 路线图上的三件事：服务端指标元数据（help/type）、采纳 OpenMetrics、时间序列回填（backfill）。

## 导读

这篇是 Björn Rabenstein 在 DevTalks Cluj 和 DevOpsCon Berlin 两场演讲的整理稿，回答的是「Prometheus 毕业之后还在动吗、动了什么、接下来要动什么」。结论是毕业反而带来了更规律的发布节奏和更多外围创新。读完你能拿到一份 2019 年年中的 Prometheus 服务端改进清单（哪两个老 bug 关了、哪个默认值该调、子查询为什么重要），以及当时官方路线图上三个方向的具体卡点——尤其是 backfill 为什么「管道已经有了但还不能用」。

---

最近加入 Grafana Labs 的 Björn "Beorn" Rabenstein 是 [Prometheus](https://github.com/prometheus) 的长期贡献者。他最近在 [DevTalks Cluj](https://www.devtalks.ro/cluj/) 和 [DevOpsCon Berlin](https://devopsconference.de/) 做了演讲，讲这个项目自 2018 年以来的进展——2018 年它成为 Cloud Native Computing Foundation 托管的第二个[毕业](https://www.cncf.io/announcement/2018/08/09/prometheus-graduates/)项目。

Grafana Labs 的 Goutham Veeramachaneni 在 2 月的 [GrafanaCon 演讲](https://www.youtube.com/watch?v=KqIYM3lPtiU)里，已经讲过 [Prometheus](https://grafana.com/oss/prometheus/?pg=whats-new-and-whats-next-in-prometheus&plcmt=in-text) 社区过去一年做出的部分主要改进。

顺着这条线索，Rabenstein 以这样一个观点开场：随着项目毕业，有些人可能会觉得 Prometheus 的活儿已经干完了——接下来只是维护而已。但事实完全不是这样。Rabenstein 指出，如果你去看它的 [CNCF DevStats 页面](https://prometheus.devstats.cncf.io/d/8/dashboards?orgId=1&refresh=15m)，会发现毕业之后活跃度实际上是上升的。

自 Prometheus 在 CNCF 毕业以来，Prometheus server 已经转向[计划性定期发布](https://github.com/prometheus/prometheus/blob/master/RELEASE.md)，每六周一次，附带大量新功能、增强和 bug 修复。

但不只是 Prometheus server 本身。事实上，大部分增量活动发生在 [Prometheus GitHub 组织](https://github.com/prometheus)下的其他仓库里。此外还有整个更广的生态——它们位于 Prometheus GitHub 仓库之外，因此甚至没有被算进上面那张活跃度图。

先看 Prometheus 项目官网上的[集成](https://prometheus.io/docs/operating/integrations/)和 [metric exporter](https://prometheus.io/docs/instrumenting/exporters/)列表。在 Rabenstein 看来，在外围发生的事情，可能实际上正变得越来越重要、也越来越有意思。

比如 Grafana Labs 就为「Prometheus as a service」的 [Cortex 项目](https://github.com/cortexproject/cortex)做贡献，并支持 [Thanos](https://github.com/improbable-eng/thanos) 这套 Prometheus 部署方案。此外，围绕 Prometheus 侧与 Cortex、Thanos 以及许多其他远程存储方案集成的各种改进，也有大量令人兴奋的进展。

## 过去一年的几个亮点

一场演讲能塞进去的东西是有限的。因此，虽然在充分承认整个生态进展之重要的前提下，Rabenstein 还是把重点放在 Prometheus server 自身近期的一些值得注意的改进上。即便做了这样的取舍，仍然剩下太多话题，所以很容易避免与 [Veeramachaneni 早前的演讲](https://www.youtube.com/watch?v=KqIYM3lPtiU)重复。

**最老的 bug 被修复：** 早在 2014 年 12 月提交的 [Issue #422](https://github.com/prometheus/prometheus/issues/422) 指出：Prometheus 每次重启，触发中告警的 `for` 状态都会丢失。这个问题几乎从项目一开始就为人所知，最终由现在在 Grafana Labs 的 Ganesh Vernekar 作为他去年的 [Google Summer of Code](https://summerofcode.withgoogle.com/) 项目关闭。

**第二老的 bug 被修复：** [Issue #968](https://github.com/prometheus/prometheus/issues/968) —— 请求为 Prometheus 的磁盘空间用量提供可配置上限 —— 于 2015 年 8 月提交。有了 Prometheus 2 引入的新存储引擎，这个功能变得容易实现得多。但即便如此，它仍然花了 18 个 commit、273 条评论和 7 位 reviewer，才在今年年初被关闭。现在，除了保留时长之外（或作为它的替代），你可以告诉 Prometheus 在被删除旧指标数据之前最多能用多少磁盘。Rabenstein 说，另一个值得注意的点是：这个功能的大量工作是由一位不在核心开发团队里的非常驻贡献者完成的——他就是走过来，想修点东西，然后修好了。

**PromQL 优化与样本上限：** 有两种简单方法可以把你的 Prometheus server 压垮、直到它直接崩溃：摄入太多指标，以及跑昂贵的 PromQL 查询。前者已经有一阵子有应对办法了——本质上就是限制指标基数过高的几个杠杆。但意外地（或恶意地）输入一个足以 OOM 服务器的昂贵查询，仍然是个现实问题。Rabenstein 特别提到 Brian Brazil 的[艰巨努力](https://github.com/prometheus/prometheus/pull/3966)：把 PromQL 优化得更快、更省内存。在此之后，想要命中一个能把 Prometheus server 压垮的查询就更难了。这项工作还顺手铺好了管道，使得可以为「一次查询最多能把多少样本加载进内存」设一个上限。Grafana Labs 的 Callum Styan 在 v2.5 实现了这个上限，通过 `--query.max-samples` 参数配置，默认值为 50,000,000。超过这个上限的查询会被中止。Rabenstein 建议，如果你内存紧张，就该把上限调低；反过来，如果你内存充裕又喜欢跑昂贵查询，你需要把它**调高**，免得 Prometheus server 过早杀掉你的查询。

> 💡 **译注**：这里说的两个上限作用在不同层面，别混为一谈。基数限制（例如 `sample_limit` 之类的抓取侧约束）管的是「写进来多少」，属于摄入侧；而 `--query.max-samples` 管的是「读出去时一次能在内存里放多少样本」，属于查询侧。默认 5000 万这个数字看似很大，但一个跨多天时间范围、又带高基数 label 的聚合查询很容易撞上；撞上时的表现不是慢，而是**被主动中止并返回错误**，所以看到这个报错先别怀疑数据源，应该缩小时间范围或收窄选择器，而不是简单调大上限——调大只会把风险从「查询失败」换成「进程 OOM」。

**子查询支持：** [Issue #1227](https://github.com/prometheus/prometheus/issues/1227) 曾经是 Prometheus 最常见问题之一那个令人沮丧的答案：当你把一个 range selector 套在另一个 range selector 上，拿到的只有一句看起来像乱码的报错，你该怎么办？它[由前述的 Ganesh Vernekar 解决](https://prometheus.io/blog/2019/01/28/subquery-support/)，子查询支持在 v2.7 加入。你也可以在[这篇博客文章](https://grafana.com/blog/2019/04/01/how-were-using-prometheus-subqueries-at-grafana-labs./?pg=whats-new-and-whats-next-in-prometheus&plcmt=in-text)里看到 Grafana Labs 实际怎么用它的一些真实例子。

## 接下来要做什么

了解 Prometheus 社区当前在做什么的一个好办法，是看官方路线图：

**服务端指标元数据支持：** Prometheus 一直完全忽略被监控目标为每个指标暴露的 help 字符串和 type。「几乎没人注意到，v2.4 开始把这些数据留在内存里，你可以通过 API 取回它，」Rabenstein 说。「可惜到目前为止似乎还没人用起来。一个明显的用例是在 Grafana 或 Prometheus 自带的表达式浏览器里，把 help 字符串作为 tooltip 显示在指标旁边。利用指标 type 会是一项更费劲的工作，但它会打开处理指标的一个全新维度。」

**采纳 OpenMetrics：** [OpenMetrics](https://openmetrics.io/) 项目进展缓慢，但无论它最终产出什么，Prometheus 都会支持，Rabenstein 说：「它是一份指标暴露格式的规范，很大程度上基于我们从 Prometheus 里已有的东西。但它应该成为一个开放、共享的标准，而不只是由 Prometheus 团队来规定。」

**回填时间序列：** 「让数据回填成为可能所需的管道已经加进存储后端了，但这并不意味着你现在就能通过一次 API 调用回填数据，」Rabenstein 说。「'Backfill' 允许你把其他时序数据库里的单条时间序列塞进 Prometheus。它也会让 recording rule 具备回溯评估的能力。Prometheus 的存储后端是为「向数百万条时间序列并发追加实时数据」而优化的。回填场景在技术上要简单得多，但按照 Prometheus 存储后端的设计方式，它其实是相当昂贵的操作。这类操作现在实现了，但我们仍然缺易用的工具，来让回填变简单，或者只是给 Prometheus 加一条 recording rule 然后告诉它「对整个保留期回溯评估一遍」。」

> 💡 **译注**：为什么「追加实时数据」优化得好、「回填历史数据」反而昂贵？因为 Prometheus 的 TSDB 按时间分块（block）存储，每个 block 内部的时间序列样本必须按时间有序；实时写入时，新样本总是落在 head block 的末尾，天然有序，写成顺序追加。而回填意味着往一个已经写满、已经压缩成不可变 block 的时间区间里插入数据，只能重写整块或创建重叠块，代价与「块大小」而不是「插入条数」成正比。这也解释了为什么路线图强调「缺的是工具」：底层的写入路径已经有了，缺的是把一个区间切成可安全合并的单位、再触发 compaction 的那一层编排。

## Summer of Code

Rabenstein 特别致意了 Google Summer of Code（GSoC）——上文提到的 Ganesh Vernekar 等人正是在这个项目下为 Prometheus 做了大量工作。而且他指出，今年还有更多事情在推进。

在今年度的 Summer of Code 中，Prometheus 及相关项目正在指导若干学生，他们做的事情包括扩展与 GitHub 集成的 Prometheus TSDB 基准测试工具，以及查询层和存储层的各种优化。Rabenstein 特别点出了他们在 PromQL 格式化工具上的工作。「用 PromQL 这门 Prometheus 表达式语言写出来的表达式可以变得相当吓人，如果有个工具能按可读的、规范的方式把缩进和换行都处理好，那就很舒服了，」他说。「Summer of Code 是件很棒的事。我们从中收获太多了。」

总的来说，Summer of Code 的参与者、维护者，以及常驻和偶尔出现的贡献者们，共同让 Prometheus 项目在毕业很久之后依然保持活跃、持续演进。

**想了解更多相关话题，请看**[**我们博客上的 Prometheus 内容**](https://grafana.com/categories/prometheus/?pg=whats-new-and-whats-next-in-prometheus&plcmt=in-text)**。**

## 总结

- 「毕业」对 Prometheus 不是终点：发布节奏从不定时变为每六周一次，且增量活动更多来自组织内的外围仓库（exporters、Cortex、Thanos），看活跃度不能只看主仓库。
- 两个陈年 issue 的关闭方式值得记住：#422 是靠 GSoC 学生完成的，#968 是等新存储引擎（Prometheus 2）落地后才变得可行的——技术债有时不是没人修，而是前置条件没到。
- `--query.max-samples` 默认 5000 万，内存紧张要调低、内存充裕要调高；撞上它时是主动中止而非变慢，先缩查询范围而不是调大上限。
- 服务端指标元数据（help/type）从 v2.4 起就在内存里、可通过 API 读取，但当时几乎无人使用——这类「已经可用但无消费方」的能力，往往是后续工具链的机会点。
- 回填的写入管道已有、tooling 未有；它的成本由存储后端的块结构决定，与插入条数无关，这也决定了它短期内不会是一个「一个 API 调用就能搞定」的功能。
- 生态的重要性在上升：Rabenstein 的判断是外围（集成、exporter、远程存储）比核心服务端更值得关注，这对选型和二次开发的方向判断有直接参考价值。
