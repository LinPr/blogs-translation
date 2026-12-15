# ClickHouse 在 FOSDEM 2025：演讲、技术与社区晚宴

> 原文标题：ClickHouse at FOSDEM 2025: talks, tech, and a community dinner
> 原文链接：https://clickhouse.com/blog/clickhouse-at-fosdem-2025
> 发布日期：2025-02-25
> 原文作者：Tyler Hannan

---

## 核心要点

- ClickHouse 在 **FOSDEM 2025** 派出多名团队成员赴布鲁塞尔，带来 **3 场**演讲，主题从全新 **JSON 数据类型**到数据库 fuzzing 的困难。
- Robert Schulze 讲的是新 JSON 类型：**真正的列式存储** + 支持**动态变化的数据结构** + 对单个 JSON 路径的快速查询，背后是 [RFC #54864](https://github.com/ClickHouse/ClickHouse/issues/54864) 与 `Variant`(#58047)、`Dynamic`(#63058)、JSON(#66444) 三个实现 PR。
- Pedro Ferreira 讲了 **3 年**数据库 fuzzing 经验，并介绍新 fuzzer **BuzzHouse**（首个迭代 [#71085](https://github.com/ClickHouse/ClickHouse/pull/71085)）：fuzzer 的简单设计决策，直接决定了它能发现哪类问题。
- Alexey Milovidov 展示了 [reversedns.space](https://reversedns.space/)——一张**大规模 rDNS 映射**，做法本身不难，难的是过程中的大量异常与趣事。
- 三场演讲的录像都已公开，另有一场布鲁塞尔的社区晚宴。

## 导读

这是一篇会议 recap：ClickHouse 在 2025 年 FOSDEM 上讲了什么、讲者是谁、录像和资料在哪。三条主线分别对应 ClickHouse 当年最重要的三个工程方向——半结构化数据的原生存储、数据库的可靠性测试、以及对海量网络数据的建模能力。如果你只关心技术内容，第一节的 JSON 类型和第二节的 BuzzHouse 是唯二值得点开录像的部分；其余是社区活动记录。

---

今年，ClickHouse 在 FOSDEM 2025 上表现亮眼：多位团队成员前往比利时，多场演讲覆盖了从强大的新 JSON 数据类型到数据库 fuzzing 挑战的各类话题。如果你没能到场（或者只想看个回顾），以下是布鲁塞尔发生的事。

## FOSDEM 是什么？

给不熟悉的人介绍一下：**FOSDEM**（Free and Open Source Developers' European Meeting，自由及开源开发者欧洲会议）是世界上最大的开源会议之一。每年有成千上万的开发者、工程师和开源爱好者聚集到布鲁塞尔，分享知识、展示项目、展开深入的技术讨论。这里是开源软件与创新相遇的地方，深度技术演讲是常态。

而今年，ClickHouse **得到了充分展示**。

## ClickHouse 的演讲

### 我们如何为 ClickHouse 打造一个强大的新 JSON 数据类型

JSON 支持是 ClickHouse 用户的热门话题，在 FOSDEM 上我们分享了所构建的**新 JSON 数据类型**的细节。这场演讲覆盖了**为什么**要引入它、它**与传统 JSON 处理方式的差异**，以及用户能期待什么样的性能收益。如果你要处理大规模半结构化数据，这是必看的一场。

**讲者：** Robert Schulze

**摘要：** JSON 已成为现代数据系统中处理半结构化和非结构化数据的通用语言。无论是在日志与可观测性场景、实时数据流、移动应用存储，还是机器学习流水线中，JSON 灵活的结构都使它成为跨分布式系统采集与传输数据的首选格式。

在 ClickHouse，我们早就认识到无缝 JSON 支持的重要性。但 JSON 看似简单，要在大规模下高效利用它却带来了独特的挑战。在这场演讲中，我们将讨论如何为 ClickHouse 构建一个强大的新 JSON 数据类型：真正的列式存储、支持动态变化的数据结构，并且能够极快地查询单个 JSON 路径。

相关链接：

* [RFC: Semistructured Columns #54864](https://github.com/ClickHouse/ClickHouse/issues/54864)
* [Implement Variant data type #58047](https://github.com/ClickHouse/ClickHouse/pull/58047)
* [Implement Dynamic data type #63058](https://github.com/ClickHouse/ClickHouse/pull/63058)
* [Implement new JSON data type. #66444](https://github.com/ClickHouse/ClickHouse/pull/66444)

<iframe width="768" height="432" src="https://www.youtube.com/embed/JohjugQedSk?si=6jBEdh9MHSoAP7yA" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

> 💡 **译注**：这里列出的四个链接不是随便附的资料，而是一条清晰的实现路径：先有 RFC 定义「半结构化列」的语义边界，再有 `Variant` 解决「同一列可以是多种类型之一」，`Dynamic` 解决「类型要到写入时才确定」，最后 JSON 类型把两者组合起来。理解这个顺序很关键——JSON 类型不是给 `String` 加了个解析器，而是在类型系统层面把「结构未知但需要列式存储」这件事做成了原生能力，这也是它比 `JSONExtract*` 函数快得多的原因。

### 给数据库做 fuzzing 很难

数据库的可靠性与安全性始终是重要优先级，而 fuzz 测试是发现隐藏 bug 的一种手段。但事实证明，**给数据库做 fuzzing 很难**。这场演讲深入探讨了 fuzz 测试的复杂之处、为什么传统方法对数据库不一定奏效，以及哪些策略能提升有效性。如果你对数据库内部机制或安全感兴趣，这场就是为你准备的。

**讲者：** Pedro Ferreira

**摘要：** 在过去 3 年给数据库做 fuzzing 之后，我认识到 fuzzer 上一些简单的设计决策，会影响到它究竟能发现哪些问题。在这场演讲中，我想谈谈其中一些决策。举例来说，我会讨论 BuzzHouse 的设计——一个用于测试 ClickHouse 的新数据库 fuzzer。

相关链接：
[First iteration of Buzzhouse #71085
](https://github.com/ClickHouse/ClickHouse/pull/71085)

<iframe width="768" height="432" src="https://www.youtube.com/embed/CW4Ntdtp7lg?si=8zlyBIg8xzXiecCF" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

### rDNS Map：互联网在你手中

反向 DNS（rDNS）是一个常被忽视、但理解互联网结构时非常有力的工具。这场演讲探讨了我们如何**大规模地映射 rDNS 数据**，以及它对网络监控、安全研究、甚至性能优化为什么有用。

**讲者：** Alexey Milovidov

**摘要：** 我做了张 rDNS 地图，放在 https://reversedns.space/ ，我想讲讲它是怎么来的。这件事本身不难，但过程中有大量不寻常又有趣的东西。

<iframe width="768" height="432" src="https://www.youtube.com/embed/0hDOr9Pp1-4?si=ppV4bjsQUqxwz6b8" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 以社区晚宴收尾

当然，没有社区时间的 ClickHouse 活动是不完整的。一整天的演讲之后，我们在布鲁塞尔与社区成员聚在一起吃晚饭、喝点东西。这是一次认识用户、讨论数据库内部机制、在美食与美酒间交换想法的机会。如果你在场，感谢你的参与！如果不在，希望下次能见到你。

与此同时，欢迎来 [Slack](https://clickhouse.com/slack) 加入我们，或者给 [ClickHouse 仓库](https://github.com/ClickHouse/clickhouse)点个 star。

## 一些照片

![FOSDEM_Robert.png](https://cms.clickhouse-dev.com:1337/uploads/FOSDEM_Robert_7ae18824d8.png)

![FOSDEM_Pedro.png](https://cms.clickhouse-dev.com:1337/uploads/FOSDEM_Pedro_281eabed62.png)

![FOSDEM_Alexey.png](https://cms.clickhouse-dev.com:1337/uploads/FOSDEM_Alexey_f71f4433fb.png)

![FOSDEM_Room_Full.png](https://cms.clickhouse-dev.com:1337/uploads/FOSDEM_Room_Full_42d27aab9b.png)

![FOSDEM_Dinner_Venue.jpg](https://cms.clickhouse-dev.com:1337/uploads/FOSDEM_Dinner_Venue_2d60dbbefb.jpg)

![FOSDEM_Dinner_Full.jpg](https://cms.clickhouse-dev.com:1337/uploads/FOSDEM_Dinner_Full_bbae49afa6.jpg)

---

## 总结

- 三场演讲对应三条工程主线：**JSON 原生类型**（半结构化数据的列式存储）、**BuzzHouse**（数据库可靠性测试）、**rDNS 地图**（海量网络数据建模）。
- JSON 类型的价值在类型系统层，而不是解析函数层：`Variant` + `Dynamic` 的组合让它能同时支持结构未知与列式压缩。
- fuzzing 的关键洞察是「fuzzer 的设计决策决定了它能发现的问题类别」——这解释了为什么通用 fuzzer 在数据库上效果有限。
- 所有录像都在正文里可直接播放，资料链接（RFC、PR）也都给了，适合当作 ClickHouse 2025 年技术方向的索引来用。
- 这是社区活动 recap，不含新功能公告或版本号，实际信息量集中在两场技术演讲的摘要里。
