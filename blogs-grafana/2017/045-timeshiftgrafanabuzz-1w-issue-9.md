# timeShift(GrafanaBuzz, 1w) 第 9 期：Grafana 4.4.3 与 Prometheus 新查询编辑器首秀

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 9
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-9/
> 发布日期：2017-08-19

---

## 核心要点

- Grafana v4.4.3 发布，属于 4.4.x 系列的补丁级更新，完整 changelog 在社区站点。
- PromCon 2017 慕尼黑站上，Grafana 的 Carl Bergquist 首次公开演示了**尚未发布**的 Prometheus 查询编辑器：语法高亮、函数文档、自动补全三项编辑期能力，是 Grafana 当时转发量最高的一条推文。
- 三项能力都发生在浏览器里，改的是「写 PromQL 时看不看得见」，查询本身仍由 Prometheus 在服务端求值，Grafana 不存指标。
- 同期团队在斯德哥尔摩集中做 v5.0 的 UX，本期的编辑器首秀正是那批工作的对外露头。
- 社区侧三条线索：Wikimedia 公开的实时指标站、用 InfluxDB 造 annotations 的短文、以及 Telegraf + InfluxDB + Grafana 监控 LizardFS 的完整链路。
- 本周 MVC 是 ericslaw，他的第一个公开 PR 只是修了 templating 文档里一个坏链接——本期想说的是这类小改动同样重要。

## 导读

这是 2017 年 8 月第三周的 timeShift 周报，回答的是「这一周 Grafana 发生了什么」。产品上只有一条补丁级新闻：v4.4.3 可下载，没有功能变化。真正的主角是 PromCon 2017 上的那次演示——Grafana 把「写 PromQL 的痛苦」当成产品问题来解决，用语法高亮、自动补全、函数文档把反馈搬进编辑器。读完你会知道这三项能力各自解决什么、为什么它们都只是客户端体验而不会改变查询链路，以及 2017 年 8 月社区在拿 Grafana 接哪些数据源。

---

Grafana NYC 的 Matt 这一周都在斯德哥尔摩，和 Torkel 一起专心做 v5.0。尽管有人提醒过天气不会好，结果却一直很漂亮，给一连串 UX 讨论提供了不错的背景。非常非常期待尽快把我们在做的东西展示出来。

#### 最新发布

Grafana v4.4.3 现在可以下载了。完整[改动记录（changelog）](https://community.grafana.com/t/release-notes-for-grafana-v4-4-x/1650/4?utm_source=blog&utm_campaign=timeshift_8&pg=timeshiftgrafanabuzz-1w-issue-9&plcmt=in-text)请到我们的社区站点查看。

#### Grafana <3 Prometheus

我们自己人 Carl Bergquist 昨天在慕尼黑的 PromCon 2017 上做了分享，介绍了 Grafana 近期的一些特性和增强。

我们也借这个机会，首次展示了**即将推出**的 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-9&plcmt=in-text) 查询编辑器，带了一堆新功能；看起来社区是认可的——事实上这是我们迄今转发量最高的一条推文！

> 我们刚刚在 #PromCon2017 上揭晓了即将推出的 @PrometheusIO 查询编辑器，支持语法高亮、函数文档和自动补全，来看看吧！[pic.twitter.com/7ZD30ltCBi](http://pic.twitter.com/7ZD30ltCBi)
>
> —— Grafana (@grafana) 2017 年 8 月 17 日

这三项能力各自解决的是写查询时的一个具体卡点，而它们都只发生在浏览器里：

![Prometheus 查询编辑器的三项编辑期能力（高亮 / 补全 / 函数文档）与一条查询路径：前面三项都在浏览器里完成，点 Run 之后才是一次发往 Prometheus 的 HTTP 请求，序列返回后由 Grafana 画成面板。](/images/posts/grafana/045-timeshiftgrafanabuzz-1w-issue-9/01-prometheus-editor.svg)

