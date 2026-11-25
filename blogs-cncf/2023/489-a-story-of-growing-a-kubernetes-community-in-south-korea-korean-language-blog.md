# 在韩国培育一个 Kubernetes 社区的故事（韩语博客）

> 原文标题：A story of growing a Kubernetes community in South Korea (Korean-language blog)
> 原文链接：https://www.cncf.io/blog/2023/08/17/a-story-of-growing-a-kubernetes-community-in-south-korea-korean-language-blog/
> 发布日期：2023-08-17
> 原文作者：Seungkyu Ahn（Kubernetes Korea Group）

---

## 核心要点

- Kubernetes Korea Group 起步于 2016 年 1 月 9 日的一个 Facebook 群组，最初只有作者和 5 位熟人，第一场 meetup（2016 年 10 月）到场 10 余人。
- 转折发生在 2018 年：3 月 60 余人、8 月 70 余人、11 月突破 300 人；Facebook 群组成员数到 2018 年 11 月已增至 2,260 人。
- 规模超出 meetup 的承载能力后，社区与 OpenInfra 合并办会：2019 年 7 月的「OpenInfra & Cloud Native Days 2019」两天吸引了 800 余人，Dan Kohn 到场做 keynote。
- 疫情两年转为线上：2020 年 10 月「CNCG Seoul 2020」、2021 年 9 月「KCD Korea 2021」，两场都在 1,000 人以上。
- 2023 年 7 月 3 日的 KCD Korea 有 40 位 speaker、37 个 session、940 人到场，场地提前一年签约，8 人团队从当年 2 月开始筹备。

## 导读

这是一篇社区组织者的第一人称复盘，讲一个技术社区怎样从「一个人周末拉群写笔记」长成千人规模的大会。它给出的不是方法论清单，而是一串可以核对的时间点和人数：10 人 → 60 人 → 300 人 → 800 人 → 1,000 人。真正值得读的是规模变化背后的几个动作：把 meetup 升级成 conference、与 OpenInfra 联合办会、加入 CNCF 的社区组计划、把线下转成线上再转回线下。想在任何地方从零做技术社区的人，可以把这篇当参照系。

---

Kubernetes Korea Group 社区最早是 2016 年 1 月 9 日以一个 Facebook 群组的形式创建的。2015 年参加 OpenStack Summit 时，我看过 CoreOS 的 Tectonic 演示——看到用 Tectonic 可以很方便地在裸金属服务器上装好 Kubernetes，我就照着装了一遍。折腾了一个星期总算装上了，可接下来要弄懂 Kubernetes 的运行原理就很难了。一个人学下去太吃力，于是我周末建了这个社区，这就是 Kubernetes Korea Group 的起点。最初只有 5 位认识的同事。因为没人写文章，几乎全程都是我一个人把当时学到的东西整理成文。

那时我是 OpenStack Korea User Group 的 organizer，经常组织社区的 meetup 活动，多少有些经验。所以 2016 年 10 月，我们办了第一场 Kubernetes Meetup。当时来了 10 余人，其中大多数人从没用过 Kubernetes。我们把用 Tectonic 装好的 Kubernetes 集群展示出来，互相分享了 Kubernetes 的概念和简单用法。之后在 2016 年 12 月、2017 年 4 月又接连办了 meetup，但参加者仍然只有 20 余人。技术分享几乎都得由我来讲——在韩国，大家对 Kubernetes 的了解还是很少。

然后从 2018 年开始，奇怪的是参加的人突然多起来了。2018 年 3 月的 meetup 来了 60 余人，同年 8 月 70 余人，年底 11 月则有 300 余人参加。当然，2018 年 11 月的 meetup 办成了一整天（1 Day）的活动，场地更大、session 也更多，但当初完全没想过能聚起这么多人。

从下面这张 Facebook 上 Kubernetes Korea Group 的会员增长曲线可以看到，会员数从 2018 年 3 月起急剧上升。

![Kubernetes Korea Group 会员数增长曲线（2017–2018）](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194640.839.png)

*Kubernetes Korea Group 会员数增长曲线（2017–2018）*

![2018 年 11 月的 Meetup – Seungkyu Ahn](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194645.516.png)

*2018 年 11 月的 Meetup – Seungkyu Ahn*

2019 年 4 月的 meetup 上，MS Korea 邀请到 Brendan Burns，我们也有了他亲自分享的环节。

![2019 年 4 月的 Meetup – Brendan Burns](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194649.875.png)

*2019 年 4 月的 Meetup – Brendan Burns*

到这时，meetup 这种形式已经容纳不下这么多参加者了。于是我们和 OpenInfra 一起把活动升级成 conference，场地也换成了能容纳 1,000 人左右的规模。结果在 2019 年 7 月，我们办了两天（2 Days）的「OpenInfra & Cloud Native Days 2019」，800 余人到场。当时 Dan Kohn 也来到韩国做了 keynote。

![2019 年 7 月的 Meetup – Dan Kohn](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194653.780.png)

*2019 年 7 月的 Meetup – Dan Kohn*

