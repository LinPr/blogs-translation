# 回顾 Kubernetes Community Days 伊斯兰堡 2024 的成功

> 原文标题：Reflecting on the success of Kubernetes Community Days Islamabad 2024
> 原文链接：https://www.cncf.io/blog/2024/05/28/reflecting-on-the-success-of-kubernetes-community-days-islamabad-2024/
> 发布日期：2024-05-28
> 原文作者：Saim Safdar（CNCF Ambassador）

---

## 核心要点

- KCD Islamabad 2024 于 5 月 3 日在 System Limited 的 Amazon 办公室举办，是巴基斯坦第二届年度 KCD，2023 年 2 月举办了首届。
- 社区起点是 2020 年 8 月创立的 Cloud Native Islamabad：此前已办 45 场线上研讨会，覆盖 CNCF 全景中的 23 个开源项目。
- KCD 全球项目从 2022 年到 2023 年增长 100%，2023 年一年就有 32 场 KCD，目标是把 KubeCon 的体验带到本地社区。
- 议程主线是平台工程（Paula Kennedy 主题演讲「Platform as a Product」）、Kubernetes 的四种扩展（Knative、Crossplane、Dapr、KEDA）与 eBPF 调试。
- 会后所有演讲已上传到 KCD Islamabad 的 YouTube 频道与播放列表，可公开回看。

## 导读

这是一篇社区活动复盘，作者是 Cloud Native Islamabad 的创办者。文章的叙事结构很典型：先讲社区怎么从 2020 年的线上研讨会攒到 45 场、覆盖 23 个 CNCF 项目，再讲 2023 年首届 KCD 落地，最后落到 2024 年第二届的完整议程与致谢名单。技术内容集中在两处值得一读：Paula Kennedy 关于「平台即产品」的主题演讲（讲平台团队如何向内部客户交付价值），以及 Viktor Farcic 用四个项目讲 Kubernetes 的扩展方式。如果你在运营本地技术社区，文中「先做线上内容积累受众、再办线下大会」的路径，以及把赞助商、演讲者、志愿者全部逐一点名的做法，都可以直接参考。

---

