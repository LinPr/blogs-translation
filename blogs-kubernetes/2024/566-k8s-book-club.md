# 走进 Kubernetes Book Club

> 原文标题：A look into the Kubernetes Book Club
> 原文链接：https://kubernetes.io/blog/2024/02/22/k8s-book-club/
> 发布日期：2024-02-22
> 原文作者：Frederico Muñoz (SAS Institute)

---

## 核心要点

- Kubernetes Book Club 由 Carlos Santana 在 2021 年一次 TGIK 直播的闲聊中发起，第一本书《Production Kubernetes》读了 36 周，2021 年 3 月 5 日开读。
- 现在每周两场：一场覆盖 EMEA 时区，一场面向美国时区由 Carlos 本人组织；一本书通常一到两章一周，几十周读完的历史已不再复现。
- 并入 CNCF 成为 Cloud Native Community Group 是关键转折：截至访谈时成为 CNCF 社区一部分约六个月，成员增长到 600 多人，办下 40 多场活动，平均每场 30 人出席。
- 保持活跃的两条经验是规律的日程（只在节假日和 KubeCon 停）与互动性（例如随堂小测），而非内容本身。
- 想加入只需三步：进社区、在活动页 RSVP、加入 CNCF Slack 的 `#kubernetes-book-club` 频道。

## 导读

技术书很难读下去，通常不是因为难，而是因为没人陪着读、也没有截止时间。这篇访谈讲的是 Kubernetes Book Club 这个社区组织：它怎么从一次直播的随口提议变成每周固定两场的读书会、怎么选书、凭什么在十七本书之后还有人参加。对话里最有价值的部分不是书单，而是「规律 + 互动」这两条运营经验，以及并入 CNCF 之后成员数与活动量发生的变化。

---

