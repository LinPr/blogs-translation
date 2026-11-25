# 在火山口起舞：Kubernetes 安全流程详解

> 原文标题：Dancing at the Lip of a Volcano: The Kubernetes Security Process - Explained
> 原文链接：https://kubernetes.io/blog/2017/05/kubernetes-security-process-explained/
> 发布日期：2017-05-18
> 原文作者：Brandon Philips（CoreOS）、Jess Frazelle（Google）

---

## 核心要点

- 常规发布全程在公开仓库里进行，安全发布则必须反过来：在修复可用之前不能让潜在攻击者看到细节，因此需要一条独立的发布通道。
- Kubernetes 为此建立了 Product Security Team（PSC）与安全发布流程，每个安全事件由一名 lead 统一协调与外部披露方的沟通。
- 严重级别用 CVSS v3.0 计算，把「多快发版」这个判断从主观争论变成可比较的分数，假期或人力紧张时据此调整节奏。
- 四条硬指标：24 小时内响应报告者并组建修复团队、7 天内向用户披露即将发布的修复、14 天内向厂商发出预告、21 天内发布修复。
- 这套流程的前提是 Kubernetes 已有 1200+ 贡献者、上百万行代码的规模——没有流程，安全修复的协调成本会吞掉修复本身。

## 导读

这篇文章回答一个看似矛盾的问题：Kubernetes 的日常开发完全透明，为什么安全修复却不能透明？两位作者（CoreOS 的 Brandon Philips 与 Google 的 Jess Frazelle）给出的答案是节奏不同——常规发布按计划走，安全发布必须加速，而且在补丁可用之前要保密。文章交代了 Product Security Team 的职责、用 CVSS v3.0 量化严重级别的做法，以及四条以「披露日起算」的时限承诺。读完你能理解开源项目在「透明」与「负责任披露」之间如何划线，也能看到一套安全响应流程里真正起作用的不是文档，而是事先约定好的时间预算。

---

跑在服务器上的软件，正支撑着世界上越来越多的商业、通信与物理基础设施。而这些系统几乎全都连着互联网，这意味着关键的安全更新必须被快速交付。作为软件开发者与 IT 从业者，我们常常发现自己就在火山边缘起舞：要么因为一个在我们修好之前就被利用的安全漏洞而坠入岩浆、化为乌有，要么因为应对安全漏洞的流程不给力而从山侧滑落。

Kubernetes 社区相信，我们可以用一套以 Kubernetes 为地基的方案，帮助各个团队在这座火山上重新站稳脚跟。而这套地基的岩床，要求我们有一个流程，能够快速地确认、修补并向不断壮大的 Kubernetes 用户社区发布安全更新。

Kubernetes 有 1200 多名贡献者和[超过一百万行代码](https://www.openhub.net/p/kubernetes)，每一次发布都是一项浩大的工程，由勇敢的志愿[发布经理](https://github.com/kubernetes/community/wiki)承担。这些常规发布完全透明，整个过程都在公开场合进行。但安全发布必须以不同的方式处理，以便在修复交付给用户之前，让潜在攻击者一直蒙在鼓里。

我们从其他开源项目汲取灵感，制定了 [**Kubernetes 安全发布流程**](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-release/release.md)。与按计划进行的常规发布不同，安全发布必须按加速的时间表交付，为此我们成立了 [Product Security Team](https://git.k8s.io/security/security-release-process.md#product-security-committee-psc) 来处理这一流程。

这个团队会迅速选出一名 lead 来协调工作，并管理与漏洞披露方以及 Kubernetes 社区之间的沟通。安全发布流程还以文档形式规定了如何用 [Common Vulnerability Scoring System（CVSS）Version 3.0 Calculator](https://www.first.org/cvss/calculator/3.0) 衡量漏洞的严重程度。这一计算结果有助于在遇到假期或开发者带宽有限时，就发布节奏作出决策。把严重程度的判定标准公开透明，我们就能更好地设定预期，并在事件期间守住关键时间线——我们力求做到：

- 在 24 小时内响应报告漏洞的个人或团队，并组建一支负责修复的开发团队
- 在披露后 7 天内向用户告知即将发布的修复
- 在披露后 14 天内向厂商提供提前通知
- 在披露后 21 天内发布修复

下图把这四条时限摊在一条时间轴上——它们全部以「披露日」为原点起算，而不是以「我们开始修」为原点：

{{< figure src="/images/posts/kubernetes/157-kubernetes-security-process-explained/01-timeline.svg" caption="安全发布流程的四条时限承诺：从披露日起算，24 小时内响应并组队、7 天内告知用户、14 天内通知厂商、21 天内发布修复。" >}}

> 💡 **译注**：为什么安全流程要用 CVSS 分数而不是「严重 / 一般 / 轻微」这样的标签？因为发布节奏需要的是一个可比较、可审计的连续刻度。CVSS v3.0 把攻击向量、复杂度、权限要求、影响范围这些维度折算成一个 0–10 的分数，团队据此可以说「7.5 分走 21 天通道，9.8 分走加速通道」，而不是每次开会重新吵一遍这次算不算严重。分数同时也是一个对外承诺的锚点：用户看到分数就知道自己该多快升级。

随着我们[持续加固 Kubernetes](https://lwn.net/Articles/720215/)，安全发布流程将帮助确保 Kubernetes 继续成为互联网级计算的安全平台。如果你想进一步了解安全发布流程，请在 YouTube 上观看 KubeCon Europe 2017 的[演讲](https://www.youtube.com/watch?v=sNjylW8FV9A)，并配合[幻灯片](https://speakerdeck.com/philips/kubecon-eu-2017-dancing-on-the-edge-of-a-volcano)一起看。如果你想进一步了解 Kubernetes 中的认证与授权，以及 Kubernetes 集群安全模型，可以考虑加入 [Kubernetes SIG Auth](https://github.com/kubernetes/community/blob/master/sig-auth/README.md)。我们也希望在下一次 Kubernetes 社区活动上见到你：5 月 31 日与 6 月 1 日在旧金山举办的 [CoreOS Fest 2017](https://coreos.com/fest/)，届时会有与安全相关的演讲和圆桌讨论。

作为对 Kubernetes 社区的感谢，使用优惠码 k8s25code 或通过这个[七五折专属链接](https://coreosfest17.eventbrite.com/?discount=k8s25code)，可以获得 CoreOS Fest 的 25% 折扣，今天就注册 CoreOS Fest 2017。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目

---

## 总结

- 「透明」与「安全」在开源项目里不是同一件事：常规发布可以全程公开，安全修复必须在补丁就绪前保密，否则等于提前给攻击者发通知。
- 这套流程真正约束的是时间，而不是技术：24/7/14/21 天四道闸门，把「尽快」变成了可以对外承诺、也可以事后复盘的指标。
- CVSS 的价值在于把严重级别外置成一个公开标准，减少内部争论，也让用户能自行判断升级紧迫性——这是流程能跑快的前提。
- 单点负责人（lead）是流程的核心机制：安全事件最大的成本不是写补丁，而是多方沟通与信息同步，没有明确的 lead 就会拖。
- 局限也要看清：四条时限都是「披露后」起算，而披露本身由报告者与 PSC 协商决定，因此实际修复窗口可能远早于此；另外这条通道只覆盖 Kubernetes 本身，发行版与上层组件的响应节奏需要各自评估。
