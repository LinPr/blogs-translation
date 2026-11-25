# Istio 在 KubeCon + CloudNativeCon Europe 2023

> 原文标题：Istio at KubeCon + CloudNativeCon Europe 2023
> 原文链接：https://www.cncf.io/blog/2023/05/09/istio-at-kubecon-cloudnativecon-europe-2023/
> 发布日期：2023-05-09
> 原文作者：Faseela Kundattil

---

## 核心要点

- 2023 年 4 月 18–21 日的阿姆斯特丹 KubeCon 上，Istio 从 ServiceMeshCon 的参与者升级为**首个官方同址活动（co-located event）的主办方**——Istio Day Europe 2023。
- Istio Day 的内容重心明显偏向**安全**：Ambient Mesh 的安全态势、Bloomberg 用 Istio 保护高敏感金融信息、用 Istio 满足控制项合规。
- 生态侧接连发布：Microsoft 宣布 **Istio 成为 AKS 托管 add-on**，D2iQ Kubernetes Platform 的 Istio 支持 GA，Tetrate 发布 Tetrate Service Express，Solo.io 发布 Gloo Fabric。
- KubeCon 主会期有 **8 场** Istio 相关议题，几乎全部满场；主 keynote 播放了项目更新视频，steering committee 成员 Craig Box 被授予 CNCF mentor。
- 展台被问得最多的问题是 **CNCF 毕业（graduation）进展**，作者确认正在推进。
- 本文是 Istio 博客的客座活动回顾，不含技术细节，适合作为生态动向的时间切片。

## 导读

这是一篇活动回顾，但它顺带记录了一个项目成熟的三个维度：社区运营（自己办同址活动）、生态集成（被云厂商做成托管服务、被平台产品内建）、以及治理进程（等待 CNCF 毕业）。文章按时间顺序梳理了 Istio Day 的议程、生态伙伴的发布、主会期的议题清单，最后落到展台上被问最多的问题。读这篇不会学到 Istio 的用法，但能看清 2023 年年中 Istio 在云原生版图里的位置——尤其是 Ambient Mesh 已经占据议程中心这件事。

---

开源与云原生社区于 4 月 18 日至 21 日齐聚阿姆斯特丹，参加 2023 年的第一场 KubeCon。这场由 Cloud Native Computing Foundation 组织的四天大会对 Istio 而言意义特殊：我们从 ServiceMeshCon 的参与者，成长为举办自己首个官方项目同址活动的主办方。

