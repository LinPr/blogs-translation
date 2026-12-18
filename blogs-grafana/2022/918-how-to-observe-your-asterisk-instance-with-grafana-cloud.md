# 如何用 Grafana Cloud 观测你的 Asterisk 实例

> 原文标题：How to observe your Asterisk instance with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-observe-your-asterisk-instance-with-grafana-cloud/
> 发布日期：2022-05-05

---

## 核心要点

- Asterisk 从 **v17** 起内置 `res_prometheus` 模块，等于自带一个 Prometheus exporter，无需额外插件即可暴露指标。
- Grafana Cloud 的 Asterisk 集成会一次性装好 **2 块预置 dashboard**（概览、日志）和一组告警规则。
- 概览 dashboard 覆盖 Channels、Endpoints、Bridges 与系统信息四类关键指标；日志 dashboard 目前只跟踪主日志文件 `/var/log/asterisk/full`。
- 预置告警用到 `asterisk_core_uptime_seconds`、`asterisk_core_last_reload_seconds`、`asterisk_core_scrape_time_ms` 与活跃通话数四个指标，其中后两者的阈值可按环境自行调整。
- 采集由 **Grafana Agent** 完成，指标与日志走同一套集成配置，不需要另搭 exporter。

## 导读

呼叫中心这类场景里，一次通话中断就是一次用户体验事故，但 Asterisk 的监控长期依赖各家的轮子。这篇文章讲的是把 Asterisk 拉进 Grafana Cloud 集成体系的标准路径：打开内置 exporter、用 Grafana Agent 抓取、直接拿到预置的 dashboard 和告警。读完你会知道要开哪个模块、采集哪些指标、以及四条预置告警分别在防什么问题。

---

可观测性与监控是呼叫中心环境的基础组成部分。当数以千计的实时语音和其他多渠道交互同时发生时，密切盯住系统至关重要——因为任何服务问题都会立刻打击客户体验。

[Asterisk](https://www.asterisk.org/) 是一个用于构建通信应用的免费开源框架，由 Sangoma 赞助。它是全球通信与呼叫中心部署中最流行的开源 IP PBX 软件。

下面我们将带你一步步完成 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的 Asterisk 集成配置，并说明它如何让 Asterisk 的指标、日志监控与告警变得轻松许多。

## 如何把 Asterisk 配置到 Grafana Cloud

Asterisk 集成基于 [res\_prometheus](https://wiki.asterisk.org/wiki/display/AST/Asterisk+18+Configuration+res_prometheus) 模块。这个内嵌的 Prometheus exporter 是在 Asterisk v17 中加入的。按照下面几步，你就可以用 Grafana Cloud 开始监控你的 Asterisk 部署：

1. 使用 Asterisk 集成需要一个 Grafana Cloud 账号。如果你还没有，可以[今天免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在 Asterisk 中启用内嵌的 Prometheus exporter。参见 [Asterisk 集成文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-asterisk/?pg=blog&plcmt=body-txt)。
3. 安装 Asterisk 集成，并配置 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 以采集 Asterisk 的日志和指标。参见[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=body-txt)文档；更高级的 Grafana Agent 配置参见 [Asterisk 集成文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-asterisk/?pg=blog&plcmt=body-txt)。

## 开始监控你的 Asterisk 实例

集成安装完成后，你的 Grafana Cloud 账号里会自动出现两块预置的 Asterisk dashboard，以及一组与 Asterisk 相关的告警。

### Asterisk 概览 dashboard

这块 dashboard 基于 Asterisk 内嵌 Prometheus exporter 暴露的全部指标，给出 Asterisk 实例的整体概览。

下图是这个集成里各组件的连接方式：

![数据从 Asterisk 内置的 res_prometheus 模块出，由 Grafana Agent 同时抓取指标与日志，送入 Grafana Cloud 后落到预置的 dashboard 与告警规则上。](/images/posts/grafana/918-how-to-observe-your-asterisk-instance-with-grafana-cloud/01-integration-flow.svg)

该 dashboard 还包含若干分区，覆盖以下关键指标：

- Channels 信息
- Endpoints 信息
- Bridges 信息
- Asterisk 系统信息

### Asterisk 日志 dashboard

这块 dashboard 提供 Asterisk 日志文件相关的指标与详情。目前它只跟踪 Asterisk 的主日志文件 `/var/log/asterisk/full`。

### Asterisk 告警

该集成还打包了一组顺手的告警。

- ***AsteriskRestarted***

这条告警监控 `asterisk_core_uptime_seconds` 指标，如果系统在过去 60 秒内重启过就触发。这可能是一次计划内重启，也可能是因异常或故障导致的重启。

- ***AsteriskReloaded***

这条告警监控 `asterisk_core_last_reload_seconds` 指标，如果系统在过去 60 秒内重载过就触发。这条告警对系统管理员很重要，它提示有配置变更被在线应用到了系统上。

- ***AsteriskHighScrapeTime > 100ms（阈值可由用户设置）***

Asterisk 的 Prometheus exporter 暴露一个叫 `asterisk_core_scrape_time_ms` 的指标，表示 exporter 采集 Asterisk 数据所花的毫秒数。抓取耗时偏高会导致系统性能下降。这个值通常应该非常低，所以一旦抓取时间超过 100ms，这条告警就会触发。

- ***AsteriskHighActiveCallsCount > 100（阈值可由用户设置）***

Asterisk 部署的容量因环境而异；不过这条告警可以被配置为标记系统中异常偏高的活跃通话数。

> 💡 **译注**：为什么 Asterisk 的告警里要专门盯「抓取耗时」？因为 `res_prometheus` 是在 Asterisk 进程内同步采集的——exporter 跑得慢，占的是处理语音信令的同一批 CPU 和锁。抓取时间从 4ms 涨到 100ms，往往意味着管理的通道数已经接近该实例的容量拐点，比等到通话质量劣化再报警要早得多。

## 进一步了解 Asterisk 集成

预置的 dashboard 和告警能帮你轻松把 Asterisk 监控跑起来，这正是这个 Grafana Cloud 集成的目标。更多信息请参阅我们的 [Asterisk 集成文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-asterisk/?pg=blog&plcmt=body-txt)。

试试我们的 Asterisk 集成，然后告诉我们你的想法！你可以在 [Grafana Labs 社区 Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道找到我们。

*Grafana Cloud 是上手 metrics、logs、traces 和 dashboard 最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

## 总结

- **零插件起步**：Asterisk v17 及以后自带 `res_prometheus`，开启模块即可暴露指标，这是整个集成的前提。
- **一次安装、全套到位**：集成同时交付 2 块 dashboard、告警规则和 Grafana Agent 配置，省去手工拼面板的工作。
- **日志范围有限**：日志 dashboard 目前只覆盖 `/var/log/asterisk/full`，需要跟踪其他日志文件时得自己补配置。
- **两条告警要调阈值**：抓取耗时与活跃通话数的默认阈值（100ms、100）只是起点，必须按实际部署容量校准，否则不是漏报就是误报。
- **重启与重载分开看**：`AsteriskRestarted` 看 uptime，`AsteriskReloaded` 看 reload 时间，后者常用于追踪线上配置变更。