2019 年 12 月，CNCF 主办的 Kubernetes Seoul Forum 也办了起来。我以 Program Committee 的身份参与，负责挑选 session；也就是那时从 Dan 那里听说了 CNCG（Cloud Native Community Group）计划，并加入其中。

> 💡 **译注**：文中提到的 CNCG（Cloud Native Community Group）是 CNCF 面向本地社区的一个计划，作用不是给钱，而是给「身份与接口」：加入后本地社区可以用 CNCF 的品牌与活动模板，能直接对接 CNCF 的员工、讲师与 KubeCon 的社区资源，也更容易被写进 CNCF 的社区地图。对一个从 Facebook 群组长起来的社区来说，这一步的意义在于把「一群人的兴趣小组」变成「有正式通道的社区组织」——这也是文章里从 meetup 升级到 conference 之后，作者要专门提一笔的原因。

其实我和 Dan Kohn 第一次见面是在 2017 年 5 月的「OpenStack Summit In Boston」。当时 Dan 正在筹备 CNCF，为了借鉴 OpenStack 的经验来到波士顿，他和我以及几位同事一起吃了午饭，聊了韩国的 OpenStack 社区是如何活跃起来的。之后韩国有活动时我也会邀请他，一起交流——现在再也没法和他说上话了，实在太遗憾。

2020 年和 2021 年因为 Covid-19，活动通过 KCD 主页改为线上举办。由 Kubernetes Korea Group 主办：2020 年 10 月以「CNCG Seoul 2020」的名义，2021 年 9 月以「KCD Korea 2021」的名义，两场活动都有 1,000 人以上参加。

COVID-19 进入稳定期后，2022 年我们又和 OpenInfra 一起筹备了大型活动。2022 年 11 月以「OpenInfra & Cloud Native Day 2022」为名在 Coex Grandballroom 举办。Priyanka Sharma 以「Make Cloud Ubiquitous」为主题做了视频 keynote。36 个 session 围绕多种 Cloud Native 技术做了分享，现场有约 1,000 人以上参加。

![Kubernetes Korea Group 历年活动时间线（2016–2023）](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194657.996.png)

*Kubernetes Korea Group 历年活动时间线（2016–2023）：每场活动的日期、形式与参加人数*

不久前的 2023 年 7 月 3 日，「Kubernetes Community Days & OpenInfra, Ceph Day Korea 2023」KCD Korea 活动在去年同一间 COEX GrandBallroom 举办。共有 40 位 speaker、37 个 session，940 人到场。这次活动的 keynote 由 Keith Chan（CNCF China Director）以「CNCF Report」为题发表，为活动增色不少。为了这次活动，场地在一年前、也就是去年年初就提前签了约，筹备工作由 8 个人从今年 2 月做起——这绝不是什么轻松的活动。每年都有同样的感受：筹备时累到不想再来一次，可活动结束之后又因为那份成就感，开始准备明年的活动。

最后，再次感谢为这次活动辛苦付出的 KCD Korea Organizers，以及给予了大量帮助的 Audra Montenegro 和 Sue Chang。

![2023 年 7 月的 KCD Korea – Keith Chan](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194702.784.png)

*2023 年 7 月的 KCD Korea – Keith Chan*

![2023 年 7 月的 KCD Korea – Seungkyu Ahn](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194707.062.png)

*2023 年 7 月的 KCD Korea – Seungkyu Ahn*

![2023 年 7 月的 KCD Korea – Seungkyu Ahn、Keith Chan、Sue Chang](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194712.261.png)

*2023 年 7 月的 KCD Korea – Seungkyu Ahn、Keith Chan、Sue Chang*

![2023 年 7 月的 KCD Korea – SKTelecom Booth](https://www.cncf.io/wp-content/uploads/2023/08/pasted-image-0-2023-08-23T194717.100.png)

*2023 年 7 月的 KCD Korea – SKTelecom Booth*

---

## 总结

- **社区的增长不是线性的，而是有触发点**：前两年（2016–2017）一直停在 10–20 人，2018 年三个月内从 60 跳到 300。作者没有解释全部原因，但可以看出「持续办活动」是前提——没有前两年的积累，2018 年的爆发也不会落到这个社区头上。
- **规模会倒逼形式变化**：meetup 装不下就升级成 conference，`1 Day`、`2 Days`、换更大的场地、和 OpenInfra 联合办会，每一步都是被人数推着走的，而不是先规划好再执行。
- **线上不是降级**：2020、2021 两场线上活动都做到 1,000 人以上，说明社区的核心资产是「人 + 议题」，不是「场地」。
- **办大会的真实成本在场地与筹备周期**：场地提前一年签约、8 人团队筹备 5 个月、40 位 speaker、37 个 session，这些数字比「热情」更能说明千人级 KCD 的门槛。
- **社区组织者的角色很具体**：从写第一篇笔记、自己顶下技术分享，到进 Program Committee 选 session、对接 CNCF 计划——个人角色的变化和社区的成长是同一条曲线。
