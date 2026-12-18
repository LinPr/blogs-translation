# 认识 Grafana Labs 团队：Cortex 与 Loki 贡献者 Owen Diehl！

> 原文标题：Meet the Grafana Labs team: Cortex and Loki contributor Owen Diehl!
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-cortex-and-loki-contributor-owen-diehl/
> 发布日期：2020-03-07

---

## 核心要点

- Owen Diehl 常驻华盛顿特区（UTC-5），在 Grafana Labs 的 Cortex 与 Loki 团队工作，是 Loki 项目的 maintainer。
- 他的主要方向是「如何查询大数据集」：既有缓存这类常规手段，也有改写查询让它更可并行的非常规手段。
- 一个具体例子是把 **average** 重写成 **sum/count**——平均值不可分段合并，而和与计数可以。
- 他参与了 Loki v1.3 新增的 query frontend 组件、LogQL 查询语言扩展，以及从 Cortex 起家后扩展到 Loki 的 query sharding。
- 他认为这份工作最大的好处是 self-direction：不仅能自主决定怎么解决问题，还能决定去解决**哪些**问题。

## 导读

这是一篇团队人物速写，篇幅短、信息密度集中在技术部分。真正值得读的不是他的业余爱好，而是他描述工作方式时透露的方法论：面对大数据集的查询，第一反应不是加机器，而是看这个查询能不能被拆开、能不能被缓存、能不能换一种等价但可并行的写法。average → sum/count 这个例子几乎可以直接搬到任何聚合系统里。读完你会知道 2020 年前后 Loki 查询侧的关键演进（query frontend、LogQL 扩展、query sharding）分别解决了什么问题，以及这些能力为什么先在 Cortex 落地再回流到 Loki。

---

随着 Grafana Labs 持续成长，我们希望你能认识那些正在做你在用的酷东西的团队成员。来看看最新一期的周五团队档案。

## 认识 Owen！

**姓名：** Owen Diehl

**当前位置/时区**

我住在华盛顿特区（UTC-5）。

**你在 Grafana Labs 做什么？**

我在 Grafana 的 [Cortex](https://github.com/cortexproject/cortex) 和 [Loki](https://github.com/grafana/loki) 团队工作。给不了解的人说明一下，这两个开源项目分别用来通过 metrics 和 logs 监控应用。具体来说，我一直在找查询大数据集的办法。这既包括缓存这类常规手段，也包括更少见的做法，比如把查询重写成更容易并行的形式（也就是说，**average** 可以表达成 **sum/count**）。

**你为哪些开源项目做贡献？**

我主要贡献 Loki 项目，是它的 maintainer。最近我：

- 参与了[新的 query frontend 组件](https://grafana.com/blog/2020/02/05/new-feature-in-loki-v1.3-the-query-frontend/?pg=meet-the-grafana-labs-team-cortex-and-loki-contributor-owen-diehl&plcmt=in-text)
- [扩展了 LogQL](https://grafana.com/docs/loki/latest/logql?pg=meet-the-grafana-labs-team-cortex-and-loki-contributor-owen-diehl&plcmt=in-text) 查询语言
- 参与了「query sharding」，一种把进来的查询重写得更可并行的办法。这项工作从 Cortex 起步，后来扩展到了 Loki。

> 💡 **译注**：`average` → `sum/count` 不只是数学上的等价变形，而是分布式聚合的硬约束。平均值不可结合（combine）：两个分片的平均值再求平均，权重就错了；而 sum 和 count 都是可结合的，各分片算出局部 sum/count 后，在归约层再做一次除法就能得到全局平均值。所以「查询能否并行」很多时候取决于它能不能被拆成一棵可结合的聚合树——这也是 query sharding 这类工作必须改写查询、而不只是增加并行度的原因。

**你的 GitHub 和 Twitter 账号是？**[GitHub 上的 owen-d](http://github.com/owen-d) 和 [Twitter 上的 castle\_vanity](http://twitter.com/castle_vanity)。

**空闲时间你喜欢做什么？**

我喜欢：徒步、打电子游戏、跑步、小型聚会（聊天/吃饭/喝酒）。我希望今年开始弄个菜园！

**写代码时你靠什么进入「心流」？**

我在家里走来走去，自言自语地说我想做的东西。

**你工作中最棒的部分是什么？**

在 Grafana Labs 工作最棒的部分绝对是自主性。我不只在解决问题上有创造力，更重要的是可以决定去解决**哪些**问题。这里的人也不错。；)

**你最喜欢的食物？**

小龙虾（去查查！）。具体说是新奥尔良做法的那种，不过我也很想试试休斯敦的越南风味。

**你最近一口气刷完的是什么？**

Netflix 上的 *Giri-Haji*。

---

## 总结

- **查询优化的顺序是「能不能拆」先于「加多少机器」**：可结合性是并行的前提，先看聚合函数能不能重写，再谈加资源。
- **缓存与改写解决的是不同问题**：缓存挡住重复查询，改写降低单次查询的代价；两者不能互相替代，高频重复与低频重查询要分别处理。
- **能力常常先在 Cortex 成形再回流 Loki**：两者共享同一套查询侧架构思路（frontend 拆分、sharding），所以关注其中一个的演进对另一个有预测价值。
- **别把他的自述当客套**：self-direction 在这里有具体含义——query sharding 这种改造是自下而上发起的，不是排期任务。
- 一句话：这篇速写的技术含量全在「average 可以写成 sum/count」这一句话里。
