# 走近 Grafana Pyroscope 背后的四个人：Christian、Cyril、Dmitry 和 Ryan

> 原文标题：Meet the minds behind Grafana Pyroscope: Christian, Cyril, Dmitry, and Ryan
> 原文链接：https://grafana.com/blog/meet-the-minds-behind-grafana-pyroscope-christian-cyril-dmitry-and-ryan/
> 发布日期：2023-03-24

---

## 核心要点

- 这篇是 Grafana Pyroscope 四位核心成员的问答：Pyroscope 创始人 Dmitry Filimonov、Ryan Perry，以及 Phlare 技术负责人 Cyril Tovena、Christian Simon。
- 背景是 Grafana Phlare 与 Pyroscope 于 2023 年 3 月合并为 Grafana Pyroscope，两支团队正式合流为一条持续剖析（continuous profiling）产品线。
- 四人进入可观测性的路径各不相同：Dmitry 招了零编程经验的 Ryan，Cyril 被 CTO Tom Wilkie 招去做 Cortex，Christian 因 Kubernetes 的复杂度转向可观测性。
- 合并后最被看重的是「把持续剖析带进 Grafana Cloud」，让更多开发者用上 profiling，而不是各自维护两套实现。
- 文中也记录了他们的个人侧面：Raspberry Pi 手工、国际象棋、卢浮宫修票机、办了 15 年的本地音乐节。

## 导读

这是一篇人物访谈，价值不在技术细节，而在解释一件事：两个持续剖析项目为什么会合到一起，以及合并后由谁负责。四位受访者分别是 Pyroscope 的两位创始人和 Phlare 的两位技术负责人，他们谈了自己如何进入可观测性领域、对合并最期待什么，以及一些与技术无关的爱好。读完之后你会知道 Grafana Pyroscope 不是「又一个 profiling 后端」的重新包装，而是两条独立实现路线的团队合并。

---

把四位才华横溢的技术头脑的机智、智慧和古怪幽默凑在一起，会得到什么？答案是一场出人意料地热闹的问答。

