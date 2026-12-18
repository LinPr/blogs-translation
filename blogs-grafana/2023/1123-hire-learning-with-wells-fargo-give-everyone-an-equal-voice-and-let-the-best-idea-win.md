# HIRE Learning 访谈 Wells Fargo：「让每个人都有平等的声音，让最好的想法胜出」

> 原文标题：HIRE Learning with Wells Fargo: ‘Give everyone an equal voice and let the best idea win’
> 原文链接：https://grafana.com/blog/hire-learning-with-wells-fargo-give-everyone-an-equal-voice-and-let-the-best-idea-win/
> 发布日期：2023-02-18

---

## 核心要点

- Wells Fargo 的 observability 团队由 4 个小组组成，分布在**美国和印度**两地，负责人 Nikhilesh Tekwani 坚持每月与每位成员做一次 one-on-one。
- 他的管理公式是「赋能 + 问责」：鼓励试错、允许失败，但在金融机构背景下，轻视风险控制与安全是**一票否决**的红线。
- 招聘时不考知识点而是破冰：问「CPU 全称是什么」，收到的搞笑答案包括 *cloud platform universe*、*Cassandra, Python, Unix*。
- 团队采用 50% 到办公室、50% 远程的混合模式，依赖 Microsoft Teams 维持跨洲协作。
- 看重的候选人特质：通才式的可观测性广度 + 某个细分领域（metrics、Prometheus、OpenTelemetry、synthetic monitoring、日志、trace 等）的专家深度。

## 导读

这是 Grafana「HIRE Learning」系列的一期访谈，主角是 Wells Fargo 的 Senior Software Engineering Manager Nikhilesh Tekwani——他正带队从传统监控体系迁移到以 Grafana Cloud 和 Grafana Enterprise 为基础的可观测性架构。访谈的重点不是技术选型，而是招聘与管理：他如何给分布在美国和印度的四个团队做一对一、如何用「CPU 全称是什么」破冰、如何平衡授权与问责。对正在组建可观测性团队、或者想了解大行内部工程文化的读者，这篇提供了一手细节。

---

*HIRE Learning 系列深入招聘经理的头脑——这些经理正在寻找聪明的工程师、热情的 Grafana 用户和可观测性爱好者加入他们的团队。你会看到他们会问什么问题、会警惕哪些红旗信号，以及什么能帮助团队成功。*

Nikhilesh Tekwani 心里早有安排。这位 Wells Fargo 的 Senior Software Engineering Manager 提前一年就规划好了 2023 年的假期——寒假、春假，还有一次去加拿大阿尔伯塔省度假小镇 Banff 的梦幻夏季旅行。

他也鼓励自己分布在全球的工程与开发团队这么做。「我在一对一沟通里、团队会议上，以及每月的和每季度的记录里，都会主动提 PTO（带薪休假），」Tekwani 说。「我的理念是，如果你管理好了工作与生活的平衡，你就能在个人和专业两个层面都获得成长。」

虽然他也承认有时候工作量会「打破这种平衡」，但 Tekwani 说，「这不应该变成常态，因为那不符合我们打造高绩效团队的长期战略。」

