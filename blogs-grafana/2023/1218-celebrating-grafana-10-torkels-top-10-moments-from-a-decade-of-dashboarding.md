# 庆祝 Grafana 10：Torkel 眼中十年仪表盘生涯的十个高光时刻

> 原文标题：Celebrating Grafana 10: Torkel’s top 10 moments from a decade of dashboarding
> 原文链接：https://grafana.com/blog/celebrating-grafana-10-torkels-top-10-moments-from-a-decade-of-dashboarding/
> 发布日期：2023-06-17

---


## 核心要点

- 今天，Grafana Labs 内部约有 19 个团队专注于 Grafana 的改进与创新，更不用说项目已有近 2000 位贡献者
- 感觉观众里已经有 20% 在用 Grafana，而项目才推出几个月
- 我记得自己站在阿姆斯特丹 GrafanaCon 的观众面前——那是个非常漂亮的场地——并把所有人都请上台：那时我们几乎装不下全部员工，我们当时只有 20 到 25 个人！
- 2013 年发布这个开源项目后的几个月内，很明显它引起了人们的共鸣
- SpaceX 首次让 Falcon 9 火箭着陆时，发布了一段宣传视频（见下文），我们看到 Grafana 被用在那座大型控制中心里

## 导读

Grafana 的创造者 Torkel Ödegaard 永远不会忘记 2015 年第一届 GrafanaCON——那时他在纽约市的会场里，向观众分享了一些重大消息。「我会永远记得自己站在台上宣布我们刚刚达到 12,000 个实例，还特别自豪，因为那时我们才开始统计这些数字几个月，」Torkel 说；他也在 2014 年与联合创始人 Raj Dutt、Anthony Woods 一起创办了 Grafana Labs。「我完全不知道接下来八年会发生什么。」（全文分 11 个小节展开。）

---

快进到 6 月 12 日至 14 日全球直播的 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)，值得庆祝的事更多了：目前全球有超过 120 万个活跃的 Grafana 实例，每天约有 2000 万用户在用 Grafana 可视化数据。

随着 Grafana 10 在 [GrafanaCON 2023](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=celebrating-grafana-10-torkels-top-10-moments-from-a-decade-of-dashboarding&plcmt=in-text)上发布，今年标志着这个开源项目的一个重要里程碑；它始于 2013 年 12 月 Torkel 的第一个 commit。随后他在 GitHub 上连续 14 天提交代码，从此再没回头。今天，Grafana Labs 内部约有 19 个团队专注于 Grafana 的改进与创新，更不用说项目已有近 2000 位贡献者。而 Torkel 一直与他们并肩活跃在一线。

「我在 Grafana 上工作了很长时间，但这段经历不可思议。某种意义上，很多事没怎么变。我几乎每天醒来都在做 Grafana——修 bug、看 PR、审 issue，」他说。另一方面，「事情的规模发生了巨大变化，社区的成长也远超我曾经的想象。」

在这里，他用第一人称，罕见地停下来回顾过去十年中一些最难忘的时刻与开发细节——正是它们造就了这个被全世界使用的、事实上的数据可视化平台。

> 💡 **译注**：Torkel 在文中说的「instances」（实例）与「users」（用户）要分开看：**active instances** 指正在运行的 Grafana 进程数（一个公司可能只跑一两个，但服务上千人），而 **users** 指使用这些实例看数据的人。因此「120 万实例 / 2000 万用户」不是同一维度的指标，前者衡量部署广度，后者衡量人的覆盖面。这也解释了为什么 Grafana 早期会为「12,000 个实例」如此自豪——在一个需要自行部署的开源项目里，这个数字直接等同于「有多少组织选择信任它」。

下图示意 Grafana 十年演进中，本文提到的几个关键节点与版本号：

```
2013 ─┬─ 首个 commit（12 月），连续 14 天提交
      │
2014 ─┼─ Grafana 1.0 · Graphite 查询编辑器 · Monitorama 演讲
      │  （会上宣布全职做 Grafana）
      │
2015 ─┼─ 首届 GrafanaCON（纽约）· 12,000 实例
      │
2016 ─┼─ SpaceX Falcon 9 控制中心出现 Grafana
      │
2018 ─┼─ GrafanaCON 阿姆斯特丹（全员约 20-25 人上台）
      │
2021 ─┼─ Grafana 8.0 state timeline 面板
      │  Grafana 8.1 渐变配色（gradient color scales）
      │
2022 ─┼─ Grafana 9.0 Prometheus / Loki 查询构建器
      │
2023 ─┴─ Grafana 10 · 导航重构（面包屑）· 120 万实例 / 2000 万用户
```

