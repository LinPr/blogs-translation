# KubeCon + CloudNativeCon 北美同场活动深度解读：EnvoyCon

> 原文标题：KubeCon + CloudNativeCon North America co-located event deep dive: EnvoyCon
> 原文链接：https://www.cncf.io/blog/2024/09/09/kubecon-cloudnativecon-north-america-co-located-event-deep-dive-envoycon/
> 发布日期：2024-09-09
> 原文作者：Matt Turner

---

## 核心要点

- EnvoyCon 2024 于 11 月 12 日在盐湖城举办，只排半天、单轨议程，没有并行分会场，不需要提前规划行程。
- 议程形态固定为三段：常规技术演讲 → 一场主题小组讨论 → 快节奏闪电演讲（lightning talks），中间仅一次咖啡休息。
- 今年的主题覆盖 Zero Trust、生产环境韧性、性能、扩展点（extension points），以及把 Envoy 当 VPN 集中器用的实践分享。
- 定位是「实践者驱动」：只收终端用户案例与 Envoy 开发者技术分享，明确不接受产品推销（product pitch）。
- 首届 EnvoyCon 是 2018 年西雅图 KubeCon 北美站，时间是 Envoy 于 2017 年 9 月捐给 CNCF 之后一年。

## 导读

这是一篇活动预告，回答的是「EnvoyCon 值不值得来、来了能听到什么、要不要提前做准备」三个问题。作者 Matt Turner 是本届主席，他给出的关键信息很具体：半天、单轨、无产品推销，主题集中在 Zero Trust、生产韧性和扩展点这些真正在跑 Envoy 的人关心的地方。对已经在用或打算基于 Envoy 自建数据面的人来说，这是一个能直接和 maintainer 对话、又能听到同行踩坑案例的场合。文中没有技术细节，但有明确的参会决策依据。

---

*主席：Matt Turner*
*2024 年 11 月 12 日*
*犹他州盐湖城*

[EnvoyCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/envoycon/) 是一个由实践者驱动的活动，侧重终端用户案例研究，以及来自 Envoy 开发者的技术演讲。我们没有产品推销，但会听到构建在 Envoy 之上的各种解决方案。所以，来加入我们这充满技术内容、知识分享、以及与项目维护者交流的一天吧！首届 EnvoyCon 于 2018 年在西雅图举办的 KubeCon 北美站举行，那是在 Envoy 于 2017 年 9 月捐赠给 CNCF 之后。

> 💡 **译注**：为什么 Envoy 的社区活动要单独开一场？因为 Envoy 的位置特殊——它不直接面向业务，而是被 Istio、Ambient Mesh、API Gateway、服务网格控制面等一堆项目当作数据面「底座」使用。这意味着真正的大量实践知识沉淀在「用 Envoy 搭东西的人」手里，而不是 Envoy 项目本身。EnvoyCon 强调「终端用户案例」和「不接受产品推销」，正是为了让这类经验能公开流动，而不是被厂商演讲挤掉。

**谁会从这个活动中收获最大？**

EnvoyCon 面向所有正在使用或正在构建 Envoy 的人。我们的议题覆盖多个方向与不同深度，因此 Envoy 生态中的每个人都能找到适合自己的内容。

**今年有什么新内容、有什么不同？**

今年我们涵盖了一系列新而有趣的议题，因为大家在持续突破「用 Envoy 能搭出什么」的边界。我们有关于 Zero Trust、生产环境韧性、性能、扩展点的演讲，甚至还有一个把 Envoy 当作 VPN 集中器使用的故事！

**这一天会是什么样子？**

时间很短，但内容要装下很多！今年我们只安排上午，所以除了短暂的咖啡休息，演讲会连续进行。会有传统的演讲环节，随后是一场非常有意思的小组讨论，最后以几段快节奏闪电演讲收尾。

**我需要提前做功课吗？**

不需要任何准备就能享受 EnvoyCon 并从中获得最大收益。我们是单轨活动，所以你甚至不用规划日程，来了沉浸进去就好！

*本文由 Matt Turner 撰写，他真心想听到所有构建在 Envoy 之上的东西。*

[别忘了注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/) KubeCon + CloudNativeCon 北美 2024。

---

## 总结

- **时间与地点是硬信息**：2024 年 11 月 12 日上午，盐湖城，KubeCon 北美站的同场活动。
- **形式决定体验**：单轨、半天、连续演讲，意味着不用在并行议题间取舍，但也没法「只听自己关心的那一段」。
- **内容偏向实战而非入门**：Zero Trust、生产韧性、性能、扩展点、VPN 集中器——这些题目预设听众已经在跑 Envoy。
- **无产品推销是筛选机制**：它把议程从「厂商演示」拉回「用户踩坑」，这也是判断一场社区活动质量的有效信号。
- **适合谁去**：正在用 Envoy 或在其上构建数据面的工程师；只想了解 Envoy 是什么的人，来这里性价比不高。
- 一句话概括：这是 Envoy 生态每年一次的「实践者碰头会」，重点不在发布新版本，而在交换「你把它用在哪、踩了什么坑」。
