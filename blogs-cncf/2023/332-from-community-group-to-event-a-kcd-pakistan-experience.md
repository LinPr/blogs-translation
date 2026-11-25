# 从社区小组到大会：KCD 巴基斯坦站的亲历记

> 原文标题：From community group to event: A KCD Pakistan experience
> 原文链接：https://www.cncf.io/blog/2023/03/10/from-community-group-to-event-a-kcd-pakistan-experience/
> 发布日期：2023-03-10
> 原文作者：Saim Safdar

---

## 核心要点

- Kubernetes Community Days（KCD）巴基斯坦站于 2023 年 2 月 20 日举办，是当地第一场完整形态的 KCD，采用线上 + 线下混合形式。
- 讲者来自西班牙、新西兰、印度、秘鲁、美国、英国等地，覆盖了几乎各大洲；开场主题演讲由 Rafay 联合创始人兼 CEO Haseeb Budhani 给出。
- 巴基斯坦首批获得 CKA 认证的女性到场；Ayesha Siddiqa（同时持有 CKA 与 CKAD）还分享了 CKA 备考经验，大会也把学生参与作为重点。
- CNCF 为本次活动提供了 10 个 CKA 考试名额，用于奖励组织者与表现突出的学生。
- 组织方计划把活动办成一年两场，时间对齐 KubeCon 欧洲站与北美站，让本地社区在国际舞台上更可见。

## 导读

这是一篇社区活动复盘：一个本地 Kubernetes 社区小组如何办出第一场完整的 KCD，以及他们为什么把重心放在学生身上。文章按时间线记录了 2023 年 2 月 20 日当天的议程，从平台工程、Kyverno 策略自动化、Keptn + OpenTelemetry 的 GitOps 可观测性，一路讲到 CKA 备考与个人职业转型。读者能从中看到的不是技术细节，而是一套可复制的社区运营打法：混合形式降低成本、学生参与扩大漏斗入口、CNCF 提供平台而本地负责落地。文末给出的 KCD 官网与 GitHub 链接，是其他城市照抄这份作业的入口。

---

