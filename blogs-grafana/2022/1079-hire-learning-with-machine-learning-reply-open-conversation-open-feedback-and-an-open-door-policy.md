# HIRE Learning 对话 Machine Learning Reply：「开放沟通、开放反馈、开放大门」

> 原文标题：HIRE Learning with Machine Learning Reply: “Open conversation, open feedback, and an open-door policy”
> 原文链接：https://grafana.com/blog/hire-learning-with-machine-learning-reply-open-conversation-open-feedback-and-an-open-door-policy/
> 发布日期：2022-12-17

---

## 核心要点

- Machine Learning Reply 招人时看的是「硬技能 + 表达力」的组合：能写代码只是前提，还要能把「这段代码为什么是客户的最优解」讲清楚。
- 面试里明确告知的预期是「**两周内接近某个主题的专家**」——不是要求入职即专家，而是要求知道去哪里找答案、并且愿意快速补课。
- 可观测性是加分项而非硬门槛：ELK-Grafana-Prometheus 栈的知识在筛简历时权重很高，因为 Grafana 已成为许多客户项目的标准工具。
- 管理风格是不做微观管理（micromanagement）：20 人的直属团队靠高频一对一 + 开放大门运转，但默认让成员自己发光。
- 支持是双向的：候选人主动提出自费考 AWS/Azure 认证，团队直接表示「公司出钱」；初级成员不敢独立带项目时，项目经理陪跑会议直到他能独立。

## 导读

这是 Grafana 的 HIRE Learning 系列访谈，对象是 Machine Learning Reply（Reply 集团旗下做 AI/ML 业务的公司）的一位团队负责人和他的同事。它回答的不是「怎么用 Grafana」，而是「一支以可观测性为常见交付内容的团队，到底在找什么样的人」。文章里有一些具体到可以对照自检的细节：两周内接近某个主题专家、客户需求不可行时要敢说「做不到」、每两周一次团队通话让不同项目的工具栈互相流通。如果你正在准备一场偏可观测性/DevOps 方向的面试，或者正在带一支分散在多个项目上的小团队，这篇的经验可以直接借用。

---

*HIRE Learning 系列深入招聘经理的脑子，看看他们如何寻找聪明的工程师、热情的 Grafana 用户和可观测性爱好者加入团队。你能了解到他们会问什么问题、会警惕哪些红旗信号，以及什么能帮他们的团队成功。*

擅长写代码是一回事，能说清这段代码如何为客户提供最佳方案是另一回事。

