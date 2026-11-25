# 托管自建 Git 服务 Gitea：Grafana Cloud 的全新集成

> 原文标题：Managed self-hosted Git service Gitea with the new integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/managed-self-hosted-git-service-gitea-with-the-new-integration-for-grafana-cloud/
> 发布日期：2022-03-18

---

## 核心要点

- Grafana Cloud 新增 Gitea 集成，开箱即用，无需自己写采集配置就能把自建 Git 服务的指标接进 Grafana。
- 前提是 Gitea 1.16：这个版本新增了一批分析类指标，能反映最活跃的仓库和最常用的 issue 标签。
- 集成自带一块看板，分 **General** 和 **Changes** 两行：前者看总量，后者只看新增。
- **Changes** 行能直接回答三个问题：上周哪个仓库新开 issue 最多、全站带 `bug` 标签的 issue 有多少、团队最忙的是哪一周。
- 想知道「最忙的一周」怎么来的：选预置区间 `Previous week`，把聚合间隔设成 1 天，就能同时得到按天聚合和周总量。

## 导读

这是 Grafana Cloud 集成系列的一篇短公告：对象是 Gitea——一个用 Go 写的自建 Git 服务，除了版本控制还带 issue、wiki、代码审查等协作功能。文章只讲两件事：为什么值得监控 Gitea（1.16 新增的分析指标让它从「只能看健康度」变成「能看使用模式」），以及自带看板的 General / Changes 两行分别怎么用。读完之后你会知道这块看板能回答哪些问题，以及怎么用 Grafana 的区间设置把「团队最忙的一周」这类问题算出来。

---

今天我又带来一个可用于 [Grafana Cloud](https://grafana.com/products/cloud/) 的集成。Grafana Cloud 是我们的可观测性平台，用 [Grafana](https://grafana.com/oss/) 把你的指标、日志和追踪汇聚到同一个屋檐下。

这次要介绍的是如何把 Grafana 与 [Gitea](https://gitea.io/en-us/) 配合使用。Gitea 是一个开源的 forge 软件包，用于托管软件开发版本控制。它使用 Git，同时提供缺陷跟踪、wiki、代码审查等协作功能。对于需要管理 Git 仓库的人来说，它是个很好的选择。

## 基础

指标可以作为一种重要信号，在预判和隔离服务故障或性能问题方面不可或缺。不过指标还有另一个重要用途：分析。

最近发布的 Gitea 1.16 引入了新的分析类指标，可以反映最常用、最活跃的仓库和 issue 标签。我们觉得这是个好时机，为你提供一块看板，帮助你发现性能问题、理解 Gitea 的使用模式。

Grafana 看板长这样：

![Gitea 集成看板：上半部分是 General 行（实时用户、仓库数、issue 数、CPU/内存），下半部分是 Changes 行（各仓库新增 issue、bug 标签统计）](https://a-us.storyblok.com/f/1022730/f146185145/screenshot0.png)

**General** 行集中了所有主要统计，帮你跟踪实时用户数、仓库数以及打开/关闭的 issue 数。CPU 和内存使用率这类关键指标也在其中，用于性能监控。

**Changes** 行里看到的不是总量，而是 Gitea 各项统计的新增部分。这让你可以：

- 了解指定时间段内每个仓库新开了多少 issue（比如找出上周 issue 最多的仓库）
- 观察所有仓库里带「bug」标签的 issue 一共有多少
- 判断团队最忙的是哪一周。（想看效果的话，选 Grafana 的预置区间 `Previous week`，把聚合间隔设为 1 天。这样你会同时得到按天聚合的数据和整周的总量。）

> 💡 **译注**：为什么这块看板要把「总量」和「增量」拆成两行？因为这两类指标回答的是不同的问题，而且在同一条查询里混用会失真。总量（General）适合看**健康度与规模**——用户数、仓库数、issue 存量，曲线缓变、适合判断趋势；增量（Changes）适合看**节奏与异常**——某个仓库上周突然冒出 50 个新 issue，这件事在总量曲线上几乎看不出来，但在按天聚合的增量上是一个很尖的峰。Grafana 的 `Previous week` 加 1 天聚合，本质上就是让人用「时间窗口 + 聚合粒度」两个旋钮，把存量视角临时切成流量视角。

## 开始使用

Gitea 集成现已对 Grafana Cloud 用户开放。

如果你还没在用 Grafana Cloud，我们提供慷慨的永久免费额度和适配各种场景的套餐——[立即免费注册](https://grafana.com/auth/sign-up/create-user)！这是上手指标、日志、追踪和看板最便捷的方式。想进一步了解 Grafana Cloud 与 Gitea 的监控和告警，可以[查阅我们的文档](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-kafka/)，或者加入 Grafana Community Slack 的 #integrations 频道。

后续我们会继续推出如何用好 Grafana Cloud 集成的内容，也欢迎告诉我们你想看到什么。你可以在[Community Slack](https://grafana.slack.com/archives/C02258LJ6HY) 上和 Cloud Integrations 团队聊聊。

---

## 总结

- **这次集成的真正前提是 Gitea 1.16。** 没有那批新增的分析类指标，看板只能看 CPU、内存、仓库数这类「服务活着吗」的信号；有了它才能回答「大家在怎么用」。
- **General 与 Changes 是同一份数据的两副镜片。** 总量看规模与健康度，增量看节奏与异常；判断「哪个仓库最近问题集中」这类问题必须看增量。
- **看板的可用性来自 Grafana 的区间语义。** `Previous week` + 1 天聚合同时给出按天明细和周总量，不需要写两条查询。
- **适用边界很清楚：** 这是面向自建 Gitea 的托管集成，开箱即用；如果你用的是 GitHub、GitLab 或 Bitbucket，它帮不上忙。
- **一句话概括：** 一个版本（1.16）补齐了分析指标，一块看板把「服务是否健康」和「团队在用哪些仓库」这两类问题放进了同一个页面。