可以看到一条清晰的规律：**版本号约以每年一个大版本推进，而「人」的规模变化远大于功能数量变化。**

## 1. Grafana 的早期采用（2014）

监控社区从一开始的反应就非常热烈。Twitter 和 GitHub 上充满了喜爱。2013 年发布这个开源项目后的几个月内，很明显它引起了人们的共鸣。这一点在我第一次在我当时工作的电商公司里介绍 Grafana 时变得格外明显。突然间各个团队都开始用它，它如此彻底地改变了人们的工作方式。每周五我们有全员会议，各团队展示他们在做什么，而他们普遍用 Grafana 来展示性能变更的影响，或基于用户行为的变更所带来的影响。他们能在图表中测量并看到信息，于是在公司使用 Grafana 的几个月内，一切都变得更有数据导向。看到团队工作方式的这种变化发生得如此之快，真的非常非常令人兴奋。这也让我更清楚地意识到，这确实可能成为一件了不起的事。

## 2. 参加 Monitorama（2014）

我参加的第一届 Monitorama，大概是项目首次发布后四个半月。我受邀在大会最后一天演讲，而那时监控听众对 Grafana 已经充满兴奋与喜爱。那场活动极其友好，社区反馈充满爱意。感觉观众里已经有 20% 在用 Grafana，而项目才推出几个月。那确实是一个关键时刻，让我对自己辞职全职投入 Grafana 的决定更有信心——我就是在那个大会上宣布这件事的。

## 3. 看 SpaceX Falcon 9 着陆（2016）