2020 年 8 月，我踏上了一段旅程：创办 [Cloud Native Islamabad](https://www.youtube.com/@CloudNativeIslamabad)，愿景是培育本地社区、促进知识分享，并弥合国际社区与本地社区之间的差距，以支持开源的可持续性。我认识到 CNCF 这样的基金会在推动开源创新中扮演的关键角色，于是下定决心要打造一个平台：既培养本地人才，也提供与全球基金会协作的机会。

这一路走来，我们在 Cloud Native Islamabad 举办了 45 场线上研讨会，深入探讨了 CNCF 全景中的 23 个重要开源项目。办一场会议的想法在我们脑中酝酿已久——一次聚焦知识分享、庆祝成功故事、并在伊斯兰堡社区内外建立连接的聚会。于是，KCD Islamabad 诞生了。

**KCD 落地巴基斯坦**

2023 年 2 月，我们把愿景又往前推了一步，在巴基斯坦发起了首届 KCD 活动。反响之热烈超出预期，也让我们更有决心把目标定得更高、把梦做得更大。如今，当我们迎来第二届年度活动时，我很高兴看到愿景成为现实。让我们把时钟拨回去，重温这段旅程的兴奋。

**KCD——本地社区的「KubeCon 体验」**

要大大感谢 [Audra Montenegro](https://www.linkedin.com/in/audramontenegro/)，她致力于培育技术社区，帮我们搞定了 KCD 这类开源创新活动落地所需的一切细节。在 Audra 与全球各地组织者的投入与努力下，KCD 项目从 2022 年到 2023 年增长了 100%，仅去年一年就有 32 场全球 KCD，目标是把 KubeCon 的体验带给本地社区。

**KCD 伊斯兰堡获得企业与本地社区的鼎力支持**

Kubernetes Community Days（KCD）伊斯兰堡最近在 [5 月 3 日于 System Limited 的 Amazon 办公室](https://www.linkedin.com/feed/update/urn:li:activity:7193552660963192832)结束了第二届年度活动，把对云原生技术充满热情的开发者、平台工程师与 IT 从业者聚到了一起。这场由社区驱动、得到 Cloud Native Computing Foundation（CNCF）支持的活动，成为分享洞见、探索云原生生态最新创新与趋势的平台。

感谢 [System Limited](https://www.systemsltd.com/)、[Cloud Dev](http://clouddev.tech/)、Huawei、[Open Ware Business](https://owb.com.pk/)、[Cloud Native Islamabad](https://community.cncf.io/islamabad/)、[Open Source Foundation Pakistan](https://osfp.org.pk/)、[Kube Career](https://kube.careers/)、[Kube Events](https://kube.events/) 与 [Cloud Native Podcast](https://www.youtube.com/@cloudnativefm) 等赞助方的慷慨支持，活动得以呈现多元的议程与讲者阵容。

**干货满满的 KCD 伊斯兰堡讲者阵容**

活动以 Bart Farrell 与 Cortney Nickerson 的热情欢迎与开场致辞拉开序幕，为一天充满启发的讨论与演讲定下基调。Paula Kennedy 的主题演讲「Platform as a Product: Are We Nearly There Yet」牢牢吸引了听众，并强调随着组织越来越多地采用云原生技术，「平台即产品」这一理念正变得越来越相关。通过聚焦为内部与外部客户交付价值，平台团队可以推动创新、加速数字化转型举措。然而，通往平台成熟的道路仍在继续，仍有障碍需要克服。Platform as a Product 强调了拥抱产品思维、并迭代打磨平台供给以满足用户不断变化的需求的重要性。从建立清晰的归属与治理结构，到培育协作与反馈的文化，众多因素共同促成了平台举措的成功。

与会者还欣赏了多场内容丰富的演讲，主题包括 Viktor Farcic 讲解的基于 Knative、Crossplane、Dapr 与 KEDA 在 Kubernetes 上实现 Serverless。**Daniel Niasoff** 就如何优化私有云基础设施以提升成本效率分享了宝贵洞见。在集群各节点上部署 eBPF 程序本身就是一项挑战，**Qasim Sarfaraz** 分享了用 eBPF 这项「超能力」调试 Kubernetes 与容器工作负载的技巧与窍门。**Robina Mirbahar** 的演讲强调了云原生技术之间紧密集成对于应对共享基础设施与应用管理需求的重要意义，并指出采用开源方案在灵活性、互操作性与成本效益上的优势。

**2024 年开源现状**

**Cortney Nickerson** 主持了一场关于 2024 年开源现状的圆桌讨论，嘉宾包括 **Paula Paul**、**Michale Cade** 与 **Nancy Chauhan** 等业界知名人士。整个格局已经发生了显著变化，既带来新机遇，也带来挑战。其中一个明显变化是围绕开源许可证的复杂性日益增加，尤其是在厂商引入商业支持模式的情况下。这一演进固然凸显了开源项目不断增强的商业可行性，但也引入了必须谨慎应对的复杂性。[你现在就可以收听这场演讲](https://www.youtube.com/watch?v=5P5k2ghlLW4)，所有演讲都可在 [KCD Islamabad YouTube 频道的播放列表](https://www.youtube.com/watch?v=8kR8acMfqRw&list=PLJX7DTVGo63xA2Is4ZgE0CeKCljM--Z7Y)中观看。

**特别感谢——我们出色的讲者**

这场活动是一个很好的机会，让我们向所有慷慨分享知识与洞见的讲者表达感谢。特别要感谢我们的本地讲者，包括 **Yousuf Jawad、Robina Mirbahar、Saleem Rafik、Tariq Rasheed、Ghazi Salahuddin、Shakeel Ahmed、Aftab Ahmed、Sannan Ahmed** 与 **Muhammad Mustafa**。我们也要向所有线上参与的讲者致以最深的谢意：**Viktor Farcic、Daniel Niasoff、Qasim Sarfraz、Hamza Rashid、Osama Tahir、Sergio Méndez、Mike Ashley Cedric、Nitish Kumar、Paula Kennedy、Paula Paul、Michael Cade** 与 **Nancy Chauhan**，感谢你们与参会者分享丰富的经验。

**向 KCD 伊斯兰堡的组织者致敬**

最后同样重要，要把热烈的掌声送给我们本地的组织者 **Danyal Ejaz、Taskeen Fatima、Hamza Shabbir、Hasnaat Iftikhar、Shaista Aman、Muhammad Farhan Ashraf、Usman Hamid、Babar Zahoor、Ali Abdullah** 与 **Abid Zahoor**——他们不知疲倦的付出与坚定不移的投入，在成就这场圆满成功中起了关键作用。从细致的筹备到顺畅的执行，你们确实做到了超预期，让 KCD 伊斯兰堡成为所有人难忘的经历。我们还要向线上参与其中的 CNCF 社区与组织者 **Salman Iqbal、Faisal Afzal、Bart Farrell** 与 **Cortney Nickerson** 致以最深的谢意，感谢他们一路分享宝贵的洞见、想法与专业经验。

**KCD 伊斯兰堡的明星：Bart 与 Cortney**

[Bart Farrell](https://www.linkedin.com/in/bart-farrell/) 与 [Cortney Nickerson](https://www.linkedin.com/in/cortney-nickerson-26836413a/) 对卓越的不懈追求，加上他们对推动 Kubernetes 与云原生社区的热忱，在塑造 KCD 伊斯兰堡的成功中起了关键作用。代表整个 **KCD 伊斯兰堡社区**，我们向 Bart Farrell 与 Cortney Nickerson 表达衷心感谢，感谢他们非凡的投入、领导力与贡献。你们的贡献将被珍惜与铭记多年。[Bart 给 KCD 伊斯兰堡的回顾打了 10/10](https://www.linkedin.com/feed/update/urn:li:activity:7192208208189411330)。

**以协作智慧，社区、协作与成长将继续**

KCD 伊斯兰堡 2024 取得了圆满成功，促进了云原生爱好者之间的协作、知识分享与人脉连接。随着社区持续成长与演进，像 KCD 这样的活动在推动创新、拓展云原生技术边界方面扮演着至关重要的角色。我们期待 KCD 未来的届次，也期待伊斯兰堡云原生社区持续的成功。

> 💡 **译注**：KCD（Kubernetes Community Days）的定位值得说清楚——它不是另一个 KubeCon。CNCF 对 KCD 的定位是「由本地社区自己组织的、有基金会背书的区域活动」，议程、赞助、场地全部本地决定，基金会只提供品牌授权、行为准则与组织经验。这解释了文中那个 100% 的增长数字为什么重要：当一个区域社区从「只有线上研讨会」进化到「能独立承办一场大会」，说明本地已经有了足够的人、足够的赞助商和足够的组织能力，这三样缺一样都办不下来。

---

## 总结

- **社区是长出来的，不是办出来的**：从 2020 年 8 月的线上社区，到 45 场研讨会覆盖 23 个 CNCF 项目，再到 2023 年首届 KCD，用了两年半才攒够人和势能。
- **KCD 的价值在于「本地化」**：全球一年 32 场 KCD、2023 年项目规模翻倍，靠的就是把 KubeCon 的形式与体验下放到区域，由本地决定议程。
- **议程反映本地关注点**：平台工程、Kubernetes 扩展（Knative/Crossplane/Dapr/KEDA）、eBPF 调试、开源许可证与商业化——安全与平台是两条主线。
- **可复用的运营套路**：先做低成本线上内容积累受众，再办线下大会；赞助商、讲者、志愿者全部具名致谢；演讲统一上传 YouTube 形成长期资产。
- **一个容易忽略的细节**：文中把「线上参与的讲者」与「本地讲者」分开列，说明混合模式已经成为区域 KCD 的常态——既降低差旅成本，也保证议程质量。

一句话概括：KCD 伊斯兰堡 2024 证明，一个区域社区的天花板取决于它能不能把线上流量变成线下的人。
