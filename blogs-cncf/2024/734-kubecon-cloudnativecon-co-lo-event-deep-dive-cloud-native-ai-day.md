# KubeCon + CloudNativeCon Europe 同场活动深度解读：Cloud Native AI Day

> 原文标题：KubeCon + CloudNativeCon Europe co-lo event deep dive: Cloud Native AI Day
> 原文链接：https://www.cncf.io/blog/2024/02/29/kubecon-cloudnativecon-co-lo-event-deep-dive-cloud-native-ai-day/
> 发布日期：2024-02-29

---

## 核心要点

- Cloud Native AI Day 于 2024 年 3 月 19 日在巴黎举行，是 KubeCon + CloudNativeCon Europe 的同场活动（co-located event），为期一整天。
- 该活动 2021 年以 Kubernetes AI Day 起步，逐年改名与迭代，从「AI 跑在 Kubernetes 上」扩展到整个云原生范畴——这个改名本身就是生态变化的注脚。
- 2024 年新增两块内容：来自学术界的 AI 用例 breakout session，以及处在 AI 与云原生交叉地带的 CNCF 项目进展。
- CNCF 新成立了 [AI 工作组（CNCF Working Group for Artificial Intelligence）](https://github.com/cncf/tag-runtime/blob/main/wg/cnaiwg.md)，本届的走廊讨论会围绕它展开。
- 议程形式是 lightning talk + panel + breakout 的全天混合编排，覆盖从「在云原生基础设施上开发部署 AI 应用」到「AI 与 WebAssembly 结合」这类前沿用例。
- 联席主席建议参会前做三件功课：标出必听的议程、研究讲者、锁定要交流的开源项目维护者。

## 导读

这是一篇活动宣传稿，但它回答了一个真实的困惑：AI 在云原生圈是不是只有热度没有内容。作者作为联席主席给出的答案是——交叉地带有两条方向相反但同样实在的路径，「AI for cloud native」和「cloud native for AI」，而这场一天的同场活动就是要把两条路上已经跑通的案例摊开给人看。文章的结构非常实用：谁该来、今年有什么不同、一天怎么安排、要不要提前做功课。如果你在评估要不要单独跑一趟巴黎参加这场 co-lo，或者只是想找一个 AI + 云原生的切入点，这四段内容就能给出判断依据。

---

*2024 年 3 月 19 日，巴黎*

*联席主席：Rajas Kakodkar、Yuan Tang 与 Marcin Wielgus*

[Cloud Native AI Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/cloud-native-ai-day/) 的目标是把两个前沿领域——云原生技术与人工智能——合到一起，用一整天的深度演讲、走廊讨论和前所未有的社交机会来实现这一点。这场同场活动始于 KubeCon + CloudNativeCon Europe 2021 的 Kubernetes AI Day，此后每年都经历多轮迭代，以适应两个领域快速变化的格局。这种演变本身就体现了：AI 不止关乎 Kubernetes，它影响着整个云原生范畴里非常多的领域。

尽管 AI 是当下最热的话题，但普遍的看法是 AI 主要是炒作，在云原生领域并没有多少实质内容。我们想打破这个成见，展示*AI for cloud native*与*cloud native for AI*两个方向上正在发生的革命性工作。我们计划把这些成果高亮出来，并把这份兴奋感扩散到云原生工程师当中。最重要的是，我们希望参会者认识到云原生与 AI 的交汇处存在着无边界的可能性。这场活动不仅要展示 AI 对云原生的相关性，也要展示云原生的优点与最佳实践如何帮助 AI 技术栈。我们希望促成一场社区驱动的对话，推动我们走向一个 AI 与云原生基础设施无缝集成的未来，释放前所未有的可扩展性、效率与创新。

**谁参加 Cloud Native AI Day 收获最大？**

无论你是资深从业者还是好奇的新人，这里都有值得学习、值得参与社区的内容。考虑到 KubeCon + CloudNativeCon 的规模，参会很容易让人不知所措；所以如果你想找聚焦的讨论，这场同场活动就是你的选择。Cloud Native AI Day 的设计面向不同角色与不同专业水平的多元听众：云原生开发者能获得关于「把 AI 集成进应用」和「优化基础设施」的有价值知识；希望借助云原生架构实现可扩展模型部署与管理的 MLOps 从业者与数据科学家，会发现新的策略与最佳实践；开源贡献者将有机会与维护者互动，参与到云原生与 AI 的旅程中；希望利用 AI 变革力量的企业领导者，则能获得战略视角与可落地的要点。

本质上，任何对 AI 与云原生的未来充满热情的人，都会在这个动态的生态里找到归属感。

**今年有什么新的、不同的？**

2024 年为 Cloud Native AI Day 带来了一波新东西。我们很兴奋地推出 breakout session，内容包括来自学术界的 AI 用例，以及在 AI 与云原生交叉领域工作的 CNCF 项目里的创新。我们最近启动了 [CNCF 人工智能工作组](https://github.com/cncf/tag-runtime/blob/main/wg/cnaiwg.md)，所以可以预期走廊里会有很多围绕它的讨论。我们非常期待为参会者提供社交机会，与全球的贡献者建立协作与有意义的关系。

**这一天会是什么样？**

Cloud Native AI Day 是全天活动，安排紧凑，包含 lightning talk、panel 讨论和 breakout session。我们很高兴带来一份星光熠熠、背景多元的讲者名单，话题覆盖在云原生基础设施上开发与部署 AI 应用，以及把 AI 与 WebAssembly 这类前沿技术结合的未来用例。

**我需要提前做点功课吗？**

要完整参与 Cloud Native AI Day 并不需要提前准备，但如果记住以下几点，体验会更丰富：

1. 过一遍 [Cloud Native AI Day 的议程](https://colocatedeventseu2024.sched.com/overview/type/Cloud+Native+AI+Day)，把真正想听的演讲标出来。重点放在那些与你希望从活动中收获的内容一致的场次。
2. 研究已标注场次的讲者，以及他们要讲的主题。找出有意义的问题，用来与讲者互动、并参与到他们的工作中。
3. 看看活动上会展示哪些开源项目，如果你打算为某个项目出力，就准备好与它的贡献者和维护者交流。
4. 对首次参会的朋友，这种规模的活动看起来很有挑战，但不要害怕主动开口；如果有帮助，可以给自己找个会议伙伴——通常是资深贡献者——并请他帮你引荐想认识的人。作为联席主席，我们非常乐意回答问题、帮你从这场活动里拿到最多收获，所以尽管联系我们！

> 💡 **译注**：为什么主席要专门写一段「谁来参加」？因为 Cloud Native AI Day 这类同场活动的定位一直是模糊地带——它不像主会那样有明确的技术分层，也不像培训日那样有清晰产出。2024 年这届的答案是把听众按「角色」切开：开发者要的是集成路径，MLOps/数据科学家要的是可扩展部署，贡献者要的是维护者入口，业务方要的是战略视角。这种「一段话覆盖四类人」的写法，实质是在跟主会抢注意力——告诉你如果只来一天，这一天比在主会大厅里乱逛更划算。

**找到你的社区！**

如果你想进入 AI 领域，那你已经找到了 2024 年该参加的那场活动。这可以是你在云原生视角下进入 AI 世界的入口。来和我们一起踏上云原生与 AI 的未来之旅吧。KubeCon + CloudNativeCon 还有几个以 AI 为主题的活动，包括 [AI Hub](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/ai-hub/)、[Cloud Native Hacks](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cloudnativehacks/)、[KubeCon + CloudNativeCon 的 ML/AI track](https://kccnceu2024.sched.com/overview/type/ML%2FAI+%2B+Data+Processing+%2B+Storage)，以及 [Kubeflow Summit](https://colocatedeventseu2024.sched.com/overview/type/Kubeflow+Summit)。

*本文由联席主席 Rajas Kakodkar 撰写，他正期待着品味巴黎的独特魅力，并欣赏它作为 AI Hub 的角色。*

行动号召：报名 KubeCon + CloudNativeCon Paris 2024 还不算晚。全部细节见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)！

## 总结

- **改名即路线图**：从 Kubernetes AI Day 到 Cloud Native AI Day，名字变化的背后是议题范围的变化——主角从「Kubernetes 上的 AI」变成「AI 与整个云原生栈的双向关系」。
- **两个方向要分开看**：*AI for cloud native*（用 AI 改善云原生系统）与 *cloud native for AI*（用云原生最佳实践支撑 AI 技术栈）是两条不同的技术路线，混为一谈会看不清进展。
- **2024 年的新增信号**：学术界用例、AI × 云原生交叉项目的进展、以及新成立的 CNCF AI 工作组，说明这个方向开始从「讨论」走向「有组织的产出」。
- **参会策略**：全天混合议程信息密度高，主席给的三步功课（标议程、研究讲者、锁定项目维护者）实际是把「听会」转成「社交与贡献」的前置动作。
- **别把它当成主会的附属**：这类 co-lo 的价值在于聚焦——用一天时间把与 AI 相关的交叉议题集中消化，而不是在主会的庞大规模里零散捡拾。