我们很高兴地宣布，Kubernetes Community Days 巴基斯坦站已经成功举办。巴基斯坦首批获得 CKA 认证的女性来到了现场；讲者来自西班牙、新西兰、印度、秘鲁、美国、英国，几乎覆盖了所有大洲。这是当地第一场完整形态的活动，重点在于把本地的 Kubernetes 力量介绍出来，同时为国际社区与本地社区搭一座协作的桥，推动 Kubernetes 与云原生在本地区进一步发展。感谢 [Priyanka Sharma（通过 KCD Amsterdam 的主题演讲](https://twitter.com/SoulmanIqbal/status/1629155442424266752)）连同 [Bart Farell](https://twitter.com/birthmarkbart)、[Salman Iqbal](https://twitter.com/SoulmanIqbal) 和我本人，一起为 KCD 巴基斯坦站做了大力宣传。

全球各地的 KCD 都在做一件很了不起的事：提供学习、协作、社交的教育枢纽，推动开源继续向前。而这次 KCD 巴基斯坦站有个不同之处——它把更多重心放在学生参与上，帮助他们理解行业正往哪里走；对那些准备出国读硕士的学生来说，他们也由此明白 KCD 不只是本地的，而是全球的：既然你能在本地参与，为什么不能去全球舞台参与？这些学生得以见到并认识本地与国际社区里一些最受尊敬的成员。以下是学生们在 #kcdpak 中最喜欢的内容：[Faraya Baig](https://youtu.be/3OQgB70EghM)、[Meshal Cheema](https://youtu.be/_1RU5m6MFmc)、[Fahad Baig](https://youtu.be/ODgQYmYOKAw)、[Mashaf Zaman](https://youtu.be/4nWduLQEFG8)。

下一步是什么？把更多个人和公司聚到同一把伞下，把新想法、新知识汇到一起，用集体协作的方式高强度地头脑风暴「还能怎么做得更好」，从而赋能本地公司与社区，为未来构建更好的开源项目。组织者正在努力让这场活动未来能以完整的规模持续办下去，并且有可能一年办两场，与 KubeCon 欧洲站和北美站的时间对齐，帮助本地社区在不远的将来于 KubeCon 上更可见。

Kubernetes Community Days 最初的设计就是本地化、由社区组织、线下举办的活动，把开源与云原生社区的使用者和技术人聚在一起学习、协作、社交，进一步推动云原生社区与生态的采用与改进。想了解在你的社区里把这场活动办起来需要哪些步骤，可以看 [**Audra Montenegro**](https://www.youtube.com/watch?v=JvL4-iA9KMY) 的这段短视频。

每一场活动都带来了自己独特的本地气质、文化、多样性与真实感（当然，还有自己的 logo 和 T 恤！）。感谢 CNCF，我们向组织者以及一些值得被肯定的学生送出了 10 个 CKA 名额，以表彰他们在筹办本次活动中的付出。特别感谢 F.A.S.T Islamabad 为本次活动提供了必需的支持。

走向线上！KCD 巴基斯坦站的首场活动就是混合形式。线下活动对于建设社区至关重要，但它同时会降低活动的可及性与覆盖面。条件允许时，混合形式是更可取的选择。KCD 巴基斯坦站的组织者正在想办法改善参会者的线下与线上体验，所以很快你会看到更多混合形式的活动。

2 月 20 日，#kcdpak 以 [Rafay](https://rafay.co/) 联合创始人兼 CEO **Haseeb Budhani** 的开场主题演讲拉开帷幕：[Kubernetes 平台介绍](https://youtu.be/3Zmgir-rYt4)，讲的是组织为什么应该为 Kubernetes 建一个平台团队，以及这个团队的职责如何为业务成功做出贡献。接下来是 **Salman Iqbal** 的演示[《在 Kubernetes 上运行高流量网站》](https://youtu.be/FoHlScDO6x8)，广受现场好评。这个演示向我们展示了如何用 Prometheus 从工作负载上采集指标。

**Brad Mccoy** 和 **Courtney Nickerson** 介绍了 CNCF 内部最热门、最新的一些开源工具。[Backstage](https://youtu.be/lEvUigtjl1M) 是一个用于构建开发者门户的开放平台。随后是 **Chip Zoller** 的[《用 Kyverno 做平台自动化》](https://youtu.be/9mqUenHtSNo)。Chip 分享了平台团队如何把 Kyverno 用在校验之外，真正把活干完。接着是 **Andreas Grabner** 的[《用 Keptn 编排并观测 GitOps 部署》](https://youtu.be/-cKyUKFjtwE)，他讲了如何把 Keptn 项目当作一个通过 OpenTelemetry 自动提供端到端可观测性的手段，同时引入应用部署生命周期事件，从而在 Kubernetes 上原生地实现部署前检查与部署后检查。另一场广受好评的演讲来自 **Edith Puclla**，题目是[《从失业到开源世界的技术布道师》](https://youtu.be/3ORC7cSYe28)。Edith 讲述了自己穿过一个个开源项目的旅程，以及参加 KubeCon 如何为她的职业生涯打开了许多扇门。最后，同样来自 #kcdpak 的 [Ayesha Siddiqa](https://www.linkedin.com/feed/update/urn:li:activity:7034952779391483905/)——巴基斯坦一位同时持有 CKA 与 CKAD 认证的女性——讲了如何应对 CKA 考试，以及为了在未来的 KCD 中赋能更多女性还需要改进什么。

你可以在 [KCD 巴基斯坦 YouTube 频道](https://www.youtube.com/@kcd-pak)上观看以上全部内容。

这场首秀活动把多样性与包容性做到了最好，聚起了本地与国际的组织者、本地与国际最受认可的讲者，以及那些使用 CNCF 支撑的开源技术的人们的故事。除了成功经验，也有失败经历，形式包括深入的技术演讲、开源项目演示和工作坊。

欢迎关注 [Twitter](https://twitter.com/kcd_pakistan) 与 [LinkedIn](https://www.linkedin.com/company/kubernetes-community-days-pakistan/)。

你也可以在这里观看 Saim Safdar、Katie Greenley、Bart Farell 的直播录像：[KCD 巴基斯坦站的未来计划与 Kubernetes 社区的未来](https://youtu.be/VZfesZsofSs)。

> 💡 **译注**：KCD 这类活动的关键设计在于「CNCF 出平台、本地出执行」的分工：基金会只提供平台、指导与工具，赞助、注册和全部后勤都由本地组织者自己搞定，因为这些是社区驱动的活动。也正因如此，单个城市的 KCD 成本可以压得很低、可以做成混合形式，而它又天然是 KubeCon 的「第一级台阶」——先在本地讲一次，再走向国际议程，这也是文中反复强调「学生参与」和「对齐 KubeCon 时间」的原因。

CNCF 支持每一场 KCD，为其提供平台、指导与工具，覆盖办好一场成功活动的各个方面。我们很期待与社区一起，在世界各地建设多元且有凝聚力的社区。本地活动组织者自行负责赞助、注册以及其他所有后勤事务，因为这些都是社区驱动的活动。

想进一步了解如何在自己社区举办 KCD，请访问 [**KCD 官网**](https://community.cncf.io/kubernetes-community-days/about-kcd/)与 [**GitHub**](https://github.com/cncf/kubernetes-community-days)。如果对该项目有任何疑问，请联系 **kcd@cncf.io**。

---

## 总结

- **一场活动的真正产出是社区的可见度**：KCD 巴基斯坦站把本地小组变成了国际社区的一个入口，学生因此认识了本地与国际的社区成员，也第一次意识到自己可以走上 KubeCon 的舞台。
- **混合形式是可及性与成本的折中**：首场就做成 hybrid，线下保留社区黏性，线上扩大覆盖面，这是小规模社区在资源有限时的合理默认。
- **CNCF 的边界很清晰**：平台、指导、工具由基金会提供，赞助、注册、后勤全归本地，这种分工让 KCD 能被任何城市低成本复制。
- **激励要落在人身上**：10 个 CKA 名额直接给了组织者和学生，这是把「被看见」兑现成具体资质的做法。
- **可持续性靠节奏**：计划一年两场并对齐 KubeCon 欧洲站、北美站，是把一次性活动变成稳定 pipeline 的关键设计。
