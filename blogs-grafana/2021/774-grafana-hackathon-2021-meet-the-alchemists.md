# Grafana Hackathon 2021：认识「炼金术士」战队

> 原文标题：Grafana Hackathon 2021: Meet The Alchemists
> 原文链接：https://grafana.com/blog/grafana-hackathon-2021-meet-the-alchemists/
> 发布日期：2021-10-23

---

## 核心要点

- 「炼金术士」（The Alchemists）三人组拿下 2021 年 Grafana 内部黑客松的 **Best Integration/Plugin** 奖。
- 目标是用现有的 Arrow-based data frames 加 [Arrow DataFusion](https://github.com/apache/arrow-datafusion)，为所有 Grafana 数据源造一个**统一查询接口**。
- 关键设计取舍是不搬运数据：不做「先把数据摄取进来再用 SQL 查」，而是在数据源返回结果时**实时**交给 DataFusion 处理。
- 分工三段：Stephanie Closson 做统一查询前端，Todd Treece 做兼容 Grafana 插件接口的 DataFusion 查询代理，Travis Patterson 做表达式树解析与多个数据源后端连接器。
- 三人同属 Grafana Enterprise 插件团队；这届黑客松共有 125 人参与，约占当时公司人数的 25%。
- 项目最终撞上「列式存储无法用关系型方式查询」这个复杂度天花板——但团队认为这正是最有价值的发现。

## 导读

这是一篇黑客松赛后访谈，但它记录的是一次相当硬核的技术尝试：能不能在 Grafana 里做一层通用的查询抽象，让你不必为每个数据源各写一套查询逻辑？三人的答案是用 Arrow 的内存列式格式加 DataFusion 引擎，在查询结果返回时做即时计算，从而保留数据源的原生能力而不必先做数据摄取。访谈里最有信息量的不是「他们做成了什么」，而是「他们撞到了什么」：部分数据源只返回聚合后的数据，与「在原始行上跑 SQL」的假设天然冲突。读完你能理解这个想法的技术底座、分工方式，以及为什么统一查询接口这件事比听起来难得多。

---

今年 6 月底，Grafana Labs 举办了[公司史上第一届全员黑客松](https://grafana.com/blog/2021/10/01/highlights-from-grafana-labs-first-company-wide-hackathon/?pg=grafana-hackathon-2021-meet-the-alchemists&plcmt=in-text)：整整一周，来自组织各处的 Grafanista 组队去发明、构建并解决与我们的产品、社区和业务相关的棘手技术问题。

最终的项目从[一个实时的股票与加密货币监控平台](https://grafana.com/blog/2021/10/08/grafana-labs-hackathon-2021-meet-team-stonks-n-crypto/?pg=grafana-hackathon-2021-meet-the-alchemists&plcmt=in-text)（它拿下了总冠军，也被评为 Best Pitch），到一项让组织内的 Grafana 用户可以[分享录制内容](https://grafana.com/blog/2021/10/15/grafana-labs-hackathon-2021-the-story-behind-grafana-stories/?pg=grafana-hackathon-2021-meet-the-alchemists&plcmt=in-text)（你最喜欢的看板、面板和交互过程）的功能，跨度很大。

名为「炼金术士」（The Alchemists）的三人组捧走了 Best Integration/Plugin 奖。下面是他们这个项目是怎么攒起来的。

## 电梯陈述

我们想利用现有的 Arrow-based data frames，用 Arrow DataFusion 项目为所有 Grafana 数据源创建一个统一的查询接口。

## 团队成员

[Stephanie Closson](https://grafana.com/blog/2020/05/08/meet-the-grafana-labs-team-stephanie-closson-who-writes-plugins-for-grafana/?pg=grafana-hackathon-2021-meet-the-alchemists&plcmt=in-text)（软件工程师）、Todd Treece（软件工程师）、Travis Patterson（高级软件工程师）

## 他们的黑客松经历

**项目的想法是怎么来的？**

**Todd：** Grafana Labs 的高级工程经理 Justin Hunthrop 当时在讨论为数据源做一个统一查询接口的一些想法。目前的查询接口是按每个数据源的能力分别实现的，因此维护量很大。其中一个想法是先把数据摄取进来，这样就能围绕 SQL 这类通用查询语言来构建查询接口。我们的项目基于同一思路，但我们不摄取和存储数据，而是用 [Arrow DataFusion](https://github.com/apache/arrow-datafusion) 在现有数据源返回结果的当下就地进行实时查询。

**Travis：** 我的处境和 Todd 类似。我跟 Justin 聊过「数据源的统一查询接口能带来巨大帮助」这件事，他就把我介绍给了 Todd。

**Stephanie：** Todd 给我看了他在做的东西，我觉得非常有创意。我一直对改进查询编辑器很感兴趣，觉得给这个项目做前端会很有意思。

**你们以前参加过黑客松吗？**

**Stephanie：** 规模上没这么大的！*（注：当时共有 125 人参与，约占公司人数的 25%。）*

**Todd：** 我在上一份工作时参加过一次，但因为还有其他职责，我觉得只在这个项目上投入了几个小时。

**Travis：** 没有！

**这个团队是怎么凑到一起的？**

**Todd：** Justin Hunthrop 提到 Travis 也在琢磨同一个问题。Travis 和我那时都刚加入 Grafana 不久，所以我联系了 Stephanie，看她是否愿意把她在数据源方面的专长借给团队。

**你们之前一起工作过或者见过面吗？**

**Todd：** 我们都在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=grafana-hackathon-2021-meet-the-alchemists&plcmt=in-text) 插件团队工作。

**说说分工吧。有没有谁带来了令人意外的技能或专长？**

**Todd：** Stephanie 负责统一查询接口。我负责做一个与 Grafana 插件接口兼容的 DataFusion 数据源查询代理。Travis 负责解析我们用于 DataFusion 下推过滤（push down filter）的序列化表达式树格式，并创建了若干个数据源后端连接器。

下图是这套结构的分层：

{{< figure src="/images/posts/grafana/774-grafana-hackathon-2021-meet-the-alchemists/01-query-stack.svg"
    caption="三层结构：前端只暴露统一的查询编辑器，中间由 DataFusion 查询代理承接并把过滤条件下推，底层为每个数据源各写一个后端连接器；数据不进 Grafana 存储，而是在返回结果上即时计算。" >}}

> 💡 **译注**：为什么这套设计里「下推过滤」（push down filter）是关键词？如果只是把数据源全量结果拉回 Grafana 再交给 DataFusion 跑 SQL，那么一个时序查询可能要传几百万行，网络和内存立刻成为瓶颈。所谓下推，是把 `WHERE time > now-1h AND host='a'` 这类条件下传到数据源自己的查询语言里，让它只返回必要的行，DataFusion 只处理剩下的 join、聚合、表达式计算。Travis 解析「序列化表达式树」就是在做这件事：把 DataFusion 的逻辑计划翻译成各数据源能懂的过滤条件。这也解释了他们为什么会撞墙——如果数据源只支持按聚合窗口返回结果，就没有「原始行」可供下推过滤，整个模型的前提就失效了。

**那一周里有什么特别好笑或难忘的时刻吗？**

**Todd：** 尽管这个项目在「以关系型方式查询列式存储」这个复杂度上撞了墙，它仍是我这些年做过的最有意思的项目之一。和 Stephanie 交流让我对插件如何工作了解了很多，而 Travis 真的推动了项目前进——他把一个概念验证拆解成了可以逐个实现和测试的组件。

**Travis：** 对我来说，这个项目最难忘的部分是看到这个领域究竟有多复杂。「我们需要一个统一的查询接口」这句话说起来是一回事，真正动手实现它完全是另一回事。

**黑客松期间你们最大的收获是什么？**

**Todd：** 有些数据源只返回聚合后的数据，这跟我们的项目思路并不吻合。我这一周的主要目标就是看这条路会不会撞墙——我们达成了这个目标。但我觉得最大的收获是：对于这么复杂的项目，一开始多花点时间确保所有人从同一个语境出发是至关重要的。当时看起来我们得赶紧钻进去写代码，才能在一周内把事情做完。事后看，多花些时间讨论我们到底想解决什么问题会更好。

**Travis：** 在异构、形态各异的数据源之上做统一查询是**很难**的。

**这次黑客松最棒的部分是什么？**

**Todd：** 看第一轮演示的感觉太棒了。每个人都投入了巨大的工作量，没有任何一支队伍让我失望。

**Travis：** 我同意——看到大家的工作汇聚到一起非常精彩。

**Stephanie：** 我特别喜欢借此认识了 Todd 和 Travis。在那之前我和他们共事的时间都不长，所以看到他们对这个项目的热情和激情流露出来，感觉很好。

*Grafana Labs 正在招人！我们是一支完全远程的团队，分布在全球 6 大洲 40 多个国家。* *[点这里查看我们的职位空缺](https://grafana.com/about/careers/?pg=grafana-hackathon-2021-meet-the-alchemists&plcmt=in-text)**。*

---

## 总结

- 这个项目的本质是**把查询计算搬到结果侧**：不摄取、不存储，用 DataFusion 在数据源返回的 Arrow 记录上就地执行 SQL 语义，从而避免复制一份数据。
- 「统一接口」的难点不在语法统一，而在**语义统一**：不同数据源的返回形态（原始行 vs 预聚合结果）根本不在同一个抽象层级上。
- 分工方式值得借鉴：前端接口、查询代理、表达式树解析与连接器三块由三个人并行推进，边界清晰，接口是靠 Grafana 插件接口这个既有契约固定住的。
- 最大的工程教训与代码无关：一周的项目里，把「我们到底要解决什么问题」对齐的时间，比抢着写代码更值钱。
- 适用边界要说清楚：这是黑客松的概念验证，不是产品计划；它的价值在于证伪了「一个通用查询层能覆盖所有数据源」这个过于乐观的假设。
- 一句话概括：他们没做成统一查询接口，但精确地量出了它难在哪。
