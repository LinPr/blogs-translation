# Grafana OnCall 正式上线 Grafana Cloud，并提供慷慨的免费额度

> 原文标题：Grafana OnCall is now generally available on Grafana Cloud, with a generous free tier
> 原文链接：https://grafana.com/blog/grafana-oncall-is-now-generally-available-on-grafana-cloud-with-a-generous-free-tier/
> 发布日期：2022-02-03

---

## 核心要点

- Grafana OnCall 从 2021 年 11 月 ObservabilityCON 的 beta 预览转为 **GA**，覆盖 Grafana Cloud 的免费与付费计划。
- 支持 Slack、Telegram、语音、SMS 告警，提供值班表、升级链（escalation chains）、自动分组去噪，并集成 Datadog、New Relic、AWS SNS 等现有告警源。
- 计费模型按「计费月内实际在值班的用户」（active users）而非「已配置用户」（provisioned users）收费，这是 beta 客户反复提出的诉求。
- 永久免费额度覆盖 **3 名 OnCall 用户**的 Slack / 语音 / SMS 通知。
- 同一天还发布了 Grafana Incident 的 preview，两者构成「告警 → 值班 → 事故处理」的闭环。

## 导读

值班工具的核心矛盾在于收费口径：按「配置进来的人」收费，会让团队倾向于少建账号、共用账号，最终值班表失真、责任不清。Grafana OnCall 的 GA 选择按实际在值班的活跃用户计费，并把免费额度定在 3 名用户，正是针对这个痛点。这篇发布公告除了讲定价，还交代了 beta 期间补上的几处能力：独立的升级链标签页、多团队支持、日历轮值校验、以及 Telegram 渠道。如果你正在评估替代 PagerDuty 一类工具，这篇能帮你判断它在 Grafana Cloud 体系里的位置。

---

今天我们宣布 [Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt) 在 Grafana Cloud 上正式可用（GA），覆盖所有付费与免费计划。（[获取 Grafana Cloud 并立即试用](https://grafana.com/get/?pg=blog&plcmt=body-txt)。）

交付优秀软件的一个重要部分，是在不可避免的事故发生时，确保对的人拿到对的信息。我们希望通过 Grafana OnCall 帮你做到这一点——这是一个易用、开发者优先的值班管理工具，构建在你熟悉且喜爱的 Grafana 技术栈之上。

下面我们深入介绍今天为 Grafana OnCall 发布的内容，以及一个我们认为你会喜欢的新 preview。

## Grafana OnCall GA

[Grafana OnCall 于去年 11 月](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=blog&plcmt=body-txt)在 ObservabilityCON 上以 beta 预览形式发布，今天我们很高兴它已进阶为正式可用状态。Grafana OnCall 的特性包括：

- Slack、Telegram、语音与 SMS 告警
- 轻松创建与管理值班表
- 自动升级，配合灵活路由，确保故障有人处理
- 在你熟悉且喜爱的 Grafana UI 内集中查看事故
- 自动分组，减少告警风暴与噪声
- 丰富的集成，包括 Datadog、New Relic 与 AWS SNS，以支持现有的告警配置

自 beta 预览发布以来，我们一直与 beta 客户紧密合作，改进这些特性，并从他们那里了解什么样的定价才算合理公平。

## Grafana OnCall 的改进

- 我们最终确定了升级链（escalation chain）的概念，它现在有了独立的标签页。灵活而强大的升级链确保在故障期间一定能找到人。

- 我们加入了多团队支持，帮助大型组织跨多个团队管理。

- 在处理日历、设置值班轮换时有了更好的护栏。例如，如果你在 Google Calendar 集成中把某个用户名字拼错，Grafana OnCall 现在会提醒你。

- 新增 Telegram 支持，帮助那些不用 Slack、或者不在手机上运行 Slack 的用户。

> 💡 **译注**：升级链（escalation chain）和值班表（schedule）是两个不同维度，容易混淆。值班表回答「现在该谁」，升级链回答「如果他不接，接下来找谁、多久之后找」。把升级链拆成独立标签页，实际是把「组织架构」和「值班轮转」解耦：同一套升级链可以被多个值班表复用，改人不用改轮转规则，改轮转也不用动升级顺序。

## Grafana OnCall 的免费与付费计划

作为 GA 发布的一部分，我们为 Grafana OnCall 引入了定价。定价的核心思路是：只对计费月内**实际在值班（使用 OnCall）**的用户收费，也就是活跃用户，而不是已配置的用户。这正是 beta 用户一直以来的诉求。

Grafana OnCall 也包含在 Grafana Cloud 慷慨的永久免费额度中，覆盖 3 名 OnCall 用户的 Slack / 语音 / SMS 通知。

你可以[在这里了解更多定价信息](https://grafana.com/pricing/?pg=blog&plcmt=body-txt)。

## 这仅仅是开始

Grafana OnCall 有一份令人兴奋的路线图。今天，我们还同时推出了 [Grafana Incident](https://go2.grafana.com/incident-beta-interest.html?pg=blog&plcmt=body-txt) 的 preview，它通过自动化常见任务、给团队一个专门的工作场所，让事故响应管理更轻松。关于 Grafana Incident 的更多内容，请阅读博客上的[这篇文章](https://grafana.com/blog/2022/02/02/announcing-grafana-incident-smart-incident-management-for-your-teams/?pg=blog&plcmt=body-txt)。

## 立即试用 Grafana OnCall

要在 Grafana Cloud 中开始使用 Grafana OnCall，只需点击 Grafana 实例左侧主导航里的 Grafana OnCall 图标。它在 Grafana Cloud 的所有套餐中都可用。

如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[立即注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，享受不限量的 metrics、logs、traces 与用户数、长期保留，以及高级团队协作特性。

想进一步了解 Grafana OnCall，可以阅读[文档](https://grafana.com/docs/grafana-cloud/oncall/?pg=blog&plcmt=body-txt)，并报名 2 月 23 日的「[Grafana OnCall 入门](https://grafana.com/go/webinar/getting-started-with-grafana-oncall/?pg=blog&plcmt=body-txt)」网络研讨会。

## 总结

- **收费口径是重点**：按 active user 而非 provisioned user 计费，意味着轮值表里可以放心给所有人建账号，不必为了省钱共用账号——这条直接影响到值班制度的可执行性。
- **免费额度边界**：3 名用户、Slack / 语音 / SMS 通知；小团队可以直接跑起来，超出后按实际参与者付费。
- **能力补全**：独立升级链标签页、多团队、日历轮值校验、Telegram 渠道，都是 beta 期间暴露出来的实际缺口。
- **与 Incident 的关系**：OnCall 负责「把告警送到人」，Incident 负责「人凑齐之后怎么协作」；两者同一天发布，是同一套事故响应闭环的两段。
- 一句话：值班工具的定价模型，比它的功能列表更能决定一个团队能不能把它用对。
