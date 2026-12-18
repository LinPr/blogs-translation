# 更多信号，更少噪音：GitHub Issue 反应如何帮助优先级排序

> 原文标题：More Signal, Less Noise: How GitHub Issue Reactions Help Prioritize
> 原文链接：https://opentelemetry.io/blog/2025/issue-participation/
> 发布日期：2025

---

## 核心要点

- OpenTelemetry 自项目启动以来已有超过 23,000 名贡献者，活跃的社区带来了大量反馈（2024 年关闭了超过 7,000 个 GitHub issues）
- 为了帮助维护者更有效地识别优先级，End-User SIG 推广使用 👍 emoji 反应作为表达兴趣的主要方式，替代"+1"或"me too!"评论
- 这种方式为维护者提供清晰、低成本、数据驱动的信号，可按反应数排序 issues 快速了解社区诉求
- 对用户而言，反应比评论更容易被量化和可见

## 导读

你知道 OpenTelemetry 自项目启动以来已有超过 23,000 名贡献者吗——也就是在 GitHub 上提交 issue、提交代码、发起 PR 或发表评论的个人？我们一直鼓励大家参与，无论是加入我们的众多 [CNCF Slack](https://slack.cncf.io/) 频道，还是参与任何[公开会议](https://github.com/open-telemetry/community/?tab=readme-ov-file#calendar)聆听并分享不同观点。这种开放性是我们最大的优势之一，但也意味着我们通过多种渠道收到如洪水般的反馈：GitHub、Slack、StackOverflow、会议，甚至社交媒体上的帖子。（全文分 2 个小节展开。）

---

作为在项目中活跃且每天与终端用户打交道的人，我看到了贡献硬币的两面。用户提交 GitHub issue 希望修复 bug 或开发功能，而维护者则在堆积如山的通知中筛选，试图弄清楚最好把有限的时间花在哪里。为了让你感受规模——仅在 2024 年，整个项目关闭的 GitHub issue 就超过 7,000 个！

对于如此活跃的项目，最大的挑战之一始终是理解什么是最需要关注的，这一点从 OpenTelemetry 用户和贡献者的角度来看尤其如此。而且，当我们考虑 GitHub issue 时，一连串的"+1"或"我也是！"评论并不能让事情变得更容易。虽然这种表达有价值的情感，但这种方式制造了大量噪音，使维护者更难判断到底有多少人真正受到某个 issue 的影响。

我们想让这对所有人都更容易。这就是为什么作为终端用户 SIG 的一部分，我们一直在对 GitHub 的使用方式做一个小但重要的改变：**推广使用 👍 [issue 反应](https://github.blog/news-insights/product-news/add-reactions-to-pull-requests-issues-and-comments/)作为表达关注的主要方式**。

> 💡 **译注**：GitHub 的 reaction 是**结构化数据**，「+1」评论只是一段文本：前者能直接参与 `sort:reactions-+1-desc` 排序、能进 API 和 GraphQL 查询、能用 webhook 聚合，后者只能靠人肉阅读。维护者的时间是最稀缺的资源，把「我也遇到了」从需要逐条阅读的噪音变成一次点击即可聚合的信号，本质上是把分类工作从人转移给了平台。

## 更好的信号帮助排序优先级

这里的目标很简单：提供一种清晰、低门槛、数据驱动的方式，让社区发出什么最重要的信号。对于维护者来说，这个系统穿透了通知噪音。他们可以[按反应数排序 issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/filtering-and-searching-issues-and-pull-requests#sorting-issues-and-pull-requests)，快速一览社区最迫切的需求。这帮助 SIG 和维护者在优先级排序时做出更明智的决策。

对你——终端用户来说，这意味着你的反馈更加可见。你的 👍 不再是一条消失在长串讨论中的"+1"评论，而是成为一个可量化的数据点，帮助提升 issue 的权重。

为了让这一改变落地，我们推出了几项措施。我们发布了面向 OpenTelemetry 维护者的[建议](https://github.com/open-telemetry/community/blob/706839937eb5886bb07da6bd9d63245839e3cc2f/guides/maintainer/popular-issues.md?from_branch=main)，说明如何管理和解读这些反应；我们的网站现在有一个部分解释[这对终端用户意味着什么](https://opentelemetry.io/community/end-user/issue-participation/)。你还会在所有 OTel 仓库的[issue 模板](https://github.com/open-telemetry/community/blob/706839937eb5886bb07da6bd9d63245839e3cc2f/guides/maintainer/popular-issues.md?from_branch=main#recommended-footnote-on-issue-templates)上看到新的脚注友情提醒。如果你要新建 issue，请保留该脚注，以便其他人能直接获取此建议。

## 产生影响快速指南

那么这在实践中对你意味着什么？很简单。

下次浏览 issue 时，不要只是看看就走。当你发现一个 issue 描述了你也在面临的问题或希望实现的功能时，**只需给 issue 描述一个 👍 反应**。就这样。点赞和订阅。这就是信号。

当然，如果你有一个新的、独特的用例，一个尚未提及的技术细节，或其他能帮助维护者解决问题的信息，请务必留言。这类上下文极其宝贵！只需记住，高反应数是强信号，但并不自动保证某个 issue 成为最高优先级。

开源是团队运动，这是一个小行动如何集体产生巨大影响的完美例证。

感谢你帮助我们共同让 OpenTelemetry 变得更好。

---

## 总结

**关键结论**

- OpenTelemetry 自项目启动以来已有超过 23,000 名贡献者，活跃的社区带来了大量反馈（2024 年关闭了超过 7,000 个 GitHub issues）
- 为了帮助维护者更有效地识别优先级，End-User SIG 推广使用 👍 emoji 反应作为表达兴趣的主要方式，替代"+1"或"me too!"评论
- 这种方式为维护者提供清晰、低成本、数据驱动的信号，可按反应数排序 issues 快速了解社区诉求

**行文脉络**

- 更好的信号帮助排序优先级
- 产生影响快速指南

*（本段由正文结构与核心要点自动整理。）*
