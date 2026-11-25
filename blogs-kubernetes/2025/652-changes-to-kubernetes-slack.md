# Kubernetes Slack 之变

> 原文标题：Changes to Kubernetes Slack
> 原文链接：https://kubernetes.io/blog/2025/06/16/changes-to-kubernetes-slack/
> 发布日期：2025-06-16
> 原文作者：Josh Berkus

---

## 核心要点

- 原定 2025 年 6 月 20 日把 Kubernetes Slack 降级为免费版，但 Salesforce 已通知**不会降级**，暂时不必急着备份私有频道与私信。
- 降级一旦发生，影响集中在两处：历史消息只保留 90 天，以及若干现有 app 与 workflow 必须停用。
- 频道负责人、私有频道成员与 User Group 成员仍需提前做备份与准备，行动清单见社区的 slack-migration-faq。
- CNCF 项目团队建议迁移到 Discord，理由是 Discord 支持 GitHub 群组成员同步一类的集成；最终平台由 Steering Committee 决定。
- 后续消息发布在 kubernetes-dev 邮件列表与 `#announcements` 频道；具体意见可在 GitHub issue #8490 上反馈。

## 导读

这是一条短公告，但牵扯的是十几万人日常协作的地方。它讲清了三件事：为什么 Slack 会失去定制企业版待遇、降级后具体会丢什么、以及社区接下来可能搬到 Discord。最有价值的部分其实是那句更新——计划暂时搁置。读了这篇，你能知道哪些动作是现在就要做的、哪些可以等。

---

**更新**：我们收到 Salesforce 的通知，我们的 Slack workspace **不会被降级**到 6 月 20 日。请等待更多细节，但就目前而言，不必急着备份私有频道或直接消息。

~~Kubernetes Slack 将失去其特殊待遇，并于 2025 年 6 月 20 日变更为标准免费版 Slack~~。今年稍晚，我们的社区可能会迁移到新的平台。如果你负责某个频道或私有频道，或者是某个 User Group 的成员，你需要尽快采取一些行动。

过去十年里，Slack 一直以免费的定制企业版账号支持我们的项目。他们已告知我们无法继续这样做，尤其是因为我们的 Slack 是平台上规模最大、最活跃的之一。因此，在他们做出决定并实施其他方案之前，会把我们的 workspace 降级为标准免费 Slack。

若在 6 月 20 日（周五）执行，我们将受制于[免费版 Slack 的功能限制](https://slack.com/help/articles/27204752526611-Feature-limitations-on-the-free-version-of-Slack)。对我们影响最大的两条是：只保留 90 天历史记录，以及必须停用目前正在使用的若干 app 与 workflow。Slack 管理团队将尽其所能管理这些限制。

> 💡 **译注**：90 天历史限制不只是「看不到老消息」那么简单。Kubernetes 社区的很多决策依据存在于频道讨论中——某个弃用提案的来龙去脉、一次发布事故的复盘过程，往往只在 Slack 里留痕。这也是为什么社区把「备份私有频道与私信」列为第一优先动作，而不是等着看降级后会发生什么。另外，免费版的 app 数量与 workflow 限制会直接打断 CI 通知、issue 同步这类自动化链路，比历史记录更容易被立刻感知。

负责任的频道负责人、私有频道成员与 User Group 成员应当[采取一些行动](https://github.com/kubernetes/community/blob/master/communication/slack-migration-faq.md#what-actions-do-channel-owners-and-user-group-members-need-to-take-soon)来为这次变更做准备，并尽快保全信息。

CNCF 项目团队已提议我们的社区考虑迁移到 Discord。由于我们一直在把 Slack 用到极限并因此产生了一些既有问题，他们已经探索过 Kubernetes Discord 会是什么样子。Discord 允许我们实现有助于社区的新工具与集成，例如 GitHub 群组成员关系同步。Steering Committee 将讨论并决定我们未来的平台。

请查阅我们的 [FAQ](https://github.com/kubernetes/community/blob/master/communication/slack-migration-faq.md)，并关注 [kubernetes-dev 邮件列表](https://groups.google.com/a/kubernetes.io/g/dev/)与 [`#announcements` 频道](https://kubernetes.slack.com/archives/C9T0QMNG4)获取后续消息。如果你对我们 Slack 的状态有具体意见，请加入 [GitHub 上的讨论](https://github.com/kubernetes/community/issues/8490)。

本文是[原始文章](https://www.kubernetes.dev/blog/2025/06/16/changes-to-kubernetes-slack-2025/)的转载镜像。

---

## 总结

- **这条公告的状态是「暂停」，不是「已解决」**。Salesforce 只是撤回了 6 月 20 日的降级动作，免费版待遇的问题本身仍在，长期方案（自建、Discord 或其他平台）尚未定。
- **受益于更新的是「紧急备份」，不是「无需准备」**。FAQ 里的行动清单仍然有效，只是从「本周内必须做完」变成了「在迁移实施前做完」。
- **降级的两个真实痛点**是 90 天历史窗口和 app/workflow 停用；前者丢的是决策上下文，后者断的是自动化链路。
- **迁移到 Discord 的理由是集成能力**，例如 GitHub 群组成员同步；这类能力在免费版 Slack 上不具备，也正是社区长期「用 Slack 用到极限」的副作用。
- **信息渠道要记牢**：kubernetes-dev 邮件列表、`#announcements` 频道、GitHub issue #8490，这三处才是后续结论的权威来源，别依赖转述。