正是这种硬技能与软技能的叠加，让 [Machine Learning Reply](https://www.reply.com/machine-learning-reply/it/) 的招聘经理眼前一亮。这家公司提供以人工智能（AI）、机器学习（ML）及其他前沿技术为核心的业务解决方案。

「我们要的不是单纯的技术极客，」Ahmed Mosharafa 说。他带领 Machine Learning Reply 的一支 20 多人的工程师团队，成员主要驻在慕尼黑。「我们需要思维敏捷的人。他们能从不同方向提问，去理解我们的客户是怎么想的；能抓住不同的机会和可能性，当场做出点东西；最后，他们还要能展示自己、自己的技术知识和自己的方案——并且为之站得住脚。」

这支团队交付的方案多样且不断变化。除了 AI 和 ML 方面的专长，Machine Learning Reply 还为客户提供数据科学、分析平台、DevOps 运维、机器人技术以及量子计算方面的洞察。他们也是[全球 Reply 网络](https://www.reply.com/en)的一部分——这个网络由高度专业化的公司组成，提供咨询、技术和数字服务，聚焦全球范围内的创新。但在 Machine Learning Reply 的许多客户方案里，核心都含有一个可观测性组件，可能涉及监控基础设施与应用、数据管道，或机器学习模型。筛选候选人时，对 ELK-Grafana-Prometheus 栈的了解会被高度重视。虽然可观测性不是硬性要求，但 Machine Learning Reply 的顾问经常在客户那里见到 Grafana，它已经成为许多项目里的标准工具。

在 Machine Learning Reply，不可妥协的是创业精神——这种精神贯穿整个 Reply 生态。在这里如鱼得水的人充满热情、对技术好奇、有内驱力。「只要有一个倡议出现，你就能看到大家变得超级有动力，扎进去为实现那个目标做点什么，」Mosharafa 说。「每个人都想公司的成长再上一个台阶。」

下面的内容会带你了解更多 Machine Learning Reply 的团队氛围、他们的开放大门政策如何运作，以及为什么「学」和「做」同样重要。

**Machine Learning Reply 的在招职位：**

- [Backend Software Engineer Azure (m/f/d)](https://machinelearningreply.recruitee.com/o/backend-software-engineer-azure-mfd)
- [DevOps Engineer (m/f/d)](https://machinelearningreply.recruitee.com/o/devops-engineer-mfd-munich-berlin-hamburg-stuttgart-germanyremote)
- [DevOps Engineer Azure (m/f/d)](https://machinelearningreply.recruitee.com/o/devops-engineer-azure-mfd)
- [Cloud Engineer (m/f/d)](https://machinelearningreply.recruitee.com/o/cloud-engineer-mfd)
- [Cloud Engineer Azure (m/f/d)](https://machinelearningreply.recruitee.com/o/cloud-engineer-azure-mfd-munchen)
- [Data Engineer (m/f/d)](https://machinelearningreply.recruitee.com/o/data-engineer-mfd)
- [Machine Learning Engineer (m/f/d)](https://machinelearningreply.recruitee.com/o/machine-learning-engineer-mfd)

**管理者的开放大门方案：** 「我确实欣赏开放沟通、开放反馈和开放大门政策，」Mosharafa 这样描述自己的领导风格。「我和直接向我汇报的 20 个人保持频繁的一对一。我不喜欢微观管理。但如果你需要我，我的门是开着的。最近有个项目里出了问题，需要我非常深入地钻进方案细节里。需要的话我很乐意做，但我更喜欢让人们自己发光。这才是目标。」

**你必须能对客户讲的一件事：** 「客户带着需求来，你满足了他们的要求，他们又会带着更多需求来，」与 Mosharafa 共事的 Alexander Götz 说。「你得找到平衡：这些客户请求在现有资源下可行吗？在给定的时间范围内有可能实现吗？我们也有客户每天都在改需求——甚至比每天还频繁。这时候你绝对需要有对客户说『这不可行』的能力。」

**共享有价值的智力成果：** 「团队在不同项目上工作，所以有些人和客户一起干活，另一些人做独立项目，」Mosharafa 解释。「为了把团队和他们的想法聚在一起，我们每两周开一次团队通话，大家聊各自不同的工具栈时真的很精彩。有人会说『我一直在用 Prometheus-Grafana 栈做可观测性和监控』，另一个人就说『我也在用，但我把它带向了另一个方向。』」他们也在互相教学。「如果某人的项目里客户要求实现可观测性，团队里就会有人说『我可以帮你。我们一起喝杯咖啡聊聊』，」Götz 说。Mosharafa 补充：「然后他们就一起走上这段旅程。」

**他们在面试里会告诉每个人的事：** 「面试里我们通常会说，一个人需要在两周内接近某个主题的专家水平，」Götz 说。「对我们来说非常重要的是，这个人能拿到必要的知识，或者至少知道去哪里找解决方案。」如果有客户要一位同时能搭建数据管道检测栈的 DevOps 工程师，那么擅长 CI/CD 系统的人可能会接下这个任务，但他必须快速补上可观测性的基础。「他们得学会怎么用这些工具。不能就坐在那儿说『哦，我完全不知道怎么做』。他们需要对挑战保持开放。」

> ## 成品 vs. 准备好学习
>
> 在 Machine Learning Reply，你不必在第一天就成为所有事情的专家。「如果这个人缺一些沟通技巧或某些技术方面的东西，没关系，」Mosharafa 解释。「把人带到应有的水平是我们的职责之一。」下面是这支团队如何互相托举。
>
> **技术支持：** Mosharafa 面试一位开放岗位的工程师时，候选人技术能力很强，但缺少云原生方案的经验。这位工程师立刻提出可以去上 AWS 或 Azure 的认证课程来为工作做准备。让 Mosharafa 印象深刻的不只是这种主动思考。「我们说可以出钱支持他，」他说。「你不需要是成品，但你必须准备好学更多东西。」
>
> **团队支持：** 作为项目经理，「我们帮助人们走出舒适区，因为只有在那时人才会学习，」Götz 评论道。「当我看到某人缺某些知识，我会找一个机会让他尝试新东西。」最近有位初级成员不愿接一个项目，因为他担心自己不仅要精通技术，还得熟悉客户的业务。「我跟他说『别担心，我们在你身后』，」Götz 说。他帮这位同事把控会议，事后一起复盘下一步该怎么做，直到对方能独立主导。「差不多一年后，他好到客户只想跟他合作！」Götz 总结道。「这整个就是一个学习阶段。」

*关于 Machine Learning Reply：作为拥有超过 12,000 名员工、业务遍布全球的 Reply 网络的一部分，Machine Learning Reply 提供定制的端到端数据科学解决方案，覆盖整个项目生命周期——从最初的战略咨询、数据架构与基础设施议题，到用机器学习算法处理数据并做质量保证。Machine Learning Reply 在德国 HDAX 公司的所有关键行业中拥有深厚的数据科学专长。Machine Learning Reply 帮助客户成功引入新的数据驱动业务模式，并优化既有流程与产品——重点在分布式开源与云技术。通过 Machine Learning Incubator，公司还提供一个培养下一代决策者、数据科学家和工程师的项目。*

> 💡 **译注**：为什么这篇访谈值得放进一个可观测性博客？因为「ELK-Grafana-Prometheus 栈」在这里被当作**招聘筛选项**而非技术细节出现——它说明 Grafana 已经越过了「可选工具」的阶段，成为咨询公司交付方案里的默认组件。对读者的实际含义是：可观测性知识正在从「专家技能」变成「通用工程素养」，面试中被问到的往往是「你如何用它定位问题」，而不是「你会不会点这个按钮」。

> 你是正在寻找可观测性专家和 Grafana 爱好者的招聘经理吗？我们很乐意在 HIRE Learning 系列里介绍你的团队、公司和开放的可观测性岗位。请通过 [HIRElearning@grafana.com](mailto:HIRElearning@grafana.com) 联系我们了解更多。

---

## 总结

- **筛人标准是组合而非单项**：技术能力是入场券，能用客户听得懂的方式讲清方案价值才是分水岭；这与可观测性岗位的日常高度一致——排查问题最终要落到「向业务解释影响」。
- **「两周接近专家」是一条可执行的预期管理**：它把招聘门槛从「已经会」转成「能快速学会并知道去哪找答案」，对候选人的实际要求是学习路径清晰，而不是知识面全覆盖。
- **敢说「不可行」是被明确鼓励的能力**：需求每天都在变的客户环境里，资源与时间约束下的拒绝比勉强承诺更能保护交付质量。
- **知识流通靠机制而非口号**：每两周一次的团队通话让不同项目的工具栈互相暴露，跨项目求助（「一起喝杯咖啡」）成了默认动作，这比任何文档库都更快。
- **支持的具体形态是出钱和陪跑**：认证费用公司承担、项目经理陪会议直到成员能独立主导——两条都指向同一个判断：招「准备好学习的人」，然后为学习付账。
