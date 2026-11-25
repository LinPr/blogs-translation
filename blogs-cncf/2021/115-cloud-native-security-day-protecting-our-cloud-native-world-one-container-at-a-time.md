# Cloud Native Security Day：一次守一个容器，守护我们的云原生世界

> 原文标题：Cloud Native Security Day: Protecting our cloud native world, one container at a time
> 原文链接：https://www.cncf.io/blog/2021/03/24/cloud-native-security-day-protecting-our-cloud-native-world-one-container-at-a-time/
> 发布日期：2021-03-24
> 原文作者：Magno Logan

---

## 核心要点

- Cloud Native Security Day EU 2021 与 KubeCon EU 2021 同期举办，日期是 2021 年 5 月 4 日。
- 议题覆盖 Secure Coding、CI/CD 防护、eBPF、供应链攻击，以及 Kubernetes 与 Serverless 等现代负载的安全。
- 完整议程已于公告前一周公布，讲者来自 VMware Tanzu、OpenSSF、Microsoft、Google、IBM、Cisco、Telefonica、SUSE、Datadog 等。
- 今年恢复 CNSD CTF，至少 6 个场景化挑战，让参与者以攻击者视角尝试攻入并绕过 Kubernetes 集群，并在 Twitch 直播讲解。
- CNCF SIG-Security 团队在 3 月获得 DevSecCon 的 "Most Effective DevSecOps team" 奖项。

## 导读

这是一篇 KubeCon EU 2021 周边活动（co-located event）的预热公告：Cloud Native Security Day 定在 5 月 4 日，一整天讲云原生安全。它给的不是技术细节，而是一份"这批人、这些题目、这种玩法"的清单——包括首次恢复的 CTF 和 Twitch 直播点评。读完后你会知道这场活动覆盖哪些安全议题、适合谁参加，以及为什么 CTF 用"攻击者视角"练 Kubernetes 是比读文档更有效的入门方式。

---

和任何使用各种相互连接的工具与平台的技术一样，安全在云原生计算中扮演着至关重要的角色。难怪我们会在 KubeCon EU 2021 期间再办一届 Cloud Native Security Day（CNSD）。没错，你听对了！Cloud Native Security Day EU 2021 将在对所有《星球大战》粉丝来说非常特别的那一天举行：2021 年 5 月 4 日（May the 4th be with you）。

图片来源：<https://unsplash.com/photos/_sDlQf6f7gc>

今年的议题从 Secure Coding、保护你的 CI/CD、eBPF 与供应链攻击，一直到保障 Kubernetes、Serverless 这类现代负载的安全。你需要用来防住黑暗面的东西，这里都有。

完整日程已于上周公布，可在此链接查看：<https://events.linuxfoundation.org/cloud-native-security-day-europe/program/schedule/>。

至于入选的演讲，据 CNSD 程序委员会说，今年的投稿太多、质量太好，选出最终名单非常困难；不过幸运的是，我们会有一份很棒的讲者阵容，包括 VMware Tanzu 的 CTO James Waters，以及 Linux 基金会 OpenSSF 的 Director David A. Wheeler。其他演讲者来自 Microsoft、Google、IBM、Cisco、Telefonica、SUSE、Datadog 等公司。

今年我们还会再办一届 CNSD CTF！CTF 去年大获成功，所以我们把它带回来了，而且这次要做规模更大、体验更好的版本！我们计划至少设置 6 个场景化挑战，参与者可以从攻击者的视角体验如何攻入 Kubernetes 集群、如何在其中横向移动。我们还会在 CTF 期间于 Twitch 直播，请来几位在云原生安全领域经验丰富的嘉宾，点评这些挑战，并给出他们自己会怎么解其中某些题的视角（PoV）。

最后但同样重要的是，CNCF SIG-Security 团队在 3 月获得了 DevSecCon 颁发的一个奖项，类别是 Most Effective DevSecOps team。恭喜 SIG-Security 的每一位成员，以及为这个奖项做出贡献的所有人！希望我们能很快和大家一起庆祝。详细信息看这里：<https://www.devseccon.com/2020-devsecops-leadership-awards/>

关于作者：Magno Logan 在 [Trend Micro](http://trendmicro.com) 担任信息安全专家。他专攻云、容器与应用安全研究、威胁建模和红队工作。他经常受邀在全球各地的安全会议上担任演讲嘉宾。他也是 [CNCF SIG-Security](https://github.com/cncf/sig-security) 团队的成员。你可以在 Twitter、Linkedin 和 GitHub 上以 @magnologan 找到他。

> 💡 **译注**：为什么一场安全活动要把 CTF 单列一段来讲？因为云原生安全的难点不在于"知道有哪些风险"，而在于"知道攻击面在哪儿"。Kubernetes 的默认配置里，一个能创建 Pod 的 ServiceAccount 往往等价于能读取同命名空间的 Secret、能挂载宿主机路径、能借 kubelet API 横向移动——这些链路读文档很难建立直觉，只有真的上手打一遍才会记住。CTF 用攻击者视角把这条链路压缩成几小时，这也是它比听演讲更"费脑但更有效"的原因。

---

## 总结

- **时间与形态**：2021 年 5 月 4 日，与 KubeCon EU 2021 同期的单日活动，一整天的演讲加实操，不是多日大会。
- **议题重心**：Secure Coding、CI/CD 防护、eBPF、供应链攻击、Kubernetes 与 Serverless 负载安全——覆盖从代码到运行时的主要环节。
- **CTF 是重点**：至少 6 个场景化挑战、攻击者视角、Twitch 直播点评，适合想练手的工程师而不是只想听趋势的人。
- **组织背书**：由 CNCF SIG-Security 相关社区推动，同期该团队刚拿到 DevSecCon 的 DevSecOps 团队奖项，说明这是一条持续投入的线而不是一次性活动。
- **怎么用这份公告**：把它当索引用——真正的日程和报名都在链接指向的官方页面上，公告本身不含具体场次时间。