SpaceX 首次让 Falcon 9 火箭着陆时，发布了一段宣传视频（见下文），我们看到 Grafana 被用在那座大型控制中心里。那时 Grafana 与 Grafana Labs 的旅程还很早期，而这是一个非常激动人心的时刻，因为我一直密切关注那个过程——毕竟我是个太空迷。几周后，微软也发布了一段展示水下数据中心的视频，里面同样有 Grafana 仪表盘，很酷。看到[真实世界中的 Grafana](https://grafana.com/blog/2022/12/30/grafana-dashboards-in-2022/?pg=celebrating-grafana-10-torkels-top-10-moments-from-a-decade-of-dashboarding&plcmt=in-text)总是很有趣，无论是在客户电话会议里他们演示自己搭的仪表盘，还是看 Grafana 用户通过添加各种 hack、或用 text 面板配合自定义面板与插件，把仪表盘系统推到多远。

## 4. 在阿姆斯特丹举办 GrafanaCON（2018）

我记得自己站在阿姆斯特丹 GrafanaCon 的观众面前——那是个非常漂亮的场地——并把所有人都请上台：那时我们几乎装不下全部员工，我们当时只有 20 到 25 个人！我只记得这场大会是一次巨大成功，是（截至那时）我们办得最好的一次线下活动。让每位员工都上台，并为到场人数之多感到惊讶——这给了我非常积极、自豪的感觉，也让我对未来充满兴奋。

## 5. 给可视化加上颜色渐变（Grafana 8.1，2021）

在功能层面，我在 Grafana 里非常喜欢的一个能力是[渐变配色标尺](https://grafana.com/blog/2021/09/10/new-in-grafana-8.1-gradient-mode-for-time-series-visualizations-and-dynamic-panel-configuration/?pg=celebrating-grafana-10-torkels-top-10-moments-from-a-decade-of-dashboarding&plcmt=in-text)。我对那种有强烈视觉钩子或亮点的可视化非常执着。你可以让折线或柱状图基于阈值呈现渐变。没有多少仪表盘工具或可观测性工具支持这种级别的配色标尺控制，所以我挺自豪你能在 Grafana 里做出这样的酷东西。你可以指定一套配色标尺，而同一套标尺特性在很多不同可视化里都通用，比如 table 面板与 stat 数值。

## 6. 重构 Grafana 导航（Grafana 10，2023）

我们对 Grafana 10 中作为默认上线的新导航非常兴奋。在所有界面上都有一致的面包屑，是我多年来一直思考并想推动的特性。我和负责导航的团队一起参与了这个特性的设计与开发。我非常激动和高兴，我们终于对导航与页面布局做了一次大重构。

## 7. 打造 state timeline 面板（Grafana 8.0，2021）

[state timeline 面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/state-timeline/?pg=blog&plcmt=body-txt)是我们在 Grafana v8 中加入的特性，我认为它非常有用。它也是人们设计仪表盘时可能不太会想到的东西。它既支持随时间变化的字符串值，也能应用于时间序列，并基于阈值把时间序列切成一个个独立的区块。于是，与其盯着一堆曲线，你可以非常清楚地看出某个特定数值范围或某条特定时间序列在何时是好的、何时是坏的。这类时间线是一种非常强大的可视化，我觉得很多人会忽略它。

## 8. 推出查询构建器（Grafana 1.0，2014；Grafana 9.0，2022）

[Graphite 查询编辑器](https://grafana.com/docs/grafana/latest/datasources/graphite/query-editor/?pg=blog&plcmt=body-txt)在 Grafana 第一个版本里就有，而我认为它在强大与易用方面至今无人能及。从 1.0 版起它基本没变，只有些小改进。我仍然认为它是所有时间序列数据库中最强大、最易用的查询构建器。与此相承，我另外最喜欢的特性是[Prometheus](https://grafana.com/blog/2022/07/18/new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/?pg=celebrating-grafana-10-torkels-top-10-moments-from-a-decade-of-dashboarding&plcmt=in-text) 与 [Grafana Loki](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=celebrating-grafana-10-torkels-top-10-moments-from-a-decade-of-dashboarding&plcmt=in-text) 的新查询构建器，这两个我本人也参与了。它们更复杂，因为 Loki 与 Prometheus 的查询语言更复杂，但仍然非常强大，让你可以在完全不懂语法的前提下用 UI 创建查询。而且它们也很独特——没有别的 Prometheus 查询构建器像 Grafana 里这个一样。

## 9. 以数据之名选择简约设计（2015；Grafana 1.0）

与 Kibana 相比，Grafana 的面板非常干净简单——当时 Kibana 每个面板上有五个按钮。我从一开始就把它们去掉了，因为当你把仪表盘挂到电视墙上，或只是在屏幕上看着它时，我希望它有一种非常干净的观感。有些遗留系统只是把图表的 PNG 图片渲染进网格，因为它们是图片，所以上面没法放按钮。所以我想模仿那种干净的观感，让编辑操作更多是「按需出现」。我们很早就决定优先考虑美学，而 Grafana 背后的设计哲学就是一种「不挡道」的极简观感——不干扰数据本身。

## 10. 与开源社区一起工作（2013 年至今）

这段旅程中最令我难忘的是社区。大多数时候——尤其是早期，但我想多年来也是如此——提 bug 的人几乎总是对这个项目充满感激。即使他们发现了不工作的东西，通常也非常支持。当然偶尔也会有些捣乱的人，但绝大多数人在提 issue 时也会顺便感谢这个项目。这让开源工作成为如此有回报的体验——即便是在挣扎中的人，也能看到这种感激。

## Grafana：一切是如何开始的

[GrafanaCON 2023 开幕主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)（可按需观看）以一段记述 Grafana 项目及其开源社区历程的视频开场。一部更长的纪录片将于今年晚些时候发布。

想了解更多关于最新大版本的内容，请看我们[近期的 Grafana 10 博客文章](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=blog&plcmt=body-txt)，并按需观看 GrafanaCON 议程[「深入 Grafana 10」](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与仪表盘的最简单方式。我们有慷慨的永久免费额度，以及适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 今天，Grafana Labs 内部约有 19 个团队专注于 Grafana 的改进与创新，更不用说项目已有近 2000 位贡献者
- 感觉观众里已经有 20% 在用 Grafana，而项目才推出几个月
- 我记得自己站在阿姆斯特丹 GrafanaCon 的观众面前——那是个非常漂亮的场地——并把所有人都请上台：那时我们几乎装不下全部员工，我们当时只有 20 到 25 个人！

**行文脉络**

- 1. Grafana 的早期采用（2014）
- 2. 参加 Monitorama（2014）
- 3. 看 SpaceX Falcon 9 着陆（2016）
- 4. 在阿姆斯特丹举办 GrafanaCON（2018）
- 5. 给可视化加上颜色渐变（Grafana 8.1，2021）
- 6. 重构 Grafana 导航（Grafana 10，2023）
- 7. 打造 state timeline 面板（Grafana 8.0，2021）
- 8. 推出查询构建器（Grafana 1.0，2014；Grafana 9.0，2022）

*（本段由正文结构与核心要点自动整理。）*
