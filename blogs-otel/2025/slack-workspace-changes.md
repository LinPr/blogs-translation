# 需要采取行动——Slack 工作区变更将于 6 月 20 日（周五）到来

> 原文标题：Action Required - Slack Workspace Changes are Coming Friday, June 20
> 原文链接：<https://opentelemetry.io/blog/2025/slack-workspace-changes/>
> 发布日期：2025-06-17

---

## 核心要点

- CNCF 宣布将于 2025 年 6 月 20 日（星期五）将 CNCF Slack 工作区从企业版降级为免费版
- 此变更对 OpenTelemetry 社区的协作影响有限，但用户需要注意免费版的限制：仅保留最近 90 天的消息历史、文件将被删除、部分功能受限
- 虽然 OpenTelemetry 对工作区的访问不会中断，但超过 90 天的历史消息将不可访问

## 导读

昨天，云原生计算基金会（CNCF） [宣布](https://www.cncf.io/blog/2025/06/16/cncf-slack-workspace-changes-coming-on-friday-june-20/) CNCF Slack 工作区将于 2025 年 6 月 20 日（周五）从企业版套餐转为免费套餐。这将对 OpenTelemetry 社区使用 Slack 的方式产生影响，包括一些我们需要知晓的限制；不过我们预计这一变更不会对协作产生根本性影响。

---

昨天，云原生计算基金会（CNCF）
[宣布](https://www.cncf.io/blog/2025/06/16/cncf-slack-workspace-changes-coming-on-friday-june-20/)
CNCF Slack 工作区将于 2025 年 6 月 20 日（周五）从企业版套餐转为免费套餐。这将对 OpenTelemetry 社区使用 Slack 的方式产生影响，包括一些我们需要知晓的限制；不过我们预计这一变更不会对协作产生根本性影响。

> 💡 **译注**：Slack 免费版不是在界面上把旧消息藏起来，而是服务端不再保留 90 天以前的内容——降级生效后，超出窗口的历史就真的取不回来了。这也是公告要求在周五之前导出私有频道和私信的原因：公开频道由 CNCF 统一备份，私有频道和 DM 不在备份范围内，事后没有任何补救手段。

虽然 OpenTelemetry 访问 Slack 工作区不会中断，但所有用户和项目贡献者都应考虑采取以下行动：

- **导出私有频道历史和私信。** 新的 Slack 免费套餐只保留 90 天的帖子。到了周五，你将无法访问任何超过 90 天的帖子。CNCF 将备份所有公开频道的历史。如果你有想保留的私有频道或私信，请按照
  [CNCF 指南](https://github.com/cncf/foundation/blob/268daffb181e0cb2bc36947039c0400c68e506f7/policies-guidance/slack-backup.md?from_branch=main)
  导出并本地存储内容。
- **备份文件。** 如果你有存储在 Slack 中的文件，它们将被删除！请在周五之前下载并保存到 GitHub 或 Google Docs。
- **保存置顶帖子。** 如果你有重要信息存储在置顶帖子中，周五可能无法访问。请复制一份信息并存到 GitHub 或 Google Docs。你可以为频道添加一个指向该位置的书签。

更多细节请见 CNCF 的
[博客文章](https://www.cncf.io/blog/2025/06/16/cncf-slack-workspace-changes-coming-on-friday-june-20/)。如有疑问或想跟进讨论，请加入
[#slack-faq](https://cloud-native.slack.com/archives/C091NUGP5KN) 频道。

---

## 总结

**关键结论**

- CNCF 宣布将于 2025 年 6 月 20 日（星期五）将 CNCF Slack 工作区从企业版降级为免费版
- 此变更对 OpenTelemetry 社区的协作影响有限，但用户需要注意免费版的限制：仅保留最近 90 天的消息历史、文件将被删除、部分功能受限
- 虽然 OpenTelemetry 对工作区的访问不会中断，但超过 90 天的历史消息将不可访问

*（本段由正文结构与核心要点自动整理。）*