学习和掌握 Kubernetes 以及围绕它的整个技术生态并非没有挑战。在这次访谈中，我们将与 [Carlos Santana（AWS）](https://www.linkedin.com/in/csantanapr/) 聊一聊，了解更多关于他如何创建 [Kubernetes Book Club](https://community.cncf.io/kubernetes-virtual-book-club/)、它如何运作，以及任何人如何加入并享用这种基于社区的学习体验。

**Frederico Muñoz（FSM）**：你好 Carlos，非常感谢你抽时间。首先，能否介绍一下你自己？

**Carlos Santana（CS）**：当然可以。六年前我在生产环境部署 Kubernetes 的经历，为我加入 [Knative](https://knative.dev/) 打开了大门，之后又通过 Release Team 为 Kubernetes 做贡献。参与上游 Kubernetes 是我在开源领域最好的经历之一。过去两年，作为 AWS 的 Senior Specialist Solutions Architect，我一直在帮助大型企业在 Kubernetes 之上构建内部开发者平台（IDP）。接下来，我的开源贡献将投向 [CNOE](https://cnoe.io/) 以及 [Argo](https://github.com/argoproj)、[Crossplane](https://www.crossplane.io/)、[Backstage](https://www.cncf.io/projects/backstage/) 等 CNCF 项目。

## 创建 Book Club

**FSM**：所以你的路径把你带到了 Kubernetes，那么在那个时候，是什么促使你创办 Book Club 的？

**CS**：Kubernetes Book Club 的想法源自一次 [TGIK](https://github.com/vmware-archive/tgik) 直播中的随口建议。对我来说，这不仅仅是读书，而是创建一个学习社区。这个平台不仅是知识来源，也是一个支持系统，尤其是在疫情那段艰难的时期。看到这个倡议帮助成员们应对并成长，我很欣慰。第一本书[《Production Kubernetes》](https://www.oreilly.com/library/view/production-kubernetes/9781492092292/)花了 36 周，我们是 2021 年 3 月 5 日开始的。现在读完一本书不需要那么久了，每周一到两章。

**FSM**：能否描述一下 Kubernetes Book Club 的运作方式？你们如何选书，又如何推进阅读？

**CS**：我们根据小组的兴趣和需求共同选书。这种务实的方式帮助成员——尤其是初学者——更容易掌握复杂概念。我们每周有两个系列，一个面向 EMEA 时区，美国那个由我组织。每位组织者与自己的联合主持人合作，在 Slack 上挑一本书，然后安排接下来几周的主持人阵容，逐章讨论。

**FSM**：如果我没记错，Kubernetes Book Club 已经进行到第 17 本书了，这很了不起：让活动保持活跃有什么秘诀吗？

**CS**：保持俱乐部活跃和有吸引力的秘诀在于几个关键因素。

首先，稳定性至关重要。我们努力维持规律的日程，只在节假日或 KubeCon 这类重大活动期间取消聚会。这种规律性帮助成员保持参与感，也建立了一个可靠的社区。

其次，让每场活动有趣且具备互动性非常关键。例如，我经常在会上安排随堂小测（pop-up quiz），既能检验成员的理解，也增添了趣味。这种做法让内容更贴近实际，帮助成员理解理论概念如何应用到真实场景中。

## Book Club 涵盖的主题

**FSM**：书的主要主题一直是 Kubernetes、GitOps、安全、SRE 和可观测性：这反映了云原生生态的现状吗，特别是在流行度方面？

**CS**：我们的旅程从《Production Kubernetes》开始，为「聚焦务实、可用于生产的方案」定下了基调。此后，我们深入到 CNCF 生态的各个方面，每本书对应一个不同的主题。每个主题——无论是安全、可观测性还是服务网格——都基于其在社区中的相关性和需求来选择。例如，在我们最近关于 Kubernetes 认证的主题中，我们把书的作者请进来担任主持人，用他们的专业知识丰富了讨论。

**FSM**：我知道这个项目最近有变动，即作为 [Cloud Native Community Group](https://community.cncf.io/) 并入 CNCF。能否谈谈这个变化？

**CS**：CNCF 慷慨地接受了读书会作为 Cloud Native Community Group。这是一个重要进展，简化了我们的运营并扩大了影响力。这种对齐对我们提升管理能力起到了关键作用，与 Kubernetes Community Days（KCD）meetup 使用的机制类似。现在，我们在会员管理、活动排期、邮件列表、网络会议托管和会议录制方面都有了更健壮的结构。

**FSM**：过去六个月里，你与 CNCF 的合作如何影响了 Kubernetes Book Club 的成长与参与度？

**CS**：自从六个月前成为 CNCF 社区的一部分以来，我们看到 Kubernetes Book Club 发生了显著的量化变化。我们的成员数已增长到 600 多人，期间成功组织和举办了 40 多场活动。更令人鼓舞的是稳定的出席率，平均每场活动有 30 位参与者。这些增长和参与度清楚地表明，CNCF 的隶属关系对 Kubernetes Book Club 的影响力和社区覆盖产生了积极影响。

## 加入 Book Club

**FSM**：对于想加入的人，他们应该怎么做？

**CS**：加入有三步：

- 首先，加入 [Kubernetes Book Club Community](https://community.cncf.io/kubernetes-virtual-book-club/)
- 然后在社区页面上 RSVP 报名[活动](https://community.cncf.io/kubernetes-virtual-book-club/)
- 最后，加入 CNCF Slack 的 [#kubernetes-book-club](https://cloud-native.slack.com/archives/C05EYA14P37) 频道。

**FSM**：太好了，谢谢！最后还有什么想说的吗？

**CS**：Kubernetes Book Club 不只是一群专业人士讨论书籍；它是一个充满活力的社区，还有一群了不起的志愿者在帮助组织和主持：[Neependra Khare](https://www.linkedin.com/in/neependra/)、[Eric Smalling](https://www.linkedin.com/in/ericsmalling/)、[Sevi Karakulak](https://www.linkedin.com/in/sevikarakulak/)、[Chad M. Crowell](https://www.linkedin.com/in/chadmcrowell/) 和 [Walid (CNJ) Shaari](https://www.linkedin.com/in/walidshaari/)。在 KubeCon 上找我们，领一张 Kubernetes Book Club 贴纸！

> 💡 **译注**：把读书会挂到 CNCF 的 Cloud Native Community Group 之下，听起来只是多了一个组织标签，实际解决的是运营基础设施问题：会员名册、活动日历、邮件列表、视频会议与录制，这些工具自建成本高、维护更麻烦。KCD meetup 用的是同一套机制，所以并入之后读书会可以直接复用成熟的流程——这也是「成员涨到 600、半年办 40 场」这类数字背后真正的驱动力，而不是内容突然变好了。

本文是[原文](https://www.k8s.dev/blog/2024/02/22/k8s-book-club/)的镜像。

---

## 总结

- **读书会的核心资产是日程表，不是书单。** 只在节假日与 KubeCon 暂停，这种可预期性才是成员愿意持续参加的原因；内容好不好决定了第一次来不来，规律不规律决定了第十次还来不来。
- **一本 36 周的开局反而是资产。** 第一本书读得慢，说明这个组织愿意为「真正读懂」付出时间，这也解释了它为什么能活到第 17 本书。
- **并入 CNCF 带来的是运营杠杆。** 会员管理、活动排期、邮件列表、会议录制这些琐事一旦有成熟机制承接，组织者就能把精力放回内容和互动上。
- **互动设计可以很轻。** 随堂小测这类成本极低的安排，同时解决了「检验理解」和「保持趣味」两个问题。
- 一句话：社区型学习项目的成败，主要取决于运营节奏而非知识密度。
