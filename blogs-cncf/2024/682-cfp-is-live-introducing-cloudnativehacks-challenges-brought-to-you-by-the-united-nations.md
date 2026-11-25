# CFP 已开放！CloudNativeHacks 黑客松：来自联合国的挑战题

> 原文标题：CFP is live! Introducing CloudNativeHacks, challenges brought to you by the United Nations
> 原文链接：https://www.cncf.io/blog/2024/01/24/cfp-is-live-introducing-cloudnativehacks-challenges-brought-to-you-by-the-united-nations/
> 发布日期：2024-01-24

---

## 核心要点

- CloudNativeHacks 是 KubeCon + CloudNativeCon Europe 史上**首届黑客松**，巴黎站主题是「为更可持续的未来而 hack」。
- CNCF 与联合国合作，挑战题围绕[联合国 17 项可持续发展目标（SDG）](https://sdgs.un.org/goals)设计。
- 报名截止：**2024 年 2 月 19 日 07:45 CET**（即 2 月 18 日 23:45 PST）。
- 奖金：**一等奖 10000 美元、二等奖 7500 美元、三等奖 2500 美元**，获奖者在巴黎 KubeCon 主题演讲舞台公布。
- 已公布三道示例题：数据中心余热回收（SDG 11/2/7）、建筑空间再利用为边缘数据中心（SDG 11/17）、循环供应链（SDG 12）。

## 导读

这是一篇活动公告，信息密度不高但截止日期很硬：CloudNativeHacks 是 KubeCon Europe 2024 首届黑客松，与联合国合作，把 17 项可持续发展目标变成可编程的题目。文章给出了报名时间、奖金档位和三道示例挑战的完整描述，并鼓励参赛者自提选题。对云原生从业者来说，这类赛题的特别之处在于「约束不在技术栈，而在数据」——开放数据许可、空间复用、全生命周期追踪，这些要求把可持续性从口号变成了工程指标。

---

在 [KubeCon + CloudNativeCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上，我们将举办史上首届黑客松——[CloudNativeHacks](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cloudnativehacks/)。巴黎站聚焦于「为更可持续的未来而 hack」。CNCF 正在与联合国合作，联合国为本次黑客松提出了若干支持[联合国 17 项可持续发展目标](https://sdgs.un.org/goals)的挑战题。

报名通道[已开放](https://docs.google.com/forms/d/e/1FAIpQLSdsPJGr5ot1CuloirdXTEzuKVqU_oDCyIJrXHwZOXmVttqGgA/viewform)，我们迫不及待想看到 #TeamCloudNative 提交并开发出什么，来帮助解决面向更可持续世界的问题。报名将于 2 月 19 日 07:45 CET（2 月 18 日 23:45 PST）截止，所以别拖，尽快提交你的想法。获奖者将在巴黎 KubeCon + CloudNativeCon Europe 的主题演讲舞台上公布，同时会获得奖金，把想法推向下一阶段（一等奖 10000 美元、二等奖 7500 美元、三等奖 2500 美元）。

这个云原生社区已经改变了我们为互联网供电、交付软件、推动 AI 运动前进的方式，也在影响世界变得更具可持续性。携手并进，我们能为可持续的未来解决问题。

赞助机会即将公布！欲了解更多信息，请查看黑客松的 [FAQ](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cloudnativehacks/#faq)、[联合国建议的挑战题](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cloudnativehacks/#united-nations-suggested-challenges)以及[活动概览](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cloudnativehacks/#event-overview)。今天就[提交](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cloudnativehacks/#application-and-suggested-challenges)你的申请！

如果你还不熟悉联合国 17 项可持续发展目标，它们涵盖的范围从扩大安全管理的清洁水与卫生设施的可及性，到建设可持续的城市与社区，再到消除贫困。

虽然联合国提出了示例挑战，我们仍鼓励参赛者提交自己的、可能有助于支持这些目标的想法。

关于这些[挑战题](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cloudnativehacks/#united-nations-suggested-challenges)你可以读到更多，这里先列几个亮点：

**余热重定向 —— 开发类挑战**

（SDG 11）可持续城市与社区

（SDG 2）零饥饿

（SDG 7）经济适用的清洁能源

开发开源软件，监测数据中心产生的热量，并把这份热量导向能产生价值的应用。你的软件应当足够智能，能把热量导向有价值的应用。设想一下，用这份「废物」来促进可持续农业，或为边缘化社区供暖。有了你的软件，热量就从副产品变成了商品。

> 💡 **译注**：数据中心余热回收的工程难点不在「采集热量」，而在**温度品位太低**与**供需时空错配**。风冷机房的回水温度往往只有 25–35°C，热泵要提温才能并入区域供热管网，能效比（COP）直接决定项目是否经济；同时服务器负载随业务波动，而供暖需求有季节性，中间必须有储热或调度层。因此这道题真正的挑战是把「热量」当成一个有价格、可调度、需计量（计费）的资源来建模——这也是「商品化」三个字的含义。

**建筑空间再利用 —— 开发类挑战**

（SDG 11）可持续城市与社区

（SDG 17）促进目标实现的伙伴关系

在一个远程办公与边缘计算促使人们重新评估城市空间的世界里，我们需要洞察：哪些潜在空间可以被改造为用于边缘计算的数据中心——需要考量位置、面积、供电与网络连接等因素。开发一个开源工具来分析这些数据，并设想与设计出有效利用这些空间的方案。目标不仅是识别可再利用的潜在区域，还要为其改造生成创新想法。当我们重塑城市景观时，你的软件可以在这一转型中扮演关键角色。突破边界，想象可能性，并提出让这些空间重获生机的方案。

可以使用任何技术栈，但应用必须聚焦于空间的再利用。所使用的数据集必须是开放的——采用 Creative Commons、CDLA 或类似开放数据许可。

**挑战题 5：循环供应链**

（SDG 12）负责任的消费与生产

这道挑战题是你影响地球未来的机会：重新定义供应链，向真正的循环经济靠近。开发一个聚焦循环供应链的开源软件方案。这个工具应能管理关键组件的生命周期，从再利用、维修到回收。但不止于此——你的方案还应追踪运输里程与包装方案，聚焦于降低环境影响、推动可持续性。同时思考：你所开发的原则与机制如何适配到其他供应链。这远不只是一项编程任务——它是一个影响多个行业向循环经济范式转变的机会。

开发一个开源应用，管理数据中心供应链中的组件与生命周期，考量联合国 SDG 与数据中心行业的环境影响。

可以使用任何技术栈，但应用必须聚焦于空间的再利用。所使用的数据集必须是开放的——采用 Creative Commons、CDLA 或类似开放数据许可。

以上只是这些挑战题中的几个示例。感谢所有提交 CFP 的人，我们期待社区携手解决我们这个世界面临的全球性挑战。

---

## 总结

- **时间最紧**：报名 2024 年 2 月 19 日 07:45 CET 截止，获奖名单在巴黎 KubeCon 主题演讲舞台现场公布。
- **奖金是激励不是回报**：一等奖 10000 美元，对一支团队的工程投入而言并不构成商业回报；真正的价值在 KubeCon 舞台曝光与联合国 SDG 框架下的项目背书。
- **赛题的共同约束**：三题都要求开源交付、开放数据许可（Creative Commons / CDLA 之类），这意味着方案必须可复现、可被他人基于同一数据集验证，而不是演示型 demo。
- **数据中心是可持续议题的交汇点**：余热回收、空间再利用、循环供应链三条线看似无关，实际都指向同一件事——把数据中心的能耗、占地与硬件生命周期从「外部成本」变成可计量、可优化的运行指标。
- 一句话：这不是一场考算法速度的比赛，而是要求你用开源软件把「可持续」翻译成可测量的工程指标。
