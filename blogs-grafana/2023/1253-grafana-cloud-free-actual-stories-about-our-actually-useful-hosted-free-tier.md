# Grafana Cloud Free：关于我们「确实有用」的托管免费额度的真实故事

> 原文标题：Grafana Cloud Free: Actual stories about our ‘actually useful’ hosted free tier
> 原文链接：https://grafana.com/blog/grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier/
> 发布日期：2023-08-02

---


## 核心要点

- 但从零搭建并配置整套技术栈可能很难，这就是我们提供 Grafana Cloud 这个完全托管的可观测性平台的原因
- Loki 做日志、Grafana 做可视化、Tempo 做追踪、Mimir 做指标；同时它还忠于我们的「大帐篷」（big tent）理念，允许你从众多其他数据源摄入数据
- 为了「更聪明地练、而不是更拼命地练」，Shelton 决定建一个健身中枢，把他所有的训练数据——包括各种训练、精力水平与心血管数据——汇总起来，以便追踪进展并衡量如何改进
- 此外，Grafana Labs 还与腾讯云和阿里云合作，在亚太地区提供托管 Grafana 服务
- 众所周知，任何人都可以下载我们的开源软件并运行它，因为——再强调一次——开源在我们的 DNA 里

## 导读

众所周知，任何人都可以下载我们的开源软件并运行它，因为——再强调一次——[开源在我们的 DNA 里](https://grafana.com/oss/?pg=blog&plcmt=body-txt)。但从零搭建并配置整套技术栈可能很难，这就是我们提供 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 这个完全托管的可观测性平台的原因。我们开放且可组合的托管 LGTM 技术栈集各家之长：[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 做日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 做追踪、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 做指标；同时它还忠于我们的[「大帐篷」（big tent）](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/?pg=blog&plcmt=body-txt)理念，允许你从众多其他数据源摄入数据。（全文分 1 个小节展开。）

---

「我们的部分目标是让 Grafana Cloud 既成为运行我们软件的最佳方式，也成为理解我们全部能力、体验 Grafana Labs 所提供一切的好方式，」Grafana Labs CEO 兼联合创始人 Raj Dutt 在 [GrafanaCON 2023 主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier&plcmt=in-text)中说道。

为此，我们[在主题演讲中宣布](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier&plcmt=in-text)，Grafana Cloud Free 层级将扩展到包含全部 Enterprise 插件目录——此前这些只在我们的付费产品 Grafana Enterprise 与 Grafana Cloud Advanced 中提供，或作为 Grafana Cloud Pro 的单项附加项提供。

现在我们自豪地称之为「确实有用」的 Cloud Free 层级，不仅给你 3 个用户、10k 指标、50GB 日志、50GB 追踪与 500 虚拟用户小时的性能测试额度；Cloud Free 用户还能获得 [Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)、[MongoDB](https://grafana.com/solutions/mongodb/visualize/?pg=blog&plcmt=body-txt)、[Oracle](https://grafana.com/solutions/oracle-database/visualize/?pg=blog&plcmt=body-txt) 等 Enterprise 插件的访问权。

这套完全托管的 Grafana Cloud 可观测性技术栈还可以扩展，加入 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 的负载与性能测试、[Grafana Cloud IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 的事件响应与管理、[Grafana Cloud Profiles](https://grafana.com/blog/2023/06/07/continuous-profiling-now-in-public-preview-in-grafana-cloud/?pg=grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier&plcmt=in-text) 的持续剖析，以及像 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 这类基础设施监控的即用集成。

但不必只听我们说。在 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier&plcmt=in-text) 上，Kyle Shelton 讲述了他如何把在 Toyota Racing Development 担任高级 DevOps 工程师时使用 Grafana Cloud 的经验，带回家用 Grafana Cloud Free [监控自己的铁人三项训练](https://grafana.com/about/events/grafanacon/2023/session/triathlon-training-with-prometheus-python-grafana-cloud/?pg=blog&plcmt=body-txt)。

Shelton 是一名热衷运动的运动员，在铁人三项赛前拼命训练，却往往在冲过终点时感到失望。「我没能赢下那些铁人三项，而我是喜欢赢的，」他说。

为了「更聪明地练、而不是更拼命地练」，Shelton 决定建一个健身中枢，把他所有的训练数据——包括各种训练、精力水平与心血管数据——汇总起来，以便追踪进展并衡量如何改进。为此，他需要一个能快速搭建起来的方案，让他在同时应付「三个月大婴儿的新手爸爸」这一职责的情况下，也能轻松挖掘自己的训练数据。

有了 Grafana Cloud Free 账户，「把任何类型的数据摄入平台并用 Grafana 可视化，真的很容易，」他说。「我有能力把任何我想要的东西、在任何地方、以任何我想要的方式可视化出来。」

由于这是一个人的项目，「我从数据源用到的数据非常少，所以远低于 Grafana Cloud 免费额度的用量，」他说。（注意：如果你要为**一群人**追踪训练数据，可能需要从 Free 层级起步，再升级到 Grafana Cloud Pro 或 Grafana Cloud Advanced，以跟上团队数据的增长节奏。）

在演讲中，Shelton 走了一遍他的设置，以及为了监控从目标心率到跑步、游泳、骑行距离所打通的各项依赖。他用生成式 AI 写了一些样板 Python 代码，从各种 API 拉数据并全部送进 Google Sheets——这是一个他熟悉、「快速粗糙」的平台。「我不会把这个架构用在生产上，」他承认，「我选的是我熟悉、能快速把数据弄进 Grafana 的方式。」

速度也很重要——铁人三项里如此，可观测性里也是如此。用 Grafana Cloud Free，「你可以很快跑起来、很快拿到数据分析。你可以很快摄入数据并构建仪表盘，」Shelton 说。他也喜欢利用 [Grafana Cloud 集成](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)——那是针对流行可观测性工具的即用方案，自带预构建仪表盘以及预配置的指标与告警。

「部署仪表盘时的门槛并不高，」Shelton 说，并补充道：「我们都是这场仪表盘革命的一部分。」

> 💡 **译注**：Shelton 这个案例值得作为一个「免费额度到底能干什么」的参照系来读，因为它的数据量结构与生产环境完全不同：
>
> | 维度 | 个人训练追踪 | 典型生产环境 |
> |------|-------------|-------------|
> | 数据源 | 少量第三方 API（手表、心率带） | 成百上千个服务与主机 |
> | 时间序列数量 | 几条到几十条 | 数十万到数百万 |
> | 采集频率 | 一次训练一份数据 | 秒级或 15 秒级持续写入 |
> | 查询模式 | 少量固定仪表盘、偶发刷新 | 多团队并发、持续刷新 |
> | 免费额度是否够 | **够**（且余量很大） | 通常只够做 POC 或小规模试点 |
>
> 所以「Free 层级够不够」这个问题没有统一答案，要先估自己的**活跃序列数 × 采样频率 × 保留时长**。文中那句「为团队追踪可能需要升级」正是这个意思：真正会先把额度用光的，往往不是查询量，而是序列基数——这和前面几篇文章里 Adaptive Metrics 要解决的问题是同一个。

这就是为什么我们坚持用**活跃序列基数**来估算额度是否够用：

```
  你的环境实际用量 ≈ 序列数 × 采样频率 × 保留时长
                     （指标）    （指标）     （日志/追踪）

  个人训练：几十条序列 × 每天一次 → 距离 10k 指标的上限很远
  小团队试点：几千条序列 × 15s    → 接近上限，需要看基数
  生产环境：几十万条序列 × 15s    → 免费层级只够做 POC

  免费额度的边界（Cloud Free）：
    3 用户 / 10k 指标 / 50GB 日志 / 50GB 追踪 / 500 虚拟用户小时
    ↑ 前四项是配额，最后一项是 k6 压测额度

  真正先撞墙的通常是「活跃序列数」，而不是查询次数。
```

## 分享你的 Grafana Cloud Free 仪表盘与故事

你说**你**想要一场革命？你可以[今天就注册免费的 Grafana Cloud 账户](https://grafana.com/signup/cloud/?pg=blog&plcmt=body-txt)。Grafana Cloud 也在所有主流云平台上可用：[AWS](http://aws.amazon.com/marketplace/pp/prodview-anxuqzhheaoya)、[Microsoft Azure](https://azuremarketplace.microsoft.com/en-gb/marketplace/apps/grafana-labs.grafana-cloud-new) 与 [Google Cloud](https://console.cloud.google.com/marketplace/details/grafana-public/grafana-cloud)。此外，Grafana Labs 还与[腾讯云](https://www.tencentcloud.com/products/tcmg)和[阿里云](https://grafana.com/about/press/2021/09/14/grafana-labs-and-alibaba-cloud-bring-pervasive-visualization-and-dashboarding-to-asia-pacific-region/?pg=grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier&plcmt=in-text)合作，在亚太地区提供托管 Grafana 服务。

我们也很想听听你的故事：你如何在家庭、办公室或非常规场景中使用 Grafana Cloud Free。写信到 [stories@grafana.com](mailto:Stories@grafana.com)，告诉我们 Cloud Free 是如何对你「确实有用」的。

---

## 总结

**关键结论**

- 但从零搭建并配置整套技术栈可能很难，这就是我们提供 Grafana Cloud 这个完全托管的可观测性平台的原因
- Loki 做日志、Grafana 做可视化、Tempo 做追踪、Mimir 做指标；同时它还忠于我们的「大帐篷」（big tent）理念，允许你从众多其他数据源摄入数据
- 为了「更聪明地练、而不是更拼命地练」，Shelton 决定建一个健身中枢，把他所有的训练数据——包括各种训练、精力水平与心血管数据——汇总起来，以便追踪进展并衡量如何改进

**行文脉络**

- 分享你的 Grafana Cloud Free 仪表盘与故事

*（本段由正文结构与核心要点自动整理。）*
