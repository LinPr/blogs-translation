# GrafanaCONline 2022：Grafana Labs 所有重要发布一览

> 原文标题：GrafanaCONline 2022: A guide to all the big announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/grafanaconline-2022-a-guide-to-all-the-big-announcements-from-grafana-labs/
> 发布日期：2022-06-15

---

## 核心要点

- **Grafana 9.0 发布**：主打易用性，新增 Prometheus / Grafana Loki 可视化查询构建器、面板与看板搜索、以及新的 heatmap 面板（高分辨率直方图可视化，可细调色谱）。
- Grafana 9.0 已对 OSS 与 Grafana Enterprise 用户开放，Grafana Cloud 用户在滚动升级中（大部分实例已完成），新注册用户直接拿到 9.0。
- **Grafana Alerting 在 9.0 中成为默认**，告警 UI 与文档同步改进。
- **Grafana OnCall 开源**：此前只有 Grafana Cloud 托管版，现在提供自托管 / 本地部署的 OSS 版本，可从 GitHub 下载。
- **Grafana Live 线下巡展**启动，今夏走进四座城市，围绕 LGTM 栈（Loki、Grafana、Tempo、Mimir）做面对面交流。
- 大会共 30 多场演讲、50 多位讲者，来自 Optum、Dish Network、Cisco、Apeel Sciences 等公司。

## 导读

这是 GrafanaCONline 2022 开幕当天的发布汇总，把一周里分散在各场演讲的重头消息收在一页：Grafana 9.0 上线、Alerting 转正成默认、OnCall 开源、Grafana Live 线下巡展。对使用者来说，最实质的只有一件事——9.0 的可用性范围（OSS 与 Enterprise 立即可用，Cloud 滚动升级中）；对自建团队来说，OnCall 开源是这一届最值得记的一条，它把原本只有托管版才有的值班管理搬进了自己的机房。文中链接均为当时的活动与发布页。

