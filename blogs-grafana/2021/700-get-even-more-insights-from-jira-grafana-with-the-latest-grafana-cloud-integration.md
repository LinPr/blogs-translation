# 用最新的 Grafana Cloud 集成，从 Jira + Grafana 拿到更多洞察

> 原文标题：Get even more insights from Jira + Grafana with the latest Grafana Cloud integration
> 原文链接：https://grafana.com/blog/get-even-more-insights-from-jira-grafana-with-the-latest-grafana-cloud-integration/
> 发布日期：2021-07-15

---

## 核心要点

- Grafana Cloud 新增 [Jira 集成](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-jira/)，用于监控 Jira Data Center 或 Server 实例本身的健康状况：许可证到期、可用用户名额、服务器延迟等。
- 它与既有的 Jira Enterprise 插件互补：插件看「研发过程」（平均解决时长、issue 吞吐、sprint 速度），集成看「Jira 服务本身是否健康」。
- 兼容范围明确：Jira Data Center（跑在 AWS 或 Azure 上）与 Jira Server（自建本地服务器）可用，Jira Cloud 暂不支持。
- 集成自带预配置仪表盘与 4 条告警：`LicenseExpired`、`LicenseWarning`（剩余不足 7 天）、`NoUserCapacity`、`EmailErrorsHigh`（邮件发送失败率超过 1%）。
- 仪表盘可回答两类规划问题：许可证何时到期、当前还空多少用户名额——名额少于即将入队的新成员时，就该考虑升级授权。

## 导读

这篇文章介绍 Grafana Cloud 面向 Jira 的一个新集成：它盯的不是项目进度，而是 Jira 服务器本身。文章说明了它与已有 Jira Enterprise 插件的分工、支持的 Jira 部署形态，以及开箱即用的仪表盘和四条告警分别管什么。读完你能判断自己的 Jira 实例是否在支持范围内，以及这套集成能不能替你省掉「许可证到期才发现」这类事故。

---

我们看到社区里很多人从用 [Jira](https://www.atlassian.com/software/jira) 做软件规划、跟踪和发布中获得了价值，所以我们很高兴地宣布面向 [Grafana Cloud](https://grafana.com/products/cloud/?pg=get-even-more-insights-from-jira-grafana-with-the-latest-grafana-cloud-integration&plcmt=in-text) 的全新 [Jira 集成](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-jira/?pg=get-even-more-insights-from-jira-grafana-with-the-latest-grafana-cloud-integration&plcmt=in-text)。

组织已经可以通过 Grafana 的 [Jira Enterprise 插件](https://grafana.com/blog/2021/03/30/want-to-visualize-software-development-insights-with-grafana-with-our-new-jira-enterprise-plugin-you-can/?pg=get-even-more-insights-from-jira-grafana-with-the-latest-grafana-cloud-integration&plcmt=in-text)把软件开发洞察可视化，轻松理解平均解决时长、issue 吞吐量、sprint 速度这类指标。现在，借助新的 Jira 集成，Grafana Cloud 用户可以通过监控许可证到期、可用用户名额数量、服务器延迟等来跟踪其 Jira Data Center 或 Server 实例的健康状况。二者结合，能为组织的 Jira 实例带来更多可见性。

> 💡 **译注**：这里容易混淆的是「插件」与「集成」的分工，理解「为什么」要分成两件事很关键。插件是 Grafana 侧的数据源，它主动去查 Jira 的业务数据（issue、sprint）；集成则是 Cloud 侧的采集器，定期去 Jira 服务器拉服务自身的运行指标。前者回答「团队干得怎么样」，后者回答「工具本身会不会突然不可用」，两者的采集频率、失败语义和告警对象都不同，混在一个面板里会让根因定位变得含混。

## Jira 的版本要求

Jira 有三种运行方式：Jira Cloud、Jira Data Center 和 Jira Server。该集成兼容 Jira Data Center 实例（用户把 Jira 跑在 AWS 或 Azure 上）以及 Jira Server 实例（用户在自己的本地服务器上运行 Jira）。目前不兼容 Jira Cloud 实例。

## 快速监控 Jira

Jira 集成自带[预配置的仪表盘与告警](https://grafana.com/docs/grafana-cloud/reference/integrations/?pg=get-even-more-insights-from-jira-grafana-with-the-latest-grafana-cloud-integration&plcmt=in-text)，帮助用户快速上手。

### 仪表盘

Jira 集成仪表盘让 Grafana Cloud 用户能轻松跟踪 Jira 许可证的到期时间并据此提前规划。它还能让用户查看可用账号数量，并在可用用户数少于即将加入的团队成员数时，规划一次 Jira 许可证升级。

该仪表盘还允许用户查看 Jira 实例的资源利用率以及整体使用情况。

### 告警

有四条预配置告警：

- **LicenseExpired**：Jira 许可证已过期时告警。
- **LicenseWarning**：距 JIRA 许可证到期不足 7 天时告警。
- **NoUserCapacity**：服务器上已无可用用户账号时告警。
- **EmailErrorsHigh**：超过 1% 的邮件发送失败时告警。

## 开始使用

Jira 集成现已向 Grafana Cloud 用户开放。如果你还没用上 Grafana Cloud，我们有免费与付费方案可供选择，覆盖各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。这是开始观测指标、日志、链路和仪表盘最省事的方式。

想了解 Grafana Cloud 上的监控以及 Jira 的更多信息，请[查阅文档](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-jira/?pg=get-even-more-insights-from-jira-grafana-with-the-latest-grafana-cloud-integration&plcmt=in-text)，或加入 Grafana Community Slack 的 #integrations 频道。

## 告诉我们你的想法

请继续关注我们后续关于如何用好 Grafana Cloud Jira 集成的内容。也欢迎告诉我们你想看到什么！你可以在[Community Slack](https://grafana.slack.com/archives/C02258LJ6HY) 上与 Cloud Integrations 团队交流。

## 总结

- **分工要守住**：Jira Enterprise 插件管研发效能指标，Jira 集成管 Jira 服务自身健康；两条线各自告警，不要合并成一个「Jira 大盘」以免根因模糊。
- **四条告警覆盖的是「到期/容量」类事故**：许可证到期、剩余不足 7 天、名额耗尽、邮件失败率超 1%。这些都属于「不监控就一定会在最坏时刻发现」的类型。
- **适用边界**：仅支持 Jira Data Center 与 Jira Server，Jira Cloud 用户用不上；计划迁移到 Cloud 的团队要提前考虑这段监控能力的缺口。
- **容易踩的坑**：把「有空余名额」当成容量充足。名额反映的是许可证授权，不等于服务器负载能力，资源利用率还要另看仪表盘。
