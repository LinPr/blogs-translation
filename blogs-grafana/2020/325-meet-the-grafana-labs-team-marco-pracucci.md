# 认识 Grafana Labs 团队：Marco Pracucci

> 原文标题：Meet the Grafana Labs Team: Marco Pracucci
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-marco-pracucci/
> 发布日期：2020-01-11

---

## 核心要点

- Marco Pracucci 是 Grafana Labs 的软件工程师，隶属 Prometheus、Cortex、Loki 团队，当前重心是让 Cortex 在自建机房和云上都好运行、好扩展。
- 他主要向 Cortex 与 Thanos 两个项目贡献代码，只在 Loki 上做零散的随手修补。
- 他正在和社区成员一起给 Cortex 引入基于 Prometheus TSDB block 的新存储引擎，实现直接建立在 Thanos 之上，目标是在大规模运行时降低运维成本。
- 这套跨社区复用的关系是双向的：Cortex 借 Thanos 快速落地 block 存储，反过来又能把改进回贡给 Thanos。
- 他住在意大利里米尼（Rimini）附近的小镇，骑车可达海边与山丘；业余时间在地下室的小作坊做木工，去年夏天做了一台弹珠台。

## 导读

这是一篇团队档案式的访谈，回答的是「Cortex 背后是谁在做、他正在改什么」。核心信息不在人物八卦，而在一个具体的工程动向：2020 年初 Cortex 正从旧的 chunk 存储切向基于 Prometheus TSDB block 的存储，且实现路径是复用 Thanos 的代码。读完你会知道这条技术路线为什么同时牵动 Cortex 和 Thanos 两个社区，也会顺带看到 Grafana Labs 工程师日常产出开源代码的方式——不是单点提交，而是在两个项目之间来回搬。

---

随着 Grafana Labs 不断壮大，我们希望你能认识那些正在打磨你所使用产品的团队成员。以下是新一期周五团队档案。

## 认识 Marco！

**姓名：** Marco Pracucci

**目前所在地 / 时区：** 我住在意大利里米尼（Rimini）附近的一个小镇。骑车就能到海边，也能到周围的山丘，这让它成为一个非常舒服、安静的住处。

**你在 Grafana Labs 做什么？** 我是 Prometheus、Cortex 和 Loki 团队的软件工程师。目前我的重心是让 Cortex 在自建机房（on premise）和云上都易于运行和扩展。

**你参与哪些开源项目？** 我主要向 [Cortex](https://github.com/cortexproject/cortex) 和 [Thanos](https://github.com/thanos-io/thanos) 贡献代码，偶尔在 [Loki](https://github.com/grafana/loki) 上做几次随手修补。

具体来说，我目前正与社区的其他成员一起，为 Cortex 引入一套基于 Prometheus TSDB block 的新存储引擎，它将让你能够大规模运行 Cortex，同时降低运维成本。这套新存储引擎的实现基于 Thanos，这也是我目前把时间分摊在 Cortex 与 Thanos 两个社区的原因。

> 💡 **译注**：Cortex 早期的 chunk 存储要把索引写进 DynamoDB / Bigtable 这类 KV 后端、把数据块写进对象存储，等于维护两套后端；换成 TSDB block 之后，索引和样本一起按 block 落进对象存储，成本和运维面都缩小了。选择直接复用 Thanos 而不是另写一套，是为了不必重新解决「对象存储上的 block 怎么做全局查询视图」这个已经被 Thanos 解决过的问题——代价是两个项目的代码与发布节奏从此绑在一起。

我个人对 Cortex 这项正在进行的工作以及两个社区之间的交叉协作非常兴奋。一方面，把 Thanos 用进 Cortex 让我们能快速推进 block 存储的实现；另一方面，我们也有机会把增强提案回贡（backport）到 Thanos 里。我预期两个社区都会从中受益匪浅。

**你的 GitHub 和 Twitter 账号是？** 我在 [Twitter](https://twitter.com/pracucci) 和 [Github](https://github.com/pracucci) 上都是 "pracucci"。我在 Twitter 上相当活跃，那也是我唯一使用的社交媒体。欢迎在那里找我：我的私信是开放的。

**空闲时间你喜欢做什么？** 我有两个年幼且非常闹腾的孩子，还有一份全职工作，所以空闲时间被压缩到极限。不过我很享受木工：我在地下室有个小作坊，时不时做一些木质玩具。去年夏天我做了一台弹珠台。

**最喜欢的冰淇淋口味？** 嘿，我是意大利人。冰淇淋对我来说是件严肃的事。对我来说关键不是口味，而是原料的品质；只要原料好，从水果到奶油我都能享受。

**你最近一口气追完的是什么？** Netflix 上的 *Umbrella Academy*。我通常不太喜欢超级英雄题材，但这部剧的角色写得太好了，我看得很享受。推荐！

**你最近从人生清单上划掉的一件事？** 多年来我一直告诉自己降噪耳机卖得太贵、不值那个钱，结果我买了一副……现在再也回不去了。:)

我在完全安静的环境里效率最高——理想状态下什么都不戴——但当这不可能时，我现在有了一个好工具，能帮我在工作时进入「心流」。

---

## 总结

- **这篇的价值是技术动向而非人物介绍**：真正可用的信息是 Cortex 在 2020 年初切向 TSDB block 存储，且实现基于 Thanos。
- **跨项目复用是双向收益**：Cortex 借 Thanos 省掉了从零实现 block 存储的时间，Thanos 则从 Cortex 的规模化场景里获得改进输入。
- **不要把「基于 Thanos」理解成「依赖 Thanos 部署」**：这里复用的是库与 block 格式层面的实现，Cortex 仍是独立运行的单体/微服务系统。
- **人物档案类文章的正确读法**：跳过生活问答，盯住「你参与哪些开源项目」这一段，那里通常藏着路线图。
- 一句话：这是一份 2020 年初 Cortex 存储引擎换代的侧写。
