# 视频：几分钟上手 Grafana Mimir

> 原文标题：Video: Get started with Grafana Mimir in minutes
> 原文链接：https://grafana.com/blog/video-get-started-with-grafana-mimir-in-minutes/
> 发布日期：2022-04-16

---

## 核心要点

- 上手只需三步：`git clone` Mimir 仓库 → `cd docs/sources/tutorials/play-with-grafana-mimir/` → `docker-compose up`，本机就能拉起一个可用的 Mimir 集群。
- 教程架构包含三个 Mimir 实例，前置 Nginx 做负载均衡并分流读写请求，Grafana 预装好仪表盘，MinIO 作为对象存储保存时序数据与规则配置。
- Mimir 自带一套可直接用于生产的仪表盘与告警；也可以借 Grafana Alerting UI 自己建记录规则和告警。
- 演示用复制因子 3：故意打挂一个 Mimir 实例后，另外两个仍正常服务、查询照常返回，告警经 Email / PagerDuty / Slack 等 Contact Point 通知团队去重启。
- 告警的价值在于故障期间「有人知道」——单实例故障不影响读，但如果没人收到通知，故障实例就一直不会被修复。

## 导读

这是 Grafana Mimir 视频系列里「入门」那一支的配套短文，同系列还有「Mimir 简介」与「迁移到 Mimir」。它只解决一个问题——怎么在自己的机器上把 Mimir 跑起来：给出三行命令、讲清这套 docker-compose 教程里的四个组件各干什么，然后展示一个关键的可靠性演示：杀掉一个实例看集群是否还能服务。想快速验证 Mimir 行为、又不想先读完整部署文档的人，可以把它当作最小可行实验。

---

自我们发布 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)——全球最可扩展、性能最好的[开源时序数据库](https://github.com/grafana/mimir)——以来，我们已经[回答了许多关于这个最新开源项目的问题](https://grafana.com/blog/2022/03/30/qa-with-our-ceo-about-grafana-mimir/?pg=video-get-started-with-grafana-mimir-in-minutes&plcmt=in-text)，包括它的发音。（一起念：[/mɪ'mir/](https://itinerarium.github.io/phoneme-synthesis/?w=/m%C9%AA%27mir/)。）我们讲解过如何把 Grafana Mimir 扩展到 [10 亿活跃序列](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=video-get-started-with-grafana-mimir-in-minutes&plcmt=in-text)。我们还将举办[网络研讨会](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)，展示查询分片与 [Mimir 的两阶段 compactor](https://grafana.com/blog/2022/04/19/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/?pg=video-get-started-with-grafana-mimir-in-minutes&plcmt=in-text) 这类前沿特性。

现在，对于所有想知道怎么开始用 Grafana Mimir 的人，我们也准备好了。下面是一个易上手的[「Grafana Mimir 入门」](https://www.youtube.com/watch?v=pTkeucnnoJg)视频教程，属于我们的 Grafana Mimir 视频系列，同系列还包括[「Grafana Mimir 简介」](https://www.youtube.com/watch?v=ej9y3KILV8g)和[「迁移到 Grafana Mimir」](https://www.youtube.com/watch?v=aaGxTcJmzBw)。

## 如何搭起 Grafana Mimir

搭起 Grafana Mimir 需要三步：

1. 克隆 Grafana Mimir 的 GitHub 仓库 `git clone https://github.com/grafana/mimir.git cd mimir`
2. 进入教程目录 `cd docs/sources/tutorials/play-with-grafana-mimir/`
3. 启动 Grafana Mimir `docker-compose up`

就这么简单！你的 Grafana Mimir 集群应该已经在运行、功能完整了。这个视频教程的架构包括三个 Mimir 实例，前面用 [Nginx](https://www.nginx.com/) 做负载均衡、分流发往 Mimir 的读请求与写请求；配置了预装仪表盘的 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)；以及用 [MinIO](https://min.io/) 对象存储来存放 Mimir 的时序数据和规则配置。

下图是这套 docker-compose 教程的组件连接关系：

![教程架构：Grafana 经 Nginx 访问 Mimir 集群，Nginx 把读写请求分发到三个 Mimir 实例，三个实例共同把数据与规则写入 MinIO；复制因子为 3，因此可容忍一个实例失效。](/images/posts/grafana/901-video-get-started-with-grafana-mimir-in-minutes/01-tutorial-arch.svg)

Mimir 发布时就带了一整套生产可用的仪表盘与告警。但我们还会演示，用 [Grafana Alerting UI](https://grafana.com/docs/grafana/latest/alerting/unified-alerting/?pg=blog&plcmt=body-txt) 创建自己的记录规则和告警有多么容易。

演示的最后一部分展示了告警被真正用起来时会发生什么。沿用前面搭好的同一套架构，我们模拟某个 Grafana Mimir 实例发生故障。幸运的是，由于 Mimir 以复制因子 3 运行，集群可以容忍一个实例失效。你会看到另外两个实例保持活跃，即使存在不健康的实例，所有查询依然成功返回。而你的告警通知——你可以[配置成通过邮件、PagerDuty、Slack](https://grafana.com/blog/2020/02/25/step-by-step-guide-to-setting-up-prometheus-alertmanager-with-slack-pagerduty-and-gmail/?pg=blog&plcmt=body-txt) 或「Contact Points」下拉列表里的任意渠道接收——会触发，让团队知道该去重启那个失败的实例。

> 💡 **译注**：复制因子 3 保证的是「写入不丢、读取不间断」，但它不保证「故障被修复」。副本数虽然让服务对单点失效透明，代价是集群实际容量打了折扣——三个副本意味着同样的数据占三份空间、写三份网络与磁盘 I/O，可用容量约等于标称容量的三分之一。所以这个演示真正想说的不是「Mimir 很能扛」，而是「能扛的同时你仍然必须收到通知」，否则带病运行的集群会在下一个实例也挂掉时才暴露问题。

想自己搭起来试试 Grafana Mimir 吗？请参阅我们的 [Play with Grafana Mimir 教程](https://grafana.com/tutorials/play-with-grafana-mimir/?pg=blog&plcmt=body-txt)，了解更多入门内容。更多信息也可参阅 [Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt)。

你也可以报名参加我们 4 月 26 日的免费网络研讨会[「Grafana Mimir 入门：可扩展到 10 亿指标以上的开源时序数据库」](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)。我们会基于自身经验，分享在生产环境运行 Mimir 的技巧，并聊聊这个开源项目的下一步。

---

## 总结

- **最小可跑路径只有三行命令**：官方仓库里就带着 `play-with-grafana-mimir` 这个 docker-compose 教程，不需要先准备对象存储或证书，适合做第一次验证。
- **四个组件的分工要分清**：Nginx 负责入口分流与负载均衡，Mimir 实例是无状态计算层，MinIO 提供对象存储，Grafana 只做查询与展示。
- **复制因子 3 是这套演示的可靠性前提**：挂掉一个实例后查询仍成功，是因为另外两个副本还在；换成单副本部署，同样的故障会直接中断读写。
- **告警与仪表盘解决不同问题**：仪表盘让你在故障后复盘，告警让你在故障中知道要动手；演示特意把两者串起来，说明「自愈」并不存在，只有「被发现」。
- **适用边界**：这是本地学习环境，MinIO 单实例、Nginx 单点都不具备生产可用性，别把它直接当部署模板。
