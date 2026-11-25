# KubeCon + CloudNativeCon 北美 2024 第三天：主题演讲、公告与更多内容

> 原文标题：KubeCon + CloudNativeCon North America 2024 Day 3: Keynotes, announcements and more
> 原文链接：https://www.cncf.io/blog/2024/11/15/kubecon-cloudnativecon-north-america-2024-day-3-keynotes-announcements-and-more/
> 发布日期：2024-11-15

---

## 核心要点

- 大会最后一天的主题是社区与 **Kubernetes 十周年**，盐湖城 Salt Palace 会展中心主会场座无虚席。
- CNCF 与 [Andela](https://www.andela.com/) 达成合作，自 2025 年起用 **2–3 年**为非洲培养 **2 万–3 万名**开发者，课程覆盖 KCNA 与 CKAD 两项认证。
- CNCF 一次性新增 **3 个云原生认证**：Backstage（CBA）、OpenTelemetry（OTCA）、Kyverno（KCA），认证版图首次扩展到平台工程。
- 2025 年 KubeCon + CloudNativeCon 全球共排定 **6 站**，其中**日本站（东京，6 月 16–17 日）为首次举办**。
- CNCF 技术监督委员会（TOC）点名四个值得关注的方向：云原生 + AI、成本与绿色、多集群、简化。
- Heroku CTO 强调 Twelve-Factor 已开源，接下来要补上**遥测、密钥与身份标准**，以及多组应用的部署方式。

## 导读

这是 KubeCon + CloudNativeCon 北美 2024 最后一天的现场速记。开场是 Chris Aniszczyk 与三位联席主席关于「云原生这十年走到了哪一步」的圆桌，随后是一连串社区消息：与 Andela 合作培养非洲开发者、三个新认证落地、2025 年全球日程公布（含史上首次日本站）。中段记录了两场主题演讲——Twelve-Factor 的下一步，以及 TOC 眼中的四个技术趋势。文末是当天全部公告的链接清单，适合当作「这一天发布了什么」的索引。

---

KubeCon 的最后一天恰逢其时：这一天用来庆祝社区，也庆祝 Kubernetes 的十周年。盐湖城 Salt Palace 会展中心的主会场座无虚席，观众收获了满满一堆令人兴奋的消息与未来规划，还有几轮非常好玩的「Family Feud」。

以下是当天的简要回顾。

Chris Aniszczyk 开场，并主持了一场热闹的讨论，参与者是联席主席——Adobe 的 Joseph Sandoval、Microsoft 的 Lachlan Evenson，以及 Kelsey Hightower——话题是云原生与 Kubernetes 的过去十年，以及我们是否真的已经「抵达」了终点。

当然，还有大量令人振奋的社区消息。

非洲拥有全球增长最快的开发者人群，因此 CNCF 与 [Andela](https://www.andela.com/) 合作、计划在未来两到三年内培养 2 万到 3 万名开发者，这件事就更令人期待了。该合作自 2025 年起提供 Kubernetes and Cloud Native Associate（KCNA）与 Certified Kubernetes Application Developer（CKAD）认证。

此外，还新增了三个云原生认证：[Backstage](https://www.cncf.io/projects/backstage/)、[OpenTelemetry](https://www.cncf.io/projects/opentelemetry/) 与 [Kyverno](https://www.cncf.io/projects/kyverno/)。

> 💡 **译注**：这里的「新增认证」指的是围绕具体项目设立的**角色型认证**，而不是又一个版本的 Kubernetes 考试。KCNA/CKAD 考的是通用能力，而 CBA（Certified Backstage Associate）、OTCA（OpenTelemetry Certified Associate）、KCA（Kyverno Certified Associate）考的是你在某个项目上「能不能干活」。为什么重要：认证一旦绑定到项目，企业采购和团队培训就有了可对齐的能力标尺，项目本身也多了一条从「被采用」到「被制度化」的路径——这也是平台工程作为一门独立职能被官方承认的信号。

## 记好日程！

[下一届 KubeCon + CloudNativeCon 的日程](https://www.cncf.io/blog/2024/11/15/drumroll-please-announcing-the-cncf-2025-event-lineup/)已经公布，其中包含若干「第一次」，也就是在日本举办 KubeCon + CloudNativeCon！

- **KubeCon + CloudNativeCon India 2024**｜12 月 11–12 日｜新德里
- [**KubeCon + CloudNativeCon Europe 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/?__hstc=60185074.682b8f00dcaedbb81bfdc6e5a89532cf.1717076821843.1731638891792.1731690697985.63&__hssc=60185074.5.1731690697985&__hsfp=547971816)｜2025 年 4 月 1–4 日｜英国伦敦
- [**KubeCon + CloudNativeCon China 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-china/?__hstc=60185074.682b8f00dcaedbb81bfdc6e5a89532cf.1717076821843.1731638891792.1731690697985.63&__hssc=60185074.5.1731690697985&__hsfp=547971816)｜6 月 10–11 日｜香港
- [**KubeCon + CloudNativeCon Japan 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan/?__hstc=60185074.682b8f00dcaedbb81bfdc6e5a89532cf.1717076821843.1731638891792.1731690697985.63&__hssc=60185074.5.1731690697985&__hsfp=547971816)｜2025 年 6 月 16–17 日｜日本东京
- [**KubeCon + CloudNativeCon India 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-india-2025/?__hstc=60185074.682b8f00dcaedbb81bfdc6e5a89532cf.1717076821843.1731638891792.1731690697985.63&__hssc=60185074.5.1731690697985&__hsfp=547971816)｜2025 年 8 月 6–7 日｜印度海得拉巴
- [**KubeCon + CloudNativeCon North America 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america-2025/?__hstc=60185074.682b8f00dcaedbb81bfdc6e5a89532cf.1717076821843.1731638891792.1731690697985.63&__hssc=60185074.5.1731690697985&__hsfp=547971816)｜2025 年 11 月 10–13 日｜美国佐治亚州亚特兰大
- **KubeCon + CloudNativeCon Europe 2026**｜2026 年 3 月 23–26 日｜阿姆斯特丹
- **KubeCon + CloudNativeCon North America 2026**｜2026 年 10 月 26–29 日｜洛杉矶

## Kubernetes 十周年调研

社区都清楚 Kubernetes 对云原生、乃至更广泛的技术生态产生了多大的影响，但[我们的调研](https://www.linuxfoundation.org/research/kubernetes-turns-10)还揭示了它如何改变了人们的生活与职业轨迹。

## 致敬过去，才能向前走

Salesforce 旗下 Heroku 的 CTO Gail Fredrik 谈到了云上应用开发的理想实践，强调要尽量减少脆弱性、保持增长、降低摩擦。这些理念都提炼自 TwFA，也就是 Twelve-Factor（十二要素），它如今已经是一个开源项目。[Twelve-Factor](http://github.com/twelve-factor) 计划在遥测、围绕密钥与身份建立标准，以及多组应用的部署方式上开展工作。

> 💡 **译注**：为什么一个 2011 年的应用设计方法论还值得在 KubeCon 主舞台讲？因为 Twelve-Factor 解决的是「应用怎么才能被平台无痛接管」，而在云原生时代，能被平台接管的前提已经变成「应用必须自证状态」——也就是遥测。所以它把下一步押在 telemetry、secrets、identity 上：这三样恰好是平台侧最想标准化、应用侧最不愿意各写一套的东西。一旦这三块有了统一约定，平台就不必为每个应用做定制适配。

## 值得关注的云原生技术

来自 CNCF 技术监督委员会（TOC）的 Lin Sun（solo.io）与 Karena Angell（Red Hat）点出了未来几个月与会者应当留意的四项关键技术。第一项——云原生与 AI——大概不算意外；但第二项——成本与绿色化——引发了一场关于 AI 价格与碳足迹的热烈讨论，当然，AI 本身也可以用来优化云支出与碳足迹。其他值得关注的技术趋势还包括多集群与简化。

**公告**

- [KubeCon + CloudNativeCon Japan](https://www.cncf.io/announcements/2024/11/15/announcing-the-first-ever-kubecon-cloudnativecon-japan-2025-on-june-16-17-in-tokyo/)
- [CNCF 将认证扩展到平台工程等领域](https://www.cncf.io/announcements/2024/11/15/cloud-native-computing-foundation-expands-certification-to-platform-engineering-and-more/)
- [用 Kyverno 认证助理（KCA）自动化 Kubernetes 安全与运维](https://www.cncf.io/blog/2024/11/15/automate-kubernetes-security-and-operations-with-kyverno-certified-associate-kca/)
- [用 Backstage 认证助理（CBA）规模化构建内部开发者平台](https://www.cncf.io/blog/2024/11/15/internal-developer-platforms-at-scale-with-the-certified-backstage-associate-cba-certification/)
- [用 OpenTelemetry 认证洞察云原生应用](https://www.cncf.io/blog/2024/11/15/gain-insights-into-cloud-native-applications-with-the-opentelemetry-certified-associate-otca/)
- [CNCF 与 Andela 宣布合作，培养 2 万多名非洲技术人才](https://www.cncf.io/announcements/2024/11/15/cncf-and-andela-announce-partnership-to-train-20000-african-tech-professionals/)

---

## 总结

- **这一天的基调是「回顾 + 铺路」**：Kubernetes 十周年调研谈影响，Twelve-Factor 谈应用侧还缺什么，TOC 谈接下来看什么。
- **认证是 CNCF 2024 年最实在的产品动作**：一年内从通用能力认证扩展到 Backstage、OpenTelemetry、Kyverno 三个项目级认证，等于给平台工程、可观测性、策略治理三条主线各配了一把「能力尺子」。
- **人才培养与地域扩张同步进行**：与 Andela 的合作把认证课程带到开发者增长最快的非洲市场，2 万–3 万人的规模说明这不是试点，而是渠道建设。
- **2025 年的 6 站日程里，日本站是新增变量**：亚洲一年内出现印度、中国、日本三站，社区重心东移的趋势比往年更明显。
- **「成本与绿色」被 TOC 单独列为趋势，值得留意**：它意味着 FinOps 与可持续性不再是周边话题，而开始进入 CNCF 的技术叙事主线。

一句话：第三天没有发布重磅版本，但把「谁来做云原生、按什么标准衡量、下一步往哪走」这三件事同时摆上了台面。
