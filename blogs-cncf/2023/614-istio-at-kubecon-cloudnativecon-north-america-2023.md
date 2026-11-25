# Istio 在 KubeCon + CloudNativeCon 北美 2023

> 原文标题：Istio at KubeCon + CloudNativeCon North America 2023
> 原文链接：https://www.cncf.io/blog/2023/11/24/istio-at-kubecon-cloudnativecon-north-america-2023/
> 发布日期：2023-11-24
> 原文作者：Faseela K（代表 Istio Day 程序委员会）

---

## 核心要点

- Istio Day 北美站从 4 月欧洲站的半天活动扩展成整天的 co-located event，也是 Istio 成为 CNCF 毕业项目后的首场社区活动。
- 开场 keynote 宣布 Istio Certified Associate（ICA）认证考试自 11 月 6 日起开放报名。
- 大会首日 keynote 播放了项目更新视频；Lin Sun 与 Faseela K 在第二天 keynote 上领取 CNCF「Chop Wood Carry Water」社区奖。
- 现场最集中的问题只有一个：ambient mesh 何时生产可用——维护者的答复是正在以同等严肃的态度推进。
- 技术议题的高热区集中在 ambient 规模化架构、Istio Identity 安全模型、多集群信任打通，以及用 Argo 在线升级 ambient mesh 的现场演示。
- 大会期间有 4 场外部演讲把 Istio 作为核心话题，覆盖边缘 ingress、锁竞争性能、feature gate 与证书体系。

## 导读

这是一篇社区活动回顾，回答的是「Istio 在 2023 年 KubeCon 北美站上做了什么、社区关心什么」。内容以议程流水为主：Istio Day 的 keynote、最终用户案例、ambient mesh 深度演讲、实操 workshop，以及主会场的 maintainer track、Contribfest 和三方服务网格圆桌。对读者的实际价值不在于技术细节，而在于两点信号：Istio 毕业后的社区活跃度（贡献者奖项、大使名单、认证体系），以及 ambient mesh 的生产可用性仍是唯一被反复追问的问题。

---

### *KubeCon 北美站 Istio 活动速览，地点：芝加哥 McCormick Place*

2023 年 11 月 6 日至 9 日，开源与云原生社区齐聚芝加哥，参加 2023 年最后一场 KubeCon。这场由 Cloud Native Computing Foundation 组织的四天大会，对 Istio 来说是「双倍的快乐」——我们从 4 月欧洲的半天活动，成长为一整天的 co-located event。更让人兴奋的是，Istio Day 北美站是我们成为 CNCF 毕业项目后的第一场活动。

