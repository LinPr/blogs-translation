# 认识 Grafana Labs 团队：Cortex maintainer Peter Štibraný！

> 原文标题：Meet the Grafana Labs team: Cortex maintainer Peter Štibraný!
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-cortex-maintainer-peter-tibran/
> 发布日期：2020-03-14

---

## 核心要点

- Peter Štibraný 是 Grafana Labs 的软件工程师，所在团队同时维护 Cortex、Loki 和 Prometheus。
- 他近期的主要工作是改进 Cortex 的 **blocks storage**，目标是让 Cortex 更易运行、更具成本效益。
- 正因为这项贡献，他刚被推选为 **Cortex maintainer**。
- 开源贡献上他主要投入 Cortex，也少量参与 Loki；加入 Grafana Labs 之前，他的开源贡献「非常零散」。
- 他住在丹麦哥本哈根北部的 Lyngby，时区 CET（GMT+1）。

## 导读

这是一篇团队人物速写，属于 Grafana Labs 周五例行的人物介绍。它不提供技术方案，但能回答一个具体的背景问题：2020 年推动 Cortex blocks storage 的维护者是谁、他平时在什么代码库里干活。读完你会知道 Cortex / Loki / Prometheus 三个项目在这一时期由同一个团队交叉维护，也能顺带看到一位远程优先公司的工程师如何安排专注时间。

---

随着 Grafana Labs 不断成长，我们希望你能认识那些正在打造你所用产品的团队成员。以下是本周五团队人物介绍的最新一期。

## 认识 Peter！

**姓名：** Peter Štibraný

（原文此处为 Peter Štibraný 的照片）

**当前所在地/时区**

我是一个斯洛伐克侨民，住在丹麦哥本哈根北部的 Lyngby。我的时区是 CET（GMT+1）。

**你在 Grafana Labs 做什么？**

我是负责 [Cortex](https://github.com/cortexproject/cortex)、[Loki](https://github.com/grafana/loki) 和 [Prometheus](https://github.com/prometheus) 的团队成员。这段时间我主要在改进 Cortex 的 blocks storage，这应该能帮助 Cortex 更易于运行、也更具成本效益。由于最近的 Cortex 工作，我刚被推选为 Cortex maintainer，听起来很激动人心（对吧？），不过我还在琢磨这个角色实际意味着什么。

> 💡 **译注**：Cortex 早期用的是基于 chunks 的存储（指标按时间窗口切成 chunk 存进对象存储，索引放在单独的 index 服务里）。blocks storage 换成了 Prometheus 2.x 那种 TSDB block 布局：每个 block 自带 `index` 和 `chunks` 目录，查询方可以直接用 Prometheus 的查询引擎读。之所以说「更易运行、更省成本」，是因为它砍掉了独立的 index 集群与 chunk 缓存层这一整套额外组件，对象存储的读写模式也更简单——这也是后来 Mimir 直接沿用这套设计的起点。

**你为哪些开源项目做贡献？**

我主要给 [Cortex](https://github.com/cortexproject/cortex) 做贡献，也少量参与 [Loki](https://github.com/grafana/loki/)。在加入 Grafana Labs 之前，我对开源项目的贡献非常零散。

**你的 GitHub 和 Twitter 账号是？**

[github.com/pstibrany](https://github.com/pstibrany)，以及 [twitter.com/pstbrn](https://twitter.com/pstbrn)。

**空闲时间你喜欢做什么？**

每天练 40 个小时……或者说，运气好的话大概 20 分钟。我喜欢吹我的半音阶和全音阶口琴。目前我正在啃 Max de Aloe 那本半音阶口琴教材，同时为 [Tomlin Harmonica school](https://tomlinharmonicaschool.com) 的「Advanced Beginner」结业测试练习。等到太晚、不方便打扰邻居的时候，我会学一点乐理、听 [Sticky Notes 播客](https://joshuaweilerstein.com/stickynotes)，或者追一下[寻找第九行星](https://www.youtube.com/watch?v=2UZKME9WP9M)的最新消息。

**你最喜欢的新玩意或科技玩具是什么？**

最近我和女儿一直在用 Lego Boost 套装搭各种机器人，特别有意思！除此之外，我其实不太迷科技玩具或小玩意。电子节拍器算吗？（当然算……1… 2… 3… 4…）

**写代码时你怎么进入「心流」？**

一个人待在家里、没有任何干扰，是非常好的工作方式。我不需要做什么特别的事来进入心流……一旦开始处理一个定义清晰的问题，我就能一直专注到它被解决（或者我放弃 😆）。

**你工作中最棒的部分是什么？**

最棒的是做人们喜欢用的项目。在我看来，每个加入 Grafana Labs 的人都曾把 Grafana 和某个监控工具搭配使用过，并且喜欢那种体验。我也是如此，而现在能把这些项目当成全职工作来做，是很大的荣幸。

当然还有我们这些了不起的同事——能从世界各地招人是件很棒的事！（不过我们不常见面就不那么棒了，但这就是远程工作者的生活。）

**你最喜欢的食物是什么？**

嗯，三文鱼三明治？我女儿极度讨厌三文鱼，所以我们之间是长期的战争。:)

**你最近一口气追完的是什么？**

我最近重看了 *Detectorists*，一部很可爱的英国电视喜剧。就像该剧作者说的：「千百万人都有爱好，在不感兴趣的人看来枯燥无味，但正是这些爱好让他们活得起劲。」在这部剧里，这个爱好是金属探测。最后一季里还有「Bat Action Trust——24 小时蝙蝠热线」。我很容易就能和剧中好几个角色产生共鸣。😀

- 「他们太怪了，你为什么跟他们混在一起？」
- 「他们不怪。」
- 「不，他们怪，他们是怪胎。」
- 「我喜欢他们，他们是我的朋友。」

**你希望拥有（或者已经拥有！）什么超能力？**

我希望我能把时间放慢。我做的每件事似乎都比我预期的要久得多，所以如果我能把时间放慢，就能扯平了。对吧？哦等等……

**你最近从人生清单上划掉的一件事是什么？**

大概是一年前报了一所线上口琴学校。清单上的下一项是和其他人一起玩音乐……不确定我能从哪挤出时间，但在我脑子里想想就很兴奋。😀 然后再和交响乐团合作一次，不过在那真正发生之前我需要大量练习。

---

## 总结

- **这篇文章的价值在于定位人而不是讲技术**：如果后续要读 Cortex blocks storage 的设计讨论或 PR，作者名字会反复出现。
- **三个项目由同一个团队维护**：Cortex、Loki、Prometheus 在 2020 年的 Grafana Labs 内部是同一批人交叉投入，这解释了为什么 Loki 的标签模型与 Prometheus 如此接近。
- **blocks storage 是 Cortex 走向「易运维」的分水岭**：砍掉独立 index 集群是它后来能撑起 Mimir 的前提。
- 读这类人物稿时注意：它只反映 2020 年 3 月的状态，Cortex 后来的走向（捐给 CNCF、分叉出 Mimir）不在文中，不要据此推断现状。
