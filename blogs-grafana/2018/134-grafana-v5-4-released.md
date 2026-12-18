# Grafana v5.4 发布

> 原文标题：Grafana v5.4 Released
> 原文链接：https://grafana.com/blog/grafana-v5-4-released/
> 发布日期：2018-12-04

---

## 核心要点

- 告警新增 `For` 设置：指标一旦越过阈值先进入 `Pending` 状态且不发通知，持续超过 `For` 时长才转 `Alerting` 并发出告警，这是 v5.4 抑制误报的核心手段。
- 同时支持关闭 `OK`（恢复）通知的发送，避免告警恢复时再打扰一遍。
- Google Stackdriver 数据源补齐模板查询（templating query）支持，并提供全新的模板查询编辑器，支持变量链式依赖。
- 从 v5.4 起所有数据源（含插件数据源）都能实现自己的模板查询编辑器；Stackdriver 是第一个受益者。
- MySQL 获得图形化查询构建器；Graph 面板支持高亮工作日/时间段，单点序列也会自动画点；团队（Team）层级新增首页 dashboard、时区、主题三项偏好设置。

## 导读

这是 Grafana v5.4 的发布说明。整篇围绕五组改动展开：告警的 `For` 状态机、Stackdriver 的模板查询、MySQL 的图形化查询构建器、Graph 面板的两处细节增强，以及团队级偏好设置。其中 `For` 是唯一一项改变了「判断逻辑」而不只是「界面」的功能，它把告警从二态（OK / Alerting）扩展为三态（OK / Pending / Alerting），从而在不牺牲检测灵敏度的前提下过滤抖动。其余改动更偏可用性：让不熟 SQL 的人也能查 MySQL、让 GCE 上的 Grafana 免去手工上传服务账号私钥、让团队有自己的默认首页。读完这篇，你能判断该不该升级，以及升级后哪些配置项需要复查。

---

## v5.4 稳定版发布！

Grafana v5.4 带来了新功能、大量增强与 bug 修复。本文会详述主要的新功能和增强项。

