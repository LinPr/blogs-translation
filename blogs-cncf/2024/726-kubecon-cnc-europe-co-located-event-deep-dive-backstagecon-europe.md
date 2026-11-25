# KubeCon + CNC Europe 同场活动深度解读：BackstageCon Europe

> 原文标题：KubeCon + CNC Europe co-located event deep dive: BackstageCon Europe
> 原文链接：https://www.cncf.io/blog/2024/02/23/kubecon-cnc-europe-co-located-event-deep-dive-backstagecon-europe/
> 发布日期：2024-02-23

---

## 核心要点

- BackstageCon Europe 于 2024 年 3 月 19 日在巴黎举行，这是该同场活动的第三届，也是它首次进入欧洲。
- 议程覆盖从「Backstage 101」「Developer Productivity 101」到进阶 deep dive 的完整梯度，并按成熟度分成「爬、走、跑」三档分享。
- 本届首次有大量最终用户到场，行业分布从受监管的医疗、金融扩展到人工智能甚至航天。
- Backstage 项目在 2024 年 3 月 16 日满四岁，活动周正好可以一起过这个节点。
- 技术 deep dive 的重点是项目安全与授权（authorization）机制，而不仅是插件怎么写。

## 导读

平台工程（platform engineering）是当下最热的领域之一，而 BackstageCon 是这条线上最聚焦的会议。这篇由联席主席撰写的活动说明回答了几个很实际的问题：如果你是第一次接触 Backstage，会不会听不懂；如果你已经在跑内部开发者平台，能不能拿到超出入门内容的东西；以及为什么这一届值得从欧洲各地飞过去。文中的信息不复杂，但「按成熟度分档」的议程设计值得注意——它说明这个社区已经不只是在讨论「要不要建门户」，而是在讨论「建到第三年该修哪里」。

---

活动将于 2024 年 3 月 19 日在巴黎举行。

*联席主席：Helen Greul、Balaji Sivasumbramanian、Waldir Montoya*

[BackstageCon](https://colocatedeventseu2024.sched.com/overview/type/BackstageCon) 是展示平台工程的活动，而平台工程正是当下最炙手可热的领域。我们同时也会关注同样重要的开发者生产力（developer productivity）话题。你会听到来自 Backstage 社区的各类演讲者，包括早期采用者、活跃贡献者和项目合作伙伴。这是我们的第三届同场活动，也是 BackstageCon 第一次来到欧洲。

## 哪些人参加 BackstageCon 收获最大？

我们努力把内容拼成一个健康的混合体：既有面向「Backstage 101」和/或「Developer Productivity 101」的入门内容，也有更进阶的 deep dive。

## 今年有什么新的、不同的？

我们从未在欧洲办过这个活动，所以特别兴奋的是：这一届来参会的最终用户比以往任何时候都多，而它已经是一项办得很成熟的同场传统活动了。今年有更多行业加入我们，既有来自受监管行业（医疗、金融）的，也有人工智能甚至航天领域的。可以期待一个行业构成非常多元的演讲阵容。恰好 Backstage 在 3 月 16 日满四岁，能在那一周和大家一起庆祝这个里程碑真是太好了。

> 💡 **译注**：为什么主席要把「最终用户变多」单独拎出来讲？因为 Backstage 这类内部开发者平台的价值只有在规模化之后才显现——插件生态、软件目录（Software Catalog）、模板（Software Templates）在演示环境里都很好看，真正难的是第三年怎么治理几百个实体、怎么让授权模型跟得上组织变动。最终用户比例上升，意味着议程重心会从「怎么搭起来」转向「搭起来之后怎么不塌」，这对已经上车的团队才是真正的信息量。

## 这一天会是什么样？

我们会从最基础的部分开始：怎么把它跑起来，当然还有 Backstage 101 和开发者生产力 101。一整天里，有经验丰富的平台工程采用者会分享大量经验教训，因为让人看到「下一个拐角处是什么」总是很有帮助。我们会邀请处于不同成熟阶段的演讲者，让参会者体验「先爬、再走、然后跑」的过程。我们也会有技术 deep dive，深入探讨如何保证项目安全、如何确保授权（authorization），以及一些更硬核的内容。当然也少不了 lightning talk——虽然只有五分钟，但我们认为内容会相当扎实。

## 我需要提前做点功课吗？

我不认为我们预设了参会者一定已经熟悉开发者体验（developer experience）这个概念，但把开发者体验与平台工程相关的词汇先过一遍，可能会有帮助。

*本文由联席主席 Helen Greul 撰写，她正期待着体验巴黎的科技氛围。*

CTA：现在报名 KubeCon + CloudNativeCon Paris 2024 还不算晚。详细信息见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)！

## 总结

- **首次进入欧洲是量变到质变的信号**：一个同场活动能跨大洲办第三届，说明 Backstage 的实践者基数已经足够支撑本地议程，不再需要靠项目维护者单方面输出。
- **议程按成熟度分档，而非按主题分档**：爬/走/跑三档加上 101 与 deep dive 并存，意味着既能带新人入场，也能让跑了三年的团队拿到治理层面的内容。
- **行业构成是重要指标**：医疗、金融这类受监管行业出现，说明 Backstage 已经能通过合规与权限审计的考验，而不只是互联网公司的玩具。
- **安全与授权是 deep dive 的重点**：这恰好是内部开发者平台最容易欠债的地方——目录与插件一多，谁能改什么就成了核心问题。
- **入门不需要前置知识**：主席明确说不假设参会者懂 developer experience，只需临时补一下词汇；真正的门槛在落地阶段，不在听讲阶段。
