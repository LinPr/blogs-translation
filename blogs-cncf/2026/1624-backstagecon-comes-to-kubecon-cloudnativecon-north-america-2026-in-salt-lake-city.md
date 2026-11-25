# BackstageCon 来到盐湖城：KubeCon + CloudNativeCon North America 2026

> 原文标题：BackstageCon comes to KubeCon + CloudNativeCon North America 2026 in Salt Lake City
> 原文链接：https://www.cncf.io/blog/2026/10/07/backstagecon-comes-to-kubecon-cloudnativecon-north-america-2026-in-salt-lake-city/
> 发布日期：2026-10-07
> 原文作者：BackstageCon

---

## 核心要点

- **BackstageCon** 于 **2026 年 11 月 9 日（周一）**全天举办，地点在盐湖城，正好是 KubeCon + CloudNativeCon North America 开幕的前一天。
- 单轨议程，从开场致辞到闭幕致辞连续进行，分四个方向：AI 智能体与上下文、技术深潜、开发者体验与工作流、部署与推广的经验教训。
- 每场分享都标注 **beginner / intermediate / any level**，便于按自己与 Backstage 的距离挑场次。
- 首届 BackstageCon 于 **2022 年 10 月**在底特律举办，与 KubeCon + CloudNativeCon North America 同场，起因是 Backstage 项目主动找到 CNCF。
- 与主会场的差别是深度：KubeCon 主议程只有一到两场 Backstage 分享，BackstageCon 给了一整天。
- 议程大量涉及 AI 智能体与 **MCP**（Model Context Protocol），出发前补一点 Software Catalog、Software Templates、插件与 MCP 的基础会更跟得上。

## 导读

这是一篇活动预告，但它回答了一个具体的问题：如果你已经在跑 Backstage，或者刚开始评估，为什么要单独花一整天？答案是深度与人群——KubeCon 主议程里 Backstage 只有一到两场，而这里单轨一整天，讲者大多是采用者在讲生产里做过什么。文章顺带给了议程结构与人群定位，也点出今年绕不开的主线：AI 智能体怎么接进开发者门户、又怎么给它们正确的身份与权限。读完你可以判断自己该去哪个方向，以及出发前需要补哪几块背景。

---

[BackstageCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/backstagecon/) 于 **2026 年 11 月 9 日（周一）**全天举办，就在 [KubeCon + CloudNativeCon North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 于盐湖城开幕的前一天。我们很高兴把 Backstage 的采用者、贡献者与维护者聚到一起，分享团队在实践中如何使用 Backstage，包括这个项目过去一年持续交付的 AI 能力。一个项目、一条 track、整整一天，和真正在跑它的人在一起。

### AI 正在改变规则，你的门户站在哪个位置？

AI 正在改变团队构建软件的方式。如果你已经在运行 Backstage，你大概想知道自己的开发者门户如今处在什么位置。如果你才刚起步，你会希望趁 AI 成为日常工作一部分的过程中把它用足。

Backstage 项目过去一年一直在交付 AI 能力。BackstageCon 正是你听团队讲他们实际怎么用、并遇到同样在解决这些问题的人的地方。

### 一切从哪里开始

首届 BackstageCon 于 2022 年 10 月在底特律举办，与 KubeCon + CloudNativeCon North America 同场。那是第一场官方的 Backstage 大会，起因是 Backstage 项目主动联系了 CNCF。此后它定期回归。

原因很简单。Backstage 当时增长很快，采用者和贡献者越来越多，但社区却没有地方在线下见面。BackstageCon 给了采用者、贡献者与维护者一个相互连接、交换故事的场所。

### 为什么要为 Backstage 花上一整天？

KubeCon 主议程里只有一到两场 Backstage 的分享。BackstageCon 给这个项目一整天，所以你能走得更深。

- **真实世界的案例。** 大多数场次来自采用者，讲他们在生产里做了什么。
- **单轨，一场对话。** 用户、贡献者与维护者看的是同一批分享，所以等到走廊闲聊开始时，每个人都有充足的谈资。
- **更大的图景。** Backstage 通常坐落在 Kubernetes 与云原生技术栈之上，BackstageCon 展示平台团队如何让这套栈对自家开发者真正可用。

### 议程上有什么

它是单一 track 的分组演讲（breakout）与闪电演讲（lightning talk），从开场致辞到闭幕致辞，中间留有社交茶歇。场次归入四个方向：

- Backstage 中的 AI 智能体与上下文
- 技术深潜
- 开发者体验与工作流
- 部署 Backstage 并推动采用的经验教训

每场演讲都标注了 beginner、intermediate 或 any level，你可以挑选与自己当前 Backstage 阶段匹配的场次。

### 你会带走什么

你会带着可以在自己 Backstage 实例里试的想法离开，它们来自已经做过这些事的团队。分享覆盖：

- 把 AI 智能体引入 Backstage，同时让人始终留在环路中
- 给这些智能体正确的身份与权限
- 自动化 catalog 归属（ownership）
- 在项目演进中保持插件常新

有一场分享论证了：采用过程中最难的部分是人，而不是技术。你还会看到 Backstage 的走向，包括某个团队如何用 AI 把一套已经运行了十年的 Backstage 实例现代化。

> 💡 **译注**：「给智能体正确的身份与权限」是这类议题里最容易被低估的一条。Backstage 的 Software Catalog 本身是一份组织内部的结构化清单——谁拥有哪个服务、哪个服务依赖谁、哪个环境属于哪个团队。一旦 AI 智能体接进来，它可以替人执行创建脚手架、修改 ownership、查询依赖这类动作，而这些动作的权限边界与传统「一个人的账号」并不一样：智能体可能代表某个人、也可能代表某个流水线身份，审计时需要区分。这正是为什么议程把「保持人在环路中」和「身份与权限」放在一起讲——它们是同一个问题的两面。

### 谁该来？

- **在生产中运行 Backstage 的平台团队。** 你们大概收益最大。许多讲者也在规模下被同样的问题困住，比如 catalog 归属与给门户加上 AI。
- **正在评估 Backstage 或刚起步的团队。** 向走得更远的组织学习。若干场次就是面向初学者的。
- **贡献者与插件作者。** 看看项目往哪走，并当面见到维护者。

不需要任何准备。如果你是 Backstage 新手，先浏览一遍文档会有帮助，尤其是 Software Catalog、Software Templates 与插件，因为许多分享假定你了解这些。议程中有相当一部分涉及 AI 智能体与 MCP，因此对 Model Context Protocol 有基本了解也会有用。

### 来和社区见面

[BackstageCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/backstagecon/) 是 Backstage 社区线下相聚的地方。你会听到别人怎么用这个项目，也能分享自己的经验——无论你是上个月才开始，还是已经跑了好几年。参会者常常带着新想法离开，也带着一群在活动结束后仍然保持联系的人。这也是认识维护者与贡献者的好机会，会让参与进来这件事容易得多。

**2026 年 11 月 9 日，来盐湖城的 BackstageCon，作为 [KubeCon + CloudNativeCon North America 2026](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 的一部分。**

立即注册 KubeCon + CloudNativeCon NA！

> 💡 **译注**：原文此处的「注册」按钮在抓取时指向了一个与会议无关的第三方链接，属页面残留，译文未保留该链接。报名请走 [KubeCon + CloudNativeCon North America 活动页](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)。

---

## 总结

- **单轨一整天是核心卖点**：与主会场「一到两场」相比，单轨意味着所有人看同一批内容，走廊闲聊因此有共同语境——这是社区型活动最被低估的价值。
- **今年的主线是 AI 智能体落到门户里**：不是演示智能体能做什么，而是身份、权限、人在环路中这些让它能安全上生产的前置条件。
- **人群定位很清楚**：生产中的平台团队收益最大，评估中的团队可以靠标注为 beginner 的场次补齐，贡献者则冲着维护者面对面去。
- **出发前的准备门槛很低但真实**：Software Catalog、Software Templates、插件三块是许多分享的隐含前提，MCP 也建议先了解基本概念。
- **注意**：这是一篇活动预告，议程与讲者以官方活动页为准；文中提到的「运行了十年的 Backstage 实例」属于分享者的个案，不代表 Backstage 项目的典型生命周期。
- **一句话**：如果你把 Backstage 当作平台工程的门面，这一天的价值在于看到别人在同样位置踩过的坑，而不是学会某个插件的用法。
