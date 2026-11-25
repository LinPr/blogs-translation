# CNCF 的 KubeDay 庆祝以色列云原生创新

> 原文标题：CNCF’s KubeDay celebrates Israeli cloud native innovation
> 原文链接：https://www.cncf.io/blog/2023/06/29/cncfs-kubeday-celebrates-israeli-cloud-native-innovation/
> 发布日期：2023-06-29

---

## 核心要点

- KubeDay 以色列站于 2023 年 6 月在特拉维夫举办，是这项活动在全球的**第二届**（首届 2022 年 12 月在日本），吸引了 **500 多名**参会者。
- KubeDay 与 KCD（Kubernetes Community Days）的关键区别：KCD 由社区自办，KubeDay 由 CNCF 全球团队（即办 KubeCon 的同一批人）出品，目的是把全球社区带到新兴与成长中的地区。
- 议程包含 **2 场 keynote + 16 个 session**，覆盖 CI/CD、安全、可观测性与 FinOps，涉及 OpenTelemetry、ArgoCD、Flux、Crossplane、OPA 等项目。
- 以色列贡献了全球开源贡献的 **1.6%**，2023 年当年就有 **10,000** 次贡献；在 Kubescape、Teller、Curiefense、Cloud Deployment Kit for Kubernetes 等项目上贡献量全球领先。
- 以色列有 **31 家** CNCF 成员公司，CNCF 本地 chapter 已办过 **30 多场** meetup；首届 KCD 以色列（2023 年 3 月）售罄 **400** 人。
- CNCF CTO Chris Aniszczyk 专程到场做开幕演讲，并强调可持续的开源项目最终依赖厂商的持续投入。

## 导读

这是一篇 CNCF Ambassador 的活动回顾，回答的是「KubeDay 是什么、它和 KCD 有什么不同、为什么选在以色列」。作者以联合主席（co-chair）的身份复盘了议程设计、参会规模与本地生态数据，并借 CNCF CTO 的分享说明一个判断：一个地区的开源影响力不只看个人贡献者的数量，还要看厂商是否愿意长期投入。对关心社区运营或区域生态的人来说，文中的数字和活动形态比结论更有价值。

---