Istio Day 北美站结束后，我们 2023 年的主要社区活动也就收官了。如果你错过了，[Istio Day 欧洲站](https://istio.io/latest/blog/2023/istio-at-kubecon-eu/)在 4 月举办；此外还有我们的 [Virtual IstioCon 2023](https://events.istio.io/) 活动，以及 9 月 26 日在中国上海举办的 [IstioCon China 2023](https://istio.io/latest/blog/2023/istiocon-china/)。

Istio Day 由程序委员会主席 Faseela K 与 Zack Butcher 的开幕 keynote 开场。这场 keynote 特意肯定了贡献者、维护者、release manager 与用户日常的付出，并为顶级贡献者和社区帮手颁了奖。Rob Salmond 与 Andrea Ma 因在 Istio 社区的无私付出受到表彰，过去 6 个月的前 20 名贡献者也被点名。

到场的前 20 名贡献者被请上了台。

开幕 keynote 还宣布 [Istio Certified Associate（ICA）考试](https://www.cncf.io/blog/2023/11/06/introducing-the-istio-certified-associate-ica-certification-for-microservices-management/)自 11 月 6 日起开放报名。

[](https://istio.io/latest/blog/2023/istio-at-kubecon-na/ica.jpg)

我们还播放了一段短视频，许多贡献者、厂商与最终用户在片中祝贺我们完成 CNCF 毕业。

keynote 之后是来自 DevRev 的 Kush Trivedi 与 Khushboo Mittal 的[最终用户演讲](https://www.youtube.com/watch?v=Uk0k8uhdyaA)，讲他们如何使用 Istio。

> 💡 **译注**：ambient mesh 是 Istio 的「无 sidecar」数据面模式，它把 L4 能力下沉到节点级的 ztunnel、把 L7 能力交给按需部署的 waypoint proxy。之所以整场大会都在追问它「何时生产可用」，是因为它响应的是 Istio 最实际的成本痛点——每个 Pod 一个 sidecar 带来的资源开销与升级耦合。理解这一点，才能读懂后文为什么「为规模而设计 ambient」这类演讲会成为焦点。接下来是大家期待已久的 John Howard 的[为规模而设计 ambient](https://www.youtube.com/watch?v=S39yo6ZJ4iM)，在社区里引发了不少有趣的讨论。还有一场很有意思的演讲展示了 Lilt 与 Intel 的合作：[用 Istio 扩展 AI 驱动的翻译服务](https://www.youtube.com/watch?v=jFJyLbHros0)。

再往后是另一场[来自 Intuit 的最终用户演讲](https://www.youtube.com/watch?v=Xe38vEygOqk)，Karim Lakhani 讲解了 Intuit 现代化的 SaaS 平台如何部署包括 Istio 在内的多个云原生项目。当 Mitch Connors 与 Christian Hernandez 在[一个公开可访问的真实站点上用 Argo 现场演示升级 Istio ambient mesh](https://www.youtube.com/watch?v=o71PJAqy4P8)时，观众非常兴奋——那个站点还挂着公开可访问的可用性监控。

Istio Day 的议程排得满满当当。

后续的演讲更聚焦安全：微软的 Jackie Elliot 深入探讨了 [Istio Identity](https://www.youtube.com/watch?v=QjmUDNXyckQ)；接着是 Speedscale 的 Kush Mansing 的闪电演讲，展示[用任意代码运行服务](https://www.youtube.com/watch?v=G6Y9JLnej0o)对 Istio 的影响。还有来自华盛顿大学博士生 Xiangfeng Zhu 的[闪电演讲](https://www.youtube.com/watch?v=lHUXvtSWdtQ)，他展示了一个用于分析与预测 Istio 性能开销的工具。

[Kiali 维护者](https://www.youtube.com/watch?v=MX-Sym2EkGI) Jay Shaughnessy 与 Nick Fox 的演讲非常有意思，展示了用 Kiali 更好地调试 Istio 用例的多种进阶方法。来自 Zeta 的 Ekansh Gupta 与来自 Reskill 的 Nirupama Singh 带来了另一场[最终用户演讲](https://www.youtube.com/watch?v=dl0sESwwm9c)，讲解他们生产环境中升级 Istio 的最佳实践。

Istio 多集群永远是热门话题，来自 AWS 的 Lukonde Mwila 与 Ovidiu 在[在多集群网格之间打通信任](https://www.youtube.com/watch?v=FIVmVIJlLVw)这场演讲中讲得非常到位。

我们还办了[一场与 Istio TOC 成员的互动圆桌](https://www.youtube.com/watch?v=PEUiL2BPXds)，观众提了很多问题，讨论的上座率也证明了 Istio 持续的人气。Istio Day 以 Solo.io 的 Christian Posta 与 Jim Barton 的[一场精彩的 ambient mesh 入门 workshop](https://www.youtube.com/watch?v=SyjBSM-3dOY)收尾，这正是全场观众都在期待的热门话题。

所有演讲的幻灯片可以在 [Istio Day NA 2023 议程](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/istio-day/#thank-you-for-attending)里找到。

来自 DevRev 的 Kush Trivedi 与 Khushboo Mittal 在台上。

我们在大会上的存在感并不止于 Istio Day。KubeCon + CloudNativeCon 首日 keynote 以 Mitch Connors 的项目更新视频开场。同样令我们自豪的是，我们的两位贡献者 Lin Sun 与 Faseela K 拿下了 CNCF 社区颇具分量的[「Chop Wood Carry Water」奖](https://www.cncf.io/announcements/2023/11/08/cloud-native-computing-foundation-announces-2023-community-awards-winners/)，由 CNCF CTO Chris Aniszczyk 在第二天 keynote 上颁发。

「Chop Wood Carry Water」获奖者 Faseela K 与 Lin Sun（左起第二、第三位）。

我们的一些维护者与贡献者也进入了 CNCF 2023 秋季大使名单，比如 Lin Sun、Mitch Connors 与 Faseela K。

CNCF 大使合影。这张照片里有很多 Istio 维护者！

[Istio 的 KubeCon maintainer track 演讲](https://sched.co/1R2tA)由 TOC 成员 John Howard 与 Louis Ryan 主讲，获得了极大关注，他们讲了 Istio 当前正在推进的工作与未来路线图。演讲中描述的技术，配上现场的听众规模，恰恰说明了 Istio 为什么仍是业界最流行的服务网格。

KubeCon NA 2023 上的 Istio maintainer track 演讲。

由 Lin Sun、Eric Van Norman、Steven Landow 与 Faseela K 带来的 [Contribfest 动手开发与贡献 workshop](https://sched.co/1R2q7/)也广受好评。看到这么多人对为 Istio 做贡献有兴趣，并在 workshop 结束时提交了自己的第一个 pull request，真的很棒。

KubeCon NA 2023 上的 Contribfest Istio Workshop。

一场备受期待的圆桌讨论[「服务网格的战斗伤疤：技术、时机与取舍」](https://sched.co/1R2ts)，由三个 CNCF 服务网格项目的维护者共同主持，现场座无虚席，讨论非常热烈。

KubeCon NA 2023 上的 Service Mesh Battle Scars 圆桌。

Istio 在其他多场 KubeCon 演讲中也成为热议话题。以下是我们注意到的一部分：

- [推向边缘：用 Istio 与 K8gb 构建全球分布式 ingress](https://sched.co/1R2o5/)
- [深入底层：探究 Istio 的锁竞争及其对 Expedia 计算平台的影响](https://sched.co/1R2uV)
- [用 feature gate 理清你的服务网格](https://sched.co/1R2v6)
- [服务网格中证书的种种风味：为何与如何](https://sched.co/1R2wC)

Istio 在项目展区有一个展台，被问得最多的问题集中在 ambient mesh 何时生产可用。

Istio 展台前的交流。

我们很高兴，欧洲站展台上那个主要问题——CNCF 毕业的时间表——已经有了答案；我们也向所有人保证，我们正以同等严肃的态度推进 ambient mesh。

我们的许多成员与维护者在展台提供支持，帮我们回答了用户的所有问题。

展台上的成员与维护者。

展台另一个亮点是由 Microsoft、Solo.io、Stackgenie 与 Tetrate 赞助的新款 Istio T 恤，欢迎大家来拿！

新一批 Istio T 恤。

我们要衷心感谢白金赞助商 Google Cloud 对 Istio Day 北美站的支持！最后同样重要的是，感谢 Istio Day 程序委员会全体成员的努力与支持！

[2024 年 3 月巴黎见！](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/istio-day/)

---

## 总结

- **毕业后的第一场大会**：Istio Day 从半天扩到全天，加上 ICA 认证开放报名、两位贡献者获 CNCF 社区奖、多人进入秋季大使名单，构成一组可观察的社区健康度信号。
- **ambient mesh 是唯一悬念**：无论 keynote、展台还是 workshop，问题都指向「何时生产可用」；「为规模而设计 ambient」与 Argo 现场升级演示则是在用工程证据回应这个悬念。
- **值得回看的四场技术演讲**：ambient 规模化架构（John Howard）、Istio Identity（Jackie Elliot）、多集群信任打通（Lukonde Mwila / Ovidiu）、用 Kiali 调试 Istio（Jay Shaughnessy / Nick Fox）。
- **注意主体区分**：本文是项目社区的活动回顾，谈的是议程与社区动向，不含 ambient mesh 的具体版本号或 GA 日期——这类信息应以 Istio 官方发布公告为准。
