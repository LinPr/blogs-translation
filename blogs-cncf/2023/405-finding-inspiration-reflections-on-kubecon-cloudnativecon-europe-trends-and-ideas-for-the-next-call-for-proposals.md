# 寻找灵感：KubeCon + CloudNativeCon Europe 的趋势回顾，以及对下一轮征稿的想法

> 原文标题：Finding inspiration: Reflections on KubeCon + CloudNativeCon Europe trends and ideas for the next call for proposals
> 原文链接：https://www.cncf.io/blog/2023/05/19/finding-inspiration-reflections-on-kubecon-cloudnativecon-europe-trends-and-ideas-for-the-next-call-for-proposals/
> 发布日期：2023-05-19
> 原文作者：Amanda Katona（VMware 社区参与总监）

---

## 核心要点

- 作者从场外视角总结 KubeCon + CloudNativeCon Europe 2023 的四个趋势，作为 North America 站 CFP（截止 6 月 18 日 23:59 中部时间）的选题素材。
- **Kubernetes 长期支持（LTS）**成了最实在的议题：Kubernetes Contributor Summit 上的 unconference 讨论直接推动了 WG-LTS 复活与 KEP-3935（最新控制面支持最老节点）的推进。
- **开发者体验**依然是最难啃的硬骨头：State of Kubernetes 2023 调查中 53% 的受访者认为数据安全、保护与加密是生产环境最有用的工具类别。
- **内部开发者平台**热度上升，Backstage、Tilt 这类把开发者体验从 Kubernetes 抽象出去的工具在展区无处不在。
- 作者对芝加哥站的期待集中在生成式 AI：它会如何影响上述趋势，又是否真能解放人力去做 LTS 这类硬问题。

## 导读

这是一篇参会者视角的趋势复盘。作者 Amanda Katona 没能亲临阿姆斯特丹，于是通过读文章、问朋友的方式，把 KubeCon + CloudNativeCon Europe 2023 的讨论浓缩成四条主线：会议本身的社区氛围、Kubernetes LTS 的实质性进展、开发者体验的持续挣扎、内部开发者平台的崛起。文章的价值不在技术深度，而在于它展示了「如何从一场大会里提炼出可投稿的选题」——每条趋势后面都跟着可以写成演讲的具体材料。对于准备提交 CFP 的人，这四条主线本身就是四个现成的方向。

---

*如果你是像我一样在场外看完 KubeCon + CloudNativeCon Europe 2023 的，那这篇文章就是写给你的！*

*总阅读时间：5–10 分钟*

在我圣地亚哥的家庭办公室里看 KubeCon + CloudNativeCon Europe，只能说：我从来没有像现在这样，迫切想在 6 月 18 日之前提交一份 [征稿提案（CFP）](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/cfp/)！

为了多攒一些 CFP 灵感，我读了很多文章，也请一些朋友分享他们在阿姆斯特丹的主要收获。以下是这次活动的四大收获：

## 阿姆斯特丹的会议（有趣的那部分）

阿姆斯特丹的会议很好玩、很提神，走廊里的交流（hallway track）非常活跃。朋友们终于线下相聚，共情被重新建立，技术决策被争论得像当年在柏林席地而坐的好日子里那样，各公司的人都在聊天，端着饮料互相击掌，还骑了很多趟观光自行车。

