# Grafana OnCall 发布：最省事的 on-call 管理方式

> 原文标题：Announcing Grafana OnCall, the easiest way to do on-call management
> 原文链接：https://grafana.com/blog/announcing-grafana-oncall/
> 发布日期：2021-11-10

---

## 核心要点

- Grafana OnCall 于 2021 年 11 月进入 beta preview，Grafana Cloud 的免费版与付费版用户全部可用，入口在 Grafana 主界面左侧导航的 OnCall 图标。
- 产品源自 Ildar Iskhakov 与作者三年前创立的 Amixr Inc.，该公司于 2021 年被 Grafana Labs 收购，能力随后并入 Grafana Cloud。
- 排班不走自研表单：任何带 iCal 地址的日历都能用，事件名填团队成员的 Grafana 用户名即可定义谁在值班。
- 升级路径支持 `IF` / `ELSE IF` / `ELSE` 路由逻辑，可按 payload 字段（如 `"severity": "critical"` 或 `"namespace": "synthetic-monitoring-dev-.*"`）分派到不同 escalation chain。
- 告警在 Slack 内自动分组，用来压制「告警风暴」，减少事故期间团队承受的噪声；已支持 Datadog、New Relic、AWS SNS 等监控系统的集成。

## 导读

这是一篇产品发布公告，讲的是 Grafana Labs 收购 Amixr 之后交出的第一份成果：一个把 on-call 排班、升级策略和告警分组合进 Grafana Cloud 的工具。文章没有性能数据，也没讲实现细节，重点在「为什么现有工具不好用」和「新工具怎么少干活」——排班用现成日历、升级策略用可视化规则、事故视图就在 Grafana 里、告警在 Slack 里自动归并。如果你们团队还在用 Excel 排班表加一堆告警群，这篇能帮你判断值不值得迁过来。

---

管理现代软件开发的一个关键环节，是把 on-call 轮值建立起来并持续运转。但这件事往往伴随着大量重复劳动，部分原因是现有的许多工具既笨重，对开发者又不友好。

