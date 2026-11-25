# 2023 年的平台工程趋势

> 原文标题：Platform engineering trends in 2023
> 原文链接：https://www.cncf.io/blog/2023/01/24/platform-engineering-trends-in-2023/
> 发布日期：2023-01-24

---

## 核心要点

- 首届 PlatformCon 2022 收到 78 个社区投稿演讲、吸引 6000 名参会者；Platform Engineering Slack 社区一年内从 1000 人增长到 8000+。
- Gartner 把平台工程列入 2022 年技术成熟度曲线，并将其评为 2023 年顶级技术趋势之一。
- 云原生全景图里约有 2000 个工具，选型组合本身已成为负担，因此 2023 年会出现更多标准与参考实现，而不是更多工具。
- 作者预测 DevOps Engineer 这一头衔会向 DevEx / Platform Engineer 迁移，因为其中很多人的实际工作已经是建平台。
- 「左移」把复杂度推给开发者，动态配置管理与 Score 这类以工作负载为中心的抽象将成为解药。
- Backstage 仍然难用，这给 Port、Compass、Cortex 等托管方案留出了空间；但服务目录作为 IDP 的核心 UI，用户体验必须改善。

## 导读

2022 年平台工程从一个小众词变成了 Gartner 曲线上的名词，这篇文章是 Humanitec 的 Luca Galante 对 2023 年的六条预测。它不谈具体产品功能，而是谈「生态会往哪走」：案例研究会不会变多、工具组合怎么收敛、岗位名称怎么改、抽象层该建在哪、服务目录能不能变好用、社区如何继续扩张。每一条都指向同一个判断——平台工程的核心矛盾已经从「有没有工具」变成「开发者认知负荷有多高」。

---

