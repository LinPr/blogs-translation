# KubeCon + CloudNativeCon Europe 同期活动深度解读：ThanosCon Europe

> 原文标题：KubeCon + CloudNativeCon Europe co-located event deep dive: ThanosCon Europe
> 原文链接：https://www.cncf.io/blog/2024/03/13/kubecon-cloudnativecon-europe-co-located-event-deep-dive-thanoscon-europe/
> 发布日期：2024-03-13

---

## 核心要点

- ThanosCon Europe 是 Thanos 项目的**首届**同期活动，2024 年 3 月 19 日在巴黎举办，为期半天，与 KubeCon + CloudNativeCon Europe 2024 同期。
- 联席主席为 Bartlomiej Plotka 与 Sonia Singla，活动面向所有人开放，包括刚入行的早期职业者。
- 议程包括项目共同作者的入门演讲、Cloudflare 与 Reddit 等大型组织的落地案例、QueryAPI 与多租户等新特性的社区分享，以及对某个核心组件的运维深度拆解。
- 参会无需任何预习准备；目标听众是已维护大型 Thanos 部署的团队，以及正在为「可扩展监控」做选型的工程师。
- 官方明确的定位是：如果你用 Prometheus 并需要扩展监控规模，这场活动就与你相关——无论你打算自己运维还是评估纯 OSS 方案。

## 导读

这是一篇活动预告，不是技术文章，因此本文不配架构图。它的价值在于两点：一是说明首届 ThanosCon 想解决什么问题——Thanos 已经从「Prometheus 的长期存储外挂」长成一个需要专门讨论多租户、QueryAPI、组件稳定性的独立系统；二是给出了一个判断依据——什么规模的团队值得专程飞一趟巴黎。文中 Cloudflare 和 Reddit 的案例是这次议程里信息密度最高的部分，因为「超大规模指标」的坑几乎只能从这类部署里学。

---

*2024 年 3 月 19 日，巴黎*

*联席主席：Bartlomiej Plotka 和 Sonia Singla*

[ThanosCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/thanoscon/#about) 用一天的时间来了解社区在 Thanos 项目上投入的工作，以及正在发生的各种快速改进。你会听到大型组织如何使用 Thanos、如何从这个生态中获益，也能了解 Thanos 项目将走向何方、以及如何参与进来。这是首次举办的同期活动，欢迎并面向所有人开放，包括刚入行的朋友。任何想解决自己可扩展监控需求的人，都应该参加这场为期半天的活动。

> 💡 **译注**：Thanos 之所以值得单独办一场大会，是因为它踩中了 Prometheus 的单点天花板——Prometheus 本地 TSDB 默认只保留 15 天，且单个实例难以横向扩展；Thanos 通过 sidecar 把数据上传对象存储、再用 Querier 做全局视图，把「采集」和「长期存储／全局查询」拆成两件事。但一旦拆开，就多出对象存储成本、downsample 精度、跨集群查询延迟这些新的运维课题——这正是社区案例分享最有价值的地方。

## **哪些人参加 ThanosCon Europe 收获最大？**

ThanosCon Europe 的设计目标是吸引尽可能多样的参会者，包括社区成员与贡献者、对 Thanos 好奇的工程团队、已经在维护大型 Thanos 部署及相关产品的工程师，以及那些正在研究可扩展监控方案、并且在考虑真正开源（truly OSS）方案的人。此外，任何使用或贡献 Prometheus、并希望扩展监控规模的开发者都应该来，还有那些希望参与社区的早期职业者。

## **今年有什么新的、不一样的东西？**

一切都是新的，因为这是我们的第一年，我们很高兴它终于要发生了！

## **这一天会是什么样？**

我们会以项目共同作者的一场精彩入门演讲开场，他们会分享在构建 Thanos 之后积累的深刻洞察与经验。社区演讲将包含案例研究，介绍 Cloudflare 和 Reddit 这样规模的组织如何使用 Thanos，并分享他们管理好 Thanos 的诀窍。还会有项目进展更新，以及用一段时间来探索 Thanos 社区过去一年在做／在用的一些极具创新性的东西。此外还有关于 Thanos 新特性、以及涉及 QueryAPI 与多租户概念的社区演讲。我们甚至会对某个核心组件做一次深度拆解，讲清楚如何稳定地运行它们。

## **我需要先做功课吗？**

参会者不需要任何准备！来享受演讲、认识社区就好。

## **向别人学习！**

准备好享受乐趣，并了解别人如何用 Prometheus、Thanos 和 Kubernetes 这样的开源软件，把他们的指标方案扩展到令人惊叹的规模。

*本文由联席主席 Sonia Singla 撰写，她期待在巴黎见到 Thanos 社区，并听到来自各种不同组织的人谈论他们的想法以及对这个项目的喜爱。*

行动号召：现在注册 KubeCon + CloudNativeCon Paris 2024 还不算晚，全部细节在[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)。

---

## 总结

- **这是一场「首届」活动**：没有历史包袱，也没有「去年讲过的内容」，所以议程是围绕项目当前状态重新设计的——入门演讲 + 落地案例 + 新特性 + 核心组件运维，四块正好覆盖「想用」「在用」「想用得更深」三类人。
- **听案例比听特性更有价值**：Cloudflare、Reddit 这类规模的组织分享的不是「Thanos 好用」，而是「怎么管好它」——对象存储成本、查询放大、downsample 精度这些只有在超大规模下才暴露的问题。
- **QueryAPI 与多租户是这次的技术焦点**：这两个方向的共同前提是 Thanos 已经不只是单团队的监控后端，而是被当成多租户监控平台在用。
- **参会门槛为零**：官方明确说不需要预习，且欢迎早期职业者，说明这场活动被定位成社区拉新入口，而不是深度技术研讨会。
- **适用边界**：如果你的 Prometheus 还只是单集群、保留期靠本地磁盘撑，这场活动的多数内容暂时用不上；反之，一旦开始考虑跨集群全局查询或长期存储，它就在你的路径上。

一句话总结：ThanosCon Europe 2024 是 Thanos 从「Prometheus 外挂」走向「多租户可扩展监控平台」的一次公开交底。
