# Grafana Play 更新：近期增长、新的隐私策略，以及更多

> 原文标题：Grafana Play updates: recent growth, new privacy policies, and more
> 原文链接：https://grafana.com/blog/grafana-play-updates-recent-growth-new-privacy-policies-and-more/
> 发布日期：2025-01-16

---


## 核心要点

- Grafana Play 最初由 Torkel Ödegaard 在 2015 年创建——他是 Grafana 的创造者、Grafana Labs 联合创始人
- 多年来，许多用户还把 Grafana Play 当作教学工具，我们也一直在努力更好地支持这个用例
- 我们将仔细回顾 Grafana Play 的历史、近期更新，以及我们为保护你的信息、减少所存数据而做的变更
- 多年来，Grafana Play 实现了惊人增长
- 如果你确实在 Play 上拥有账号（包括通过 Google、GitHub 或 Grafana 等 OAuth 提供方登录），你会落入以下某一类

## 导读

很难相信 [Grafana Play](https://play.grafana.com/?pg=grafana-play-updates-recent-growth-new-privacy-policies-and-more&plcmt=in-text) 已经存在将近十年了。这个平台一直是演示 Grafana、试用新功能、了解「能做什么」、甚至单纯拿数据玩一玩的好去处。（全文分 3 个小节展开。）

---

Grafana Play 提供一个公开可访问的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 版本，无需登录即可访问。它预装了大量示例 dashboard，教用户如何处理数据源、创建可视化，以及探索 Grafana 的高级功能。多年来，许多用户还把 Grafana Play 当作教学工具，我们也一直在努力更好地支持这个用例。例如在过去一年里，我们稳定了数据源，并把许多 dashboard 链接回我们的文档。

本文中，我们将仔细回顾 Grafana Play 的历史、近期更新，以及我们为保护你的信息、减少所存数据而做的变更。

## Grafana Play：历史、成长与现状

Grafana Play 最初由 Torkel Ödegaard 在 2015 年创建——他是 [Grafana 的创造者](https://grafana.com/blog/2024/02/12/the-story-of-grafana-documentary-from-one-developers-dream-to-20-million-users-worldwide/?pg=grafana-play-updates-recent-growth-new-privacy-policies-and-more&plcmt=in-text)、Grafana Labs 联合创始人。它最初是一个开放的 Grafana 实例，任何人都能登录进去创建和编辑 dashboard。早期阶段，它有点像「沙箱环境」和「Grafana dashboard 的维基百科」的结合体。

多年来，Grafana Play 实现了惊人增长。来自世界各地的用户创建并分享了数千个 dashboard。看到这么多社区成员通过这个平台贡献专业知识和经验，我们非常欣慰。

随着 Grafana Play 越来越受欢迎，用户账号数量也在增加。在某些情况下，由于使用了不同的 OAuth 方式，同一个用户会被创建出多个账号。随着 Grafana Play 与 Grafana Labs 自身的成长，我们不得不设置更好的保护措施。

今天，任何人都可以登录或不登录地查看 dashboard，而编辑权限则是在与贡献者沟通之后有选择地授予的。需要说明的是，我们仍然接受并积极鼓励社区贡献（详见下文）。

## 非活跃账号清理的新策略

作为 Grafana Labs 持续的安全与隐私工作的一部分，我们正在实施一项删除非活跃 Grafana Play 账号的策略。

保护用户隐私的基石之一是「数据最小化」实践；我们相信只应保留对维持 Play 运行有正当用途的数据。删除非活跃账号有助于保护你的隐私，并确保我们没有不必要地持有数据。

**从 2025 年 3 月 3 日**起，Grafana Labs 将移除满足两个条件的非活跃账号：超过一年未登录，**且**从未在 Play 上创建过 dashboard 或应用。

**为什么做这个变更？** 为了最小化数据保留、尊重用户隐私，与我们「只持有提供服务所必需的数据」的原则一致。

### 用户可以预期什么

大多数用户以匿名方式使用 Play，所以大多数人不会受这些变更影响。如果你*确实*在 Play 上拥有账号（包括通过 Google、GitHub 或 Grafana 等 OAuth 提供方登录），你会落入以下某一类：

- **贡献者**：如果你贡献过 dashboard，你的账号和贡献将保持原样。无论你多久未活跃，账号都不会被删除。你值得被署名，把作者信息保留在你的作品上对我们很重要
- **活跃用户**：无变化。你的账号同样保持原样。
- **非活跃用户**：如果你的账号属于非活跃类别，它将被删除——除非你变得活跃，而这只需用你想保留的凭据登录一次即可。

## 如何向 Play 贡献公开 dashboard

如果你想成为 Grafana Play 的活跃贡献者，我们很愿意听到你的消息。我们很喜欢托管那些展示 Grafana 有趣、独特用法的社区 dashboard，无论是[打电子游戏](https://play.grafana.org/d/ePolu9Lnk/doom-half-resolution?orgId=1&from=now-5m&to=now&timezone=utc)还是[监控美国电网](https://play.grafana.org/d/f62a0410-5abb-4dd8-9dfc-caddfc3e2ffd/eccb2445-b0a2-5e83-8e0f-6d5ea53ad575?orgId=1&from=now-15d&to=now&timezone=browser&var-fueltype=$__all&var-type=Demand&var-region=$__all)。我们鼓励你分享 dashboard 想法，也很乐意讨论在 Play 上展示它们。

我们在[社区 Slack](https://slack.grafana.com/?pg=grafana-play-updates-recent-growth-new-privacy-policies-and-more&plcmt=in-text) 中建立了专门频道 `#grafana-play`，专门讨论 Grafana Play。欢迎加入对话，分享反馈、提出问题，或澄清与新策略相关的任何疑问。

感谢你成为 Grafana Play 社区的一员，帮助我们维护这个学习与分享 dashboard 经验的宝贵资源！

下图示意新策略对账号的判定路径：

```
              是否有 Grafana Play 账号？
                    │
        ┌───────────┴────────────┐
       否                        是
        │                        │
        ▼                        ▼
  ┌──────────────┐      ┌────────────────────┐
  │ 匿名访问     │      │ 是否贡献过         │
  │ 不受影响     │      │ dashboard / app？  │
  └──────────────┘      └─────────┬──────────┘
                        ┌─────────┴──────────┐
                       是                    否
                        │                    │
                        ▼                    ▼
              ┌──────────────────┐  ┌─────────────────────┐
              │ 贡献者           │  │ 一年内是否登录过？  │
              │ 永久保留+署名    │  └──────────┬──────────┘
              └──────────────────┘        ┌────┴────┐
                                         是         否
                                          │         │
                                          ▼         ▼
                                   ┌──────────┐ ┌──────────────┐
                                   │ 活跃用户 │ │ 2025-03-03   │
                                   │ 无变化   │ │ 起删除账号   │
                                   └──────────┘ └──────────────┘
                                                登录一次即可保留
```

> 💡 **译注**：这里体现的「数据最小化」原则值得单独拎出来看。它不只是一条合规要求，也是一个很实际的工程决策：账号表、OAuth 关联表、会话记录这些「看起来很小」的数据会随时间无限累积，而它们既不参与业务价值创造，又是隐私风险与审计负担的主要来源。策略里两个条件必须**同时**满足才删除（一年未登录 **且** 从未贡献），这个设计是刻意保守的——避免误删偶尔潜水但曾有过贡献的社区成员。对你自建系统也有借鉴意义：给「僵尸账号」定一个明确的清理判据（时间 + 是否有过实质写入），比定期人工盘点可靠得多。

---

## 总结

**关键结论**

- Grafana Play 最初由 Torkel Ödegaard 在 2015 年创建——他是 Grafana 的创造者、Grafana Labs 联合创始人
- 多年来，许多用户还把 Grafana Play 当作教学工具，我们也一直在努力更好地支持这个用例
- 我们将仔细回顾 Grafana Play 的历史、近期更新，以及我们为保护你的信息、减少所存数据而做的变更

**行文脉络**

- Grafana Play：历史、成长与现状
- 非活跃账号清理的新策略
- 如何向 Play 贡献公开 dashboard

*（本段由正文结构与核心要点自动整理。）*