2022 年对[平台工程](https://humanitec.com/platform-engineering)来说是爆发的一年。[PlatformCon 2022](https://platformcon.com/)，第一个由平台工程师办、也为平台工程师办的会议，收获了 78 个以上社区投稿的演讲和 6000 名参会者。平台工程在 [The New Stack](https://thenewstack.io/devops-is-dead-embrace-platform-engineering/) 上刷屏，并引发了关于 DevOps 未来的一场激烈辩论。

仅 2022 年一年，[Platform Engineering Slack](https://platformengineering.org/slack-rd) 社区就从 1000 名从业者增长到全球 8000 名以上。平台工程还登上了 Gartner 2022 年的[技术成熟度曲线](https://humanitec.com/blog/gartner-internal-developer-platforms-platform-engineering)，并被评为 2023 年的顶级技术趋势之一。

但这只是开始。以下是我对接下来会发生什么的预测。

## 1️⃣ 更完整的案例研究

如果 Kognic 的 Jessica Andersson 的[这个 KubeCon 演讲](https://events.linuxfoundation.org/archive/2022/kubecon-cloudnativecon-north-america/program/schedule/)或者 PlatformCon 上的这个演讲能说明什么，那就是关于平台工程举措的完整案例研究已经需求旺盛。随着越来越多组织的平台走向成熟，我预期我们会看到更多这类资料被分享给社区。我经常看到这样的问题：怎么启动一个平台项目、怎么开始构建、怎么把平台推广到整个组织、怎么确保被采用，等等。所以更多案例研究将是 2023 年令人兴奋的进展！

## 2️⃣ 工具与蓝图的知识共享

面对平台组织可支配的云原生全景图里约 [2000 个工具](https://landscape.cncf.io/)，弄清需要哪套工具组合是件令人望而生畏的任务。2023 年，我认为我们会看到更多标准与参考实现被分享给社区并获得实际采用。避免采用不符合组织需求的技术仍将是个挑战，所以组织依然需要做用户研究并定期征求反馈。组织应当把[平台当作产品](https://thenewstack.io/platform-as-a-product-true-devops/)来对待，去解决自己开发者的独特需求。

## 3️⃣ DevEx 与平台工程师岗位会变得更流行

DevOps 工程技能仍将需求旺盛，但与之关联的职位头衔可能会有些不同。像[这个 Reddit 帖子](https://www.reddit.com/r/devops/comments/yxxeen/my_mandate_is_being_moved_from_devops_to/)里的讨论表明，工程组织重新开始关注改善开发者体验，特别是通过构建或改进内部开发者平台。Humanitec 的[平台工程现状报告](https://humanitec.com/whitepapers/state-of-platform-engineering-report-volume-1)显示，许多头衔是 DevOps Engineer 的人已经在建平台了。随着对平台工程的认知提升，我预测这些头衔会改变，以更准确地反映这些人的职责。

## 4️⃣ 关注面向开发者的基础设施抽象

「左移」运动迫使开发者对数量不断增长、日益复杂的工具与工作流有端到端的理解。这些工具往往是[以基础设施为中心](https://score.dev/blog/workload-centric-over-infrastructure-centric-development)的，也就是说开发者不得不关心他们工作负载运行其上的平台与工具。当配置涉及大量在不同环境间各不相同的技术和工具时，以基础设施为中心的做法会带来很大的认知负荷。[动态配置管理](https://humanitec.com/blog/what-is-dynamic-configuration-management)和 [Score](https://score.dev/) 之类的东西，就是为了把其中一部分复杂度抽象掉、减轻开发者的认知负荷而设计的。

## 5️⃣ 服务目录的实现会变得更易用

像 Backstage 这样的方案用起来仍然非常复杂。这给 Port、Compass、Cortex 等托管与商业支持方案创造了很大机会。很难说 Backstage 会变得更好用，还是付费替代品会领先。但随着服务目录日益成为内部开发者平台不可或缺的 UI 组件，它们必须变得更好用。

## 6️⃣ 平台工程社区持续增长

2022 年对平台工程社区来说是充满「第一次」的一年。首届 PlatformCon 为社区驱动的网络研讨会、线下工作坊和 PlatformCon 2023 打下了基础。随着平台工程持续走热，对平台实践者的资料与洞察会有更大需求。社区已经准备好促成并扩展这些对话，我迫不及待想看到 2023 年把它带向何方。

你怎么看我的清单？我漏了什么吗？在 Twitter 上 [@luca_cloud](https://twitter.com/luca_cloud) 告诉我。另外，如果你想要更多平台工程资料，看看第一份[平台工程现状报告](https://humanitec.com/whitepapers/state-of-platform-engineering-report-volume-1)。里面塞满了任何平台工程师都不该错过的关键统计与洞察。

> 💡 **译注**：为什么「左移」会反过来增加认知负荷？因为左移在组织层面是「把质量责任交给写得代码的人」，但在工具层面常常只是「把运维工具的访问权限开给开发者」。责任转移了，抽象却没有跟上——开发者既要写业务逻辑，又要懂 Helm value 的层级、K8s 的调度语义、各环境不同的 overlay。于是左移变成了「每个人都得是全栈运维」。作者主张的「以工作负载为中心」抽象（如 Score）正是要切断这条耦合：开发者只描述「我要什么」（服务、依赖、资源），由平台把它翻译成具体环境的 manifests。这也是平台工程与 DevOps 的分工边界所在。

---

## 总结

- **热度有数据支撑，不只是话术**：78 个演讲、6000 名参会者、Slack 社区 1000 → 8000+、Gartner 2023 顶级趋势——平台工程在 2022 年完成了从概念到共识的跨越。
- **工具过剩是主要矛盾**：2000 个工具的全景图意味着选型成本已经高于工具本身的差异，这也是标准与参考实现会比新工具更受关注的原因。
- **岗位名称会跟着职责走**：大量 DevOps Engineer 实际在做平台，头衔变更是对现实的追认，而不是新职业的诞生。
- **抽象层是解药也是新债**：动态配置管理与 Score 降低了开发者的认知负荷，但抽象了自己也需要被治理——否则复杂度只是被搬到平台团队。
- **服务目录是 IDP 的门面**：Backstage 的能力强但门槛高，托管方案因此有机会；最终胜负取决于谁先把「找到并使用一个服务」做到足够简单。
- **一句话**：2023 年平台工程的竞争点不是「谁的平台功能多」，而是「谁能把开发者的认知负荷降下来」。