我们升空了！GrafanaCONline 2022 今天正式开幕，[开幕主题演讲](https://grafana.com/go/grafanaconline/2022/keynote-whats-new-in-grafana-9/?pg=blog&plcmt=body-txt)由 Grafana Labs CEO 兼联合创始人 Raj Dutt、Chief Grafana Officer 兼联合创始人 Torkel Ödegaard、以及高级工程经理 Myrle Krantz 主讲。除了预览备受期待的 [Grafana 9.0 发布](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt)，我们还为开源社区公布了一些激动人心的消息。

下面是所有主要新闻的汇总——对 Grafana 是一小步，对 Grafana 社区是一大步。

现在还不算晚，[注册 GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)（免费！）就能赶上 30 多场演讲中的任意一场，讲者超过 50 位，来自 Grafana 全球社区。整周里，我们会持续介绍 [Grafana Mimir](https://grafana.com/go/grafanaconline/2022/grafana-mimir-migrate-your-metrics-in-minutes/?pg=blog&plcmt=body-txt) 在指标、[Grafana Tempo](https://grafana.com/go/grafanaconline/2022/grafana-tempo-new-distributed-tracking-features/?pg=blog&plcmt=body-txt) 在 trace、[Grafana Loki](https://grafana.com/go/grafanaconline/2022/grafana-loki-recent-developments-and-features/?pg=blog&plcmt=body-txt) 在日志、[Grafana k6](https://grafana.com/go/grafanaconline/2022/demo-load-testing-with-k6/?pg=blog&plcmt=body-txt) 在性能测试等方面的特性，还有更多。我们还会用实时演示带用户深入了解产品，并分享来自 [Optum](https://grafana.com/go/grafanaconline/2022/optum-portal-monitoring-with-grafana-enterprise-use-case/?pg=blog&plcmt=body-txt)、[Dish Network](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)、[Cisco](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=blog&plcmt=body-txt)、[Apeel Sciences](https://grafana.com/go/grafanaconline/2022/apeel-sciences-automation-alerting-use-case/?pg=blog&plcmt=body-txt) 等公司专家的技巧与最佳实践。整周都欢迎参与，也可以在 Grafana Labs Community Slack 的 #grafanacon 频道找到我们。

## Grafana 9.0 来了！

等待结束。Grafana 9.0 今天首次亮相，重点是改进用户体验，让可观测性和数据可视化对每个人都更简单、更易上手。凭借新的 Prometheus 和 Grafana Loki 可视化查询构建器，以及新增的面板与看板搜索功能，Grafana 9.0 引入了更新的工作流，让发现和排查数据变得更简单直观。

我们自然也给 Grafana 不断扩充的面板库加了一个动态面板选项。新的 heatmap 面板（见下文）让你获得快速且强大的直方图可视化，具备高分辨率和对色谱的细粒度控制。

Grafana 9.0 现已面向[开源](https://github.com/grafana/grafana)和 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 用户开放，并正在向 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用户增量推送。（大多数实例已经升级完成！）新注册的 Grafana Cloud 用户会立即获得 Grafana 9.0 体验。

想看到 Grafana 9 全部最新最强的演示，别错过 **6 月 15 日周三 8:00 PDT / 17:00 CEST / 15:00 UTC** 的 GrafanaCONline 场次[「Deep dive into Grafana 9」](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)。

用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 几分钟就能开始用 Grafana。我们有免费和付费的 Grafana Cloud 方案适配各种用例——[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。

## Grafana Alerting：Grafana 9 中的新改进

在 Grafana 8.0 中，我们引入了全面翻新的告警系统，把 Prometheus 告警和 Grafana 告警汇入同一个界面来查看和编辑，并为开源、Grafana Cloud 和 Grafana Enterprise 的所有 Grafana 用户提供一致的体验。[Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt) 系统现在是 9.0 的默认，伴随这一变化，我们进一步改进了告警体验——尤其是 UI 和文档。

想了解 Grafana Alerting 的最新改进，请收看 **6 月 16 日周四 8:00 PDT / 17:00 CEST / 15:00 UTC** 的 GrafanaCONline 场次[「Alerting in Grafana 9: what's new and improved」](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)。也可以阅读我们最新的 [Grafana Alerting 博客文章](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=blog&plcmt=body-txt)，或查阅 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/about-alerting/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这里说的「默认」有具体后果，不只是开关位置换了。Grafana 8 时期统一告警需要手动启用，一旦启用，面板上原有的告警就被纳入新模型；到 9.0 默认启用后，升级即生效，而旧模型被改名为 legacy alerting 并计划在 Grafana 10 移除。所以跨大版本升级前要先把面板告警迁移完，否则升级窗口内可能既没配好新规则、旧规则又已标记为待废弃。

## Grafana OnCall 现已开源

Grafana OnCall 去年年底在 Grafana Cloud 上发布，目标是让 DevOps 和站点可靠性工程（SRE）团队把值班管理接入现有的 Grafana 部署、告警源和监控工具。虽然集中查看事件响应能帮助用户更快解决故障，但由于安全要求、敏感数据的法律问题、连通性受限等原因，并不是每个组织都能用上这种云方案。

在 GrafanaCONline 2022 上，Grafana Labs 宣布已将 Grafana OnCall 开源，供自管理与本地部署安装使用。[Grafana OnCall OSS](https://grafana.com/oss/oncall/?pg=blog&plcmt=body-txt) 现在可以从 [GitHub 下载](http://github.com/grafana/oncall)，同时全托管的 Grafana Cloud 各项付费与免费方案也继续提供。想了解更多 [Grafana OnCall 开源](https://grafana.com/oss/oncall/?pg=blog&plcmt=body-txt)信息，请看 [GitHub 仓库](https://github.com/grafana/oncall)、[博客文章](https://grafana.com/blog/2022/06/14/introducing-grafana-oncall-oss-open-source/?pg=blog&plcmt=body-txt)和[文档](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt)。

## Grafana Live 即将来到你所在的城市！

今年夏天，Grafana Labs 要攒一大把飞行里程，来到你附近的城市。通过我们新的 [Grafana Live 会议系列](https://grafana.com/about/events/grafana-live/?pg=blog&plcmt=body-txt)，Grafanistas 会走进四座不同的城市，分享在组织中用好 Grafana 的新方法，在我们的 Ask-the-Expert 展台回答你的所有技术问题，最重要的是，与你以及当地的 Grafana 社区面对面交流。想更了解 Grafana Labs 的 LGTM 开源栈（日志用 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、看板用 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)、trace 用 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)、Prometheus 与 Graphite 指标用 [Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)），并与所在地区的 Grafana 社区建立宝贵的联系，今天就来注册 Grafana Live。

*想了解更多关于这些发布的信息，请阅读我们完整的 [GrafanaCONline 2022 新闻稿](https://grafana.com/about/press/2022/06/14/grafana-labs-announces-release-of-grafana-9.0-featuring-new-visualizations-and-alerting-improvements-and-expands-its-open-source-offerings-with-on-call-management/?pg=blog&plcmt=body-txt)。*

---

## 总结

- **9.0 的主线是易用性**：查询构建器、面板与看板搜索、heatmap 面板，都是降低「找到数据并理解它」的门槛，而不是加新的信号类型。
- **可用性节奏要看清**：OSS 与 Enterprise 立即可用，Cloud 是滚动升级，同一份版本说明不代表你的实例立刻获得全部能力。
- **OnCall 开源是最大结构变化**：值班管理从纯托管服务变成可自托管，安全与合规受限的团队第一次有了合规的选择。
- **Alerting 转正有迁移成本**：默认启用意味着升级即生效，legacy 模式会在 Grafana 10 移除，迁移不能拖到那时候。
- **LGTM 栈的定位更清晰**：Loki 管日志、Grafana 管看板、Tempo 管 trace、Mimir 管指标，这四条产品线在同一届大会上各自讲进展。
