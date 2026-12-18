# 实战技巧：用 Grafana 与 VictorOps 缩短 MTTR、提升可用性

> 原文标题：Pro Tips: How to Decrease MTTR and Increase Uptime with Grafana and VictorOps
> 原文链接：https://grafana.com/blog/pro-tips-how-to-decrease-mttr-and-increase-uptime-with-grafana-and-victorops/
> 发布日期：2019-07-03

---

## 核心要点

- MTTR 的瓶颈通常不在「发现异常」，而在「告警没送到对的人」「送到时没有上下文」——后者才是 3 a.m. 被叫醒时最耗时的部分。
- VictorOps（2018 年被 Splunk 收购）承担的是告警路由：把告警按 on-call 班表和专家分工定向投递，而不是让它们「死在某人的收件箱里」。
- 一个可量化的效果参考：信用合作社服务商 PSCU 把 MTTR 从 4 小时压到 2 分钟，同时把责任归属（accountability）显性化。
- 部署与告警是强相关的：每天多次发布意味着「测试在生产里发生」，必须能回看某次 deploy 是否触发了这批告警。
- 最能压缩「动员时间」的动作是给告警挂上下文：Grafana 图表、runbook、注解、Jira ticket，让值班人不需要从零重建现场。
- 最后一步是事故复盘：无指责地走一遍事故生命周期，把改进写回图表和 runbook，否则下一次还是同样的 MTTR。

## 导读

这篇来自 GrafanaCon 2019 的一场分享，回答的是一个非常实际的问题：同样一套监控，为什么有的团队几分钟定位、有的团队几小时？VictorOps 的产品市场经理 Melanie Postma 给出的答案是四个动作，而且顺序本身就是方法论：先把告警路由做对，再读懂 deploy 的影响，然后给告警补上下文，最后用复盘把改进固化。读完你能拿到一份可执行的 MTTR 拆解清单，知道每个环节该配哪个工具、该往告警里塞什么信息，以及为什么「事后复盘」是唯一能让 MTTR 持续下降的环节。

## 正文

> 原文作者：Melanie Postma（VictorOps 产品市场经理），本文由 Grafana Labs 整理

我们可以从数据的汪洋里淘出信息，可以按预设参数触发告警，可以一天交付多次提交。

