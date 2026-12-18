# 用 Jira、ServiceNow、GitHub、GitLab 插件把软件开发流程画进同一块仪表盘

> 原文标题：Learn how to use the Jira, ServiceNow, GitHub, and GitLab plugins for Grafana for better visibility into software development
> 原文链接：https://grafana.com/blog/learn-how-to-use-the-jira-servicenow-github-and-gitlab-plugins-for-grafana-for-better-visibility-into-software-development/
> 发布日期：2021-07-28

---

## 核心要点

- Grafana 对 GitHub、GitLab、Jira、ServiceNow 四个研发协同工具都有 data source 插件，目标是把「软件运营」的指标并到同一块 glass pane 上。
- 可用范围并不一致：GitHub 插件对所有 Grafana 用户开放，Jira、GitLab、ServiceNow 需要 Grafana Cloud 账号或 Grafana Enterprise 许可。
- 演示者是 Grafana Labs 高级工程经理 Justin Hunthrop，重点是「不用盯着团队做事，也能看到交付流程的状态」。
- 与之配套的 Grafana Cloud Pro 提供 14 天免费试用，含不限量 metrics、logs、traces 与用户数、长期保留，以及一个 Enterprise 插件的使用权。
- 该文已更新，以反映 Grafana Enterprise data source 插件在 Grafana Cloud 用户中可用性的变化。

## 导读

这篇文章本身是一场网络研讨会的导流页，回答的是「研发流程数据能不能和系统指标放在一起看」这个具体问题。结论是能：Grafana 分别为 GitHub、GitLab、Jira、ServiceNow 提供了 data source 插件，把 issue、PR、流水线、变更单这些对象变成可查询的数据源。读完你至少能判断两件事——你所在的 Grafana 部署能不能用这些插件（授权决定了这件事），以及该去报名哪场演示看具体做法。

---

> 本文已更新，以反映 Grafana Enterprise data source 插件在 Grafana Cloud 用户中可用性的变化。

GitHub、GitLab、Jira 和 ServiceNow 是当下最流行的几款软件开发工具，而 Grafana 与它们每一个都有深度集成。可以看看我们的 [Grafana 插件网络研讨会](https://grafana.com/go/webinar/grafana-plugins-demo-github-gitlab-jira-servicenow-and-more/?pg=blog&plcmt=body-txt)，其中专门讲了这几个 data source 插件，以及如何搭出一块统一视图（single pane of glass）来查看研发运营指标的最佳实践。

Grafana Labs 高级工程经理 Justin Hunthrop 会演示如何用下面这些插件挖掘出研发团队的运转情况，而不必去微观管理日常操作：

- [Jira](https://grafana.com/solutions/jira/visualize/?pg=blog&plcmt=body-txt)（Grafana Cloud 账号或 Grafana Enterprise 许可用户可用）
- [GitHub](https://grafana.com/grafana/plugins/grafana-github-datasource/?pg=blog&plcmt=body-txt)（所有 Grafana 用户可用）
- [GitLab](https://grafana.com/solutions/gitlab/visualize/?pg=blog&plcmt=body-txt)（Grafana Cloud 账号或 Grafana Enterprise 许可用户可用）
- [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)（Grafana Cloud 账号或 Grafana Enterprise 许可用户可用）

在这场研讨会上，你还会了解到其他 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) data source 插件。更多信息可以看我们的[解决方案页面](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，也可以[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&%3Fpg=blog&plcmt=body-txt&pg=learn-how-to-use-the-jira-servicenow-github-and-gitlab-plugins-for-grafana-for-better-visibility-into-software-development)。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在注册即可获得 14 天免费试用的 Grafana Cloud Pro](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，不限量的 metrics、logs、traces 和用户数，长期保留数据，还能用上一个 Enterprise 插件。*

> 💡 **译注**：这里真正需要留意的是授权边界，而不是插件清单。Grafana OSS 一个 dashboard 里可以混排任意多个数据源，但 Enterprise data source 插件是**在插件加载阶段**就被许可门控的：没有 Cloud 账号或 Enterprise 许可，插件根本装不上，而不是装上之后只报个水印。所以「我的 Grafana 能不能查 Jira」取决于部署形态——自建 OSS 要单独买 Enterprise 许可，Cloud 用户则按套餐是否含 Enterprise 插件来定。同一篇文章里 GitHub 插件对所有人免费、其余三个要授权，这个差异在上表里已经写清楚，读的时候不要把它当成行文疏忽。

---

## 总结

- **插件解决的是「数据源异构」，不是「数据模型统一」**：Jira 的 issue、GitHub 的 PR、ServiceNow 的变更单字段各不相同，最终仍要靠每条面板自己写查询和转换。
- **授权先于功能**：GitHub 插件全员可用；Jira、GitLab、ServiceNow 需要 Grafana Cloud 账号或 Grafana Enterprise 许可，选型时先确认这一点。
- **「不微观管理团队」是这类 dashboard 的正确用法**：看的是 WIP、评审耗时、变更频率这类流程量，而不是个人产出排名。
- **注意文章时效**：文首的更新说明表明 Enterprise 插件在 Cloud 上的可用性发生过变化，落地前应对照当前套餐条款，而不是照抄 2021 年的描述。
- 一句话：这篇是研讨会导流页，价值在于把四个研发工具插件的可用范围讲清楚了。
