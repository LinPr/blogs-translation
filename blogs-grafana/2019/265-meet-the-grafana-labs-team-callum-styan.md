# 认识 Grafana Labs 团队：Callum Styan

> 原文标题：Meet the Grafana Labs Team: Callum Styan
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-callum-styan/
> 发布日期：2019-09-21

---

## 核心要点

- Callum Styan 是 Grafana Labs 的开发者，主要做 Cortex 与 Prometheus，在加入公司前已利用业余时间给 Prometheus 贡献了约一年代码。
- 他重写了 Prometheus remote write，让它利用 Write Ahead Log（WAL）——这正是 Prometheus 2.8 的 WAL-based remote write 那一版改动。
- 当时他投入最多的方向是在 Cortex 里支持接收来自 HA Prometheus 实例的样本，解决一对 HA 副本重复写入的问题。
- 他个人 star 数最高的仓库不是监控相关，而是 Android ADB 协议的逆向工程文档，源于大学的数据通信/网络协议背景和一次实习任务。
- 常驻加拿大温哥华（太平洋时区），是当时公司里唯一在西海岸的人；同时主持本地 Go meetup。

## 导读

这是 Grafana Labs 团队介绍系列中的一篇，篇幅很短，主要是人物侧写而非技术文章。它的价值在于把几个后来影响很深的技术决定和具体的人对上号：remote write 的 WAL 改造、以及 Cortex 对 HA 副本去重的支持，都出自 Callum Styan。读完你能知道这些特性的作者背景、他的其他开源项目（ADB 协议文档），以及他维护本地 Go 社区这件事——这在评估一个开源项目的长期活跃度时，往往比代码本身更能说明问题。

---

随着 Grafana Labs 不断成长，我们希望你能认识那些正在构建你所用产品的团队成员。以下是本周五团队介绍的最新一篇。

## 认识 Callum！

**姓名：** Callum Styan

**当前所在地/时区：** 加拿大温哥华，太平洋时区。就我所知，我仍然是公司里唯一在西海岸的人！

**你在 Grafana Labs 做什么？** 我做 [Cortex](https://github.com/cortexproject/cortex) 和 [Prometheus](https://prometheus.io/)。在加入 Grafana 之前，我已经用业余时间给 [Prometheus](https://grafana.com/oss/prometheus/?pg=meet-the-grafana-labs-team-callum-styan&plcmt=in-text) 贡献了大约一年。如果你用过 [Prometheus remote write](https://grafana.com/blog/2019/03/25/whats-new-in-prometheus-2.8-wal-based-remote-write/?pg=meet-the-grafana-labs-team-callum-styan&plcmt=in-text)，那是我重写的，让它能用上 Write Ahead Log（WAL）。

**你参与哪些开源项目？** 我主要在做上游 Prometheus，但最近大部分时间花在给 Cortex 增加「接收来自 HA Prometheus 实例的样本」这个支持上。

我自己 star 数最高的「项目」是 [Android ADB 协议](https://github.com/cstyan/adbDocumentation)的文档。我大学时的大部分学习都集中在数据通信和网络协议上，所以实习期间有人让我去逆向工程并重新实现 ADB。

如果我有更多空闲时间，我想给我自己也在用的类似项目做贡献，比如 [i3](https://i3wm.org/) 或 [Alacritty](https://github.com/jwilm/alacritty)。

**你的 GitHub 和 Twitter 账号？** GitHub 上是 [cstyan](http://github.com/cstyan)，Twitter 上是 [@callumstyan](http://twitter.com/callumstyan)。

**空闲时间你喜欢做什么？** 读奇幻小说（目前在读 Brandon Sanderson、Scott Lynch、Michael Sullivan 和 Robin Hobb），带狗去公园，做饭和烘焙。我在运营[本地的 Go meetup](https://www.meetup.com/golangvan/)，最近还开始玩皮具手作。

**你最喜欢的新玩意儿或科技玩具？** 其实不算新，但一副好耳机是必需品。我用的是 [Sennheiser HD650](https://en-us.sennheiser.com/high-quality-headphones-around-ear-audio-surround-hd-650)。

**你最近一次刷完的剧？** HBO 的 *Chernobyl*。

**你喜欢安静地写代码、戴着耳机听音乐/环境音，还是周围有人说话？** 绝对不是安静。我至少需要白噪声。我通常听音乐或「背景噪音」视频。

**最喜欢的冰淇淋口味？** 我长大的地方华盛顿州汤森港的 [Elevated Ice Cream](https://www.elevatedicecream.com/legacy) 的 Swiss Orange Chocolate Chip。

> 💡 **译注**：为什么一篇闲聊式的人物介绍值得收进技术博客库？因为 remote write 的 WAL 化是 Prometheus 生态里一个分水岭式的改动：在它之前，remote write 用的是内存里的队列加自建 WAL，进程崩溃就会丢样本、重启后还可能重发；改成复用 Prometheus 自己的 WAL 之后，「写本地」和「写远端」共享同一份持久化日志，重启可从 WAL 续传、丢数据窗口大幅收窄。理解这个背景，再看 Cortex 后来要支持 HA 副本，就能明白这两件事是同一个问题的两面——WAL 保证了「不丢」，HA 去重才保证「不重」。

## 总结

- 这是一篇人物介绍，技术信息量集中在两处：remote write 的 WAL 重写，以及 Cortex 对 HA Prometheus 样本的支持。
- 这两个改动其实是配套的：WAL 让崩溃重启后可续传，HA 去重让一对副本不会把同一份样本写两遍。
- 值得注意的职业路径：先以业余贡献者身份参与上游约一年，再转成公司里的全职维护者——这也是很多开源项目的常态。
- 读这类文章的正确姿势是把它当「代码考古」的索引：遇到 remote write 行为怪异的坑，知道该去看谁的 commit 和设计讨论。