但当组织开始依赖这些层层叠加、彼此交织的复杂监控系统时，「我们同时也必须开始实践可观测性，来丰富我们解决问题时采取的动作，并推动持续改进，」VictorOps 的产品市场经理 [Melanie Postma](https://twitter.com/melanie_postma_?lang=en) 说。

VictorOps 就是能帮你做到这一点的一个工具。它去年被 [Splunk](https://www.splunk.com/en_us/newsroom/press-releases/2018/splunk-agrees-to-acquire-victorops.html) 收购，是一套自动化告警系统，负责把正确的告警送到正确的人手里，从而缓解告警疲劳。

在 [GrafanaCon 2019](https://www.grafanacon.org/) 上，Postma [列出了](https://www.youtube.com/watch?v=JOu4bec0big&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=7)用 VictorOps 和 Grafana 缩短 MTTR、提升可用性的四个步骤。

### 用上足够强的监控方案

Postma 说，有一份好的基线信息、知道组织的基础设施在「全绿」时是什么样子，这当然很好。「但我们是人，我们不可能捕获所有东西，」她说。「要预测基础设施上的每一次负面影响是不可能的……尤其是在[团队]一天提交多次的情况下。」

当问题真的发生时，「告警只有在正确的时间到达正确的人手里才有用，」Postma 说。「它们不能就这么死在一个邮件收件箱里。」

这就是 VictorOps 的用武之地：它可以把告警直接投给[正在 on-call](https://grafana.com/blog/2019/05/29/grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls/?pg=pro-tips-how-to-decrease-mttr-and-increase-uptime-with-grafana-and-victorops&plcmt=in-text) 的那个人，或者能介入处理这次事故的专家。「我们在很多客户身上看到过实际效果，」她指出。「最近的一个是[信用合作社服务商] PSCU。他们真的把 [MTTR 从四小时降到了两分钟](https://victorops.com/case-studies/pscu-safeguards-reliability-and-security)，并且获得了大量的责任归属清晰度。」

### 理解发布的冲击

「一次发布（deploy）本质上是要理解那次事故里到底在发生什么，」Postma 说。换句话说，「不要设完就不管了」。

随着组织比以往跑得更快，「在生产环境里做测试现在是常态，」她说。结果是，「可能正是我们在让这些告警响起来」。

「我们真的必须去观察[发布]对基础设施造成了什么影响，然后把这些告警在正确的时间送到正确的人手里，才能缩短 MTTR，」Postma 说。

用 VictorOps，工程师能看到自己和同事做过的哪些发布可能触发了某条告警。「你就多了一点上下文和数据，能真正快速挖到根因，」Postma 说。

### 提供更多上下文

当告警不可避免地发生时，目标是给第一响应者尽可能多的内容与上下文，让他们能快速行动。

「大幅缩短从动员到解决的时间，一个重要办法就是提供尽可能多的上下文，」Postma 说。

「VictorOps 会从 Grafana 摄取告警，但它也允许你把 [Grafana 图表](https://grafana.com/grafana?pg=pro-tips-how-to-decrease-mttr-and-increase-uptime-with-grafana-and-victorops&plcmt=in-text)附加到具体告警上，」Postma 说。「这样凌晨 3 点你扫一眼指标就能开始干活。」

此外，把 runbook、注解（annotation）、Jira ticket 这类参考信息一并挂到告警上，能让值班的人具备成功排障的起点。

「不管你收到的是一条你记得三个月前处理过、但想不清当时具体做了什么操作的告警，还是你刚到新公司、[第一次值班](https://grafana.com/blog/2019/07/01/how-amgen-manages-on-calls-and-burnout-with-grafana/?pg=pro-tips-how-to-decrease-mttr-and-increase-uptime-with-grafana-and-victorops&plcmt=in-text)，手上有 runbook、注解和 Grafana 图表，都能大幅缩短动员时间，让你们更快地协作走到解决方案。」

### 用数据驱动改进

可观测性不只是向系统提问，它还包括复盘流程、采取行动，去改进团队今后灭火的方式。

「我们真正能改进流程的唯一办法，是理解这次事故生命周期里每一步都发生了什么，然后做数据驱动的改进——要么降低这次事故再次发生的概率，要么从中学习，」Postma 说。

事故后复盘（post-incident review）让团队可以无指责地把事故生命周期里的每一步走一遍，并规划持续改进的方式。「任何一点微调都会让下一个用户在事故中走得更快，」Postma 说。「也许有一张更有效的图，也许你可以给团队更新一份 runbook。」

又或者，「你甚至能找到一个让这次事故再也不发生的办法，」Postma 提议。「谁知道呢？」

下图示意这四个步骤构成的闭环——告警路由、部署上下文、告警上下文、复盘，最终都反馈回图表与 runbook：

![MTTR 的四个抓手串成一条链：Grafana 负责看见、VictorOps 负责把人连上、上下文决定动员速度、复盘决定下一次是否更快。](/images/posts/grafana/216-pro-tips-how-to-decrease-mttr-and-increase-uptime-with-grafana-and-victorops/01-flow.svg)

**想了解更多 [GrafanaCon 2019](https://www.grafanacon.org/) 的内容，请在 [YouTube](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=1) 上查看全部演讲。**

> 💡 **译注**：MTTR（Mean Time To Resolution/Recovery）常被当成一个「监控好不好」的指标，但它其实横跨三个不同的阶段：检测（detect）、动员（mobilize）、解决（resolve）。这篇的价值在于它点明了瓶颈位置——大多数团队在检测上已经做得不错，真正吃掉时间的是「告警找到了谁」和「那个人拿到告警时知道多少」。所以 Postma 的四步里，第一步和第三步都在解决「信息与人的匹配」，而不是加更多指标。另外注意她把 deploy 事件当成告警上下文的一部分：当发布频率高到「测试在生产里进行」时，一条告警如果不告诉你最近谁动过这套服务，值班人就得从零开始重建时间线，这一段往往就是几十分钟。

## 总结

- 缩短 MTTR 的杠杆在「人」和「上下文」，而不是再多加几条告警规则；告警死在收件箱里等于没告警。
- 告警路由要按 on-call 班表与专家分工走，PSCU 的 4 小时 → 2 分钟是这条路径效果的极端样本。
- 高频发布环境下必须把 deploy 事件和告警关联起来，否则值班人无法快速排除「是不是刚发的东西」。
- 把 Grafana 图表、runbook、注解、工单直接附加到告警上，是 3 a.m. 场景下性价比最高的投入。
- 无指责复盘是把一次性改进变成持续下降曲线的唯一机制；不复盘，MTTR 会在下一次事故里回到原点。
