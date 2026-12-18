# 视频：如何上手 MongoDB 与 Grafana

> 原文标题：Video: How to get started with MongoDB and Grafana
> 原文链接：https://grafana.com/blog/video-how-to-get-started-with-mongodb-and-grafana/
> 发布日期：2022-08-10

---

## 核心要点

- MongoDB Enterprise plugin 解锁两类数据：MongoDB 里存的业务数据，以及监控 MongoDB 自身运行状况的诊断指标，两者都能用来可视化、探索和告警。
- 插件面向两类用户：持有 Grafana Cloud 账号的用户，或持有 Grafana Enterprise license 的用户。
- 上手时间不到 3 分钟：几次点击把 MongoDB 与 Grafana Cloud 连起来，再按视频步骤配置数据源、执行查询。
- 插件自带查询编辑器，可以直接粘贴 MongoDB 查询语句，无需做任何改写。
- 配好之后即可用 template variable 和各类 visualization 搭动态 dashboard。
- 该插件在 Grafana Cloud Pro 中属于 add-on，也可通过 Grafana Enterprise license 使用。

## 导读

这是一篇很短的视频导读，内容本身不复杂，但点出了一个常被混淆的区别：MongoDB 的 Grafana 插件同时提供了「查业务数据」和「查数据库自身诊断指标」两条路径，而后者才是把 MongoDB 当被监控对象时的入口。文中的关键前提是授权方式——插件不是开箱即用的 OSS 功能，需要 Grafana Cloud Pro 的 add-on 或 Grafana Enterprise license。如果你只是想在 Grafana 里看一眼 Mongo 集合里的数据，这篇能告诉你要准备什么；如果想要完整的 Mongo 监控 dashboard，重点应放在诊断指标那一侧。

---

MongoDB 是世界上最流行的 NoSQL 数据库之一，数百万开发者用它存储从电商交易到用户登录的应用指标数据。

面向 Grafana 的 [MongoDB Enterprise 插件](https://grafana.com/grafana/plugins/grafana-mongodb-datasource/?pg=blog&plcmt=body-txt)——持有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) license 的用户均可使用——能把 MongoDB 里存储的全部数据，以及用于监控 MongoDB 自身的诊断指标，一并解锁出来做可视化、探索和告警。

下面用不到 3 分钟演示如何在 Grafana Cloud 上上手 MongoDB Enterprise 插件。

用几次点击把 MongoDB 与 Grafana Cloud 连接起来之后，你就可以跟着视频的分步指南配置 Grafana 并执行查询。（额外好处：MongoDB 插件提供了一个编辑器，你可以直接在里面编写或粘贴 MongoDB 查询语句，不需要做任何修改。）

Grafana 与 MongoDB 配置完成后，你就可以立刻用 [template variable](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=body-txt) 和丰富多样的 [visualization](https://grafana.com/docs/grafana/latest/visualizations/?pg=blog&plcmt=body-txt)，基于自己的数据搭建动态 Grafana dashboard。

> 💡 **译注**：为什么插件要强调「可以直接粘贴原生 MongoDB 查询」？多数数据源插件会定义自己的查询模型，用户得把原有语句翻译成插件的 DSL，迁移成本高、出错点也多。允许直接贴原始查询，意味着已经在用的查询、聚合管道可以零改动搬进 Grafana，这在「先让数据能看，再谈优化」的场景里能显著降低接入阻力。另外要注意上文提到的「诊断指标」——它指的是 MongoDB 自己暴露的 server status 一类指标，与业务集合是两条不同的数据路径，做数据库监控时以后者为主。

## 进一步了解 Grafana 与 MongoDB

MongoDB Enterprise 插件可通过 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) license 使用，或作为 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) Pro 账号的 add-on 使用。如果你还没有在用 Grafana Cloud——上手可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=MongoDB)，包含不限量的指标、日志、trace 和用户，长期保留，并可访问一个 Enterprise 插件。

想了解更多信息或开始使用，请查看 [MongoDB 解决方案页面](https://grafana.com/solutions/mongodb/visualize/?pg=blog&plcmt=body-txt)，或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=MongoDB&pg=blog&plcmt=body-txt)。

另外，如果你在 EMEA 时区，欢迎报名我们即将在 8 月 10 日 8:00 UTC 举办的网络研讨会[「用 Grafana 插件统一你的数据：Datadog、Splunk、MongoDB 及更多」](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-emea/?pg=blog&plcmt=body-txt)。

---

## 总结

- **一次接入，两条数据路径**：插件既查 MongoDB 中的业务数据，也查 MongoDB 自身的诊断指标。前者用于业务分析，后者才是数据库监控的主线。
- **授权是前置条件**：插件不是 Grafana OSS 的默认能力，需要 Grafana Cloud Pro 的 add-on 或 Grafana Enterprise license；Grafana Cloud 免费层用户需先确认自己所在的套餐。
- **接入成本主要在「连接」而非「查询」**：插件允许直接粘贴原生 MongoDB 查询，省掉了改写语句这一步，因此真正的准备工作是把连接串、认证和网络打通。
- **上完手就到 dashboard**：template variable 负责在多实例/多集合之间切换，visualization 负责呈现，两者组合才能把「能查」变成「能看」。
- **适用边界**：这类插件适合已经在用 Grafana 做统一可观测性入口的团队；如果只需临时查数，直接用 `mongosh` 往往更快。
