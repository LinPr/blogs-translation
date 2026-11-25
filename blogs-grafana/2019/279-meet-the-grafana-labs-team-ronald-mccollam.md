# 认识 Grafana Labs 团队：Ronald McCollam

> 原文标题：Meet the Grafana Labs Team: Ronald McCollam
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-ronald-mccollam/
> 发布日期：2019-10-19

---

## 核心要点

- Ronald McCollam 是 Grafana Labs 的 Solutions Engineer（解决方案工程师），驻波士顿，负责帮客户搞清 Grafana、Prometheus、Graphite 三者如何拼在一起，并设计高可用、大规模指标采集的监控架构。
- 他不写生产代码，开源贡献以文档为主——入职头几周就给 Grafana 文档提过 PR。
- 业余做硬件小项目并开源电路图：烘干机停机传感器、骂人的「Magic 8 Ball」、在通灵板上拼出推文的机器人。
- 家里用了一整套 Ubiquiti 网络设备，对自己的用途来说明显性能过剩，好处是能暴露大量可拉进 Grafana 的数据。
- 他看重网络设备能否方便地做分段隔离（segment），好把自制 IoT 与家庭自动化流量切出去。

## 导读

这是 Grafana Labs 周五团队介绍系列中的一篇，访谈对象是 Solutions Engineer Ronald McCollam。问答表面上是生活化的，但它准确描述了一类岗位的边界：Solutions Engineer 不写生产代码，产出是「架构方案 + POC 环境 + 文档」，是产品与客户环境之间的翻译层。文中提到的 Grafana / Prometheus / Graphite 三者关系、高可用与大规模采集的架构设计，正是这个岗位的日常命题。读完你能知道这个角色具体交付什么、他为什么说自己「不写生产代码」，以及一个重度折腾硬件的人是怎么把家庭实验室接进 Grafana 的。

---

随着 Grafana Labs 不断壮大，我们希望让你认识那些正在打造你所用功能的团队成员。以下是本周五团队介绍的最新一篇。

## 认识 Ronald！

**姓名：** Ronald McCollam

```
    Grafana Labs Solutions Engineer Ronald McCollam
```

**当前所在地/时区：** 我住在美国马萨诸塞州的波士顿，所以时区是东部时间（Eastern Time）。

**你在 Grafana Labs 做什么？** 我是解决方案工程师（Solutions Engineer），意思是我的工作是和人一起，帮他们理解 Grafana Labs 做的产品，并和他们协作找出监控其环境的最佳方式。这可以是从讲清 Grafana、Prometheus 和 Graphite 之间怎么配合，一直到帮他们设计高可用架构、以及在大规模下采集指标。

说实话这是最好的工作！我能做设计和架构里所有好玩的部分，能搭出 POC 工具和环境，而且总能遇到新问题、体验我们技术的新用法。从不无聊！

> 💡 **译注**：Grafana、Prometheus、Graphite 三者在 2019 年的典型分工是——Prometheus 负责拉取式（pull）指标采集与时序存储，Graphite 负责接收 push 过来的指标（statsd 生态），Grafana 只做查询与可视化，本身不存数据。所谓「怎么拼在一起」，本质是回答数据从哪来、存在哪、谁负责长期保留，以及三者之间的数据源插件该怎么配。这也是解决方案工程师最常被问到的一类问题。

**你参与哪些开源项目？** 我不是全职开发者，所以大多数时候大家并不希望我去写生产代码。:) 但有机会的时候我也会贡献一点！通常是文档（我想我入职头几周就给 Grafana 文档提过一个 PR），偶尔也能找到一些我能帮上忙的地方。

我也出于兴趣折腾小电子项目，并把代码（和电路图）开源出来。最近[我做了个传感器](https://github.com/mccollam/UDLDryerSensor)，烘干机停止运行时它会给我发短信；一个[「Magic 8 Ball」](https://github.com/mccollam/h8ball)，可以显示可自定义的粗鲁留言；还有[一个在通灵板（Ouija board）上把推文拼出来的机器人](https://github.com/mccollam/ouijarobot)。

我不太爱更新，但通常会把这些东西放到 GitHub 或 [Hackaday.io](http://Hackaday.io) 上。

**你的 GitHub 和 Twitter 账号是什么？** GitHub 上是 [mccollam](https://github.com/mccollam)，Twitter 上是 [@RonaldMcCollam](https://twitter.com/ronaldmccollam?lang=en)（不过我很少用，我更爱 Mastodon，在那边我是 [@rm@mastodon.amaseto.com](https://mastodon.amaseto.com/@rm)）。我在 Hackaday 上也是 [ronaldmccollam](https://hackaday.io/ronaldmccollam)，个人主页是（你猜对了）<https://ronaldmccollam.com>。

**你空闲时间喜欢做什么？** 我折腾东西！我很容易无聊——一旦开始理解某个东西怎么运作，它就不再神秘、不再有趣，所以我就得跑去找点新东西玩。（这也是我这么喜欢这份工作的部分原因！）你可以在上面的链接里看到我最近的一些项目。

我最近还开始玩水肺潜水，它把「探索新地方」和「近乎无限的买装备、改装备的能力」结合在了一起，所以我希望能玩上很久。

除此之外，我的社交生活很丰富，所以如果我不是在拆某个东西研究它的原理，那多半是和朋友（两三个）在博物馆、派对或者演出现场。

**你最喜欢的新玩意儿或科技玩具是什么？** 我最近迷上的是一堆 Ubiquiti 的网络设备。对我实际做的事情来说它几乎肯定是性能过剩，但玩起来非常有意思（而且它暴露了大量数据，我可以拉进 Grafana！）。我做了很多自制 IoT 和家庭自动化，所以有一套能让我更容易把这些东西分段隔离的网络设备是件好事。

**最喜欢的冰淇淋口味？** 在店里排到队头之前，我从来不知道自己要点什么——那时候我会慌。但巧克力花生酱永远是安全选择！

**你最近一口气追完的是什么？**《苍穹浩瀚》（*The Expanse*）。我对好的太空歌剧毫无抵抗力。

**你希望拥有（或者已经拥有）什么超级能力？** 我*希望*拥有的超能力是：当有人在网上活该挨揍时，能顺着网线过去给他一拳。但我*实际*拥有的超能力是：一种干到能吸收自身重量五倍液体（的玩笑）的幽默感。

## 总结

- Solutions Engineer 的产出不是代码，而是「讲清产品边界 + 设计架构 + 搭 POC」：这篇文章把这条边界说得很直白——不写生产代码，开源贡献以文档为主。
- Grafana、Prometheus、Graphite 的关系问题是这个岗位的高频入口问题：谁采集、谁存储、谁可视化，在 2019 年的混合栈里经常被混为一谈。
- 他描述的「高可用 + 大规模指标采集」是 Grafana 生态里最难的两块：高可用要靠 Prometheus 双写加远端存储去重（Cortex/Thanos 一类），大规模则受限于单机 Prometheus 的抓取与存储上限。
- 一个容易被忽略的信号：他把自己家里的 Ubiquiti 设备指标接进 Grafana，这类「先用自己环境验证」的习惯，正是解决方案工程师做 POC 的常规路径。
