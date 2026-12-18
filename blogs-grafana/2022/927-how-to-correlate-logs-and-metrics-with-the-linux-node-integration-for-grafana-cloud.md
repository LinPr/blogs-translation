# 如何用 Grafana Cloud 的 Linux Node 集成把日志和指标关联起来

> 原文标题：How to correlate logs and metrics with the Linux Node integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-correlate-logs-and-metrics-with-the-linux-node-integration-for-grafana-cloud/
> 发布日期：2022-05-18

---

## 核心要点

- 升级版 Linux Node 集成把日志能力接进了**所有**预置仪表盘，可以在指标开始异常的那个时间点直接查看同一台机器的日志。
- 默认采集三类日志：应用日志（`/var/log/syslog` 或 `/var/log/messages`）、认证日志（`/var/log/auth.log` 或 `/var/log/secure`）、内核日志（`/var/log/kern.log`）。
- 新增 systemd journal 抓取选项，可按 unit 过滤应用日志，官方建议开启以完整获得日志能力。
- 集成随附 16 条告警与一个基于 USE 方法的新仪表盘，按利用率、饱和度、错误三个维度组织资源视图。
- 采集侧仍是 Grafana Agent 一个组件，指标与日志分别入库，关联发生在 Grafana 的时间轴上，而不是在采集端做拼接。

## 导读

Linux 实例出问题时，指标往往只能告诉你「什么时候开始不对劲」，却说不清「为什么」。这篇升级说明回答的是如何把这两种信号放到同一个时间点上：Linux Node 集成把日志面板嵌进了全部预置仪表盘，并给出三类日志文件的采集位置与 systemd journal 的过滤方式。文章还包含一个磁盘写满的真实例子——Grafana Agent 报错与磁盘使用率曲线同时抬头。读完你可以判断是否该升级这个集成，以及需要在 Agent 侧开启哪些抓取项。

---

我们很高兴地宣布，升级版 [Linux Node 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-linux-node/?pg=how-to-correlate-logs-and-metrics-with-the-linux-node-integration-for-grafana-cloud&plcmt=in-text) 已在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中可用，它带来了把日志与既有指标关联可视化的能力。此外还包含一个新的预置仪表盘，基于 USE 方法构建，重点展示资源的利用率（utilization）、饱和度（saturation）与错误（errors）。

![Linux Node 集成在 Grafana Cloud 中的仪表盘](https://a-us.storyblok.com/f/1022730/845bec7d75/linux-node-integration-in-grafana-cloud.png/m/filters:format(webp):quality(90)/)

下图是整个链路的形状——指标与日志走同一条采集路径，但分别入库，只在查询时才被放到一起：

![Linux Node 集成的采集与关联路径：Grafana Agent 同时抓指标和日志，两者进入 Grafana Cloud 后各自成库，仪表盘靠同一时间轴把异常曲线与对应日志对齐。](/images/posts/grafana/927-how-to-correlate-logs-and-metrics-with-the-linux-node-integration-for-grafana-cloud/01-correlation-flow.svg)

## Linux Node 集成这次升级为什么值得关注

就排查 Linux 实例问题而言，这次 Linux Node 集成的升级是一个转折点，因为有时候只有指标是不够的。指标可能只暴露出问题的症状，而日志才能真正告诉你问题的根因是什么。

在新的日志能力于 Linux Node 集成的所有预置仪表盘中启用之后，再加上同样随集成提供的 [16 条告警](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-linux-node/?pg=how-to-correlate-logs-and-metrics-with-the-linux-node-integration-for-grafana-cloud&plcmt=in-text#alerts)，你可以直接跳到指标开始出现异常行为的那个具体时间点，并把它与实例日志关联起来——日志来自哪几个文件取决于你的发行版：

- **应用日志：** `/var/log/syslog` 或 `/var/log/messages`
- **认证日志：** `/var/log/auth.log` 或 `/var/log/secure`
- **内核日志：** `/var/log/kern.log`

此外，我们还增加了使用 systemd journal 抓取的选项，让你可以过滤出属于某个特定 unit 的应用日志。我们建议你启用这个功能，以便完整享受到这一特性的好处。

> 💡 **译注**：这里要分清「关联」发生在哪一层。Grafana Agent 采集时，指标和日志是两条独立的 pipeline，不会在采集端做拼接；真正把它们「连起来」的是查询时的上下文——仪表盘里的日志面板和指标面板共享同一个时间范围与同一个实例标签（`instance`、`job` 等）。所以这条能力成立的前提是日志和指标都带上了可识别的同一台主机的标签，而不是依赖某种日志到指标的映射表。也正因如此，systemd journal 的按 unit 过滤才值得开启：它让日志在采集阶段就带上应用维度的信息，后面才能和某个服务的指标对上。

下面是一个应用所占磁盘被写满时的样子。你可以看到，指示磁盘已满的 Grafana Agent 错误开始不断冒出来，同时磁盘使用率指标也在往上走。

![磁盘写满时 Grafana Agent 的报错与磁盘使用率曲线同时抬头](https://a-us.storyblok.com/f/1022730/35b964411d/linux-node-integration-grafana-cloud-dashboard-disk-usage.png/m/filters:format(webp):quality(90)/)

## 开始使用 Linux Node 集成

关于如何配置 Grafana Agent 抓取你的日志文件的细节，请参阅我们的 [Linux Node 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-linux-node/?pg=how-to-correlate-logs-and-metrics-with-the-linux-node-integration-for-grafana-cloud&plcmt=in-text)。

不妨试试最新版本的 Grafana Cloud Linux Node 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #integrations 频道联系我们。

*Grafana Cloud 是上手指标、日志、trace 和仪表盘最省事的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **这次升级解决的是「看到症状之后」的问题**：指标负责发现异常时间点，日志负责解释异常原因，两者在同一时间轴上对齐才有意义。
- **日志采集是可选开关**：三类日志文件与 systemd journal 需要你在 Agent 侧显式开启，默认并不等于「日志已经进来了」。
- **systemd journal 值得开**：按 unit 过滤后日志才带应用维度，才能和某个具体服务的指标对上，否则只能靠时间碰运气。
- **告警只是起点**：16 条告警负责把你叫到现场，真正定位还要顺着日志面板往下看。
- **USE 方法给出的是资源视角**：利用率、饱和度、错误三问分别对应「用得多满」「排队有多深」「失败了多少次」，和日志面板是互补关系。