Istio Day Europe 2023 由程序委员会主席 Mitch Connors 与 Faseela K 的开幕 keynote 拉开帷幕。活动内容极为丰富，从新特性到最终用户分享，会场始终座无虚席。[开幕 keynote](https://youtu.be/h9EgMrJ0ahs) 以 Istio 趣味问答的形式破冰，并表彰了我们的贡献者、维护者、release manager 与用户在日常工作中的付出。

随后是 TOC 成员 Lin Sun 与 Louis Ryan 带来的 2023 [路线图更新](https://youtu.be/GQccKyVe0R8)。我们期待已久的 [Ambient Mesh 安全态势](https://youtu.be/QnfrbbY_Hy4)议题由 Christian Posta 与 John Howard 主讲，在社区里引发了有趣的讨论。接下来是第一场[最终用户分享，来自荷兰本地公司 Wehkamp 的 John Keates](https://youtu.be/Gb_I2RJr8kQ)，然后是 Bloomberg 的 Alexa Griffith 与 Zhenni Fu 讲[他们如何用 Istio 保护高度敏感的金融信息](https://youtu.be/f6jMix46ZD8)。Istio Day 对安全的关注更多，Zack Butcher 讲[用 Istio 做控制项合规](https://youtu.be/gIntE4Nn5r4)时这一点更加突出。我们还安排了闪电演讲，分别由 Mitch Connors、Zhonghu Xu 和 Matt Turner 讲[更快的 Istio 开发环境](https://youtu.be/Onsukvmmm50)、[Istio 资源隔离指南](https://youtu.be/TmlfQjChmNU)和[保护混合云部署](https://youtu.be/xejbMNbOwXk)。

我们的多家生态成员在活动上发布了与 Istio 相关的消息。Microsoft 宣布 [Istio 成为 Azure Kubernetes Service 的托管 add-on](https://learn.microsoft.com/en-us/azure/aks/istio-about)，而对 Istio 的支持也已在 [D2iQ Kubernetes Platform](https://www.prnewswire.com/news-releases/d2iq-takes-multi-cloud-multi-cluster-fleet-management-to-the-next-level-with-kubernetes-platform-enhancements-301799358.html) 中正式 GA。

Tetrate 发布了 [Tetrate Service Express](https://tetrate.io/blog/introducing-tetrate-service-express/)，一个面向 Amazon EKS、基于 Istio 的服务连接、安全与韧性自动化方案；Solo.io 发布了 [Gloo Fabric](https://www.solo.io/blog/introducing-solo-gloo-fabric/)，把基于 Istio 的应用网络能力扩展到跨云环境的虚拟机、容器与无服务器应用。

Istio 在大会上的存在感并未止于 Istio Day。第二天的 keynote 以 Lin Sun 的[项目更新视频](https://twitter.com/linsun_unc/status/1648952723604221953)开场。同样令我们自豪的是，我们的 steering committee 成员 Craig Box 在 keynote 中被[表彰为 CNCF mentor](https://twitter.com/IstioMesh/status/1648722572366708739)。由 TOC 成员 Neeraj Poddar 带来的 Istio maintainer track 吸引了大量关注，他讲了当前正在推进的工作与 Istio 的未来路线图。这场演讲以及听众的规模，再次印证了 Istio 为何仍是业界最受欢迎的服务网格。

KubeCon 上以下议题都基于 Istio，而且几乎每一场都座无虚席：

- [Istio 的未来——Sidecar、无 Sidecar，还是两者皆要？](https://sched.co/1HySB)
- [在生产环境中用 ArgoCD 运维多租户 Istio](https://sched.co/1Hyd1)
- [用任意编程语言创建 Istio Filter](https://sched.co/1HybK)
- [用 Kubernetes 与服务网格实现自动化云原生事件响应](https://sched.co/1HyZ9)
- [用无代理 gRPC 与 Istio 为有状态应用自动扩展弹性 Kubernetes 基础设施](https://sched.co/1HyXz)
- [建立 Istio 的心智模型：从 Kubernetes 到 Sidecar 再到 Ambient](https://sched.co/1HyZj)
- [ServiceMesh 的未来——Sidecar、无 Sidecar 还是无代理？——圆桌讨论](https://sched.co/1Hydb)
- [Istio 十大安全风险与缓解策略](https://sched.co/1HyPQ)

Istio 在 KubeCon 项目展区设了全程展台，被问到最多的问题是我们在 CNCF 的毕业进展。得知用户如此热切地期待毕业消息，我们非常激动，也承诺正在为此积极努力！

我们的多位 TOC 成员与维护者也在展台提供支持，围绕 Istio Ambient Mesh 发生了许多有趣的讨论。

另一个亮点是 Istio TOC 与 steering 成员、同时也是作者的 Lin Sun 与 Christian Posta 为《Istio Ambient Explained》一书签名。

最后同样重要的是，我们要向支持 Istio Day 的白金赞助商 [Tetrate](http://tetrate.io/) 表达衷心感谢！

2023 年对 Istio 来说将是重要的一年，未来几个月还有更多活动在计划中！请关注 IstioCon 2023 的消息，以及 Istio 在中国和北美 KubeCon 上的动态。

> 💡 **译注**：为什么「Istio 成为 AKS 托管 add-on」这条公告比任何一场技术演讲都重要？因为它改变了 Istio 的安装与升级责任边界。此前在 AKS 上装 Istio，集群的 control plane 版本、sidecar 注入、升级顺序都要用户自己对齐；做成托管 add-on 后，控制面的生命周期由云厂商跟随集群版本推进，用户只需管理自己的配置与策略。对采用者来说，这消除了服务网格落地中最常见的一类事故来源——网格版本与集群版本错配。这也是判断一个开源项目是否真正进入「平台化」阶段的可靠信号：不是有多少人演讲，而是有多少云厂商愿意替你运维它。

## 总结

- **同址活动是社区成熟的标志**：从在 ServiceMeshCon 上讲，到自己主办 Istio Day，意味着项目有了独立的议程设置能力与稳定的参会人群。
- **议程重心是安全与 Ambient**：安全态势、金融场景、控制项合规，加上多场 Ambient 相关议题，说明项目的主要技术叙事已经从「要不要用 sidecar」转向「L4/L7 怎么分层」。
- **生态集成的方向是托管化**：AKS add-on、DKP GA、Tetrate Service Express、Gloo Fabric，共同点是都在降低「自己装 Istio」的门槛，把 Istio 藏进平台里。
- **毕业是社区最关心的事**：展台高频问题不是功能而是治理进程，说明用户把 CNCF 毕业当作长期投入的风险指标。
- **这类文章的用法**：把它当成生态动向的时间切片，用来判断某一时期谁在集成 Istio、议题热点在哪；技术细节需要另找演讲录像。