这就是我们兴奋地发布 [Grafana OnCall](https://grafana.com/products/cloud/features/?pg=announcing-grafana-oncall&plcmt=in-text#grafana-oncall) 的原因——一个易用的 on-call 管理工具，通过更简单的工作流和为开发者量身定制的界面，帮助减少 on-call 管理中的重复劳动。它现在已经以 beta preview 形式提供给所有 Grafana Cloud 用户，免费版与付费版套餐均可使用。

Grafana OnCall 诞生于 Amixr Inc.，这家公司由 Ildar Iskhakov 和我在三年前创立，今年早些时候被 Grafana Labs 收购。Ildar 和我认识超过 21 年了。我们小时候是最好的朋友，后来失去了联系，直到成年后在硅谷重逢。

我们创办 Amixr，是因为我们俩都亲身体会过值班的痛苦，觉得自己能把它做得更好。我们注意到，现有的 on-call 工具配置和维护都很复杂，对开发者不友好，而且与告警真正被处理的地方——Slack——缺少深度集成。

从一开始，Amixr 的使命就是打造一款简单易用的产品，让你能从小处起步，并随时间扩展 on-call 管理。当我们开始与 Grafana Labs 接触时，感觉很自然——两家公司都信奉打造易用、灵活、多用途的工具。加入 Grafana Labs 大家庭之后，我们一直在全力把产品中最好的部分集成进 Grafana Cloud，同时继续专注于让 on-call 管理变得超级简单。

有了 Grafana OnCall，DevOps 和 SRE 团队能够更高效地协作、优化 on-call 工作流，并最终更快地发现和解决事故。同时这一切都受益于与 [Grafana Cloud——我们全托管的可观测性栈](https://grafana.com/products/cloud/?pg=announcing-grafana-oncall&plcmt=in-text)——的深度集成。

## 轻松创建与管理 on-call 排班

首先，你可以完全通过日历来创建和管理 on-call 排班。事实上，任何有 iCal 地址的日历都能用。要安排值班时间，就创建日历事件，事件名用团队成员的 Grafana 用户名。这种做法有几个好处：

- 配置和设置非常快，让你能迅速试用 Grafana OnCall。
- 排班管理发生在团队已经熟悉的工具和工作流里，从而减少重复劳动。

## 自动升级与灵活路由，确保故障被处理

Grafana OnCall 提供了一个灵活的升级策略创建界面，确保故障被处理。其中包含强大的路由选项，支持 `IF`、`ELSE IF`、`ELSE` 逻辑，并能根据告警类型做调整。比如，你可以把 payload 里带 `"severity": "critical"` 的告警发到名为 `Bob_OnCall` 的 escalation chain；也可以为 payload 匹配 `"namespace": "synthetic-monitoring-dev-.*"` 的告警创建另一条路由，并选择名为 `NotifySecurity` 的 escalation chain。

下图示意一条告警从进入到最终触达值班人的分派路径：

![Grafana OnCall 的分派逻辑：先按告警 payload 命中路由，再由路由指向具体 escalation chain，最后由 Slack 完成通知并在频道内自动分组。](/images/posts/grafana/786-announcing-grafana-oncall/01-escalation-route.svg)

> 💡 **译注**：把「路由」和「升级链」分成两层，是这套设计里最实用的部分。路由负责回答「这条告警属于谁管」，升级链负责回答「找不到人时按什么顺序继续找、隔多久找下一次」。很多自建方案把两件事揉在一个脚本里，结果是每加一个团队就要改一次代码。而这里的路由条件基于 payload 中的 label 字段做正则匹配，和 Prometheus 的告警标签体系天然对齐，迁移时不必重写判定逻辑。

## 事故的统一视图，就在你熟悉的 Grafana UI 里

Grafana OnCall 提供所有事故的统一视图，就在 Grafana Cloud 和你熟悉的 Grafana UI 之中，让你快速查看和更新事故状态，并检索更早之前已解决的事故。

## 自动分组，减少告警风暴与噪声

借助 Grafana OnCall 在 Slack 内部对告警的自动分组，你可以避免告警风暴，减少事故期间团队暴露在噪声中的程度。

## 丰富的集成，支持你现有的告警配置

Grafana OnCall 支持广泛的监控系统，包括 Datadog、New Relic 和 AWS SNS。关于集成的更多信息，请[查看我们的文档](https://grafana.com/docs/grafana-cloud/oncall/oncall-integrations/?pg=blog&plcmt=in-text)。

## 现在就试试

Grafana OnCall 以 beta preview 形式提供给 Grafana Cloud 用户，免费版和付费版套餐都可以用。只需点击你 Grafana 实例左侧主导航里的 Grafana OnCall 图标即可。如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，享有不限量的 metrics、logs、traces 和用户数、长期留存，以及高级团队协作功能。

你可以阅读[文档](https://grafana.com/docs/grafana-cloud/oncall/?pg=announcing-grafana-oncall&plcmt=in-text)了解更多关于 Grafana OnCall 的信息，也可以观看 ObservabilityCON 的 session：[深入 Grafana、Prometheus 与 Alertmanager 的告警和 on-call 管理栈](https://grafana.com/go/observabilitycon/2021/alerting/?pg=blog&plcmt=in-text)。

---

## 总结

- **定位是「减少 toil」而不是「增强告警能力」**：Grafana OnCall 不替代 Alertmanager 做告警判定，它接管判定之后的分派、升级与协作环节。理解这个边界，才不会指望它解决告警规则写错的问题。
- **排班复用日历是刻意的取舍**：用 iCal 地址 + Grafana 用户名定义值班，好处是零学习成本、改班不用进后台；代价是排班能力受限于日历本身（例如复杂的轮换规则要在日历侧实现）。
- **路由与 escalation chain 两层解耦**是核心设计：路由按 payload 字段匹配决定归属，escalation chain 决定升级顺序与间隔，两者组合出的策略空间比单层脚本大得多。
- **Slack 自动分组是应对告警风暴的低成本手段**：同源告警在频道内归并成一条，事故期间人不必在刷屏里找关键信息。
- **beta preview 意味着可以试但不该赌**：免费版可用降低了试用门槛，但关键值班链路在 beta 期仍建议保留既有工具兜底。
