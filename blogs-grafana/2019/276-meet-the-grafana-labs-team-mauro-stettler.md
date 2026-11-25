# 认识 Grafana Labs 团队：Mauro Stettler

> 原文标题：Meet the Grafana Labs Team: Mauro Stettler
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-mauro-stettler/
> 发布日期：2019-10-12

---

## 核心要点

- Mauro Stettler 是 Grafana Labs 的高级软件工程师，日常以写后端服务为主，偶尔也做 Ops/DevOps 的活。
- 他的开源贡献主要落在 [Metrictank](https://github.com/grafana/metrictank) 项目，也参与 [tsdb-gw](https://github.com/raintank/tsdb-gw) 与 [carbon-relay-ng](https://github.com/grafana/carbon-relay-ng) 等周边服务。
- 他常驻巴拉圭（UTC-4），写作这篇访谈时人在台北（UTC+8），跨时区是远程团队的常态。
- 自由时间他喜欢长途摩托旅行，已骑过亚洲、非洲、南美的不少国家，也偏爱雨林。
- 他靠健身让自己「进入状态」：身体越疲惫，头脑反而越平静专注。

## 导读

这是 Grafana Labs 周末团队介绍系列中的一篇，形式是一份短问答，没有技术论证，价值在于侧面记录 2019 年这家公司的工程文化与人员构成。读完你能知道 Metrictank 这条时间序列后端链路当时由谁在维护、远程团队如何跨越 UTC+8 与 UTC-4 的时差协作，以及一位后端工程师平时把精力放在哪些开源项目上。如果只想找结论，一句话：这是一篇人物小传，不必从中寻找产品结论。

---

随着 Grafana Labs 不断壮大，我们希望你认识那些正在打造你所用产品的团队成员。以下是本周五团队介绍的最新一篇。

## 认识 Mauro

**姓名：** Mauro Stettler

*Grafana Labs 高级软件工程师 Mauro Stettler*

**当前位置/时区：** 我现在在台北（UTC+8），但大部分时间住在巴拉圭（UTC-4）。

**你在 Grafana Labs 做什么？** 我一天中大部分时间在写后端服务，偶尔也做一些 Ops/DevOps 的事。

**你参与哪些开源项目？** 我的贡献大多给了 [Metrictank 项目](https://github.com/grafana/metrictank)，也有一部分给了我们的辅助服务，比如 [tsdb-gw](https://github.com/raintank/tsdb-gw) 和 [carbon-relay-ng](https://github.com/grafana/carbon-relay-ng)。

> 💡 **译注**：Metrictank 是 Grafana Labs 早期自研的时间序列存储，也是托管 Grafana Cloud 的指标后端，它把 Graphite 风格的碳数据链路（carbon-relay-ng 负责转发与分片、tsdb-gw 负责写入网关）与基于分片的 TSDB 结合起来。理解这条链路，才能明白为什么这篇访谈里的三个项目其实是同一套系统的三段。

**你的 GitHub 和 Twitter 账号是？** GitHub 是 [replay](https://github.com/replay)，Twitter 是 [r3pl4y](https://twitter.com/r3pl4y)。（我在 Twitter 上不太活跃，基本只看别人的帖子。）

**空闲时间你喜欢做什么？** 长途摩托旅行。我已经骑过亚洲、非洲和南美的不少国家。我也喜欢雨林，觉得在那里永远不会无聊，因为可看的动植物实在太多了。在巴拉圭的家里时，我也很享受每天去健身房。

**写代码时你会做什么来「进入状态」？** 我觉得运动对我帮助很大，能让我静下来、只专注一件事。身体越累，脑子反而越平静、越专注。

**空格还是 Tab？** 当然是空格！

**你希望拥有（或者已经拥有）什么超级能力？** 一天 48 小时！

## 总结

- 这是一篇团队介绍，不含产品发布或技术方案，主要信息是人员分工与开源项目归属。
- Metrictank、tsdb-gw、carbon-relay-ng 三个项目由同一批人维护，对应 Grafana Cloud 指标链路的不同环节。
- 跨时区（UTC+8 / UTC-4）在此不是特例而是日常，远程办公是这家公司的默认工作方式。
- 访谈里没有任何版本号、性能数字或路线图信息，不要把它当作技术决策的依据。
- 阅读这类文章的正确姿势是当成「人」的索引：想知道某个子系统当时谁最熟，从这里能找到名字。