*本文是 Dotan Horovits（CNCF Ambassador）最初发表在 [Medium](https://horovits.medium.com/cncfs-kubeday-celebrates-israeli-cloud-native-innovation-a45a3fddd052) 上的 Ambassador 文章。*

*Cloud Native Computing Foundation（CNCF）* 近期组织了全球第二届 KubeDay，举办地是以色列。活动于 2023 年 6 月在特拉维夫举行，汇聚了国际与本地专家、开发者和实践者，为 **500 多名**参会者带来了一场高质量的学习体验。很感谢 CNCF 邀请我与 Dana Rozen 共同担任本次活动程序委员会（program committee）的联合主席。这篇文章里，我想分享一些 KubeDay 背后的故事，以及它与本地社区之间的协同效应。

## KubeDay 到底是什么？和 Kubernetes Community Days 有何不同？

很多人知道 *Kubernetes Community Days*（简称 KCD）——这是由社区运营的活动，由全球数十个城市的本地生态自己组织。相比之下 KubeDays 知名度低一些，这并不奇怪：它去年年底才启动，至今只办过两场，2022 年 12 月在日本，现在是以色列。

与社区自办的 KCD 不同，*KubeDays* 由 CNCF 全球团队出品（就是打造 KubeCon 的那支团队），目的是帮助全球社区与新兴及成长中的地区建立连接。毕竟不是所有人都能参加全球性的 KubeCon。KubeDay 活动旨在把特拉维夫这类全球城市中的国际专家与本地专家，同采用者、开发者和实践者连接起来，提供高质量的学习体验。更多信息可以看 CNCF 的[活动页面](https://www.cncf.io/events/)。

## KubeDay 以色列站速览

[KubeDay Israel](https://events.linuxfoundation.org/kubeday-israel/) 包含 **2 场 keynote 和 16 个 session**，分为入门与进阶两个 track，主题涵盖 CI/CD、安全、可观测性和 FinOps。议程覆盖了 OpenTelemetry、ArgoCD、Flux、Crossplane 和 OPA 等热门 CNCF 项目；也有关于 Kubernetes 的演讲，涉及新 API、多集群部署等进阶话题。

不少演讲者来自以色列本地社区，但我们同样邀请到了全球生态中的专家，包括来自美国、印度、德国乃至新西兰的讲者。session 录像可以在 CNCF 的 YouTube [频道](https://www.youtube.com/playlist?list=PLj6h78yzYM2MhSj0z2nh3BeVjBQ1TE4mn)观看。

## KubeDay 与以色列在云原生生态中的角色

在我看来，把 KubeDay 放在以色列举办，是对我们活跃本地社区的一次真正信任投票，也是对以色列身处全球科技舞台中心这一地位的认可。

CNCF 的 CTO Chris Aniszczyk 专程飞抵以色列参加活动，并做了开幕演讲。此外，他还在 KubeDay 前夜的一场社区 meetup（由 CNCF 成员 Logz.io 友情提供场地）上做了一次开放的「ask-me-anything」问答。在这些环节中，Chris 分享了一些有力的统计数据与洞察，展示了以色列在云原生生态中的关键作用。

> 🇮🇱 小小的[#以色列](https://twitter.com/hashtag/Israel?src=hash&ref_src=twsrc%5Etfw)在 [@CloudNativeFdn](https://twitter.com/CloudNativeFdn?ref_src=twsrc%5Etfw) 生态中影响不小。全球[#开源](https://twitter.com/hashtag/opensource?src=hash&ref_src=twsrc%5Etfw)贡献的 1.6%，仅今年就有 1 万次！多棒的社区🇮🇱 [#CNCF](https://twitter.com/hashtag/CNCF?src=hash&ref_src=twsrc%5Etfw) CTO [@cra](https://twitter.com/cra?ref_src=twsrc%5Etfw) 在 [#kubeday](https://twitter.com/hashtag/kubeday?src=hash&ref_src=twsrc%5Etfw) 开幕演讲中分享的惊人数据[#פידטק](https://twitter.com/hashtag/%D7%A4%D7%99%D7%93%D7%98%D7%A7?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/XOt3NAf8kc](https://t.co/XOt3NAf8kc)
>
> — 𝙳𝚘𝚝𝚊𝚗 𝙷𝚘𝚛𝚘𝚟𝚒𝚝𝚜 #CNCFAmbassador 🇮🇱🎗 (@horovits) [2023 年 6 月 19 日](https://twitter.com/horovits/status/1670681334757335040?ref_src=twsrc%5Etfw)

以色列对开源的贡献相当可观：按 KubeDay 年中活动公布的数据，**全球开源贡献中有 1.6% 来自以色列**，2023 年贡献量达 10,000 次。具体而言，以色列在对 Kubescape、Teller、Curiefense 和 Cloud Deployment Kit for Kubernetes 这些开源项目的贡献上居全球首位。这些贡献既体现了以色列科技生态的成熟度，也体现了它的创新性。值得一提的是，刚刚加入 CNCF sandbox 的 Teller 就诞生于特拉维夫，这进一步巩固了以色列作为技术创新枢纽的地位。

在社区参与方面，CNCF 的本地 chapter 一直很活跃。以色列已办过 **30 多场**社区 meetup，CNCF 社区页面上有数百名成员，培育出了一个充满活力的云原生社区。2023 年 3 月在特拉维夫举办的首届 Kubernetes Community Days（KCD）以色列站同样印证了人们对云原生技术日益增长的兴趣与参与度：活动门票售罄，到场 **400** 人，展现了本地社区的热情与投入。

## 厂商在云原生生态中扮演关键角色

在 meetup 上，Chris 强调了可持续开源项目的重要性，以及厂商在项目长期存续中所起的作用。他指出，个人贡献者固然重要，但项目最终依赖厂商的支持与贡献。

这同样是以色列活跃的领域：有 **31 家** CNCF 成员公司总部设在以色列，其中不少是厂商，基于云原生技术栈提供商业化产品。

除了上面提到的开源代码贡献，企业还有很多其他参与方式。例如，作为 Logz.io 的首席开发者关系布道师兼 [CNCF Ambassador](https://www.linkedin.com/feed/update/urn:li:activity:7046756561272061952/)，我通过演讲、博客、教程以及刚过完[三周年](https://logz.io/blog/openobservability-talks-third-year/?utm_source=devrel&utm_medium=devrel)的 *OpenObservability Talks* 播客等多种媒介，帮助社区了解可观测性领域的 CNCF 项目并推动讨论。

> 💡 **译注**：为什么 CNCF 反复强调「厂商参与」而不是「个人贡献者数量」？因为一个项目能否长期存活，取决于有没有人持续投入工程资源做发版、修安全问题、维护兼容性——这些工作大多由雇用了维护者的厂商承担。个人贡献者带来创新与使用反馈，厂商贡献带来可持续性，两者缺一不可。这也是 CNCF 用「成员公司数量」来衡量一个区域生态成熟度的原因。

厂商还会提供开源项目的发行版与下游版本，这反过来强化了开源的采用与创新，最终为终端用户社区提供了更多选择。

## KubeDay 把全球 CNCF 社区带到成长中的社区

担任这次活动的主席是我的荣幸。KubeDay 以色列站不仅展示了云原生技术的最新进展，也彰显了以色列在全球科技格局中日益增长的影响力。凭借活跃而充满生机的社区、对开源项目的可观贡献，以及成功的社区 meetup 与活动，以色列已经证明自己是云原生领域的一片创新热土。随着 CNCF 持续推动和支持云原生技术的发展，像 KubeDay 这样的活动正成为知识共享、协作以及培育社区成长的重要平台。

> 很高兴分享我拿到了一个新认证：  
> [#KubeDay](https://twitter.com/hashtag/KubeDay?src=hash&ref_src=twsrc%5Etfw) Israel 2023 的 Track Chair，由 [@CloudNativeFdn](https://twitter.com/CloudNativeFdn?ref_src=twsrc%5Etfw) 和 [@linuxfoundation](https://twitter.com/linuxfoundation?ref_src=twsrc%5Etfw) 颁发！🎉<https://t.co/BKhnu4jBIk>  
>  
> 看看 [#KubeDay](https://twitter.com/hashtag/KubeDay?src=hash&ref_src=twsrc%5Etfw) 的精彩瞬间：<https://t.co/kse5ZWikq3> [pic.twitter.com/v9dFyGQoqs](https://t.co/v9dFyGQoqs)
>
> — 𝙳𝚘𝚝𝚊𝚗 𝙷𝚘𝚛𝚘𝚟𝚒𝚝𝚜 #CNCFAmbassador 🇮🇱🎗 (@horovits) [2023 年 6 月 26 日](https://twitter.com/horovits/status/1673393780563517454?ref_src=twsrc%5Etfw)

---

## 总结

- **KubeDay 是 CNCF 直营的区域活动**，不是社区自办的 KCD：同样的团队、同样的质量标准，目的在「把 KubeCon 带到参加不了 KubeCon 的地方」。
- **规模与内容并重**：500+ 参会者、2 场 keynote、16 个 session、两个难度 track，覆盖 CI/CD、安全、可观测性、FinOps，说明议程是按本地实际采用情况设计的。
- **区域生态的量化信号**：1.6% 全球贡献、10,000 次年度贡献、31 家成员公司、30+ 场 meetup、400 人售罄的 KCD——这组数字比任何形容词都更能说明生态成熟度。
- **厂商参与是可持续性的前提**：项目长期存活依赖工程资源投入，个人贡献者解决创新与反馈，厂商解决发版与维护。
- **注意这是一篇活动回顾**：文中的「全球领先」等表述基于作者与 CNCF 公布的数据，具体排名口径原文未细述，引用时宜标注来源与时间。
