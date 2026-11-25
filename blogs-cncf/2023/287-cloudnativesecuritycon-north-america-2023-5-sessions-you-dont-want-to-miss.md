# CloudNativeSecurityCon North America 2023：5 个不该错过的议题

> 原文标题：CloudNativeSecurityCon North America 2023: 5 sessions you don’t want to miss!
> 原文链接：https://www.cncf.io/blog/2023/01/04/cloudnativesecuritycon-north-america-2023-5-sessions-you-dont-want-to-miss/
> 发布日期：2023-01-04

---

## 核心要点

- CloudNativeSecurityCon North America 2023 从 KubeCon 的同址活动升级为**独立两天大会**，2023 年 2 月 1–2 日在西雅图举办。
- 议程共 72 场，覆盖从入门到专家的全部经验层级，主题包括架构与策略、安全软件开发、供应链安全、身份与访问、取证等。
- 官方点名的 5 场里，两场直指供应链（GitBOM 的构件依赖图、Yahoo 用 Grafeas + Sigstore + Screwdriver + Kyverno + Anchore 的大规模方案），一场讲用 OPA 做自愈式 GitOps，一场讲应用安全如何转化为业务价值，一场复盘 7 起真实云泄露事件。
- 数字背景：85% 的云原生社区成员认为安全现代化对所在组织的云原生部署「非常重要」；76% 的 CIO 预计未来一年自己在网络安全上的参与度会上升，51% 表示当前角色完全围绕安全管理。
- 2023 年 1 月 13 日前注册最多可省 200 美元；两天的主题演讲（PST 8:55–10:30）会直播，免费直播注册 1 月开放。

## 导读

这是一篇大会预热文，但它选择议题的逻辑本身就是一份「2023 年初云原生安全在关心什么」的采样：供应链相关的占了两席，且都不再停留在「生成 SBOM」，而是转向「构件依赖图由构建工具产出」和「大规模自动化验证」；策略侧则从「用 OPA 拦」推进到「用 OPA 让部署自愈」。如果你不打算去西雅图，也可以只把 5 段摘要当成一份阅读清单——每一段都对应一个可以立刻在自己集群里试的方向。

---

CloudNativeSecurityCon 一直是 KubeCon + CloudNativeCon 最受欢迎的同址活动之一，我们也从社区听到希望这个主题有更多内容。因此我们决定把 CloudNativeSecurityCon North America 变成一个**独立的两天活动**，于 2023 年 2 月 1–2 日在华盛顿州西雅图举办。

云原生安全对开源生态的成功至关重要。近来几起高关注度的攻击，让从开源开发者到 CIO 的每个人都更加关注安全。根据我们的[云原生安全微调查](https://www.cncf.io/wp-content/uploads/2021/10/Cloud-Native-Security-Microsurvey-rev.pdf)，85% 的云原生社区成员认为安全现代化对其所在组织的云原生部署非常重要。同时，近期一项[研究](https://foundryco.com/tools-for-marketers/research-state-of-the-cio/)发现，76% 的 CIO 认为未来一年自己在网络安全上的参与度会上升，而 51% 表示当前角色完全聚焦于安全管理。

CloudNativeSecurityCon North America 的参会者可以从 72 场议题中挑选，覆盖所有经验层级。议题与闪电演讲由资深实践者带来，主题包括架构与策略、安全软件开发、供应链安全、身份与访问、取证等。

- **《是的，应用安全能带来更好的业务价值。听专家怎么说》**——*Larry Carvalho，RobustCloud；Hillary Benson，Gitlab；Kirsten Newcomer，Red Hat；Valentina Alaria，VMware*——云原生技术给了组织更好的工具集，以获得应对业务挑战的敏捷性。这场由行业专家组成的圆桌将给出真实案例，展示企业如何用应用安全实践降低不合规风险并交付创新方案。
- **《GitBOM：为供应链安全提供「收据」》**——*Ed Warnicke，Cisco Systems；Aeva Black，Microsoft*——供应链要求让你头疼？你的「SBOM 扫描器」不停地报误报？你花在证明「这不是误报」上的时间，比修复代码里真实漏洞的时间还多？一定有更好的办法。有的。这场议题将展示一种捕获软件完整构件依赖图的新方式：它不是事后「扫描」出来的，而是构建工具本身的输出。
- **《自愈式 GitOps：用 Argo CD、Helm 和 OPA 实现持续且安全的 GitOps》**——*Upkar Lidder，Tenable*——Argo CD 让社区得以在 K8s 上采用 GitOps。它实现了集群部署的超自动化，但团队如何确保自己不被安全、隐私与合规等要求拖慢？这场议题将讨论如何借助 Open Policy Agent 自动化交付安全合规的部署，并向社区演示一种自愈式 GitOps 的新方法。
- **《如何大规模保障供应链安全》**——*Hemil Kadakia、Yonghe Zhao，Yahoo*——这场议题将展示 Yahoo 用来防御未授权访问、利用已知漏洞、注入恶意软件等攻击的高层系统设计：它集成了 Grafeas、Sigstore、Screwdriver、Kyverno 与 Anchore 等开源工具，用于源码扫描、安全错误配置检测、漏洞管理，并用动态策略保护 K8s 部署。
- **《该做与不该做——从 7 起登上头条的安全事件中学到的》**——*Maya Levine，Sysdig*——云安全事件是怎么发生的？错误配置、暴露的 API、加密劫持等等。攻击者的动机没怎么变，但手法已经适配了新技术。作为防御方，你也必须适应。这场议题将逐一复盘 7 起真实的云泄露事件，讨论哪里出了问题、为什么值得关注，以及你可以怎么做才不会出现在类似的名单上。

完整的 CloudNativeSecurityCon 2023 议程请见[日程表](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/program/schedule/)。

**注册 CloudNativeSecurityCon North America**

在 2023 年 1 月 13 日前[注册](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/program/schedule/)最多可省 200 美元。

主题演讲将在 2 月 1 日和 2 日两天的太平洋时间 8:55–10:30 直播。免费的直播注册将于 1 月开放。

> 💡 **译注**：为什么供应链议题会占掉两个席位？因为 SBOM 在实践中撞上了一堵墙：扫描器只能看到「装了什么」，看不到「它是怎么被构建出来的」，于是误报与漏报同时存在，团队陷入「自证清白」的循环。GitBOM 的切入点是换数据来源——让构建工具在编译时直接吐出构件依赖图，相当于把证据从「事后取证」变成「出厂附带」。Yahoo 那场则是另一个极端：不追求单一方案，而是把 Grafeas（元数据）、Sigstore（签名）、Screwdriver（构建）、Kyverno（准入）、Anchore（扫描）串成一条链。两场放在一起看，正好是「换范式」与「拼装现有工具」两条路线的对照。

---

## 总结

- **会本身**：CloudNativeSecurityCon 从同址活动变成独立两天大会（2023 年 2 月 1–2 日，西雅图），72 场议题，说明云原生安全已经撑得起独立议程。
- **供应链是主线**：5 场里有 2 场聚焦供应链，且方向从「生成 SBOM」转向「让构建过程产出可验证的依赖图」与「大规模自动化校验」。
- **策略的下一步是自愈**：OPA 的角色从「拦截不合规部署」演进为「自动修正到合规状态」，与 Argo CD 的 GitOps 循环结合。
- **只剩复盘与业务价值两场偏「软」的议题**：一场从 7 起真实泄露事件倒推防御要点，一场讨论应用安全如何转成业务指标——这类内容往往是落地时最难推动的部分。
- **实用信息**：1 月 13 日前注册省 200 美元；主题演讲免费直播，无需线下参会也能看。