> 💡 **译注**：把「语法高亮、函数文档、自动补全」归到同一类，是因为它们改变的是**编辑时的反馈延迟**，而不是查询能力。2017 年之前写 PromQL，你得记住 `rate()` 接的是区间向量而不是瞬时向量、得知道 `histogram_quantile()` 的签名、得把整套函数清单开在另一个标签页里对着抄；写错之后唯一的结果是面板上一片空白或者一条 400。编辑器把这三件事拉到了敲字的位置，等于把「试错」从一次网络往返压成零成本。但也要看清边界：这三项全是纯前端行为，面板刷新时发出去的 PromQL 一个字符都没变，真正执行 `rate(...)`、真正做 range query 求值的始终是 Prometheus 服务端——所以「编辑器变聪明了」并不等于「查询变快了」，慢查询还是得回到 Prometheus 那边看 `query_range` 的耗时。

#### 博客圈

- [**Wikimedia 指标**](https://grafana.wikimedia.org)：这一周的一条推文让我们想起 Wikimedia 公开的这套指标站，它就是拿 Grafana 搭的。能够实时探索全球第五大网站的性能数据，还挺有意思的。
- [**用 InfluxDB 创建 Grafana Annotations**](https://maxchadwick.xyz/blog/grafana-influxdb-annotations)：Max Chadwick 的一篇短小好文，讲怎么快速把 InfluxDB 配成一个 Grafana annotations 的数据源。
- [**在 Grafana 里看 LizardFS**](https://blog.kruyt.org/lizardfs-in-grafana/)：这篇讲如何用 Telegraf 采集 LizardFS 的指标、存进 InfluxDB，再用作者提供的 dashboard 在 Grafana 里查看。挺利落。

> 💡 **译注**：annotations（注解）和普通面板是两条完全独立的查询路径——面板要的是「一段时间内的序列」，annotations 要的是「某个时刻发生了什么事」。所以它可以接另一个数据源、按另一套查询去捞事件，比如把发布记录、告警、变更单直接标在图上，让「指标为什么在那个点跳起来」有据可查。Max 这篇的价值就在于此：不必等 Grafana 自己产生事件，让 InfluxDB 里已有的业务记录充当时间轴上的标记。

#### 本周最有价值贡献者

本周的 MVC 正好体现了开源软件好在哪儿。

**ericslaw**

过去这一周，ericslaw 向他人生中的第一个公开项目提交了 PR。就个人经验而言，提交 PR 这件事是有点让人发怵的，所以我们很幸运他选的是 Grafana。哪怕是最小的贡献——比如 Eric 修掉了我们 templating 文档里的一个坏链接——影响也是很大的。

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

看来围绕 Prometheus 和 Grafana 的热情，也引起了某位超级英雄的注意。

> 该死。Batman 偷偷溜进了我的某张 @PrometheusIO/@grafana 图表里。#PromCon2017 [pic.twitter.com/IcsiwJOfqW](http://pic.twitter.com/IcsiwJOfqW)
>
> —— Viktor Petersson 🎩 (@vpetersson) 2017 年 8 月 18 日

#### 你觉得怎么样？

又一期结束了。希望你觉着这些周报有价值，也欢迎告诉我们做得如何！在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_8&pg=timeshiftgrafanabuzz-1w-issue-9&plcmt=in-text)发帖。帮我们把它做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_8&pg=timeshiftgrafanabuzz-1w-issue-9&plcmt=in-text)。

---

## 总结

- **本期唯一的产品新闻是补丁**：v4.4.3 属于 4.4.x 的修复版本，4.x 的功能面此时已经冻结，团队的人力压在 v5.0 上。
- **查询编辑器是「编辑体验」而不是「查询引擎」**：高亮、补全、函数文档全在浏览器里跑，PromQL 一字不改地发给 Prometheus，慢查询的锅不在编辑器。
- **发布节奏值得记住**：官方口径是 "coming"，没有给版本号；同一期又说 Matt 在斯德哥尔摩做 v5.0 的 UX——想用上新编辑器，得等一个大版本。
- **annotations 是被低估的能力**：它把「事件」和「指标」放到同一条时间轴上查，且可以用与面板完全不同的数据源，这是当时 Grafana 里少见的跨源关联手段。
- **社区生态的形态**：Wikimedia 的公开指标站、LizardFS 的 Telegraf + InfluxDB 链路，说明 Grafana 在 2017 年已经不只是「给运维看的图」，而是任何有时间的数字都能挂上去的前端。
- 一句话：这一周 Grafana 展示的不是更快的图，而是更少的「查不到为什么」。
