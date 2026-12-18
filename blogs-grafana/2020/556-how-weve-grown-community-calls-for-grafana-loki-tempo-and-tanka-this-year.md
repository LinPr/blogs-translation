# 这一年，我们如何把 Grafana、Loki、Tempo 和 Tanka 的社区电话会议做起来

> 原文标题：How we’ve grown community calls for Grafana, Loki, Tempo, and Tanka this year
> 原文链接：https://grafana.com/blog/how-weve-grown-community-calls-for-grafana-loki-tempo-and-tanka-this-year/
> 发布日期：2020-12-11

---

## 核心要点

- community call 是作者 2020 年初加入 Grafana Labs 后做的第一件事，本意是服务线下 meetup 战略，线下活动停摆后它自己长成了一条独立的内容线。
- 到 2020 年底，Grafana Labs 旗下每个项目都有了自己固定的 call；Grafana 那场最初以「隐身模式」起步，专门留出时间试错。
- 除项目 call 外还开了 UX 专项 call，已持续数月，甚至公开了内部 UX 设计讨论会的录像。
- 每场 call 的现场嘉宾最多十几人，但 YouTube 播放量稳定在两位数到三位数，说明录像的价值大于实时参与。
- 所有日程都放在公开的 Google Calendar 上（支持订阅），录像汇总在 YouTube 播放列表里，任何人都能参与。

## 导读

这篇是 Grafana Labs 社区负责人对 2020 年 community call 的一次复盘，回答的是「线上社区活动该怎么起步、怎么活下来」。结论很朴素：不要等一份完美的议程，先用「和一群技术宅朋友边喝东西边聊」的心态开起来，再在过程中补录像、补播放列表、补文档。读完你能拿到三样东西：一套可复制的启动方式（低调试运行、容忍事故、逐步工程化），一个判断标准（现场人数不等于影响力，录像播放量才是），以及参与渠道本身——公开日历和 YouTube 播放列表。

---

## 社区在呼叫

今年年初正式加入 Grafana Labs 之后，我做的第一件事之一就是把 [community call](https://www.youtube.com/c/Grafana/playlists) 搭起来。最初它只是更大一盘棋里的一小块，那盘棋押注在线下 meetup 上。meetup 起步极好，报名火爆得离谱，但你也知道，线下活动眼下基本处于暂停状态。

一年将尽，我想回头看看我们究竟做成了什么。而 community call 本身就是一段独立的故事。

帮社区成长、让它繁荣，我做这件事已经二十多年了，有一个要素一再被证明重要：给名字配上一张脸。在心理上把「我正在用的某个东西」和「一个具体的人」连起来。以及，拥有一个安全、可互动的空间，去问那个一直困扰我的「古怪问题」。community call 就是这一切，而且不止于此。

## 起步

我们一开始刻意低调、顺其自然。尤其是 Grafana 的 community call，几乎是以隐身模式启动的，因为我们需要时间和空间去试验形式。为什么需要这样的时间和空间？因为启动一场新的 community call 遵循一个固定模式：明明完全有资格主持的人，会觉得自己不够格；明明已经足够好的内容计划，会被无止境地打磨以求完美。而我们需要造出那个安全空间，让人自己发现——那份底气本来就在他们身上。老套的说法，但确实是真的。

### 熟能生巧

我自己就是个完美主义者，深知要压住「不做到闪闪发光不罢手」的冲动有多难，但这件事显然是「有个粗略计划、先开起来、边做边改」的典型场景。粗略计划其实很简单：「把这些 call 当成和你最爱的饮料一起、跟一群技术宅朋友聊天。」就这样，真的。

到现在，Grafana Labs 旗下的每个项目都有了自己独立的 call。

我们遇到过几次没录上、有几场录像丢了一部分、还有一次有人不小心展示了机密内容，于是我们直接把那一段打了码。但这都不重要，我们不断打磨、不断改进。最初我们只有手写笔记和 Google Drive 里的录像链接；现在有了 YouTube 播放列表。虽然我们还没有完整的议程描述之类的东西，但正在往那个方向走。打磨，改进。

### 子项目 call

我们还发现，大家对 Grafana 这个软件本身的 UX 有相当大的兴趣，所以这几个月来我们一直有专门的 UX community call。我们甚至公开了一场[内部 UX 设计规划与讨论会](https://www.youtube.com/watch?v=XPoqNPOsfd4&list=PLDGkOdUX1Ujo0OyE5HFffHE9GJVvaVXGs)的录像，并且计划开放越来越多这类内容。毕竟，远程优先公司的一个好处就是：任何会议都能一键录下高质量的录像。

call 本身的现场嘉宾最多也就十几位，但任何一场 call 在 YouTube 上的播放量都稳定在两位数到三位数。而我们还没做完。我们想在「开放 call」与「公开录像」的交集上做更多实验：在直播中直接对着 YouTube 观众说话，把后续文档之类的东西带进 call 里。或者更笼统地说：把我们的内部运作开放得越来越多，让外部的人更深入地看见、也更方便地接触我们在做什么、怎么做、为什么这么做。

> 💡 **译注**：community call 这类「轻量直播」之所以值得单独写一篇复盘，是因为它的成本结构和线下 meetup 完全不同：场地、差旅、餐饮这些大头全没了，剩下的只有「谁来主持」和「录下来能不能复用」。作者反复强调「先开起来再打磨」「现场十几人但录像几百次播放」，说的其实是同一个判断——社区活动的产出物是**可检索的录像与文档**，而不是那一小时的同时在线人数。这也是为什么他们后来把内部 UX 设计讨论会也公开：远程优先让「录一场会」的边际成本接近零，不公开反而是浪费。

## 日历与参与方式

如果你想参加，我们有[公开日历](https://calendar.google.com/calendar/ical/grafana.com_n57lluqpn4h4edroeje6199o00%40group.calendar.google.com/public/basic.ics)，也有[网页视图](https://calendar.google.com/calendar/embed?src=grafana.com_n57lluqpn4h4edroeje6199o00%40group.calendar.google.com)，你可以订阅或查看即将开始的活动。另外还有[播放列表](https://www.youtube.com/c/Grafana/playlists)。

如果你是在这篇博文发布的当天读到这里的：我们将在 16:30 UTC 举行第二场 [Tempo](https://grafana.com/oss/tempo/?pg=how-weve-grown-community-calls-for-grafana-loki-tempo-and-tanka-this-year&plcmt=in-text)[Community Call](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit)。来打个招呼吧？

## 加入暗色主题，我们有饼干

和往常一样，我用招聘来收尾。我们正在疯狂扩张，用业内领先的技术解决一些真正有意思的问题。如果你想从内部看清这一切，我们[一直在招人](https://grafana.com/about/careers/?pg=how-weve-grown-community-calls-for-grafana-loki-tempo-and-tanka-this-year&plcmt=in-text)，能多快就多快。

## 总结

- **社区活动的启动门槛是心态，不是资源**：一份「和朋友们聊天」级别的粗略计划就足够开场，完美议程往往是拖延的借口。
- **把事故当成流程的一部分**：漏录、录像残缺、误展示机密内容都发生过，处理方式是打码与补流程，而不是停办。
- **录像才是长期资产**：现场十几位嘉宾 vs. 稳定两位数到三位数的播放量，说明公开录像把一次性活动变成了可检索的内容。
- **开放内部运作是可持续的差异化**：从公开 UX 设计讨论会到计划把后续文档塞进 call，本质是用透明度换社区信任。
- 一句话：2020 年他们把 community call 从「线下 meetup 的替补」做成了 Grafana Labs 各项目的固定公共接口。
