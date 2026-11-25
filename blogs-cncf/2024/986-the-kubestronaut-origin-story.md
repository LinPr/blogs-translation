# Kubestronaut 的起源故事

> 原文标题：The Kubestronaut origin story
> 原文链接：https://www.cncf.io/blog/2024/10/23/the-kubestronaut-origin-story/
> 发布日期：2024-10-23

---

## 核心要点

- Kubestronaut 项目的念头起于 **2022 年 11 月 KubeCon Detroit**，到 **2024 年 2 月**才定下「Kubestronaut」这个名字，起点是 Ramesh Kumar 向 Chris Aniszczyk 提的一个想法。
- 灵感源头是 CNCF 的动手型认证体系：**2017 年**的 CKA 是第一门基于场景的实操考试，**2018 年**加了 CKAD，此后 KCNA、KCSA、CKS 陆续补齐。
- 该项目的定位不是荣誉榜，而是**学习社群**：把拿到 5 门 Kubernetes 认证的人聚起来，去带还没入门的人。
- 一个具体案例：社区里一位做了 **18 年厨师**的人，靠 Kubernetes 认证在 **18 个月**内转入技术行业。
- 作者当前的日常工具组：Kubernetes、Helm、Prometheus、Grafana、Flux（CD）、Emissary Ingress（前身 Ambassador）。
- 他给证书的定位很克制：证书不能让你成为某领域的大师，但能提供**结构化路径**和明确的下一步方向。

## 导读

这是一篇围绕「Kubestronaut 项目怎么来的」的访谈，受访者是 CNCF Ambassador、Apple 系统架构师 Ramesh Kumar。访谈从 2017 年他考 CKA 的经历讲起，串到 Dan Kohn 建议他办学习小组、2022 年 KubeCon Detroit 的想法萌芽、再到 2024 年 2 月项目定名落地。中间他解释了这个项目为什么能让社区兴奋、证书在他的职业里到底起了什么作用，以及一个非科班转行的真实案例。读完你会明白这套认证体系的设计意图：不是筛人，而是给人一条看得见的路。

---

### 与 Ramesh Kumar 的对谈

特别感谢我们的 CNCF Ambassador 之一 Ramesh Kumar，是他启发了我们创建 Kubestronaut 项目。我们最近采访了 Ramesh，聊了聊 Kubestronaut 项目是怎么来的。如果你也想成为像 Ramesh 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解更多。

### 你是怎么想到 Kubestronaut 这个点子的？

2017 年，CNCF 发布了 Certified Kubernetes Administrator（CKA）考试。我是最早那批日夜苦读、最终考过它的人之一。那是一段充满热情与兴奋的旅程。CKA 考试在我心里点了一把火——它和别的考试完全不同，是动手型、基于场景的挑战。正是这种独特性让它令人兴奋。第二年，也就是 2018 年，Certified Kubernetes Application Developer（CKAD）考试来了，同样令人激动。

一个趣事：已故的、非常出色的 Dan Kohn 赞助了我的 CKA 和 CKAD 考试。2019 年在 KubeCon 圣迭戈站，我主持了一场关于认证的圆桌问答。Dan Kohn 注意到了我的热情与兴奋，建议我办一个学习小组，去帮助别人——尤其是学生——启动他们的 Kubernetes 职业与认证目标。那个建议让我成了好几门 Kubernetes 认证考试的作者，在萨克拉门托地区发起了多个工作组，也建了几个线上小组。我还发起了一个关于 Kubernetes 认证的 meetup，以及 CKA/CKAD 这类工作坊，帮助传播 CNCF 及其出色资源。

