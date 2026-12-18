# 正式推出 Grafana Cloud 的 macOS 集成

> 原文标题：Introducing the macOS integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/introducing-the-macos-integration-for-grafana-cloud/
> 发布日期：2022-05-21

---

## 核心要点

- macOS 集成正式上线 Grafana Cloud，用同一个 Grafana Agent 采集 Mac 的指标与日志，不必再额外部署一套采集器。
- 指标里包含 Mac 专有的内存指标，预置仪表盘覆盖 CPU、内存、网络和磁盘。
- 安装只需两条 Homebrew 命令：`brew tap grafana/grafana` 与 `brew install grafana-agent`，之后按 Integrations and Connections Wizard 的提示完成配置。
- 不想用 Homebrew 也可以，向导里同样给了直接用二进制文件部署 Grafana Agent 的步骤。
- 日志面板随仪表盘一起预置；Promtail pipeline 会解析日志并抽出 `sender` 等字段，因此可以按来源进程过滤。

## 导读

这个集成补上了 Grafana Cloud 主机监控的一块空白：此前 Grafana Agent 长期支持 Linux、Windows 和 Kubernetes，macOS 只能算「能用但没打包好」。这篇公告说明了三件事——安装路径（Homebrew 或裸二进制）、开箱给出的仪表盘内容，以及日志为什么能按来源过滤。对拿 Mac 做开发机、又想把它纳入同一套可观测性栈的人来说，文章给出的操作步骤可以直接照做。顺带也说明了 Promtail pipeline 在日志链路上的位置：解析放在采集端，标签是后续过滤的依据。

---

今天，我们很高兴地宣布，[macOS 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-macos-node/?pg=blog&plcmt=body-txt)终于登陆 Grafana Cloud 了！

在 Grafana Labs 多个团队的共同努力下，你现在可以轻松监控你的 Mac，采集并可视化指标与日志。该集成已可在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中使用——这是我们用 Grafana 把指标、日志和 trace 汇聚到一起、实现全栈可观测性的平台。

![macOS 集成的仪表盘总览](https://a-us.storyblok.com/f/1022730/8436eddae3/macos-integration-dashboard.png/m/filters:format(webp):quality(90)/)

## 开始使用 macOS 集成

[Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 是通用采集器，只要它一个，就能把指标、日志和 trace 等不同遥测数据送到 Grafana Cloud stack。Linux、Windows 和 Kubernetes 是 Grafana Agent 长期支持的平台，而从现在起，它也能从 macOS 采集指标（包括 Mac 专有的内存指标）和日志了。

上手只需用 [Homebrew](https://brew.sh/) 安装 agent：

**brew tap grafana/grafana** **brew install grafana-agent**

然后按 **Integrations and Connections Wizard** 的说明完成安装。

不用 Homebrew？没关系，向导里同样提供了只用二进制文件部署 Grafana Agent 的步骤。

![Integrations and Connections Wizard 中的安装指引](https://a-us.storyblok.com/f/1022730/2cf1fbb977/macos-integration-installation-screenshot.png/m/filters:format(webp):quality(90)/)

## 用 macOS 仪表盘开始监控

预置仪表盘包含了最重要的 macOS 指标，例如 CPU、内存、网络和磁盘使用情况。但它不止于此。

就像我们对其他 [Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/integrations/integrations/?pg=blog&plcmt=body-txt)所做的那样，macOS 的日志面板也一并打包了，以便你在需要更多关于 Mac 正在发生什么的信息时快速取用：

![仪表盘中随附的 macOS 日志面板](https://a-us.storyblok.com/f/1022730/b39bd4fc3c/macos-integration-grafana-dashboard-logs-panels.png/m/filters:format(webp):quality(90)/)

Promtail 的 [pipeline](https://grafana.com/docs/loki/latest/clients/promtail/pipelines/?pg=blog&plcmt=body-txt) 会解析日志，从中抽取额外字段，其中包括日志来源（*sender*）。得益于此，日志可以按 `sender` 过滤，从而缩小结果范围。

下图是这条日志链路的形状——关键点是字段抽取发生在采集端：

![macOS 日志的采集与过滤：Promtail pipeline 在写入前解析出 sender 字段，仪表盘才能按来源进程收窄范围。](/images/posts/grafana/930-introducing-the-macos-integration-for-grafana-cloud/01-log-pipeline.svg)

> 💡 **译注**：为什么强调「字段抽取发生在采集端」？因为 Loki 只对少量标签建索引，日志正文是压缩存储、查询时才扫描的。如果 sender 只是个正文里的字符串，那么每次按来源过滤都要把匹配时间范围内的全部日志读出来做全文匹配，代价随日志量线性上升；而把它提成标签后，过滤直接作用在索引上，能在进入扫描之前就把大部分数据排除掉。代价是标签的基数（cardinality）要克制——sender 的取值如果太多，索引本身就会成为负担。

## 试试 macOS 集成

增强后的 macOS 集成现已面向所有 Grafana Cloud 用户开放。

如果你还没有在使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！这是开始观察指标、日志、trace 和仪表盘最省事的方式。

关于在 Grafana Cloud 与 macOS 上做监控和告警的更多信息，请查看我们的 [macOS 集成文档](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-macos/?pg=blog&plcmt=body-txt)，或加入 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #integrations 频道。

敬请期待后续关于如何最好地使用 [Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/integrations/integrations/?pg=blog&plcmt=body-txt)的内容。也欢迎告诉我们你希望看到什么！你可以在 [Slack](https://grafana.slack.com/archives/C02258LJ6HY) 上与 Cloud Integrations 团队交流。

---

## 总结

- **一条采集路径覆盖三种信号**：Grafana Agent 在 Mac 上同时负责指标与日志，减少了一个常驻进程和一套配置。
- **macOS 的价值在专有指标**：Mac 的内存统计口径与 Linux 不同，集成把它单独抽出来，避免用通用 node exporter 指标硬套。
- **安装门槛被压到两条命令**：Homebrew 之外还保留裸二进制路径，适合不方便装包管理器的受管设备。
- **日志可用性取决于标签设计**：`sender` 让按来源过滤成为索引层面的事，但标签基数失控会反过来拖慢查询。
- **适合的开发机场景**：把 Mac 纳入与生产环境同一套 Grafana Cloud stack，本地性能问题不必再换一套工具排查。
