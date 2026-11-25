# Grafana dashboard 即代码：如何用 Git 管理你的 dashboard

> 原文标题：Grafana dashboards as code: How to manage your dashboards with Git
> 原文链接：https://grafana.com/blog/git-sync-grafana/
> 发布日期：2026-04-22

---


## 核心要点

- 在今年之内，我们计划扩展 Git Sync 的能力，包括增加对告警等其它 Grafana 资源的支持，并改进使用不同 Git provider 的整体体验
- 一旦启用，建立了活动连接的文件夹及其中的 dashboard 就会以 Git 为唯一可信来源
- 想了解更多，可以查阅我们的 Git Sync 文档
- Git Sync 的设计目标是让你能轻松地把 dashboard 以代码形式保存和管理——不需要复杂的配置
- 如果你还没有 as code 流水线，或者当前配置已经变得难以维护，它非常适合你

## 导读

在今年之内，我们计划扩展 Git Sync 的能力，包括增加对告警等其它 Grafana 资源的支持，并改进使用不同 Git provider 的整体体验。（全文分 1 个小节展开。）

---

想了解更多，可以查阅我们的 [Git Sync 文档](https://grafana.com/docs/grafana/next/observability-as-code/provision-resources/use-git-sync/?pg=git-sync-grafana&plcmt=in-text)。

## 如何开始使用 Git Sync

Git Sync 的设计目标是让你能轻松地把 dashboard 以代码形式保存和管理——不需要复杂的配置。如果你还没有 as code 流水线，或者当前配置已经变得难以维护，它非常适合你。

Git Sync 已在所有 Grafana 版本中正式可用。如果你有兴趣试用该功能，可以按文档[配置你的连接](https://grafana.com/docs/grafana/next/as-code/observability-as-code/git-sync/use-git-sync/?pg=git-sync-grafana&plcmt=in-text#view-current-status-of-synchronization)。

我们建议逐步采用 Git Sync，而不是在生产环境中一次性全量推开；先选一小批 dashboard 开始，再逐步扩展。想了解更多 Git Sync 的[当前限制](https://grafana.com/docs/grafana/latest/as-code/observability-as-code/git-sync/?pg=git-sync-grafana&plcmt=in-text#known-limitations)，请参阅我们的文档。

一旦启用，建立了活动连接的文件夹及其中的 dashboard 就会以 Git 为唯一可信来源。这意味着如果你删除了连接配置，你会看到所有 dashboard 从实例中消失。（它们仍然存在于 Git 仓库中，你可以用例如[新的 gcx CLI](https://github.com/grafana/gcx) 重新导入。）

我们希望你去探索不同类型的连接、把你的 dashboard 复制到 Git 或反向操作，并告诉我们你的想法。我们正在 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=git-sync-grafana&plcmt=in-text) 的 #git-sync 频道积极收集反馈，很期待听到你的想法。

下图示意 Git Sync 启用后的"真相来源"关系：

```
   启用前                                启用后
   ┌──────────────┐                     ┌──────────────┐
   │ Grafana 实例 │                     │ Git 仓库     │
   │  dashboard   │                     │  dashboard   │
   │  （真相来源）│                     │  （真相来源）│
   └──────────────┘                     └──────┬───────┘
                                               │ 同步（双向）
                                        ┌──────▼───────┐
                                        │ Grafana 实例 │
                                        │ 只读镜像视图 │
                                        └──────────────┘

   ⚠ 关键行为：删除连接配置
      → 实例上的 dashboard 全部消失
      → 但 Git 仓库里仍在，可用 gcx CLI 重新导入
```

> 💡 **译注**：这段最实用的是那个**反直觉的警告**：启用 Git Sync 之后，Git 成为唯一真相来源，因此**删除连接会让 dashboard 从实例中"消失"**——它们没有被销毁（Git 里还在），但实例上确实看不到了。这对习惯了"UI 里删了才是删了"的人是个陷阱：迁移期一定要清楚"现在谁说了算"。所以文中那条建议是对的——**先拿一小批 dashboard 试点，别一次全推**。这也解释了为什么文中给了"删了还能用 `gcx` 恢复"这条退路。另外要区分 Git Sync 与 provisioning 的差异：provisioning 是单向（文件→实例），实例侧一般不能改；Git Sync 是**双向同步**，这也是它更适合"还没有 as code 流水线"的团队的原因——上手门槛低，但代价是必须接受 Git 作为权威。文中提到的"今年将支持告警等其它资源"也说明现在覆盖面还限于 dashboard 与文件夹。

---

## 总结

**关键结论**

- 在今年之内，我们计划扩展 Git Sync 的能力，包括增加对告警等其它 Grafana 资源的支持，并改进使用不同 Git provider 的整体体验
- 一旦启用，建立了活动连接的文件夹及其中的 dashboard 就会以 Git 为唯一可信来源
- 想了解更多，可以查阅我们的 Git Sync 文档

**行文脉络**

- 如何开始使用 Git Sync

*（本段由正文结构与核心要点自动整理。）*