到 2021 年前后，在考完并拿到当时所有能拿的 Kubernetes 认证之后，我想为那些拿下了 CNCF 与 Kubernetes 认证的人做点特别的东西——一个能认可他们成就、同时激励和推动他人设定更高目标的项目。我把这个想法分享给了 [Chris Aniszczyk](https://www.linkedin.com/in/caniszczyk/)，他觉得很有意思，值得落地。这个想法最早萌芽于 2022 年 11 月的 KubeCon 底特律站。之后它不断演化，到 2024 年 2 月，我们有了一个完美的名字：「Kubestronaut」。我自己的经历深刻影响了这个概念——我常常觉得自己像个宇航员，在 Kubernetes 那片广袤、未被测绘的疆域里航行。我希望别人也能体验同样的探索与发现，只不过身边有指引、有一个能支撑他们成功的社区。

（原文此处附有一张 Ramesh 在 KubeCon NA 2019 的现场照片。）

> 💡 **译注**：为什么一个「认证集合」要做成社区项目？因为发证本身不产生能力扩散——考过的人拿证走人，社区没有增益。把它做成社群（导师制、meetup、工作坊），考过的人就会回流去带新人，认证的边际价值才随人数增长而不是递减。这也是 Kubestronaut 强调「inclusive、community-driven」而不仅是「徽章」的原因。

### 你为什么觉得人们会为成为 Kubestronaut 而兴奋？

Kubernetes 社区是技术圈里最有活力、最热情的群体之一。人们总是渴望学习、贡献、突破边界、帮助他人成长，互相鼓励与支持。我在这个社区里遇到了很多很棒的导师，也有机会既做学员又做导师。这种程度的协作与成长，只有在 CNCF 社区里才可能。

做一名 Kubestronaut 很特别，它是一种成就感、满足感和被激励的感觉。Kubestronaut 计划的独特之处，在于它聚焦 Kubernetes/CNCF 教育、认证，以及在学习者之间培养社群感。CKA、CKAD、CKS 这类动手型认证，加上 KCNA（Kubernetes and Cloud Native Associate）和 KCSA（Kubernetes and Cloud Security Associate）这类基础考试，让学习者有机会在不同层级与领域深化知识。这些认证帮助参与者建立动手技能与理论理解，支撑他们的个人与职业成长。通过纳入多样化的认证，Kubestronaut 计划让个人有能力在 Kubernetes 与云原生技术上建立专业度。

### 关于这个项目，你还希望人们知道什么？

Kubestronaut 是一个独特的计划，聚焦 Kubernetes 教育、认证，以及在学习者之间培养社群感。它被设计成包容的、社区驱动的，强调通过学习、协作与导师制实现成长。这个项目的亮点之一，是有机会接触领域内的专家、交换想法、成为一个全球 Kubernetes 专业人士网络的一部分。我们的目标是让 Kubernetes 对任何人都更可及、更有回报——无论你是刚踏上云原生之旅，还是想在现有技能上更进一步。

CNCF 的认证与项目有很深远的影响。举个例子：我们社区里有一位做了 **18 年**厨师的人，靠拿到 Kubernetes 认证，在 **18 个月**内转行进入了技术行业。他的经历有力地提醒我们，这些认证能改变人生。Kubestronaut 和 Kubernetes 这样的项目能激发成长、打开新的机会，无论你从哪里起步。我迫不及待想看到还有多少人的人生会因 Kubestronaut 计划而改变。这个计划的意义，就是让每个人都能发挥出自己的全部潜力。

### 你现在主要使用或参与哪些 CNCF 项目？职业生涯里最喜欢哪些项目？

在 Apple，我们总是往大处想，无论是规模还是创新。目前我大量使用 [Kubernetes](https://www.cncf.io/projects/kubernetes/)，它是我项目的核心，尤其是在大规模管理云基础设施方面。我也用 [Helm](https://www.cncf.io/projects/helm/) 做包管理、[Prometheus](https://www.cncf.io/projects/prometheus/) 做监控、[Grafana](https://github.com/grafana) 做仪表盘、[Flux](https://github.com/flux) 做持续交付（CD）、[Emissary Ingress](https://github.com/emissary-ingress)（前身是 Ambassador）做服务代理。这些 CNCF 项目是我工作中构建和运营云原生架构的基础。管理应用需要大量的标准与安全约束，我一直非常严肃地对待这些方面，确保它们被极其精确地处理。

至于我最享受的部分，Kubernetes 一直是我的热情所在。它是一个持续演进的平台，和它打交道非常有回报。Prometheus 和 Grafana 用起来很令人兴奋，主要是因为它们强大的监控能力，以及它们如何让团队实时洞察自己的系统。

### 这些认证对你的职业发展有什么帮助？

我非常相信学习、训练和认证，因为它们提供清晰的路径、目标和靶心。认证给出一份结构化的路线图，帮你在特定领域获得深入知识。认证也许不会让你成为某个主题的完全大师，但它为持续学习和成长提供了坚实的基础与明确方向。

CNCF 的认证——[KCNA](https://www.cncf.io/training/certification/kcna/)、[CKA](https://www.cncf.io/training/certification/cka/)、[CKAD](https://www.cncf.io/training/certification/ckad/)、[KCSA](https://www.cncf.io/training/certification/kcsa/) 和 [CKS](https://www.cncf.io/training/certification/cks/)——在我的职业生涯里都起过关键作用。这些认证验证了我的技能，也推动我对 Kubernetes 与云原生技术建立更深的理解。它们帮我转到了能够构建、管理并运营大规模复杂 Kubernetes 环境的岗位。

这些认证还为我打开了参与更广泛云原生社区的大门：参与讨论、协作做有意义的项目。更重要的是，它们给了我向他人分享知识的信心，从而促成了我参与导师工作、以及创建 Kubestronaut 这样的教育项目。这些认证在提升我的职业、扩展我的人脉、把我与契合 Kubernetes 与云原生热情的机会连接起来这些方面，起了关键作用。

***关于 Ramesh 的更多信息***

[Ramesh Kumar](https://www.linkedin.com/in/rk132) 是云原生技术的热情倡导者，在 Kubernetes 与 DevOps 方面有深厚背景。Ramesh 在 Apple 担任系统架构师，构建并管理下一代云基础设施，并有机会从零开始运行和运营数百个应用，确保它们符合 CNCF 的云部署标准。多年来，他在教育领域和动手型的企业级落地中参与过多个 Kubernetes 相关项目。他也是一名讲师，乐于带别人在快速演进的 Kubernetes 版图中找到方向。Ramesh 致力于培育那些通过共同学习和实践经验成长起来的社区。他在 Apple 还有一个相当独特的邮箱：[Kubernetes@apple.com](mailto:Kubernetes@apple.com)！

---

## 总结

- **想法来自实操痛点，不是营销**：Ramesh 自己是被 Dan Kohn 推着办学习小组的，Kubestronaut 只是把那个模式制度化——先有社群，再有名字。
- **时间线值得注意**：2022 年 11 月萌芽、2024 年 2 月定名，中间用一年多打磨概念，说明这不是一次活动策划，而是长期项目。
- **认证的作用是「给方向」而非「发证书」**：他的原话很克制——不能让你成为大师，但能提供结构化路线图和下一步目标。
- **跨行案例是最好的说明**：18 年厨师 18 个月转行，这类案例比任何通过率数字都更能解释这套体系的开放性。
- **Kubestronaut 的门槛是 5 门 Kubernetes 认证**：KCNA、CKA、CKAD、KCSA、CKS 全覆盖，路径明确但代价不低，本质上是给已投入者的一个收束点。
