# 走进 Grafana Labs 的 Voice of Customer 项目：有什么新变化，下一步是什么

> 原文标题：Inside Grafana Labs' Voice of Customer program: what's new and what's next
> 原文链接：https://grafana.com/blog/inside-grafana-labs-voice-of-customer-program-whats-new-and-whats-next/
> 发布日期：2025-08-26

---


## 核心要点

- 35% 是我们的基线，我们会随着项目成长继续提升它
- 通过我们的 Voice of Customer 项目提交的请求中，大约 35% 已被 actioned（落实）——也就是要么已被接受并在进行中，要么已经产出了新的功能或计划
- 虽然我们听说过其他产品团队有 10–15% 之类的估计，但我们没有找到可靠的行业基准来对比
- 来自 10 家不同公司的各一票，比同一家公司的 10 票更有分量
- 跟踪自己组织提交或支持过的请求

## 导读

在 Grafana Labs，*开放* 不只是我们构建软件的方式——它是我们的一项核心公司价值观，反映了我们与社区互动的方式。这包括对我们如何收集产品反馈、如何评审反馈、以及它如何影响我们构建什么，都保持透明。（全文分 4 个小节展开。）

---

我们一直在努力把「用户提出的需求」与「我们在研发中排的优先级」之间的回路压得更短。我们的 Voice of Customer（VoC，客户之声）项目——一项集中收集、分诊并分享来自用户群产品反馈的工作——就是我们实现这一点的关键方式之一。

本文中，我们会讲清 VoC 项目是什么，分享它在 Grafana Labs 如何塑造产品方向的真实案例，并重点介绍最近的更新，比如我们新的面向客户的 portal。

## VoC 项目：它是什么，为什么重要

我们的 VoC 项目最初只是一个简单的 spreadsheet，帮我们记录来自 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用户的请求。但随着反馈量增长，对结构化的需求也增长了。

我们引入了报表、分析、定期评审，以及与产品、工程团队更紧密的对齐。今天，VoC 作为一个结构化、可靠的信号，帮助各团队识别模式、验证用例，并在更有上下文的情况下做构建决策。

我们有一支专职团队负责这件事，团队成员各自对齐到特定的产品领域。这支专职团队为我们的产品与工程团队评审、分诊每一条请求，并定期分析、分享其中的主题与趋势。

有专职团队意味着我们能让这个流程保持一致、可扩展。它也帮我们发现并串联起产品组合中不同领域之间的相关请求——这在更分散的设置里很容易被漏掉。

通过我们的 Voice of Customer 项目提交的请求中，大约 35% 已被 *actioned（落实）*——也就是要么已被接受并在进行中，要么已经产出了新的功能或计划。虽然我们听说过其他产品团队有 10–15% 之类的估计，但我们没有找到可靠的行业基准来对比。目前，35% 是我们的基线，我们会随着项目成长继续提升它。

### VoC 影响力的案例

在内部大规模运行 Grafana Cloud 给了我们独特的视角，但我们清楚自己的需求并不总与客户相同。我们努力覆盖广泛的用例、环境与运维现实。

Voice of the Customer 在确保我们不只是为自己体验做优化这一点上起着关键作用。它帮我们识别跨用户的模式，并为尽可能广的影响面去构建。

> 「随着产品演进，我们始终希望确保构建的功能与客户用例对齐，」Grafana Labs 的 Staff Product Manager Ryan Kehoe 说。「VoC 在为我的团队提供软件交付生命周期各阶段的直接客户反馈方面至关重要，让我们能带着信心构建，并在偏离方向时及时转向。」

下面看看一些近期产品更新与正在进行中的计划，它们都深受 VoC 用户反馈的影响：

**在各产品中扩展 RBAC**

