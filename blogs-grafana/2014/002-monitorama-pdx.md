# Monitorama PDX

> 原文标题：Monitorama PDX
> 原文链接：https://grafana.com/blog/monitorama-pdx/
> 发布日期：2014-05-02

---

## 核心要点

- 作者将飞往波特兰参加 Monitorama PDX，会议最后一天是全天 hackathon，包含 workshop 与闪电演讲。
- 他要在会上讲一场 Grafana workshop，内容覆盖项目背景、demo、使用技巧，以及用 Graphite 的几种有趣方式。
- 由于被加进演讲名单较晚，这一周都在赶制一个公开可访问的 demo 与 playground。
- 会后还会顺路去旧金山短暂停留两天。

## 导读

这是一篇会议行程通报，篇幅很短，没有技术细节。值得留意的只有两点：一是 2014 年 Grafana 的推广方式——作者需要自己搭一个公开 playground 让听众现场试玩；二是 workshop 的提纲，恰好反映了当时 Grafana 的定位：Graphite 的前端与可视化层，而不是独立的时序数据库。读完本文你能知道这场演讲讲了什么、以及当时生态里 Grafana 与 Graphite 的关系。

---

周六我要飞往波特兰，参加一场我期待会很精彩的会议：[Monitorama PDX](http://monitorama.com/)。会议最后一天是全天 hackathon，安排有 workshop 和闪电演讲。我会讲一场关于 Grafana 的 workshop，希望能塞进项目背景、demo、各种技巧与窍门、用 Graphite 的一些有趣方式，以及问答环节。

> 💡 **译注**：2014 年 Grafana 还没有自己的存储：它是一层前端，把查询翻译成 Graphite 的渲染 API 再画图。所以讲「用 Graphite 的有趣方式」并不是跑题，而是当时用 Grafana 的前提——dashboard、模板变量、告警这些能力都建立在 Graphite 的函数与数据模型之上。直到后来 Prometheus、然后 Mimir/Loki 出现，Grafana 才逐步变成与后端解耦的查询前端。

我被加进演讲名单的时间比较晚，所以这一周都在忙着准备一个公开可访问的 demo 和 playground，好让大家都能上手试试 Grafana。

离开波特兰后我会飞往旧金山，短暂停留两天。对接下来这一周无比期待！

我会带很多 Grafana 贴纸和几件 T 恤，记得来找我或者来听 workshop！

---

## 总结

- **这是一则会议通告，不是技术文章**：核心信息是作者将在 Monitorama PDX 讲 Grafana workshop，并顺路去旧金山。
- **workshop 提纲透露了当时的定位**：讲题里同时出现「项目背景」「demo」「用 Graphite 的有趣方式」，说明 2014 年的 Grafana 主要是架在 Graphite 之上的可视化前端，而非自带存储的完整方案。
- **playground 是刚需**：作者提到因为被加进名单太晚，整周都在赶一个公开可访问的 demo 环境——那个年代没有现成的在线试用服务，演示环境得自己搭。
- 阅读价值有限，建议直接跳过；若对 Grafana 早期历史感兴趣，可对照同期的 1.5.x 版本发布说明一起看。
