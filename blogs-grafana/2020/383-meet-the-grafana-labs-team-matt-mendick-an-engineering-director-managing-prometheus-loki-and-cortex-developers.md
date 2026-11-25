# 认识 Grafana Labs 团队：Matt Mendick，管辖 Prometheus、Loki 与 Cortex 开发者的工程总监

> 原文标题：Meet the Grafana Labs team: Matt Mendick, an engineering director managing Prometheus, Loki, and Cortex developers
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-matt-mendick-an-engineering-director-managing-prometheus-loki-and-cortex-developers/
> 发布日期：2020-04-04

---

## 核心要点

- Matt Mendick 是 Grafana Labs 的工程总监，负责北美区的后端工程师团队，主战场是 Cortex、Loki、Prometheus 三个开源项目。
- 他对「总监」这份工作的定义是「让别人能把活干好」，而不是自己写代码：公开代码贡献只有修好 Cortex README 里一个坏掉的 logo 图片链接。
- 他加入的两条理由是面试中遇到的人和公司对开源的投入程度——此前他一直是 OSS 的使用者，只能在场外看着 Grafana Labs 这类公司。
- 他的实际产出落在工程效率上：比如想办法让内部云版本发布尽可能省事；这是一个「把团队能力放大」而不是「自己产出代码」的岗位。

## 导读

这是一篇周五例行的人物档案，回答的是「在 Grafana Labs 管一群做 Cortex、Loki、Prometheus 的后端工程师，具体是什么体验」。它不给技术结论，给的是一个管理者的自我定位：目标是把团队的能力放大，代码产出不是他的 KPI。读完你能知道 2020 年 Grafana Labs 北美后端团队的职责边界、一个开源公司里的工程经理怎么理解「贡献」，以及为什么这类访谈值得技术人读——它暴露了开源项目背后的人力组织方式。

---

Grafana Labs 一直在成长，我们希望你认识一下那些正在做你所用东西的团队成员。下面是本周五最新一期团队档案。

## 认识 Matt！

**姓名：** Matt Mendick

**目前所在地 / 时区**

美国纽约州罗切斯特（Rochester, New York），美东时区。

**你在 Grafana Labs 做什么？**

我管理北美的后端工程师团队，他们主要在做 Cortex、Loki、Prometheus 这类开源项目。我的目标是用一切我能想到的方式，让团队能把活干得漂亮。我加入 Grafana Labs 的原因之一是面试过程中遇到的人——我印象非常深，当时就希望自己有运气能和他们一起工作。另外我一直很想为一家如此重度投入开源软件的公司做事：在此之前我只是 OSS 的使用者，只能在场外看着 Grafana Labs 这样的公司。

**你为哪些开源项目做过贡献？**

公开的贡献不多，但我确实合入了第一个 Cortex PR：修好了 README 里一个坏掉的 logo 图片链接 🤓。在幕后，我在和团队一起打磨一些内部流程，比如让我们的内部云版本发布尽可能省事。

> 💡 **译注**：Cortex、Loki、Prometheus 由同一个团队负责，是历史造成的：Cortex 本身就把 Prometheus 的抓取与查询语义搬到了水平扩展的存储层上（multi-tenant、长期保留），Loki 又复用了 Cortex 的分片/多租户架构，只把「指标」换成「日志」。三者的代码、协议和运维模型高度重叠，同一个后端团队维护，人力调度和发布节奏才能对齐——这也是为什么一位工程总监能同时管住三个看起来不相干的项目。

**你的 GitHub 和 Twitter 账号？**

GitHub 是 [mattmendick](https://github.com/mattmendick)，Twitter 是 [@mattmendick](https://twitter.com/mattmendick)。

**业余时间你喜欢做什么？**

我喜欢和妻子、两个孩子待在一起。他们把我搞得很忙，但每一分钟我都很享受。自从开始在家办公，我一直在试着把晚饭提前做好，好给晚上腾出更多家庭时间，这个好处相当实在。可惜对我的睡眠追踪指标不太友好——每周有几天我喜欢早起去 CrossFit 健身房，满足一下自己那点好胜的锻炼需求。

**工作时你怎么进入「心流」状态？**

看心情，我一般偏好安静；安静不奏效（或者做不到）的时候，我会放点重复性很强的音乐。

**你最喜欢的新玩意或科技玩具是什么？**

来 Grafana Labs 没多久，我就对自己的麦克风着迷了——在一个硬表面很多的房间里说话，我不想听起来太空旷。所以现在我也成了视频会议里那种人：支臂上架着一支大麦克风，离脸只有几英寸。我很喜欢 🎙️😄！

**你最近一次刷完的剧是什么？**

我最近用了好几个月把 *Silicon Valley* 看完了——对我来说这已经算刷剧了。

---

## 总结

- **这是人物档案，不是技术文档**：全文没有架构、参数或版本信息，价值在于看一家开源公司怎么组织人力，别指望从里面拿到工程结论。
- **「工程总监」的贡献不体现在 commit 上**：公开代码只有一次 README 修复，真正的交付物是发布流程和团队产出——评估这类角色不能只看 GitHub 贡献图。
- **三个项目同属一个团队不是巧合**：Cortex、Loki、Prometheus 共享抓取语义、分片架构和运维模型，合并管理能减少重复投入；理解这层血缘，才看得懂后来 Cortex 演进为 Grafana Mimir 的路线。
- **注意时效**：这是 2020 年 4 月的团队状态，人员与项目归属此后都变过，引用时不要把当时的组织结构和现在混为一谈。
- 一句话：这篇回答的是「谁在维护你天天用的那套指标与日志后端」，答案是一群被明确要求「把活干好」而不是「把代码写完」的人。