VoC 反馈里最持续被要求的能力之一就是细粒度访问控制——不只是在某一个领域，而是横跨我们的整个 stack。得益于这个信号，我们已在多个 Grafana Cloud 功能中交付了 RBAC 能力与改进，包括 [Frontend Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/rbac/?pg=blog&plcmt=body-txt)、Alerting（[silences](https://grafana.com/whats-new/2024-06-06-rule-specific-silences-with-rbac/?pg=blog&plcmt=body-txt)、[contact points](https://grafana.com/whats-new/2025-01-22-rbac-for-alerting-notifications/?pg=blog&plcmt=body-txt)、[subfolders](https://grafana.com/docs/grafana/latest/alerting/set-up/configure-rbac/access-folders/?pg=blog&plcmt=body-txt)、[Dynamic alerting](https://grafana.com/docs/grafana-cloud/machine-learning/dynamic-alerting/rbac/?pg=blog&plcmt=body-txt) 与 [notification policies](https://grafana.com/whats-new/2025-01-22-rbac-for-notification-policies/?pg=blog&plcmt=body-txt)）、[Synthetic Monitoring](https://grafana.com/whats-new/2025-05-20-rbac-for-synthetic-monitoring-is-generally-available/?pg=blog&plcmt=body-txt) 以及 [IRM](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/manage/users-and-teams/?pg=blog&plcmt=body-txt/#role-based-access-control-rbac)。这依然是我们的一个重大主题，我们承诺会持续扩展与打磨 RBAC 支持。

**改善成本可见性与控制**

成本控制与成本归属是用户反馈中的一个重要主题，尤其是来自管理多个环境或多个利益相关方的团队。作为回应，我们上线了若干基础性改进，包括升级我们的计费 dashboard 与用量 API，帮团队弄清钱花在哪了。我们还引入了 [Adaptive Telemetry](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=inside-grafana-labs-voice-of-customer-program-whats-new-and-whats-next&plcmt=in-text)，帮助在减少噪音、管理成本的同时保留关键的可观测性信号。

> 「对我们的组织来说，拥有深入的遥测量与成本明细至关重要，用于每月的内部计费分摊（chargeback），并确保各成本中心不超出既定预算。令我们欣喜的是，Grafana 交付了所需的组件，」Delivery Hero 的首席工程师 Peter Vernigorov 说。「他们花时间与我们的可观测性工程师和 FinOps 工程师协作以理解我们的需求，我们非常欣赏他们快速迭代的方式。」

**程序化工作流：Terraform、API 与 Git Sync**

用户反馈里另一个反复出现的主题是对以程序化方式管理 Grafana 的需求。这在各产品中都有体现：对更多 Terraform 覆盖、更好的 API、以及基于 Git 的 dashboard 与配置工作流的请求。作为回应，我们持续[扩展 Terraform provider](https://grafana.com/blog/2025/05/07/observability-as-code-grafana-12/?pg=inside-grafana-labs-voice-of-customer-program-whats-new-and-whats-next&plcmt=in-text#new-terraform-resource) 以覆盖更多资源，并在 [Grafana 12 版本](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=inside-grafana-labs-voice-of-customer-program-whats-new-and-whats-next&plcmt=in-text)中[引入了 Git Sync](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=inside-grafana-labs-voice-of-customer-program-whats-new-and-whats-next&plcmt=in-text#git-sync)——一个把 Git 工作流直接带进 Grafana UI 的 observability as code 工具。

**Grafana Cloud Synthetic Monitoring 的 secrets management**

在生产环境运行 synthetic check 的用户提出的头号请求之一，是能安全地存储并注入敏感值，而不必把它们硬编码在脚本里。今天，要做到这一点既安全又方便很难，这引入了风险、也增加了合规的复杂度。我们正在积极构建一套安全的 secrets management 流程，允许把敏感数据存放在后端的 secret 存储里，作为环境变量注入脚本，并在 UI 与日志中完全隐藏。

> 「secrets management 在我们的 Voice of Customer 反馈里一次又一次地出现。它是 Synthetic Monitoring 用户最大的痛点之一，也是采用上的真正障碍，」Grafana Labs 的 Staff Product Manager Mark Meier 说。「有了那些 VoC 数据，一切都不同了——它帮助把用户反馈变成了真正的推动力。」

敬请期待更多更新。

## 新变化：VoC 的客户侧 portal

我们上线了一个面向客户的 Feature Request Portal，让我们的反馈流程更高效、更透明。

以前，所有反馈都要通过 Grafana Labs 的客户团队人工过滤。现在，有了新的 VoC portal，用户可以查看已经有哪些请求、带着补充上下文去投票或评论，并在整个组织范围内跟踪想法。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2Fc8d0b2f7e6%2Fvoc-portal.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

客户现在可以：

- 提交并查看所有 Grafana Labs 的功能请求
- 给已有的功能请求投票
- 发表评论以阐明用例
- 跟踪自己组织提交或支持过的请求

当用户能轻松看到并参与已有的想法时，我们就能更清楚地了解哪些请求是被共享的、哪些正在获得关注。这也让人们能比较自己感兴趣的想法与其他想法的热度。

如果你是 Grafana Cloud 用户，今天就可以登录 [Feature Request Portal](https://grafana.ideas.aha.io/?pg=blog&plcmt=body-txt)，查看、投票并直接向 Grafana Labs 提交想法。

## 下一步：扩大 VoC 的覆盖范围

Voice of Customer 项目起步时聚焦于所有 Grafana Cloud 客户。这些客户常常在复杂环境里运行我们的产品，依赖紧密集成的功能，并产生与日常流程直接相关的高信号反馈。在我们搭建 VoC 项目的结构、规模与流程时，这是一个自然的起点。

但我们的根在开源，我们也知道一些最有深度的反馈来自我们的 OSS 社区。社区输入一直都在这幅图景里——通过 GitHub issue、论坛、Slack 与直接对话——但它往往是以非正式、不一致的方式到达各团队的。

现在，我们正在努力更有系统性地整合这些反馈。VoC 项目的下一阶段，是与 Grafana Labs 内部各团队合作，确保来自开源用户的输入被捕获、提炼，并与云客户信号一起被代表。这不是要替代那些收集反馈的流程，而是扩大范围。

最后，我们要感谢每一位花时间分享反馈的人——无论你是通过 feature request portal、GitHub issue、Slack 讨论串、技术支持，还是活动上的走廊闲聊。你帮助我们塑造了正在构建的产品，我们非常感谢你的输入。

## Voice of Customer 项目常见问题

**Grafana Labs 的 Voice of Customer 项目是什么？**

Voice of Customer（VoC）项目是我们结构化地收集、分析并落实用户产品反馈的方式。它作为一个集中、可靠的信号，帮助我们的团队识别模式、验证用例，并在更有上下文的情况下构建。虽然在内部运行 Grafana Cloud 给了我们很深的洞察，但 VoC 确保我们不是只为自己需求构建，而是为客户面对的广泛环境、挑战与现实践行构建。

**Grafana Labs 如何为 VoC 的功能请求排优先级？**

我们基于**有多少个组织在要求同一件事**来排优先级——而不是看单个投票数。来自 10 家不同公司的各一票，比同一家公司的 10 票更有分量。这种做法帮我们确保投资的是能解决普遍问题的功能。

**我的功能请求什么时候会被评审？**

大多数情况下，一旦我们看到来自多个组织的兴趣，功能请求就会被排入评审。我们会寻找整个客户群中的主题与模式，以便聚焦于构建有广泛影响的方案。不过也有请求会更早被评审的情况，尤其是当它与 roadmap 上已有的东西吻合、或支持某项战略计划时。虽然多组织兴趣是最常见的触发条件，但它不是唯一的。每一条请求都会被记录，并对我们的产品团队可见。

**从提交 > 评审 > 上线要多久？**

从提交到评审再到上线没有保证的时间线。这取决于若干因素：有多少客户在要求、该请求与我们当前战略和 roadmap 的吻合程度、以及已经有多少工作在推进中。即使一条请求被排入评审，也不总意味着它会被构建。我们的目标是用最可扩展的方式解决正确的问题，有时会找到替代路径，或把相似反馈归组处理。

**社区反馈呢？**

社区反馈对产品改进一直很有价值。我们通过 GitHub issue、论坛、社区 Slack 与直接对话听到用户的声音，这些输入多年来塑造了许多功能。

这些渠道不会消失。如果你已经在通过 GitHub 或其他公开论坛分享反馈，请继续这么做。那个信号很重要，它没有被替代。

我们正在努力把这些反馈更好地接入更广的 Voice of Customer 项目，让来自开源用户的洞察被更一致地捕获，并与我们从云客户听到的东西一起被代表。这会帮我们识别所有用户的共同模式，无论他们如何、在哪里运行 Grafana。

**我如何了解更多关于 Voice of Customer 的信息？**

你可以访问 VoC portal 里的 [Resources 标签页](https://grafana.ideas.aha.io/sections/7518058178676519123)，找到如何使用该 portal 的信息、常见问题解答，以及关于我们流程的更多细节。其他问题请联系 [voc-shared-inbox@grafana.com](mailto:voc-shared-inbox@grafana.com)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意 VoC 反馈从进入到落地的完整回路：

```
 ① 收集                       ② 分诊                     ③ 聚合分析
┌──────────────┐          ┌──────────────┐          ┌──────────────┐
│ Cloud 客户    │          │ 专职 VoC 团队 │          │ 识别主题/趋势 │
│ ─ Portal     │─────────▶│ 逐条评审      │─────────▶│ 跨领域串联    │
│ ─ 账号团队    │          │ 对齐产品域    │          │ 验证用例      │
│ ─ 技术支持    │          └──────────────┘          └──────┬───────┘
│ ─ Slack/活动  │                                          │
└──────────────┘                                          ▼
       ▲                                        ┌────────────────────┐
       │  ④ 反馈回路（透明）                      │ 产品/工程排优先级    │
       │                                        │ 按「组织数」加权     │
       │                                        └──────────┬─────────┘
       │                                                   ▼
┌──────┴────────────────────────────┐          ┌────────────────────┐
│ Portal 状态更新（可见/可投票）      │◀─────────│ 35% 被 actioned    │
│ 请求 → 评审中 → 已上线             │          │ 其余：存档待重评   │
└───────────────────────────────────┘          └────────────────────┘

   当前范围：Grafana Cloud 客户   ──扩展中──▶  + OSS 社区（GitHub/论坛/Slack）
```

回路的价值在于「可见」这一段：用户能看到自己的请求走到哪一步，才不会重复提交、也不会失去信心。

> 💡 **译注**：**"按组织数加权，而不是按投票数"这条规则，是全文最值得记住的一条产品运营细节**。直觉上"投票多的优先"很公平，但它有两个致命缺陷。**第一，它可以被单一客户刷榜**——一家大公司内部 200 人各投一票，就压过了 20 家各投一票的公司，而这 200 人其实只代表一个用例。**第二，它衡量的是"这家公司有多想要"，而不是"这个问题有多普遍"**——而 B2B 产品的商业价值恰恰在普遍性上。所以 Grafana 选择"一个组织算一票"。**这个规则还能反过来指导你怎么提需求**：如果你想要某功能被优先做，别在自己公司里拉人投票，而是去找同行公司一起提——文中"来自 10 家不同公司的各一票胜过同一家公司的 10 票"就是这个意思。

> 💡 **译注**：**"35% 被 actioned"这个数字要读懂它的口径，否则会误判**。`actioned` 在文中被明确定义为两种情况：**已被接受且在进行中**，或者**已经产出了新功能/新计划**。所以这 35% 不是"35% 的功能已经上线了"——它包含了"我们认了、正在做"。**为什么这个区分重要**：如果把口径理解成"上线率"，35% 是个惊人的高数字（大多数产品团队远达不到）；但按"接受率"理解，35% 就合理得多，且与文中"没有可靠行业基准""10–15% 是别家团队的传闻估计"是对得上的。**文中那句"没有找到可靠的行业基准"其实是很克制的诚实**——这类内部指标几乎没有公开数据，任何横向对比都要打问号。

> 💡 **译注**：**文中四个案例合起来，构成了一个"什么样的反馈才算高质量反馈"的示范**。注意它们的共同点：**都不是"给我加个按钮"，而是描述了一个结构性缺口**。RBAC 的反馈说的是"我的组织需要按团队隔离权限"（治理缺口）；成本可见性的反馈说的是"我们要做 monthly chargeback"（财务流程缺口）；Terraform/Git Sync 说的是"我们的配置要走代码评审"（工程流程缺口）；secrets management 说的是"硬编码凭证过不了合规"（合规缺口）。**这些反馈之所以能落地，是因为它们能被翻译成产品语言**——"某个工作流走不通"，而不是"我想要的实现方式"。**这对你写反馈是直接可用的建议**：描述你在做什么、卡在哪、为什么现在的做法不可接受，比指定实现方案更容易被采纳。事实上 secrets management 那段的客户引语就是范例——Delivery Hero 说的是"我们需要为 chargeback 做成本拆分"，而不是"请给我一个 API"。

> 💡 **译注**：**secrets management 那个案例有个时间点上的巧合值得注意：这篇文章发布于 2025-08-26，而文中说它"正在积极构建"**。事实上这个功能在几天前（8 月 20 日）就已经以公开预览形式发布了。这不是文章写错，而是**内容生产与发布的时间差**——VoC 类回顾文章往往在几周前就写好了。**这提醒你一件事**：读厂商的"roadmap 预告"时，要留意文章本身的时间戳，别把已经发布的东西当成"即将到来"，也别把"即将到来"当成承诺——文中的措辞"Stay tuned for more updates"就属于典型的模糊表述。

> 💡 **译注**：**"下一阶段：把 OSS 社区纳入 VoC"这一段的措辞非常谨慎，值得留意它在回避什么**。文中有三处刻意的限定：「这不是要**替代**那些收集反馈的流程，而是**扩大范围**」「那些渠道**不会消失**」「如果你已经在通过 GitHub 分享反馈，**请继续**」。为什么要反复强调？因为**开源社区对"公司把社区反馈纳入内部流程"这件事天然警惕**——他们担心的是：以后我的 GitHub issue 会不会被转到某个需要登录的商业 portal 才能跟进？会不会被"加权"排序后沉底？Grafana 显然意识到了这个敏感性，所以反复保证 GitHub 依然是第一类渠道。**对 OSS 用户的实践含义**：继续用 GitHub issue，它仍是被明确定义的入口；但如果你想要"可跟踪、可投票、能看到状态"的体验，portal 会更好用。两者并存，别指望它们完全同步。

---

## 总结

**关键结论**

- 35% 是我们的基线，我们会随着项目成长继续提升它
- 通过我们的 Voice of Customer 项目提交的请求中，大约 35% 已被 actioned（落实）——也就是要么已被接受并在进行中，要么已经产出了新的功能或计划
- 虽然我们听说过其他产品团队有 10–15% 之类的估计，但我们没有找到可靠的行业基准来对比

**行文脉络**

- VoC 项目：它是什么，为什么重要
- 新变化：VoC 的客户侧 portal
- 下一步：扩大 VoC 的覆盖范围
- Voice of Customer 项目常见问题

*（本段由正文结构与核心要点自动整理。）*
