# 认识 Grafana Labs 团队：Robert Milan

> 原文标题：Meet the Grafana Labs Team: Robert Milan
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-robert-milan/
> 发布日期：2019-11-16

---

## 核心要点

- Robert Milan 是 Grafana Labs 的软件工程师，负责 Hosted Metrics 的 Graphite 平台，核心组件是 **Metrictank**。
- Metrictank 的定位是「drop-in 的 Graphite 替代品」，工作范围覆盖 ingest、storage、querying 全链路，还包括 Kafka 与 Cassandra 的升级。
- 他同时是 Metrictank、carbon-relay-ng、tsdb-gw 三个开源项目的贡献者。
- 他在 GMT+2 到 GMT+8 之间移动办公，2019 年 11 月起在阿尔巴尼亚地拉那（Tirana）待数月。
- 业余时间做纪录片和剧集、跑公园和河边，并在缓慢开发给独立电影人用的免费录音软件。

## 导读

这是一篇典型的团队访谈（Friday team profile），回答的是「在这个公司里具体是谁在维护哪一块基础设施」。它的技术信息不多，但有两处值得注意：一是 Metrictank 这类「兼容 Graphite 协议、但后端换成自研存储」的路线，说明 Grafana Labs 在 2019 年同时押注 Prometheus 和 Graphite 两条指标栈；二是工程师横跨 ingest/storage/query 三段并参与 Kafka、Cassandra 升级，这在当时的团队规模下意味着很宽的责任边界。读完之后你能大致感知这家公司当时的技术债和人员密度。

---

随着 Grafana Labs 不断成长，我们希望你能认识那些正在打造你所使用的东西的团队成员。以下是本周五团队档案的最新一期。

## 认识 Robert！

**姓名：** Robert Milan

**当前所在地／时区：** 写这篇的时候我在巴黎（CEST / GMT+2），但昨天我在阿尔巴尼亚的地拉那（Tirana）。我通常在 GMT+2 到 GMT+8 之间移动（从西欧到菲律宾，以及中间所有地方），不过从 11 月起我计划在地拉那待几个月。

**你在 Grafana Labs 做什么？** 我负责我们的 [Hosted Metrics Graphite 平台](https://grafana.com/products/cloud?pg=meet-the-grafana-labs-team-robert-milan&plcmt=in-text#features)。它的核心是 Metrictank，一个 drop-in 的 Graphite 替代品。不过我的工作也延伸到所有支撑这套平台运转的基础设施和应用，它们负责让数据流过 ingest、storage 和 querying。我还参与了我们 Kafka 和 Cassandra 的升级。

**你为哪些开源项目做贡献？** 我参与 [Metrictank](https://github.com/grafana/metrictank)、[carbon-relay-ng](https://github.com/grafana/carbon-relay-ng)、[tsdb-gw](https://github.com/raintank/tsdb-gw)，以及一些私有仓库。

**你的 GitHub 和 Twitter 账号是什么？** GitHub 是 [robert-milan](https://github.com/robert-milan)。我知道，非常有创意。Twitter 是 [@robtherambler](https://twitter.com/robtherambler?lang=en)。

**空闲时间你喜欢做什么？** 我把很多空闲时间花在媒体制作和跑步上。我刚完成一部纪录长片，目前在做一部关于刻板印象的剧集。我也喜欢在公园里或沿河边跑步。这两件事占了我很多时间，但我也会尽量留一些给个人的技术项目。我一直在很缓慢地做一个给独立电影人用的免费软件，让他们能在中央控制的位置上用 lav 麦克风配合手机录音。也就是帮那些没有预算的人拿到还过得去的音频（他们买不起昂贵的无线音频设备／录音机）。我也很喜欢摄影。最近我迷上半夜在城市里游荡，长时间曝光拍建筑，或者拍水面上方的任何东西。哦，当然，我还到处旅行。

**你喜欢在安静中写代码，还是耳机里放音乐／环境音，还是周围有人说话？** 我喜欢一个人写代码，这样就不必用耳机听音乐。我写代码的时候周围有人说话会非常分心，但音乐能把一切串起来。

**最喜欢的冰淇淋口味？** 全部（除了榴莲）！我爱冰淇淋。:)

**你最近一次刷完的剧是什么？** *The Boys*。

**空格还是 Tab？** 这是个陷阱题，因为即使是用 Tab 的人，也应该把环境配置成把 Tab 转成空格。

---

## 总结

- 关键事实是 Metrictank 的定位：它对外兼容 Graphite 的查询与写入协议，所以已有 Graphite dashboard 和客户端可以不改就切过去，这大幅降低了迁移成本。
- 这套平台的运维复杂度不在应用层，而在支撑链路——Kafka 做写入缓冲、Cassandra 做索引与元数据存储，两者升级都需要专门投入，这是自建大规模指标平台绕不开的成本。
- 文章人名与链接都是真实可查的（GitHub `robert-milan`、Twitter `@robtherambler`），但内容属于人物侧写而非技术文档，不要从里面推断产品能力。
- 团队档案类文章的时效性极强：2019 年的组织分工到后来很可能已经变化，引用时注意标注时间。

> 💡 **译注**：文中说的 "drop-in 的 Graphite 替代品" 值得展开一句——Graphite 生态里客户端和 dashboard 都是围绕 `carbon`（写入）和 `graphite-web`（查询渲染）的接口长出来的，Metrictank 保留了这两层协议，只把底下的存储换成基于分区的时序存储，所以用户「什么都不用改」就能拿到更好的横向扩展能力。这也是为什么作者的工作会横跨 ingest（carbon-relay-ng）、storage（Metrictank + Cassandra）和 querying 三段——它本质上是在替换一整套栈，而不是换一个数据库。