> 现在是 [#kubecon](https://twitter.com/hashtag/kubecon?src=hash&ref_src=twsrc%5Etfw) 的展位巡游时间！我在 S22 展位看到一个宇航员，快来拿你的 [#AstronautSelfie](https://twitter.com/hashtag/AstronautSelfie?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/8OkdaaO3H5](https://t.co/8OkdaaO3H5)
>
> — Romain Decker (@woueb) [2023 年 4 月 19 日](https://twitter.com/woueb/status/1648726908870246400?ref_src=twsrc%5Etfw)

## **长期支持**（务实的那部分）

Kubernetes 社区正在合力解决 Kubernetes 的长期支持（LTS）问题。这个话题在整个生态里太重要了，以至于 Kubernetes Contributor Summit 期间专门开了一场关于上游长期支持的 unconference 会议，其结果是 [WG-LTS 被重新激活](https://github.com/kubernetes/community/issues/7259)，并且 [KEP-3935](https://github.com/kubernetes/enhancements/pull/3936)（用最新控制面支持最老的节点）正在被积极推进。与此同时，Microsoft 宣布 Azure Kubernetes Service（AKS）将为 Kubernetes 1.27 提供 [LTS](https://aka.ms/aks/upgrades-and-lts)，这释放出对长期支持的承诺信号。无论如何，我都很想看到我们在这件事上取得进展。

**开发者体验（难啃的硬骨头）**

尽管我们还没有解决[开发者体验的鸿沟](https://tanzu.vmware.com/content/blog/a-developer-perspective-on-developer-experience)，但已经有很多努力。许多厂商的演示都聚焦于改善开发者体验、提供更顺滑的上生产路径。大家想要的是自助服务、安全和规模化部署——这一点从 [State of Kubernetes 2023](https://tanzu.vmware.com/content/ebooks/stateofkubernetes-2023) 调查结果看得很清楚：53% 的受访者认为数据安全、保护与加密是生产环境中 Kubernetes 最有用的工具类别。

*[来源：[State of Kubernetes 2023](https://tanzu.vmware.com/content/ebooks/stateofkubernetes-2023)]*

开发者平台 GUI 和[内部开发者门户](https://tanzu.vmware.com/content/analyst-reports/innovation-insight-for-internal-developer-portals)也是展区的主题之一，而 CNCF 项目 [Backstage](https://backstage.io/) 几乎贯穿了各个展位。此外，像 [Tilt](https://tilt.dev/) 这样把开发者体验从 Kubernetes 抽象出去的工具也越来越常见。我很期待等这个演讲上线后看回放：[Tilt Your World! Lessons Learned in Improving Dev Productivity with Tilt](https://kccnceu2023.sched.com/event/1HydP/tilt-your-world-lessons-learned-in-improving-dev-productivity-with-tilt-yuvaraj-balaji-rao-kakaraparthi-sagar-muchhal-vmware)。

## **内部开发者平台**（未来的那部分）

由平台工程团队当作产品来运营的内部开发者平台，已经获得了显著的动能。事实上，关于平台工程的媒体报道已经很多了。转向「平台即产品」的思维方式、以及平台工程团队的出现，带来很多好处。平台工程的兴起和「平台即产品」理念，是组织需要培育的关键学科。它会通过建立共享服务来减少重复建设，并让终端用户不必再背负自建运行环境的负担。Gartner Research 提供了一张概念图，用来界定平台工程这一学科。可以阅读完整报告 [Top Strategic Technology Trends for 2023: Platform Engineering](https://tanzu.vmware.com/content/analyst-reports/technology-trends-for-2023-platform-engineering)。

*[来源：Gartner Research Inc.® “Top Strategic Technology Trends for 2023: Platform Engineering.” 2022 年 10 月。]*

> 💡 **译注**：「平台即产品」（platform as a product）之所以在这几年成为关键词，是因为早期内部平台多以「基础设施项目」的方式交付——上线即完工，后续无人维护、无人问津。把它当产品运营意味着要有用户（开发者）、要有采纳率指标、要有迭代节奏；这也是平台工程团队与运维团队在职责上的分界线。

## **展望**

这些趋势表明，Kubernetes 作为一个平台仍在持续演化，并且对企业的重要性在上升。不过当我展望在[芝加哥](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)举办的 KubeCon + CloudNativeCon North America 时，我最兴奋的是想了解我们如何把生成式 AI 融入技术、文档和支持体系。AI 将如何影响这些趋势？在到 11 月的这段不长的时间里，我们真的会看到 AI 把人解放出来、去做 LTS 这类更难的问题吗？开发者真的会因为日常琐事被拿走而获得更顺滑的体验吗？至少我个人很想知道这些问题的答案，同时也会尽量去尝试，并提交一个讲讲自己体验的演讲。

这会是一场狂野的旅程！

一起把芝加哥那场大会办好吧——[征稿已经开放！](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/cfp/)

## **需要记住的日期：**

- **CFP 开放：4 月 26 日，星期三**
- **CFP 截止：6 月 18 日，星期日 23:59 中部时间（UTC-5）**
- **CFP 通知：8 月 28 日，星期一**
- **议程公布：8 月 30 日，星期三**
- **活动日期：11 月 6–9 日**

到时候见！

---

## 总结

- **四条主线的价值在于可操作。** LTS、开发者体验、内部开发者平台、生成式 AI，每一条后面都挂着现成的社区讨论、调查报告和技术演示，足够支撑一份 CFP。
- **LTS 是社区自下而上推动的典型案例。** 一场 Contributor Summit 的 unconference 会议，最终变成 WG-LTS 复活和 KEP-3935 的推进，外加 AKS 的商业背书——这类「讨论 → 工作组 → KEP → 厂商跟进」的链路值得观察。
- **开发者体验的痛点有数据支撑。** 53% 的受访者把数据安全、保护与加密列为生产环境最有用的工具类别，说明「顺滑」的前提是「可信」，而不是单纯的易用。
- **平台工程的边界正在定型。** 把内部平台当产品运营，意味着要有用户视角、采纳指标和迭代机制，而不仅仅是把基础设施打包。
- **注意这是场外复盘。** 作者本人并未到场，结论来自二手阅读与朋友转述，适合当作选题线索而不是事实权威。

一句话概括：大会趋势文章的真正用途，是把社区热度翻译成你下一份 CFP 的选题清单。
