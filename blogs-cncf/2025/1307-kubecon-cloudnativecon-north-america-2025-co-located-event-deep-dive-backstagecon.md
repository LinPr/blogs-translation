# KubeCon + CloudNativeCon North America 2025 同址活动深度介绍：BackstageCon

> 原文标题：KubeCon + CloudNativeCon North America 2025 Co-Located Event Deep Dive: BackstageCon
> 原文链接：https://www.cncf.io/blog/2025/09/29/kubecon-cloudnativecon-north-america-2025-co-located-event-deep-dive-backstagecon/
> 发布日期：2025-09-29

---

## 核心要点

- BackstageCon 自 2022 年在 KubeCon + CloudNativeCon North America（底特律）首秀，North America 2025 这一届继续作为同址活动举办，单 track 全天议程。
- 今年新增三类议题：各种规模的组织如何用 Backstage 规模化提升开发者生产力、开发者门户（developer portal）的未来，以及规模化 AI 开发。
- 上午从主席欢迎词与「规模化开发者生产力」的采用者场次开始，接着是赞助商 keynote，随后是通知系统（notification system）、用 scaffolder 编排工作流、以及开发者门户未来的圆桌讨论。
- 下午由贡献者与采用者主导：MCP 部署与治理的标准化、如何用 Backstage 度过「启动之后」的阶段、以及某采用者把洞察变成 golden path 的实践，最后以联合主席闭幕词收场。
- 参会无需任何准备，但作者建议先看最新 [Backstage release change](https://github.com/backstage/backstage/releases) 与四份延伸材料。
- 议程对全技能水平友好，但平台工程、开发者门户与开发者生产力方向的从业者收益最大。

## 导读

这是一篇会前预热，由三位联合主席执笔，写给正在评估或已经上手 Backstage 的人。它没有讲 Backstage 是什么，而是直接回答「今年这场和往年有什么不同」——新增的规模化、门户未来与 AI 开发三条线，恰好对应 Backstage 采用者当前最常卡住的三个阶段。文章后半段把一天的单 track 议程按上午/下午拆开，并给出四份可提前读的材料，读它可以快速判断这届议程是否值得排进你的日程。

---

[BackstageCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/backstagecon/?ajs_aid=b4cbcea8-db3a-48a5-b9ca-81b8469a1e6a) 自 2022 年诞生，首次亮相是在底特律举办的 KubeCon + CloudNativeCon North America。我们希望参会者离场时，对 Backstage 的最新趋势与用例有更深的理解。去年，Backstage 在终端用户社区获得了很强的参与度，大量贡献推动了它的势能。我们想从那次成功起跳，把 Backstage 社区聚到一起，分享成功故事、用例以及 Backstage 项目的未来。

## 谁参加这场活动收获最大？

BackstageCon 的议程适合所有技能水平，但我们认为，任何从事平台工程、开发者门户工作，或对提升开发者生产力感兴趣的人，收获都会最大。对 Backstage 的早期采用者来说，这场活动是向有经验的用户和贡献者学习的绝佳机会。有经验的 Backstage 用户则能获得关于 Backstage 未来的洞察，也可以把这场活动当作与其他采用者建立联系的良机。

## 今年有什么新的、不同的？

今年的议程引入了新主题，包括各种规模的组织如何用 Backstage 规模化提升开发者生产力、开发者门户的未来，以及规模化 AI 开发。

## 这一天会是什么样？

活动将在主会场以主席的欢迎致辞开场。我们采用单 track 议程，先是一场关于规模化开发者生产力的采用者场次。来自赞助商的 keynote 场次之后，会进入若干精彩场次，主题从使用新的通知系统（notification system）、用 scaffolder 编排工作流，到一场关于开发者门户未来的圆桌讨论。

下午的场次由贡献者与采用者主导，覆盖诸如 MCP 部署与治理的标准化、如何用 Backstage 度过「启动之后」（post-startup）阶段，以及某位采用者如何把他们的洞察转化为 golden path。下午以项目联合主席的闭幕致辞结束，之后大家就可以去体验亚特兰大的夜生活了。

> 💡 **译注**：三个关键词值得展开。「post-startup 阶段」指的是 Backstage 上线之后的那段尴尬期——demo 很好看，但没人天天用，软件目录逐渐过期；这是采用者最常见的死亡谷。「golden path」不是模板库，而是组织认可的「默认正确做法」：一条铺好的、包含脚手架、CI、可观测性、合规检查的路径，走它就能少做决策。「MCP 部署与治理」出现在这里，说明 Backstage 社区已经把 AI 工具（Model Context Protocol 服务）当成了门户需要纳管的新一类「资产」，和当初纳管 API、服务、流水线是同一个逻辑。

## 我需要提前做功课吗？

不需要任何准备工作，但参会者提前了解一下最新的 [Backstage release change](https://github.com/backstage/backstage/releases) 并阅读以下材料会更有收获：

- [Banishing the Sprawl, Why our engineering team needs an internal developer portal](https://tfir.io/banishing-the-sprawl-why-your-engineering-team-needs-an-internal-developer-portal/)
- [Backstage.io Blog](https://backstage.io/blog)
- [Backstage in London](https://backstage.io/blog/2025/04/29/backstagecon-kubecon-25-london)
- [Previous BackstageCon sessions](https://www.youtube.com/playlist?list=PL8iP9yIjU0Q3K8LV_a9CcFmhvvNTAUzL1)

来的时候准备好聊 DevEx 的一切！

## 来自联合主席的一句话

一如既往，我们期待听到其他 Backstage 采用者和开源爱好者的分享，也期待大快朵颐[亚特兰大著名的餐饮](https://discoveratlanta.com/dining/culinary-scene/)！

## 总结

- **BackstageCon 的第四个年头**：2022 年底特律首秀，2025 年北美站继续作为同址活动，单 track、全天，规模可控。
- **今年三条新议题线**：规模化开发者生产力、开发者门户的未来、规模化 AI 开发——分别对应「用起来了但推不动」「门户还能往哪走」「AI 工具怎么纳管」三个现实问题。
- **议程的隐含结构是采用生命周期**：上午讲规模化与产品能力（notification、scaffolder），下午讲治理与落地（MCP 治理、post-startup、golden path），后者才是采用者的主战场。
- **参会门槛低、准备成本也低**：无需预习，作者只建议看 release notes 与四份延伸材料。
- **适合谁**：平台工程、开发者门户、DevEx 方向的从业者收益最大；早期采用者适合来学经验，成熟用户适合来聊未来与 networking。
- 一句话概括：这届 BackstageCon 的重心从「门户能做什么」转向「门户怎么活下去并被持续使用」。
