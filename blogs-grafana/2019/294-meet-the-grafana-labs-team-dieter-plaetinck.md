# 认识 Grafana Labs 团队：Dieter Plaetinck

> 原文标题：Meet the Grafana Labs Team: Dieter Plaetinck
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-dieter-plaetinck/
> 发布日期：2019-11-09
> 原文作者：Julie Dam

---

## 核心要点

- Dieter Plaetinck 是 Grafana Labs 的首席软件工程师，与 Torkel 同期加入，属于公司最初的几位成员。
- 他的主要产出是 Metrictank：因为 Worldping 需要一个 TSDB，他试过多种方案，最后自己动手做，至今已投入约四年。
- 除了写代码，他还负责 Hosted Metrics Graphite 的部分产品管理、招聘管理，以及 Metrictank 项目的 tech lead，带约 5 人的团队。
- 早年由他创建、如今仍在维护的项目是 carbon-relay-ng。
- 他的工作方式值得注意：解决复杂问题时会主动切断 Slack 与一切通知，靠两天不被打断的专注拿下问题；任何背景声音对他都是干扰。

## 导读

这是 Grafana Labs 周五团队介绍系列的其中一篇。它回答的问题很朴素：这家公司的人从哪来、在做什么、怎么工作。对 Metrictank 的读者，这篇提供了一段少见的起源史——Worldping 缺告警就写 Grafana backend，缺 TSDB 就自己造一个，最终长成了 Metrictank。读完你能拿到两样东西：一是 Metrictank 与 carbon-relay-ng 之间的人脉与时间线关系，二是一个高敏感噪音工程师如何给自己营造可工作的环境。

---

随着 Grafana Labs 不断壮大，我们希望你能认识那些正在打造你所用产品的团队成员。以下是本周五团队介绍的最新一篇。

## 认识 Dieter！

**姓名：** Dieter Plaetinck

```
    Grafana Labs Principal Software Engineer Dieter Plaetinck
```

**当前所在地/时区：** 马耳他（UTC+2），不过我也会常去塞浦路斯、希腊、比利时和纽约。（我的家人也是分散在各地的。）

**你在 Grafana Labs 做什么？** 当 Torkel 决定联合创办 Grafana Labs（当时还叫 Raintank Inc.）、并认定这是 Grafana 往前走的路时，我和他一起加入了公司。用一个分布式创业公司来做开源监控解决方案，几乎完全就是[我在寻找的东西](http://dieter.plaetinck.be/post/focusing-on-open-source-monitoring-joining-raintank/)。

也正因为如此，这些年我戴过很多顶不同的帽子。早期我主要做 [Worldping](https://worldping.raintank.io/)。它需要告警，于是我去做 Grafana 后端；它需要一个 TSDB，于是我试了很多不同方案，最终开始做我们自己的原型——[MetricTank](https://github.com/grafana/metrictank)。想听更多来龙去脉，可以看我的 [GrafanaCon 演讲](https://youtu.be/jy4ZWyxkdw0?t=1320)。

当我们转向 [Grafana Cloud](https://grafana.com/cloud?pg=meet-the-grafana-labs-team-dieter-plaetinck&plcmt=in-text)（当时还只有 Hosted Metrics Graphite）之后，MetricTank 得到了更多投入。到现在为止，我基本上只在这一个项目上做了大约四年。

我的职责范围已经扩展到包含 Hosted Metrics Graphite 的部分产品管理工作、招聘管理，以及担任 Metrictank 项目的主理人（tech lead）、支撑一个约 5 人的团队。剩下的时间刚好够我偶尔亲自写一点有意思的代码。哦对，还有 PR review，大量的 PR review。

我还在维护自己的老业余项目 [carbon-relay-ng](https://github.com/grafana/carbon-relay-ng/)，那是我在这家公司存在的好几年前就做出来的。不过我们在用它，所以就一直维护着。

**你的 GitHub 和 Twitter 账号是？** GitHub 上我是 [Dieterbe](https://github.com/Dieterbe)，Twitter 上我是 [@Dieter\_be](https://twitter.com/Dieter_be)。（对，这种不一致就是我人生的克星。）

**空闲时间你喜欢做什么？** 我喜欢徒步和山地骑行，尤其是在美国西南部的几个州。如果你感兴趣，我在 [YouTube 上有一些视频](https://www.youtube.com/channel/UC4SLxs4zmHL8RDuVnnQYAMw)。我以前还相当认真地打鼓，和金属、流行、拉丁乐队都合作演出过。但那些视频我就不放这儿了，你得自己去搜。：）

**写代码时你怎么进入「心流」？** 最近我需要处理一件非常复杂的事，于是把自己关进办公室，好好请我太太不要打扰我，关掉 Slack 以及一切会发出声音或通知的东西。这样做了两天之后，我把这个硬骨头啃下来了，感觉很爽。如果能专注，你能做成的事情会让你吃惊。

**你喜欢在安静中写代码，还是戴着耳机听音乐/环境音，或者周围有人说话？** 任何声音对我都是荒唐级别的干扰。开放式办公室和吵闹的咖啡店对我的影响，我想比一般人严重得多。听我熟悉的音乐是干扰，听我不熟悉的音乐也是干扰，噪音是干扰。Spotify 上所有专注/学习歌单我都试过，但只要出现一首带一丁点人声、打击乐或有趣旋律的歌，立刻就变成干扰。而绝对安静又会让我烦躁（除了那几次我真的需要它的时候）。总之：我觉得我需要帮助。

**最爱的冰淇淋口味？** 其实我不喜欢冰淇淋。是谁决定冰淇淋就该和冰一样凉的？我确实喜欢任何带椰子的东西。酸奶、pina colada、泰式咖喱、洗发水……你说吧！

> 💡 **译注**：为什么这篇看起来「只是个人介绍」却值得留意？因为它顺手交代了 Metrictank 的诞生逻辑：它不是先有技术愿景再去找场景，而是 Worldping 缺告警就补 Grafana 后端、缺 TSDB 就自己造一个，被真实需求一步步逼出来的。文中「大约四年只做一个项目」和「带 5 人团队 + 大量 PR review」这两个细节放在一起，也解释了为什么这类基础设施项目往往由极少数长期投入的人撑起来——人员一换，上下文就丢了。

## 总结

- Metrictank 的起点不是架构设计，而是 Worldping 的缺口：先要告警就写 Grafana 后端，再要 TSDB 就试遍现成方案后自己造。
- 一个人在同一项目上持续投入四年，是这个项目能成熟的主要原因；但代价是角色被迫扩散到产品管理与招聘，真正写代码的时间被压缩到「偶尔」。
- carbon-relay-ng 是入行更早的业余项目，因为公司自己在用所以一直在维护——这也是开源项目活下来的常见理由：有内部用户。
- 关于专注的那段自述有实操价值：解决复杂问题的有效手段不是加班，而是两天内主动切断 Slack 与通知，制造一段无人打断的连续时间。
- 适用边界：这种「靠绝对安静换深度」的工作方式对噪音敏感者有效，但在开放式办公室文化里需要团队层面的配合，不是个人自律能解决的。

