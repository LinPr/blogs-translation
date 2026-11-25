# K8sPort：用一个活动一个活动地拉近 Kubernetes 社区

> 原文标题：The K8sPort: Engaging Kubernetes Community One Activity at a Time
> 原文链接：https://kubernetes.io/blog/2017/03/k8sport-engaging-the-kubernetes-community/
> 发布日期：2017-03-24
> 原文作者：Ryan Quackenbush（Apprenda）

---

## 核心要点

- K8sPort 是 CNCF 推出的社区积分平台，用「挑战（challenge）」这种游戏化任务把社区贡献折算成积分。
- 积分可兑换慈善捐款、礼品卡、会议门票等奖励，同时累积徽章、社区等级与排行榜名次。
- 早期试点反馈正面：Jonas Kint（Showpad）、Kevin Duane（Disney）、William Stewart（Superbalist）三位从业者给出了肯定评价。
- 2017 年 3 月 CNCF 宣布 K8sPort 全面开放，注册流程简化为直接用已有的 GitHub 账号认证。
- 与 GitHub 及 Kubernetes 核心仓库的完整集成意味着：提交 issue、发 pull request、commit 代码都会自动计分，无需额外操作。
- 起点是作者在 2016 年 11 月 KubeCon Seattle 的 lightning talk，初衷是「让做贡献的人拿到应得的认可」。

## 导读

开源社区有个长期没被解决的问题：写代码的人留下 commit 记录，但组织 meetup、在 Stack Overflow 答题、帮别人 review 文档的人，贡献同样大却很难被量化。K8sPort 就是针对这一点的尝试——它把一个社区运营系统做成带挑战、积分、徽章和排行榜的游戏化平台，并通过 GitHub 账号把身份和贡献自动关联起来。这篇文章是平台全面开放时的公告，作者回顾了从 KubeCon 预览到试点的过程，附上早期用户的评价，并说明了注册方式和自动计分的机制。读完你能判断这套设计把哪些行为定义为「贡献」，以及 2017 年的社区运营是怎么思考激励问题的。

---

[**K8sPort**](http://k8sport.org/) 是一个枢纽，目的只有一个：帮你——Kubernetes 社区的一份子——为你付出的努力赢得认可，正是这些努力让它成为有史以来最成功的开源项目之一。去年 11 月在 KubeCon Seattle，我做过一次 [lightning talk](https://youtu.be/LwViH5eLoOI)，预览了 K8sPort。

这个枢纽，以及我们推动这项社区举措的初衷，源于一个愿望：培养一个积极参与的 Kubernetes 布道者社区。做法是游戏化——一个装满各类活动的社区枢纽，这些活动被称为「挑战（challenges）」，用来引导社区成员参加各种活动和会议、分享重要内容并给出反馈、回答 Stack Overflow 之类的站点上的问题，等等。

完成这些挑战就能收集积分，并兑换不同类型奖励和体验，例如慈善捐款、礼品卡、会议门票等。随着布道者完成挑战、积累积分，他们会获得与绩效相关的徽章、在社区层级中晋升，并参与一个有趣的社区排行榜。

简而言之，我在 KubeCon 的那次演讲就是一次早期用户招募。参与试点的那些人对自己的体验大多给出了正面评价。

> 我知道只有我一个人在玩 [@K8sPort](https://twitter.com/K8sPort)，但它可能是 [#Kubernetes](https://twitter.com/hashtag/Kubernetes?src=hash) 社区最重要的东西。
>
> — Justin Garrison（@rothgar）[2016 年 11 月 22 日](https://twitter.com/rothgar/status/800941707558670336)

- *「改善社区和文档的好办法。Kubernetes 的游戏化也让我对这个技术栈有了更深的了解。」*
  - Jonas Kint，Showpad DevOps 工程师
- *「一个参与 kubernetes 项目、同时帮助社区的好方式。很有意思。」*
  - Kevin Duane，The Walt Disney Company 系统工程师
- *「K8sPort 看起来是个绝妙的主意，它用激励的方式鼓励回馈社区，希望能让比平时更多的人提供更有价值的帮助。」*
  - William Stewart，Superbalist 站点可靠性工程师

今天我很高兴地宣布，[Cloud Native Computing Foundation](https://www.cncf.io/)（CNCF）正在把 K8sPort 向整个贡献社区全面开放！我们简化了注册流程，想成为布道者的人可以用已有的 GitHub 账号认证并注册。

如果你是 Kubernetes 社区的贡献成员，并且在 GitHub 上有与 Kubernetes 仓库关联的有效 GitHub 账号，就可以用 GitHub 凭据认证并访问 K8sPort。

除了定期发布的挑战之外，社区成员今天已经在做的事情也会被认可并累积积分。这通过 K8sPort 与 GitHub 及 Kubernetes 核心仓库的完整集成来实现。一旦完成认证，你就会自动开始因各种贡献而获得积分与认可——包括提 issue、发 pull request、提交代码等等。

如果你有兴趣加入这个布道者枢纽，请到 [k8sport.org](http://k8sport.org/)！我们希望你对所见之处的兴奋程度，和我们继续构建它、把它呈现给你的热情一样高。

关于 K8sPort 认证和枢纽本身的快速演示，见下方视频。

> 💡 **译注**：这个设计的巧妙之处在于「零额外操作」——积分不是靠你去平台里打卡，而是靠 GitHub webhook 把既有行为回放成分数。这解决了社区激励系统最常见的死因：需要贡献者额外投入精力去维护自己的「贡献档案」，于是没人用。反过来它也带来一个隐含边界：只有能在 GitHub 上留下痕迹的行为才被计量，线下组织、口头答疑、私下 code review 这类真正费时的贡献仍然落在系统之外。

---

## 总结

1. **K8sPort 要解的问题是「贡献不可见」**。代码之外的社区劳动（组织活动、答题、反馈内容）缺乏计量方式，平台用「挑战 + 积分 + 徽章」把它显性化。
2. **游戏化只是手段，身份打通才是关键**。用 GitHub 账号认证、与核心仓库集成，让贡献记录自动流入，用户不需要额外维护档案——这是它和多数积分社区的本质区别。
3. **奖励设计偏「体验型」而非「物质型」**：慈善捐款、礼品卡、会议门票。会议门票尤其有意思，它把积分换成了更深度参与社区的机会，形成正反馈。
4. **它只覆盖可被 GitHub 观测的行为**。线下组织、口头答疑、非公开 review 依然在计量之外，评价这套机制时要意识到这个盲区。
5. **这是一个 2017 年的历史切片**。K8sPort 后来的实际运营情况与本文的期待并不完全一致，读它更多是理解当年社区运营的思路，而不是当作今天可用的工具。
