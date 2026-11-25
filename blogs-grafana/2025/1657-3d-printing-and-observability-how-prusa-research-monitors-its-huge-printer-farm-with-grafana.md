# 3D 打印与可观测性：Prusa Research 如何用 Grafana 监控其庞大的打印机集群

> 原文标题：3D printing and observability: How Prusa Research monitors its huge printer farm with Grafana
> 原文链接：https://grafana.com/blog/3d-printing-and-observability-how-prusa-research-monitors-its-huge-printer-farm-with-grafana/
> 发布日期：2025-01-11

---


## 核心要点

- 点击一个 metric 会瞬间发出大约 15 个查询，这给 Mimir 集群带来很大压力，但 Mimir 处理得很好
- 对 DevOps 来说，我们是走在前沿的，跑在 10.4.1 上，正在准备迁移到版本 11
- 如果你去过 Grafana Labs 的活动，可能见过公司现场两台 3D 打印机之一在源源不断地产出 Grafana 纪念币和其他小玩意
- 许多 Grafanista在家里也有自己的 3D 打印机，用它制作和搭建东西是如此受欢迎的爱好，以至于公司里最热闹的非工作 Slack 频道之一就是专门讨论 3D 打印的
- 在第二季大结局中，他和联合主持人、Grafana Labs 工程总监 Mat Ryer 聊了可观测性与 3D 打印的交集

## 导读