随着 [Grafana Pyroscope](https://github.com/grafana/pyroscope?pg=blog&plcmt=body-txt) 从 [Grafana Phlare 与 Pyroscope 的合并](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt)中诞生，是时候*真正*认识一下这两个持续剖析项目背后的人了。为此，我们把 Pyroscope 的创始人 Dmitry Filimonov 和 Ryan Perry，以及 Phlare 的技术负责人 Cyril Tovena 和 Christian Simon 请到一起，做了这场轻松的对话。

四位聊了是什么把他们吸引到这些项目上，以及他们对即将到来的合并有多兴奋。他们也分享了一些关于个人生活的有趣细节（以及各自的超能力愿望）。

## 你最初是怎么进入可观测性领域，又是什么吸引了你？

**Dmitry：** 这一切要从很多年前我有幸招 Ryan 进来做他的第一份软件工程师工作说起。我们很快发现彼此都对「软件性能的细枝末节」有共同热情，也发现作为队友我们很互补。

**Ryan：** 哈哈，没错！我在可观测性领域的起点要归功于 Dmitry——我当时不知怎么说服了零编程经验的他招我进来。从那以后，无论在个人层面（一起环游世界）还是职业层面（一起研究如何用持续剖析优化软件），我们都走过了一段疯狂的旅程。

**Cyril：** 我是被 [Grafana Labs CTO] Tom Wilkie 招来做 Cortex 的。有个有趣的故事：和 Tom 的面试快结束时，因为我之前做的是电子游戏，他问我：「最好的驾驶类电子游戏是什么？答错就不录你。」Tom 是个十足的车迷，而我不是。我说了「Need for Speed」，但还是被录用了。

加入 Grafana Labs 之后，我爱上了 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，也爱上了分布式系统本身。在 Loki 上工作时，我对性能变得着迷，总想让它尽可能快、尽可能高效。

**Christian：** 印象里我从很早就在折腾 Linux，但 Kubernetes 带来的复杂度把我带进了可观测性的世界。加入 Grafana Labs 后，我先做 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)，后来又和 Cyril 一起做 Loki。我很喜欢用 pprof 能得到的洞察，也看到了 [Phlare](https://grafana.com/oss/phlare/?pg=blog&plcmt=body-txt) 的潜力，于是抓住机会，和我这位好朋友一起踏上这段冒险。

## Pyroscope 与 Phlare 合并，你最期待的是什么？

**Dmitry：** 我非常期待把我们的专长与资源结合起来，做出一个更强大、更顺滑的可观测性方案。我们两个团队之间的协作已经证明是有成果的。

**Ryan：** 看到我们的项目随着时间推移越来越趋同，这感觉很棒。我很兴奋能一起把用户服务得更好，并在剖析技术领域创造新的可能。

**Cyril：** 我觉得最好的部分是我们两个项目方向一致，并且有机会把持续剖析集成进 Grafana Cloud，从而为用户提供更完整的可观测性体验。

**Christian：** 让我兴奋的是我们拥有的关注度（mind share），我认为我们有一个极好的机会把 profiling 带给更多开发者。

> 💡 **译注**：这里说的「合并」不是收购，而是两个开源项目的代码与团队合流：Pyroscope 原本是独立的持续剖析产品，Phlare 是 Grafana Labs 基于 Loki 架构自研的同类项目。合并的现实考虑是——两者解决的是同一个问题（低开销、可长期保留的 CPU/内存剖析数据采集与查询），各自维护一套存储与查询引擎是重复投入；合流后 Pyroscope 成为 Grafana 的持续剖析产品名，Phlare 这个名字不再独立演进。

## 有什么关于你自己、或者我们可能不知道的个人爱好？

**Dmitry：** 我喜欢用 Raspberry Pi 和 Arduino [做点酷东西](https://www.instagram.com/string.art.bird/)。我也喜欢英式喜剧、Ryan 永远记不住名字的小众音乐（再说一遍，是 [UK garage](https://en.wikipedia.org/wiki/UK_garage)，Ryan！），以及一堆其他又酷又宅的东西。

**Ryan：** 自从在 Netflix 上看了《The Queen's Gambit》，我就对国际象棋上瘾了，无论是看别人下还是学策略。我也是个游戏节目狂热爱好者，最近刚完成了我的[游戏节目首秀](https://youtu.be/_fBYMxxxewQ?t=324)。这是我走向真人秀之路的第一步——我有点不太好意思承认，那在我的遗愿清单上排得挺靠前。

**Cyril：** 大约 16 年前，我在巴黎卢浮宫修售票打印机，用来付工程学院的学费。同一时期我也在[法国]议会修部长们的工作站。这么说吧，如果哪天我们在饭局上一起喝杯酒，我有些相当难以置信的故事可讲。

另外，我有一个双胞胎姐姐。我为她非常骄傲。她是一名全科医生，把一生都献给了帮助别人。

**Christian：** 过去 15 年，我一直和朋友在家乡组织一个小型音乐节。

此外，我父亲对木工的热情传给了我。现在，不忙音乐或写代码的时候，你通常能看到我在做定制木家具，或者抡着锤子敲点什么。

## 如果你能拥有一种超能力，会是什么，为什么？

**Ryan：** 瞬间移动。我可以在伦敦、奥克兰、法国，以及团队其他成员所在的任何地方之间立刻往返。这会让协作更好，也能省下大量通勤时间（不过我会想念那些里程积分）！

**Dmitry：** 如果我能加速、减速甚至暂停时间——这对调试和优化复杂系统会极其有用！而且我还能多出些时间练习棋艺，好打败 Ryan。

**Cyril：** 我会回到过去。我想修正自己过去犯的错误，或者单纯重温某个特别的时刻。

**Christian：** 因为我不信任自己搞时间旅行，我退而求其次，选飞行。

## 敬请期待

希望你喜欢认识 Grafana Pyroscope 背后的这几位主脑！随着 Dmitry、Ryan、Cyril 和 Christian 继续同行，敬请期待更多令人兴奋的进展。在我们把 Phlare 和 Pyroscope 合并为新的 Grafana Pyroscope 的过程中，这几位会继续推进剖析技术的前沿，并为 Grafana 社区交付强大的可观测性方案。

---

## 总结

- **这是一次团队合流，不是产品换名**：Pyroscope（创始人 Dmitry、Ryan）与 Phlare（技术负责人 Cyril、Christian）合并为 Grafana Pyroscope，两条实现路线收敛成一条。
- **合并的技术理由是去重**：两个项目解决同一个问题——低开销采集、长期保留、可查询的持续剖析数据；继续各维护一套存储与查询引擎属于重复投入。
- **目标是「让更多开发者用上 profiling」**：Christian 明确把「mind share」和「把 profiling 带给更多开发者」列为最期待的事，路径是通过 Grafana Cloud 集成。
- **四人的技术底色解释了合并的可行性**：Dmitry/Ryan 深耕剖析采集与性能，Cyril/Christian 深耕 Loki、Mimir 这类可扩展分布式存储，正好覆盖 profiling 后端的两半。
- **访谈不作为技术依据**：这篇没有任何配置、性能数字或版本信息，涉及 Pyroscope 具体用法请查官方文档。
