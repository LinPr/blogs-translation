# 认识 Grafana Labs 团队：Cyril Tovena

> 原文标题：Meet the Grafana Labs Team: Cyril Tovena
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-cyril-tovena/
> 发布日期：2019-08-17

---

## 核心要点

- Cyril Tovena 是 Grafana Labs 的软件工程师，常驻加拿大蒙特利尔，时区 EST，用 Go 写 Loki 与 Cortex 这类开源分布式系统。
- 他在 Loki 上的主攻方向是性能优化与 LogQL——一门刻意向 PromQL 靠拢的日志查询语言。
- 他也参与 Docker 集成与 promtail（日志采集 agent），并因为 Loki 与 Cortex 共享大量代码而间歇性地向 Cortex 提交改动。
- 业余时间他仍在给 Agones 贡献代码——那是 Kubernetes 上做专用游戏服务器伸缩的方案。
- 编辑器习惯是 tab，但他自己说「幸好有 gofmt，这件事在 Go 里几乎不用操心」。

## 导读

这是 Grafana Labs 每周五团队介绍系列的一篇，对象是当时专注 Loki 的工程师 Cyril Tovena。它本身没有技术论证，但回答了一个对读源码的人有用的问题：Loki 的性能优化、LogQL 和 promtail 这几块代码背后是同一个人，且他同时也在 Cortex 上工作——这解释了为什么 2019 年 Loki 与 Cortex 的很多改动是成对出现的。读完你会知道该关注哪些仓库，以及他与 Kubernetes 游戏服务器项目 Agones 的那层关系。

---

随着 Grafana Labs 不断壮大，我们希望让你认识那些正在打造你所使用的东西的团队成员。以下是本周五团队介绍的最新一期。

## 认识 Cyril！

**姓名：** Cyril Tovena（Grafana Labs 软件工程师）

**当前所在地/时区：** EST，加拿大蒙特利尔。

**你在 Grafana Labs 做什么？** 我是一名软件工程师，负责用 Go 编写的开源分布式系统，例如 [Loki](https://grafana.com/oss/loki) 和 [Cortex](https://github.com/cortexproject/cortex)。

**你参与哪些开源项目？** 我目前聚焦在 [Loki](https://github.com/grafana/loki)——我们受 [Prometheus](https://prometheus.io/) 启发的无索引日志聚合系统。在 Loki 上，我主要做性能优化、LogQL（一门类似 PromQL 的日志查询语言），以及 Docker、promtail 等其他集成。由于 Loki 与 Cortex 共享大量代码，我偶尔也会给 Cortex 贡献代码。剩下的空闲时间里，我会尽量继续为 [Agones](https://agones.dev/site/) 做贡献，那是一个在 Kubernetes 上伸缩专用游戏服务器的方案。

> 💡 **译注**：LogQL 的语法刻意做成 PromQL 的形状——同样的 `{label="value"}` selector、同样的 metric 函数（`rate`、`sum by`），只是数据源从时间序列换成了日志行。这不是巧合，而是为了让人用同一套心智模型在 Grafana 里从指标下钻到日志，也让「把日志聚合成指标」这件事不需要第二套查询语言。理解这一点，才看得懂后面几篇讲的 label 查询与 index 改动为什么值得优化。

**你的 GitHub 和 Twitter 账号是？** GitHub：[cyriltovena](https://github.com/cyriltovena)。Twitter：[@kuqd](https://twitter.com/kuqd?lang=en)。

**空闲时间你喜欢做什么？** 我喜欢和儿子一起玩电子游戏、踢足球。我也喜欢带着我的金毛犬去徒步和滑冰。

**你最喜欢的新玩意儿或科技玩具是什么？** 来 Grafana 工作时我买了台 4K Retina iMac，我非常喜欢在上面工作。

**写代码时你喜欢安静、听音乐、戴耳机听环境音，还是周围有人说话？** 我写代码时喜欢听民谣/独立音乐，它帮我集中注意力，也让我保持好心情。

**你最近一次一口气刷完的是什么？**《怪奇物语》第三季，一周刷完！

**空格还是制表符？** 上帝原谅我，我用惯了 tab。幸好有 gofmt，我们在 Go 里几乎不用操心这个问题。

**你希望拥有（或者已经拥有！）什么超级英雄能力？** 我是爸爸，这就是我的超能力！

## 总结

- 记住这个人名对应的技术面：Loki 性能优化、LogQL、promtail、Docker 集成——本系列的查询优化三篇正是这条线上的产出。
- Loki 与 Cortex 2019 年的改动高度联动，看到 `cortex#1346`、`loki#521` 这类成对 PR 不必意外，那是共享代码库的自然结果。
- LogQL 是「PromQL 形状的日志查询」，这是理解 Loki 查询设计与后续索引演进的起点。
- Agones 是他另一个贡献方向，与可观测性无关，但能看出他在 Kubernetes 生态里的偏好。
- 这类访谈不含技术结论，读它是为了建立「谁在维护哪块代码」的索引，不必从中找性能数字。