- [告警](#alerting)：用新的 `For` 设置限制误报
- [Google Stackdriver](#google-stackdriver)：现在支持模板查询
- [MySQL](#mysql-query-builder)：有了新的查询构建器！
- [Graph 面板](#graph-panel-enhancements)：高亮时间段等
- [团队偏好](#team-preferences)：给你的团队各自的首页 dashboard

## 告警

Grafana v5.4 带来一个新的告警规则设置，名为 `For`，它非常有助于消除误报。如果一条告警规则配置了 `For`，而查询违反了配置的阈值，它会首先从 `OK` 变为 `Pending`。从 `OK` 变为 `Pending` 时，Grafana 不会发送任何通知。一旦这条告警规则的触发状态持续超过 `For` 时长，它才会变为 `Alerting` 并发送告警通知。通常来说，使用这个设置总是个好主意——收到误报往往比等几分钟再收到告警通知更糟。

在截图中你可以看到一条使用 `For` 设置的告警示例时间线。大约 16:04 时告警状态变为 `Pending`，4 分钟后变为 `Alerting`，此时才发送告警通知。一旦序列回落到正常水平，告警规则就回到 `OK`。[了解更多](https://grafana.com/docs/alerting/rules/?pg=grafana-v5-4-released&plcmt=in-text#for)。

此外，现在还支持关闭 `OK` 告警通知的发送。[了解更多](https://grafana.com/docs/alerting/notifications/?pg=grafana-v5-4-released&plcmt=in-text#disable-resolve-message)。

下图是 `For` 引入的三态流转，注意 `Pending` 阶段是静默的：

```
    ┌─────────────┐
    │      OK     │   指标正常：不发送任何通知
    └─────────────┘
          │  指标越过阈值
          ▼
    ┌─────────────┐
    │   Pending   │   持续越界观察期：仍然不发通知
    └─────────────┘
          │  越界持续超过 For 时长
          ▼
    ┌─────────────┐
    │   Alerting  │   此时才发出告警通知
    └─────────────┘
          │
          └──  指标回落至正常 → 回到 OK（该恢复通知可关闭）
```

> 💡 **译注**：`For` 的本质是把「瞬时越界」和「持续越界」分开对待，代价是引入一段固定延迟。关键在于它并没有降低检测灵敏度——采样与查询仍然逐点判断，只是把「确认」这一步交给时间。因此 `For` 的取值要和数据采集间隔匹配：如果指标每 5 分钟才上报一次，把 `For` 设成 1 分钟毫无意义，状态机根本来不及看到第二次越界；反过来，`For` 设得过长，等于让真正的故障在无人知晓的状态下多跑好几分钟。经验上取 3–5 个采集周期比较稳妥。另外要注意 `Pending` 期间规则仍然占着状态、会被记录，所以它不等于「忽略」。

## Google Stackdriver

Grafana v5.3 内置了对 [Google Stackdriver](https://cloud.google.com/stackdriver/) 的支持，让你可以在 Grafana 里可视化 Stackdriver 的指标。当时缺失的一个重要功能是对模板查询的支持。现在这个功能已经补上，同时还带来了一个全新的 Stackdriver 模板查询编辑器。

Stackdriver 模板查询编辑器让你从一组 Query Type 中选择。选择后会展示额外的下拉框，帮你找到、过滤并选中你关心的模板值，详见截图。该模板查询编辑器还支持串联多个变量，让你能轻松定义依赖于其他变量的变量。

Stackdriver 是第一个支持自定义模板查询编辑器的数据源。但从 Grafana v5.4 起，所有数据源——包括插件数据源——都可以创建自己专属的模板查询编辑器。

此外，如果 Grafana 运行在 Google Compute Engine（GCE）虚拟机上，现在它可以自动从 metadata server 获取默认凭据。这样做的好处是不必为服务账号生成私钥文件，也不必把该文件上传到 Grafana。[了解更多](https://grafana.com/docs/features/datasources/stackdriver/?pg=grafana-v5-4-released&plcmt=in-text#using-gce-default-service-account)。

关于如何开始使用，请阅读[在 Grafana 中使用 Google Stackdriver](https://grafana.com/docs/features/datasources/stackdriver/?pg=grafana-v5-4-released&plcmt=in-text) 获取更详细的信息。

## MySQL 查询构建器

Grafana v5.4 为 MySQL 带来了新的图形化查询构建器。这让 MySQL 的集成更贴近其他一些数据源，也让高级用户和初学者都能更容易地在 MySQL 里处理时间序列。更多内容见[文档](https://grafana.com/docs/features/datasources/mysql/?pg=grafana-v5-4-released&plcmt=in-text#query-editor)。

## Graph 面板增强

Grafana v5.4 的 Graph 面板支持高亮工作日和/或特定时间段。这应该能让对比周末、工作时间和/或非工作时间变得更容易。

此外，当在 Graph 面板里把序列渲染为折线时，如果某个序列只有一个数据点、因而无法建立连接线，现在会自动为该数据点渲染一个点。这应该能让你在只收到单个数据点时更容易理解发生了什么。

## 团队偏好

除了已有的组织（Organization）和用户 Profile 层级的定制之外，Grafana v5.4 还支持为团队（Team）定制首页 dashboard、时区和主题。

1. 在用户 Profile 层级指定偏好会覆盖团队和/或组织层级的偏好。
2. 在团队层级指定偏好会覆盖组织层级的偏好。

## 变更日志

查看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 文件，获取新功能、变更和 bug 修复的完整列表。

## 总结

- `For` 是本次唯一改变判断逻辑的功能：三态（OK / Pending / Alerting）让「瞬时抖动」与「持续故障」在机制上被区分开，`Pending` 期间静默是它能抑制误报的原因。取值需与采集间隔匹配，建议 3–5 个采集周期。
- 关闭 `OK` 通知和 `For` 是互补的两件事：前者减少「恢复正常」时的噪声，后者减少「刚越界」时的噪声，配置时应一起考虑，否则容易一边抑制误报、一边被恢复消息刷屏。
- Stackdriver 的模板查询编辑器不是一次孤立的功能补齐，而是打开了一个扩展点——所有数据源（含插件数据源）自此都能自定义模板查询 UI，这影响的是插件生态的表达能力。
- GCE 上从 metadata server 取默认凭据消除了一项常见的运维负担（不在机器上存放服务账号私钥文件），但也意味着权限由实例的身份决定，迁移或复用到非 GCE 环境时需要另配凭据。
- 团队偏好遵循「越具体越优先」：User Profile > Team > Organization。部署时要注意这一优先级，否则会出现「组织统一了时区、个别用户看不到预期时间」这类排查成本很高的问题。