如果你去过 [Grafana Labs 的活动](https://grafana.com/events/?pg=blog&plcmt=body-txt)，可能见过公司现场两台 3D 打印机之一在源源不断地产出 Grafana 纪念币和其他小玩意。（全文分 6 个小节展开。）

---

许多 [Grafanista](https://grafana.com/blog/2020/09/24/how-im-using-grafana-and-prometheus-to-monitor-my-3d-printing/?pg=blog&plcmt=body-txt)在家里也有[自己的 3D 打印机](https://grafana.com/blog/2023/02/15/breathing-easy-with-grafana-dashboards-and-3d-printing/?pg=blog&plcmt=body-txt)，用它制作和搭建东西是如此受欢迎的爱好，以至于公司里最热闹的非工作 Slack 频道之一就是专门讨论 3D 打印的。

这些爱好者中包括 Grafana Labs CTO、播客「Grafana's Big Tent」联合主持人 Tom Wilkie。在第二季大结局中，他和联合主持人、Grafana Labs 工程总监 Mat Ryer 聊了可观测性与 3D 打印的交集。嘉宾是 3D 打印爱好者、Grafana Labs 社区总监 Richard "RichiH" Hartmann，以及 [Prusa Research](https://www.prusa3d.com/) 的 DevOps 工程师 Pavel Strobl。Pavel 的公司不仅生产许多 Grafanista 中流行的打印机，内部也用 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做 Web 开发和可观测性。

你可以在下面读到节目的一些亮点，但请收听完整一期，了解更多关于 Prusa Research 的历史（以及它与 Grafana Labs 的相似之处），并找出谁在打印风洞、花盆，以及……牙齿。

*注：以下是「Grafana's Big Tent」播客第二季第 10 期的亮点。为篇幅与清晰度，下面的文字记录经过编辑。*

## 兴趣的交集

**Tom Wilkie：** 这是一档可观测性播客。那我们为什么要做一期关于 3D 打印的节目？

**Richard "RichiH" Hartman：** 有几个原因。[Grafana Labs] 有很多工程师，其中大多数是软件工程师。如果你整天整天地写软件，其实看不到什么成果。但我们仍然喜欢动手折腾，所以这里有一个很大的创客社区。大致分成木工、3D 打印和电子三块。

用你从事的技术去理解真实世界，从你能触摸到的东西身上获取更多信息——这非常有意思，是兴趣的交集。

## Prusa Research 与 Grafana 的联系

**Tom：** Pavel，Prusa Research 到处都是 Grafana，对吧？

**Pavel Strobl：** 是的。DevOps 部门主要用于 Web 开发。我们观测跑在 Kubernetes 集群里的 Web 服务之类——很平常的东西——但我们也把 Grafana 用在开发 3D 打印机的研发部门。他们的用法不同，因为他们要开发打印机，所以拥有的数据类型和我们不一样，用的技术也不一样。虽然我不负责那个部门的可观测性，但我对它了解很多，而且它甚至可以在我们的 GitHub 上看到。

**Tom：** 那么，设计这些 3D 打印机的人用 Grafana 做什么？

**Pavel：** 基本上，当你优化打印机时，你必须测试它，而你可以看到 load cell（测力传感器）的 metrics。例如热床探测——你可以看到耗材传感器的数值，那是模拟量。你会看到打印 PLA、PETG 或柔性耗材时数值会变化。你可以拿到这些数据并分析，实现耗材耗尽检测。还有其他对用户有意义的数据——例如电流电压，这样你就能算出功耗。

**Tom：** 我非常欣赏 Prusa Research 及其产品的开源性质。疫情期间 Prusa Mini 根本买不到，全都售罄了，所以我最后自己做了一台。我下载了你们所有设计并 3D 打印出来。我喜欢 Prusa Research 的一点、也是我拥有你们打印机的原因之一，是我知道我可以改造和修改它们。

**Richi：** Prusa 生产的几乎一切，都是靠 3D 打印实现的。你去[他们位于布拉格的园区]时，会看到成百上千台 3D 打印机 7×24 小时运转，源源不断地打印新 3D 打印机的零件——这也是它们如此可靠的部分原因，因为他们把它们用于自己的生产。这不只是把产品推出门、之后就是你的问题了。他们真的长期运行。Tom 和我看到过已经连续运行 400 天、基本无需维护、错误日志为空的打印机。

**Tom：** 我认为 Grafana Labs 和 Prusa Research 另一个共同点是，我们在 Grafana Labs 大量使用自己的工具，我们的 staging 集群就是主要的生产运维集群。我们用自己[由] [Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)、[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) [驱动]的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 产品来监控我们的 Grafana Cloud SaaS，而可靠性正是由此而来。因为理想情况下，如果我们的软件有任何问题，应该由我们自己在运维集群里最先发现，所以我们不断推出变更、测试它们、真刀真枪地用，然后才交付给客户。

这种 [dogfooding](https://grafana.com/blog/2020/07/28/how-were-using-dogfooding-to-serve-up-better-alerting-for-grafana-cloud/?pg=blog&plcmt=body-txt) 我认为确实能造就高质量的产品，而 Prusa Research 这么做我觉得非常棒。

**Mat：** 打印自己的狗粮（dogfood）。

**Pavel：** 是的，可以说我们的打印农场就像我们的 staging 集群，因为我们跑着 700 多台打印机，我记得。大多数是 MK4。然后有几台 XL，用于只有 XL 才能打印的细节件。得益于这个 3D 打印农场，我们实际上提升了打印机的可靠性，在打印机发布前就发现了几个问题。

input shaper 也是在农场里测试的。农场是公司的关键部分。没有农场，我们造不出一台打印机。拥有这样的测试环境确实有用。

## 监控农场里的生活

**Mat：** 打印农场听起来很惊人——700 台打印机。这清楚地说明了为什么 Grafana 能在可观测性上帮上忙。在用 Grafana 之前你们怎么做？这种规模的事情怎么管？

**Pavel：** 据我所知，在用 Grafana 之前我们什么都没有——至少对公司的 3D 打印那部分而言。因为 MK3 还在开发时，就有监控打印机的需求。你得去打印、取出打印件等等，然后才发现打印机有问题。

Datadog 用于 Web 开发，但我加入 Prusa Research 时很幸运，Grafana 已经被接受了，此后我们一直在用 Grafana。对 DevOps 来说，我们是走在前沿的，跑在 10.4.1 上，正在准备迁移到[版本 11](https://grafana.com/grafana/download/11.0.0?pg=blog&plcmt=body-txt-btn)。研发那部分稍微老一些。

**Tom：** 你会很喜欢 [11](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=blog&plcmt=body-txt)。新的 [Explore Metrics](https://grafana.com/docs/grafana/latest/explore/explore-metrics/?pg=blog&plcmt=body-txt) 和 [Explore Logs](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/?pg=blog&plcmt=body-txt) 体验在我看来是颠覆性的。它让组织里更多的人能更容易地访问自己的 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) metrics 和 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) logs。

但你们很多场景不用 Prometheus，对吧？你们用别的东西。

> **更新：** 自 2025 年 2 月 20 日起，Explore 系列应用（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）已更名为 Drilldown 系列应用（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

**Pavel：** 在 DevOps 我们用 Prometheus，但在打印机上用 InfluxDB。主要原因是需要纳秒级精度。这在 Prometheus 上做不到。开发打印机时，你必须知道某件事发生在什么时候，纳秒级精度是必需品。

**Tom：** Richi，为什么 Prometheus 里没有纳秒级精度？

**Richi：** 因为一切都是工程权衡——多少精度对比多少数据量。对大多数计算机领域的事，微秒足够了，所以我们用它。

我的看法可能有点强硬：凡是真正需要超高精度的场景，通常不会是长时间运行的东西。几乎所有成熟行业对长周期运行的东西都用某种精度的 metrics。而当你有网络微突发、或电源抖动之类的现象时，你会用超高精度的 logs 或 events，只持续很短时间，且只发出真正重要的部分。但我不认为 Prusa 的固件已经到那一步了。

**Pavel：** 其实你确实可以把打印机的 metrics 送进 Prometheus，靠的是我写的 [Prusa Exporter](https://github.com/pstrobl96/prusa_exporter)。打印机发送的内容几乎就是 Influx 的 line protocol，但它不是 line protocol，因为 line protocol 里有时间戳。这里没有时间戳，因为打印机内存不够，发不了时间戳，所以它发的是增量，以及它已经运行了多久。

**Tom：** Richi 几乎每场 Grafana Labs 活动都带一台 3D 打印机去展示它怎么工作。

**Richi：** 我们打印周边，但重点是：我们能在 Grafana 里展示打印机发出的所有数据，这让它更有实感。我们可以放上所有 demo、录制好的视频等等，但为了真正把「整个平台的多面性」讲透，我们——或者说我自己——想出了展示人们能实际触摸的东西这个主意，而不是又给你看一个 Kubernetes 集群，那里你其实看不见发生了什么。

所以你能看到现实世界里的东西，能触摸甚至拿到产品，同时能在 Grafana dashboard 上看到它是怎么被造出来的。

## 强大的可视化

**Tom：** Pavel，既然你在收集所有这些数据，你发现的最有意思、以前不知道的事情是什么？

**Pavel：** 我不能代表整个公司，但对我来说是打印机与电源如何配合，以及它在打印时的效率如何。

对 3D 打印机来说，大概是 load cell 数据的用法。基本上，现实中的任何 3D 物体，你都可以用喷嘴上的 load cell 传感器去探测模型或打印机上的任何东西，从而得到模型在三维空间中的形状。这显然不容易，你得做大量计算、从打印机获取数据，但你确实能从 load cell 传感器得到 3D 模型。就像一个 3D 扫描仪。

作为 load cell 传感器，有意思的是你可以在任何表面上打印，我们最近就做了这个关于在不同表面打印的视频。有一个 PlayStation 4 被当作打印板，或者你也可以在 T 恤上打印。效果相当不错。

## 迁移到 Mimir

**Tom：** Pavel，在播客之前我们聊的时候，你说你在考虑为 metrics 采用 Mimir。

**Pavel：** 是的，正是如此。我们用 Prometheus 作为后端，但为了联邦（federation），我们有多个实例。目前我们用 Thanos，正在试验 Mimir，因为我们要把 DevOps 集群迁到另一个区域。这是个迁移数据的好机会，因为大部分数据我们打算直接丢弃。把 Grafana Mimir 用在我的场景——Prusa Exporter——上效果相当好，能导出我想要的任何数据。对我来说它更可扩展。就目前而言，这就是 DevOps 部门的未来。

**Tom：** 这是 Big Tent 播客，我们拥抱所有 metrics 后端——那完全没问题。但你们为什么要[从 Thanos 迁到 Mimir](https://grafana.com/docs/mimir/latest/set-up/migrate/?pg=blog&plcmt=body-txt)？驱动力是什么？

**Pavel：** 对我们来说是查询慢。我们有两年多的数据，而如果你查 14 天以上，从 Thanos 取数据要花很长时间。这基本上是主要原因。store gateway 启动也太慢，等等。

**Tom：** 在 Mimir 还叫 Cortex 的时候，我写过它的早期版本。我们设计它要做的事情之一就是大量并行查询，真正能在这个维度上扩展。我们做它是出于好玩，当时它可能并不是人们真正需要的东西。大多数人需要的是你刚才描述的那种：查询数月或数年的数据。我最兴奋的是，我们终于找到了一个「需要处理高并发查询负载」的用例，就是新的 Explore Metrics。

在 Explore Metrics 里，当你点击某个 metric，它会去为该 metric 背后的每一个 label 发起查询，看哪些 label 有离群值、分布如何。点击一个 metric 会瞬间发出大约 15 个查询，这给 Mimir 集群带来很大压力，但 Mimir 处理得很好。

这很有意思，因为有很多用户跟我们讲过这样的故事：「哦，我正在从 Thanos 迁走，因为我开始用 Explore Metrics，它把我的集群搞挂了。所以我开始迁到 Mimir，或者迁到 Grafana Cloud。」我们运行 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt) 时用了非常多的 querier 副本，就是为了应对这个用例。它曾一度是「有了方案在找问题」，现在我们终于找到了一个问题。

**Mat：** 这其实又是 dogfooding 的另一种形式。我们基本上在[对自己 DDoS](https://grafana.com/blog/2024/09/20/ddos-protection-observability-automation-and-curiosity/?pg=blog&plcmt=body-txt)，然后必须确保这能行、并且持续能行。挺有趣的。

**Tom：** 我记得 Explore Metrics 团队说「哦，我们得小心点，别给 metrics 后端发太多查询」，我说「不不不。你们只是在给 metrics 团队出难题——给他们点活儿干」。

**Mat：** 当然，我们对 [logs、profiles 和 traces](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=blog&plcmt=body-txt) 也这么做了。

## 最棒的 3D 打印项目

**Mat：** 你 3D 打印过的最棒的东西是什么？

**Tom：** 我们都举着一个小的[3D 打印 Grot](https://www.printables.com/model/655662-grafana-grot-mascot)，那是 Grafana Labs 的吉祥物，有点像幼年恐龙。我找到一个人把我们美术部门的 2D 图像转成了 3D STL。我把它发到了 Printables 上，Pavel 下载后上了色。

**Richi：** 老实说，我的大概是我打印的第一件东西——一个灯座。我当时毫无技巧，半小时就赶出来了。多年过去它依然结实，还在托着那盏灯。

**Pavel：** Atlantis，《星际之门：亚特兰蒂斯》里的那座城市，是我最早的打印件之一，我现在还留着。银色 PLA。那大概是我做过最好的一件。

**Tom：** 你可以把自己的 GitHub 时间线——那些绿点——下载成 STL 来打印，每个点高度不同。Mat，我帮你打印一个寄过去。

**Mat：** 哦，那我先写点代码吧。目前我大概用 2D 打印机就能做到。

**Tom：** 是啊，对 Mat 来说那就是一张白纸。

**Mat：** 我现在真在考虑买台 3D 打印机了，就为了这个！

*「Grafana's Big Tent」播客想听到你的声音。如果你有精彩故事要分享、想加入对话，或有任何反馈，请联系 Big Tent 团队：* *[bigtent@grafana.com](https://grafana.com/blog/2024/08/23/grafanas-big-tent-podcast-season-2-is-here/bigtent@grafana.com?pg=3d-printing-and-observability-how-prusa-research-monitors-its-huge-printer-farm-with-grafana&plcmt=in-text)**。你也可以在* *[Apple Podcasts](https://podcasts.apple.com/us/podcast/grafanas-big-tent/id1616725129)* *和* *[Spotify](https://open.spotify.com/show/3beQvS8to0rYs1gxOnPrfD?si=bf046f54fe214615)** 上收听「Grafana's Big Tent」第一季和第二季。*

下图示意 Prusa 打印农场的监控与数据流：

```
  ┌───────────────────────────────────────────────────────────┐
  │  打印农场：700+ 台打印机（多为 MK4，少量 XL）             │
  │  7×24 运转，部分已连续运行 400 天                         │
  │  同时充当「staging 集群」：新固件/input shaper 先在这里跑 │
  └───────────────┬───────────────────────────────────────────┘
                  │ 打印机固件发出的增量数据（无时间戳，内存受限）
                  ▼
        ┌──────────────────────┐
        │ Prusa Exporter       │  补上时间戳并转成 Prometheus
        │ (github.com/pstrobl96│  可抓取格式
        └──────────┬───────────┘
                   │
      ┌────────────┴────────────┐
      ▼                         ▼
┌──────────────┐         ┌──────────────┐
│ InfluxDB     │         │ Prometheus   │
│ 研发部门用   │         │ DevOps 用    │
│ 纳秒级精度   │         │ 微秒级足够   │
└──────────────┘         └──────┬───────┘
                                │ federation / remote_write
                                ▼
                         ┌──────────────┐
                         │ Thanos →     │  迁移动因：查 14 天
                         │ Mimir        │  以上太慢
                         └──────┬───────┘
                                ▼
                         ┌──────────────┐
                         │ Grafana      │
                         └──────────────┘
```

> 💡 **译注**：这期播客里最有技术价值的一段，是 Richi 关于「为什么 Prometheus 没有纳秒精度」的解释——它不是遗漏，而是**权衡的结果**。时间戳精度直接决定存储体积：纳秒时间戳比毫秒多占约 6 个字节/样本，对一个每秒百万样本的系统来说是决定性的成本差异。更关键的是他给出的判据：需要超高精度的观测对象，往往本身持续时间很短（网络微突发、电源抖动），适合用高精度但低体积的 logs/events 承载；而长周期运行的指标用毫秒/微秒级就够。这个「按数据生命周期选精度」的思路，比记住「Prometheus 只支持毫秒」有用得多。另外，Prusa 用农场当 staging 集群、Grafana Labs 用 ops 集群当 staging，本质上是同一种策略：把「自己先用」变成质量闸门。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 点击一个 metric 会瞬间发出大约 15 个查询，这给 Mimir 集群带来很大压力，但 Mimir 处理得很好
- 对 DevOps 来说，我们是走在前沿的，跑在 10.4.1 上，正在准备迁移到版本 11
- 如果你去过 Grafana Labs 的活动，可能见过公司现场两台 3D 打印机之一在源源不断地产出 Grafana 纪念币和其他小玩意

**行文脉络**

- 兴趣的交集
- Prusa Research 与 Grafana 的联系
- 监控农场里的生活
- 强大的可视化
- 迁移到 Mimir
- 最棒的 3D 打印项目

*（本段由正文结构与核心要点自动整理。）*
