# 走近 Grafana Labs 团队：Ward Bekker

> 原文标题：Meet the Grafana Labs Team: Ward Bekker
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-ward-bekker/
> 发布日期：2019-12-07

---

## 核心要点

- Ward Bekker 是 Grafana Labs 的 Solutions Engineer（SE），2019 年底加入，驻地阿姆斯特丹与海牙之间，时区 CET/CEST。
- 他的职责是当潜在客户与现有客户的"可信技术顾问"：在 POC 期间回答一切技术问题，并保证 POC 顺利落地；遇到难题会拉上其他 SE 和工程团队。
- 他的第一个 Loki 相关 PR 已合入，并发布了 LokiLogger——一个支持把日志写进 Grafana Loki 的 Elixir logger backend。
- 他此前参与过 Apache Metron，早年还给 Travis-CI 加过 Erlang 支持，并写过一个著名 Top-K 查询算法的 Erlang 实现。
- 他维护一个讲解 Grafana 与 Loki 的 YouTube 频道，GitHub 与 Twitter 都是 `@wardbekker`。

## 导读

这是一篇团队人物访谈，属于 Grafana Labs 的周五团队介绍系列。它没有技术方案，但能让你看清一个 Solutions Engineer 在开源商业公司里的真实工作切面：既要做售前的技术兜底，也要往上游提交 PR、写教程视频。读完你会知道 Ward 的技术背景（Erlang/Elixir、大数据安全、CI），以及他为什么在做 Loki 的教学内容——这也解释了 Grafana 生态里"客户工程师反过来推动产品文档与示例"的常见路径。

---

随着 Grafana Labs 不断成长，我们希望让你认识那些正在打造你在用的这些酷东西的团队成员。来看看我们最新一期的周五团队介绍。

## 认识 Ward！

**姓名：** Ward Bekker

```
    Grafana Labs Solutions Engineer Ward Bekker
```

**当前位置/时区：** 我住在阿姆斯特丹和海牙（Den Haag）之间的一个小村庄，所以是 CET/CEST。

**你在 Grafana Labs 做什么？** 我最近以 Solutions Engineer（SE）的身份加入 Grafana Labs。我的目标是为我们的潜在客户和现有客户担任可信的技术顾问，让他们从我们的产品中获得最大价值。这意味着在客户对我们产品做 POC 的期间，帮他们解答任何技术问题，并确保他们的 POC 取得圆满成功。这件事我一个人做不到，因为没人能成为所有领域的专家（虽然我一直在努力）。所以如果客户抛出一个难题，我会和其他解决方案工程师以及工程团队紧密协作，确保难题也能得到解答。

**你参与哪些开源项目？** 我最近刚刚把[第一个 pull request 合进了 Loki](https://github.com/grafana/loki/issues/963)，并发布了 [LokiLogger](https://github.com/wardbekker/LokiLogger)——一个支持把日志写入 Grafana Loki 的 Elixir logger backend。过去我参与过 [Apache Metron](https://metron.apache.org/)，那是一个大数据安全解决方案；我还在早期为 [Travis-CI](https://travis-ci.org/) 添加过 Erlang 支持。我也发布过几个小型开源 repo，比如某个著名 Top-K 查询算法的 Erlang 实现，以及一个用于 [Neurosky ECG 头戴设备](http://neurosky.com/)的 Erlang 客户端。

> 💡 **译注**：LokiLogger 的价值不在代码量，而在它出现在 Loki 早期生态最缺的位置——当时 Loki 的官方客户端集中在 Promtail 和少数语言，Elixir/Erlang 生态（Phoenix 应用常见）没有现成入口。由 SE 而不是核心团队来补这个缺口很典型：客户在 POC 里提问，SE 把答案写成库再回馈社区，产品文档里也就多了一个可复制的示例。

**你的 GitHub 和 Twitter 账号？** GitHub：[wardbekker](https://github.com/wardbekker)，Twitter：[@wardbekker](https://twitter.com/wardbekker)。也欢迎看看我的 [YouTube 频道，里面是 Grafana 和 Loki 的视频](https://www.youtube.com/channel/UCUmDIE-mRKv00cv09AeCsqA)。（我还为此[写过一篇博客](https://grafana.com/blog/2019/11/04/how-and-why-i-make-grafana-and-loki-tutorials-for-youtube/?pg=meet-the-grafana-labs-team-ward-bekker&plcmt=in-text)。）

**空闲时间你喜欢做什么？** 和妻子、两个孩子待在一起，最好是在自然风光绝佳的地方。我也喜欢跑步，偏好长距离。

**你最喜欢的新玩意儿或科技玩具是什么？** 那一定是我的 [Topo Standing Desk Mat](http://ergodriven.com/topo/)。长时间坐着感觉不太健康，所以我是站立办公桌的忠实拥护者。这块形状有趣的 Topo 垫子让长时间站立变得非常舒服。

**你喜欢在安静中写代码，还是听音乐、听环境音，或者周围有人说话？** 我喜欢伴着 Orbital、David Bowie、Talking Heads、Talk Talk 这类音乐和一些新鲜的电子乐进入编码心流。

**写代码时你会做什么来进入状态？** 理想情况是，我知道接下来好几个小时都不会有人来打扰我。那种情况下你的产出会高得惊人。

**最爱的冰淇淋口味？** 如果必须选一个，那就是草莓芝士蛋糕。

**你最近一口气追完的是什么？** Netflix 上的 *The Mind Explained*。这部系列片由 Emma Stone 旁白，探讨我们做梦、焦虑等状态下大脑里发生了什么。

**空格还是 Tab？** 用基于项目风格指南的自动代码格式化工具。都行，各位。

**你希望拥有（或者已经拥有）什么超能力？** 我的超能力是想睡就能睡着。经常出差的时候特别管用。

## 总结

- **SE 的角色是"技术兜底"而非"卖产品"**：POC 期间所有技术问题都要接住，且明确承认个人边界、用工程团队补齐，这比逞强更专业。
- **从客户问题反向产出开源组件**：LokiLogger 这类库往往诞生于 POC 现场，是 SE 工作最直接的外溢价值。
- **技术背景决定了他的切入口**：Erlang/Elixir、Apache Metron 的大数据安全经验、早期 Travis-CI 的 Erlang 支持，让他在日志管道与生态集成上更容易上手。
- **教学是 SE 工作的一部分**：YouTube 频道与博客降低了 POC 的沟通成本，也让 Loki 的示例更容易被复用。
- 这类访谈不含架构内容，价值在于理解一个开源商业公司里"客户工程"岗位的职责边界。