这正是 Tekwani 过去一年在 Wells Fargo 一手搭建和培养的团队。他主导了从遗留监控系统向更现代的可观测性战略的迁移，新体系建立在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 和 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 之上。这家有 170 年历史的银行里，从平台与应用程序开发团队到产品组织都是他们的服务对象，「我们端到端全覆盖，」Tekwani 在最近的 ObservabilityCON 演讲[《Wells Fargo 的可观测性转型，由 Grafana Enterprise 和 Grafana Cloud 驱动》](https://grafana.com/go/observabilitycon/2022/wells-fargo-observability-transformation-powered-by-grafana-enterprise-and-grafana-cloud/?pg=hire-learning-with-wells-fargo-give-everyone-an-equal-voice-and-let-the-best-idea-win&plcmt=in-text)中解释道。「我们提供数据，帮助所有这些团队完成他们的工作并取得成功。」

作为管理者，Tekwani 努力为自己的整个可观测性组织做同样的事——这个组织由 4 个团队组成，分布在美国和印度。他把每月一次的一对一会议列为优先事项，因为「这让我能和每一位团队成员保持联系，」他说。「这不仅仅是了解团队的优先事项，也是了解个人层面的优先事项。他们遇到了什么挑战？面临什么阻碍？作为领导者，我怎样才能帮助推动这些问题的解决，让他们能施展拳脚？」

Tekwani 采用「对所有人最优」的管理方式，把时间分配在三件事上：推动团队朝目标前进、推进可观测性战略的演进，或者钻研复杂问题。（「动手做工程永远是第一位的，对吧？」他说。）但无论如何，他抓住一切机会去倾听。「我想确保自己理解对方在分享什么，因为我们的持续发展依赖团队的专业能力，」他说。「我的做法是让每个人在桌面上都有平等的声音，不带偏见地让最好的想法胜出。」

想加入他的团队，或者想把他的最佳实践融入自己的招聘策略？下面由 Tekwani 用自己的话，进一步谈谈 Wells Fargo 可观测性团队的开放职位、他的管理风格、他出人意料的面试破冰问题，以及他在候选人身上寻找的红旗信号。

### Wells Fargo 的开放职位

[Principal Engineer R-202537](https://wd1.myworkdaysite.com/en-US/recruiting/wf/WellsFargoJobs/details/Principal-Engineer_R-202537-1?q=R-202537)

[Lead Software Engineer R-223467](https://wd1.myworkdaysite.com/en-US/recruiting/wf/WellsFargoJobs/details/Lead-Software-Engineer_R-223467?q=R-223467)

[Lead Software Engineer R-223472](https://wd1.myworkdaysite.com/en-US/recruiting/wf/WellsFargoJobs/details/Lead-Software-Engineer_R-223472?q=R-223472)

[Lead Software Engineer R-223473](https://wd1.myworkdaysite.com/en-US/recruiting/wf/WellsFargoJobs/details/Lead-Software-Engineer_R-223473?q=R-223473)

**怎样在 Wells Fargo 做得好。** Tekwani 看重新员工的首要品质是什么？「在工作中和言语上——无论口头还是书面——都保持尊重和周到的人，会在 Wells Fargo 真正茁壮成长，」他说。「在个人层面，我们的标准是寻找既能动手贡献、又愿意在需要时与团队成员协作的团队型选手。他们是强的问题解决者，不怕坦率表达想法或提问。总的来说，即使存在分歧，他们也能与人融洽相处。」在可观测性工程领域内，「可观测性上博而不精是好事，但在某个细分领域成为专家更好，比如 metrics、Prometheus、OpenTelemetry、synthetic monitoring、事件/告警管理、日志、trace 等，」Tekwani 说。他还看重这样的团队成员：「能持续打磨自己的知识——既懂底层细节，也有三万英尺的全局视野——并且在同侪中被认为是可信赖的领域专家或 SME。」

**冷开场。** 面对现实吧：「作为工程师，我们能做很多事，但面试并不总是我们的强项，」Tekwani 说。为了给候选人热身，「我会问一些非常基础的问题来破冰，比如 CPU 这个缩写代表什么？有些回答错得离谱或者特别好笑——或者两者兼具，」Tekwani 说，他最喜欢的答案包括 *cloud platform universe*、*computer processing unit* 和 *Cassandra, Python, Unix*。（顺便说一句，正确答案是 *central processing unit*。）「目的不是考他们知道什么，」他说。「我尽最大努力让他们笑出来。我觉得当我们能放松下来，我们得到的是他们更真实的性格，而不是把面试变成一场问答考试。」

**协作与沟通。** 「我们的团队分散在不同的洲、不同的国家、不同的州、不同的城市，」Tekwani 说。「我们采用混合办公——50% 到办公室、50% 远程——所以强沟通是我的团队真正专注的事情之一。」借助 Wells Fargo 今年早些时候采用的 Microsoft Teams，Tekwani 的可观测性组织在工程工作上效率更高了，但「我认为我们还能继续做得更好，保持连接，无论你在办公室、在家还是在不同城市，」Tekwani 说。「协作不应该困难。我们有合适的工具，我希望团队真正推进现有技术的使用，以取得成功。」

**制衡。** 「我的关注点不只是管理团队，更大的关注点是管理团队的*效能*，」Tekwani 说。「在赋能与问责之间保持平衡非常重要。我想让团队成员茁壮成长、承担风险、失败、学习、成长——但在做法上也要负责任。因为归根结底，我们是一家金融机构，我们要有效地管理风险。轻视风险控制与安全的人，对我们是巨大的红旗。而那些能证明自己在持续努力不只是提升自己、还把专业知识分享给同侪、从而改善所在群体的人，总是很突出。」

> 💡 **译注**：这段话解释了为什么银行类雇主的「可观测性岗位」和互联网公司气质不同。同样一个 SRE 职位，在金融机构里「能不能快速试错」要受合规与风险边界约束，所以 Tekwani 把「赋能 + 问责」并列——赋能给的是技术判断空间，问责对应的是变更可审计、风险可控。面试时被问到变更流程、审批、回滚，不要当成官僚主义，那是岗位的核心约束。

*Wells Fargo & Company 是一家领先的金融服务公司，资产约 1.9 万亿美元，服务约三分之一的美国住户和超过 10% 的美国小企业，也是美国领先的中型市场银行服务商。更多信息请访问 [Wells Fargo 网站](https://www.wellsfargo.com/)。*

> 你是在寻找可观测性专家和 Grafana 爱好者的招聘经理吗？我们很乐意在 HIRE Learning 系列中介绍你的团队、公司和开放的可观测性职位。请通过 [HIRElearning@grafana.com](mailto:HIRElearning@grafana.com) 联系我们了解更多。

---

## 总结

- **管理动作要落到日历上**：Tekwani 把 PTO 和一对一写进月度、季度的固定节奏，而不是靠「有空再聊」，这是分布式团队保持连接的最低成本手段。
- **赋能与问责必须同时说清**：只讲授权在金融行业行不通，只讲问责则留不住工程师；两者边界清楚，团队才敢做技术判断。
- **面试破冰服务于信息质量**：问 CPU 全称不是为了考察知识，而是降低候选人紧张度，让面试官看到更真实的人格与沟通方式。
- **专才比通才更容易脱颖而出**：可观测性广度是入场券，metrics、Prometheus、OpenTelemetry、synthetic monitoring、日志、trace 中任一方向的深度才是差异化。
- **分享知识是晋升信号**：Tekwani 明确把「把专业知识分享给同侪、改善所在群体」列为 standout 特质，这与很多团队只看个人产出的评价体系不同。
