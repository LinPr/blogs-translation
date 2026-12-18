# Grafana Alerting：Grafana 9 中的最新更新一览

> 原文标题：Grafana Alerting: Explore our latest updates in Grafana 9
> 原文链接：https://grafana.com/blog/grafana-alerting-explore-our-latest-updates-in-grafana-9/
> 发布日期：2022-06-15

---

## 核心要点

- Grafana 9 起，[Grafana Alerting](https://grafana.com/products/alerting?pg=blog&plcmt=body-txt) 成为默认告警系统；老的「legacy alerting」还能回滚，但会在 Grafana 10 正式移除。
- **多维告警**：一条规则可按 label 派生出多条独立的 alert instance，不再需要为每个对象各建一条规则或绑到面板上。
- **通知策略（notification policies）**是一棵策略树，每个子策略按 label 匹配，一条告警可同时路由到多个 contact point。
- **Silences** 只阻断通知生成，不停止规则求值，也不隐藏 UI 里的告警状态——设计上是刻意保留可观测性。
- **Mute timings** 可按时间段静音，解决「周末/家庭活动不想被 page」的诉求，这是社区呼声最高的功能之一。
- 后续路线图包括：告警创建与管理 UI 改进、RBAC、基于 Grafana 9.0 provisioning API 的 Terraform provider 更新、更平滑的迁移路径、模板改进。

## 导读

Grafana 8 把面板告警和 Prometheus 风格告警合并成一套统一体验，Grafana 9 则把它设为默认并补齐了社区提了一年的缺口。这篇文章逐条说明四个新能力：多维告警、通知策略与路由、静音、静音时段，并给出 Grafana 10 移除 legacy alerting 的时间点。如果你正在把告警从面板迁到规则，或者被每条规则只能对应一个对象、一次告警风暴刷爆 Slack 的问题困住，这篇给出的模型是最小必要的认知框架。

一条告警从「规则」走到「你的手机」要经过四段，理解这个链路比记住四个功能名更重要：

![一条告警规则按 label 派生出多条 alert instance，实例再沿通知策略树逐级匹配、按分组去重，最终投递到具体的 contact point；silence 与 mute timing 作用在通知生成这一层。](/images/posts/grafana/946-grafana-alerting-explore-our-latest-updates-in-grafana-9/01-notification-path.svg)

Grafana 8 对告警做了一次大改版。我们打造了[统一的告警体验](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=blog&plcmt=body-txt)，它实现了一套跨所有产品通用的工作流，把 Grafana 面板告警和 Prometheus 风格告警合并进同一块玻璃面板。我们把它先做成开源特性，确保你从第一天起就能自愿开启试用，无论你用的是哪种形态的 Grafana（[OSS](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、[Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 还是 [Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt)）。

过去一年里，我们收到了大量关于新告警系统的社区反馈。有些是称赞，更多的是建议我们如何做得更好。我们听到了。我们做了很多打磨，并会持续、定期地做体验改进。

随着 Grafana 9 在 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上发布，[Grafana Alerting](https://grafana.com/products/alerting?pg=blog&plcmt=body-txt) 现在已是默认告警系统；伴随这一变化，我们基于你们的反馈带来了显著改进，以及更完善的文档和视频内容来帮助上手。

一如既往，我们感谢社区的坦率与贡献。也很高兴展示团队做出的部分改动：简化告警创建、提供所有告警的统一视图，以及让你能够组合多个数据源的数据来创建告警规则。

想更深入了解 Grafana Alerting 系统、并看一些最新升级的演示，请观看我们在 GrafanaCONline 2022 上的场次[「Alerting in Grafana 9: What's new and improved」](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)，现已可点播。

## Grafana Alerting 有哪些新东西？

### 多维告警

用户对告警规则的期望其实很简单：

1. 你有一条查询。
2. 你希望这条查询能触发多条告警。
3. 你希望能逐条控制这些告警。

在 Grafana 9 之前，告警必须绑定到某个面板或看板上。现在你可以[逐条控制一条规则产生的告警](https://grafana.com/docs/grafana/v8.5/alerting/unified-alerting/difference-old-new/?pg=blog&plcmt=body-txt)。

告警规则可以为[每条规则创建多个独立的告警实例](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/alert-instances/?pg=blog&plcmt=body-txt)，也就是多维告警。这个特性让你只用一条多维告警，就能获得对整个系统的可见性，既强大又灵活。

规则定义的是「什么时候告警」，但你可以对很多对象告警！举个现实例子：假设你有个智能家居，想知道窗户什么时候开着。用 Grafana Alerting，你可以只建一条告警——「窗户开着就告诉我」——然后每扇窗都会给你一条「窗 x 开着！」。你不需要建多条规则。


### 告警的分组与路由

Grafana Alerting 允许你根据自定义的 label，把每个告警实例路由到指定的 contact point。

但新能力也带来新责任。当告警风暴来临时，你可能被同时触发的好几百条告警淹没。你多半不希望另一端收到 100 条通知。

[通知策略（notification policies）](https://grafana.com/docs/grafana/latest/alerting/notifications/?pg=blog&plcmt=body-txt)就是用来解决这个问题的。它们是一组规则，规定告警在何时、何地、以何种方式被路由到[contact points](https://grafana.com/docs/grafana/latest/alerting/contact-points/?pg=blog&plcmt=body-txt)。（这些以前叫[通知渠道 notification channels](https://grafana.com/docs/grafana/v8.4/alerting/old-alerting/notifications/?pg=blog&plcmt=body-txt)。）把通知策略和[分组](https://grafana.com/docs/grafana/latest/alerting/notifications/?pg=grafana-alerting-explore-our-latest-updates-in-grafana-9&plcmt=in-text#grouping)能力结合起来，你可以确保与系统某个组件相关的所有告警被打包在一起，这样 Grafana 会发出一条紧凑的通知，里面包含这条告警规则涉及的所有环境。

通知策略是树形结构，每个策略可以有一个或多个子策略。除根策略之外，每个策略都可以匹配特定的告警 label。每条告警先由根策略求值，再依次由各子策略求值，从而把你的告警匹配到多个 contact point 上。结果就是：一条告警可以基于特定的 [label 条件](https://grafana.com/docs/grafana/latest/alerting/fundamentals/annotation-label/?pg=grafana-alerting-explore-our-latest-updates-in-grafana-9&plcmt=in-text#labels)通知多个渠道。是不是很酷？


### 静音告警

俗话说：沉默是金——这在告警里尤其成立。[Silences](https://grafana.com/docs/grafana/latest/alerting/silences/?pg=grafana-alerting-explore-our-latest-updates-in-grafana-9&plcmt=in-text#silences) 让你停止一条或多条告警规则发出的通知。有了这个新特性，你甚至可以按特定条件部分暂停某条告警。

不过，silences 只是阻止通知被创建。它们既不阻止告警规则被求值，也不阻止告警实例显示在界面上。这是刻意设计的：你能看到求值的当前状态，但寻呼机一侧收不到通知，这样你既获得了完全透明，也保留了对告警系统内部状况的可见性。

> 💡 **译注**：这个「静音但不停止求值」的取舍很关键。如果 silence 直接暂停规则，你就失去了告警风暴期间最有用的信息——系统到底在报什么、是恢复了还是在恶化。把「检测」和「投递」两件事切开，静音只影响投递，等于给你一个安全的观察窗口；反过来，mute timing 作用在更靠后的时间维度上，两者叠用时要弄清是哪一层被静音了。

### 静音时段

[静音时段（mute timings）](https://grafana.com/docs/grafana/latest/alerting/notifications/mute-timings/?pg=blog&plcmt=body-txt)是社区呼声很高的功能，我们听得很清楚。Grafana 9 起，Grafana Alerting 允许你指定一个时间区间，期间不生成也不发送新通知。

比方说，你现在可以给若干条或全部路由设置静音时段，这样周末或参加家庭活动时就不会被 page。

## Grafana Alerting 的下一步

Grafana Alerting 系统里这些新增和改进的功能，在 Grafana 9 中对所有用户默认开启。目前 Grafana 用户仍可以选择[回滚](https://grafana.com/docs/grafana/latest/alerting/migrating-alerts/roll-back/?pg=blog&plcmt=body-txt)到原来基于面板的告警体验（现在叫「legacy alerting」），但我们会在 Grafana 10 中正式移除该功能。

以下是我们即将推出的一些 Grafana Alerting 更新：

- 改进创建和管理告警的用户体验
- 增加基于角色的访问控制（RBAC）
- 基于 Grafana 9.0 中新的 provisioning API，[更新我们的 Terraform provider](https://grafana.com/blog/2022/09/20/grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting/?pg=grafana-alerting-explore-our-latest-updates-in-grafana-9&plcmt=in-text)
- 改进迁移路径，尽量减少数据丢失的可能
- 改进模板

未来几周我们会针对其中一些改进发布专门的文章，敬请关注。想了解更多，请阅读 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/about-alerting/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 和看板最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **先分清规则与实例**：规则是「何时告警」的定义，实例是「哪些对象正在告警」；多维告警把一对多拆开，才谈得上逐条静音、逐条路由。
- **分组是防告警风暴的第一道闸**：没有 grouping，100 条实例就是 100 条通知；有了 grouping，它们合成一条含全部受影响环境的通知。
- **静音分两层**：silences 砍掉通知但保留状态可见，mute timings 按时间窗砍掉投递；生产里两者常常并用，排查「为什么没收到」时要先确认是哪一层。
- **迁移有截止期**：legacy alerting 会在 Grafana 10 移除，跨版本升级前要先把面板告警迁到告警规则。
- **告警即代码在补课**：RBAC 与 provisioning/Terraform 支持到位之后，告警配置才能真正进 Git 走 review 流程。
