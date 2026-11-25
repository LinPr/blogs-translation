# 首届 CloudNativeSecurityCon 北美站的 Capture the Flag 攻防赛

> 原文标题：Capture the flag games at the inaugural CloudNativeSecurityCon North America hosted by CNCF and ControlPlane
> 原文链接：https://www.cncf.io/blog/2023/02/17/capture-the-flag-games-at-the-inaugural-cloudnativesecuritycon-north-america-hosted-by-cncf-and-controlplane/
> 发布日期：2023-02-17

---

## 核心要点

- 首届独立举办的 CloudNativeSecurityCon 北美站上，CTF 比赛在 2,500 个节点的真实基础设施上跑起多个 Kubernetes 集群，集群按生产标准配置、跑在专用隔离账号里。
- 比赛不按段位分组：非安全工程师与资深从业者同场，目的是给所有人一个安全的练手空间，把攻防经验带回日常工作。
- 赛题由 ControlPlane 的攻防安全与工程团队设计，路径覆盖从容器逃逸、多阶段提权到浅层管理员配置错误。
- 最终 27 支队伍参赛，共夺取 69 个 flag；来自 WithSecure 的 Mohit Gupta 单人作战、以惊人速度拿下 7 个 flag，成为全场焦点。
- CNCF 明确会继续在 KubeCon + CloudNativeCon 欧洲站与北美站的安全村（Security Village）赞助并举办 CTF。

## 导读

这篇文章是一份赛后回顾，但它透露出一个值得注意的判断：云原生安全的「实战演练」正在从本地虚拟机走向真实集群。CTF 的环境由 2,500 个节点、多个 Kubernetes 集群构成，玩家面对的是跑在隔离账号里的、尽量贴近生产的配置——这正是它比本地 VM 更有紧迫感的原因。文章介绍了赛事的组织思路、赛题的难度梯度、参赛数据与获奖者。想了解云原生安全该怎么练手、以及 CTF 这种形式能给你带来什么的读者，可以从中得到答案。

---

首届独立举办的 [CloudNativeSecurityCon 北美站](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/)与往届依附于 KubeCon + CloudNativeCon 的场次略有不同。云原生安全社区从开发与工程的各个谱系汇聚到一起，参加 Capture the flag（CTF）比赛，并统一他们从安全鸿沟两侧对云原生系统与配置的理解——而弥合这条鸿沟正是本次活动的核心目标。

这些 CTF 比赛的用意，是让非安全工程师与资深从业者站在同一起跑线上，为参会者提供一个安全的空间去学习并打磨云原生安全技能，从而获得可以带回日常工作的实践经验。

为此，CTF 的基础设施尽可能贴近真实——集群在专用的隔离账号中拉起，并按尽可能接近生产环境的标准进行配置。这种对真实世界基础设施、配置与场景的重视，为 CTF 带来了一种在本地虚拟机上玩所无法比拟的紧迫感。

在幕后，这场 CTF 由一组庞大的 2,500 个节点支撑，运行多个 Kubernetes 集群，以确保这场持续一整天的 Cloud Native Capture the Flag 能直接为玩家提供基础设施。活动一如既往地请出了 CNCF 的经典 8-bit 反派——Dread Pirate Captain Hashjack！

> 💡 **译注**：把「生产级」基础设施搬进 CTF 是关键设计选择。本地 VM 里出的错没有代价，玩家容易走「试到对为止」的路子；而在真实集群里，权限边界、网络策略、准入控制器都在生效，玩家必须先形成正确的攻击假设再动手——这才是工作中真正需要的能力。

在组织方与活动志愿者的支持下，参会者得以完成指定挑战、夺取 flag，把从活动演讲中听到的内容连接并应用起来，练就更锐利的安全实战技能。

正如孙子那句常被误引的名言所说：「场景定义赛局，策略赢得胜利」——而我们的场景由 ControlPlane 的攻防安全与工程团队生成，他们是 Kubernetes 与云原生安全领域身经百战的实战者。

参会者的投入程度非常可观：他们与那些刻意制造混乱、常常一分为三的诡异容器与集群配置路径激烈搏斗，赛题范围从容器逃逸到多阶段提权，中间还夹杂着浅层的管理员配置错误。现场几乎所有人都完成了自己尝试的场景，还有不少人一路打到最终那道三 flag 的终极关卡——这本身就证明了在场者的兴趣与好奇心。

赛果统计：共 27 支队伍参赛，累计夺取 69 个 flag。恭喜来自 WithSecure 的 Mohit Gupta，他单枪匹马、以惊人速度在创纪录的时间内拿下 7 个 flag。

同样向所有参赛者致意，包括 [Greg Castle](https://twitter.com/mrgcastle) 与 [GKE](https://cloud.google.com/kubernetes-engine) 安全团队、[Jay Beale](https://twitter.com/jaybeale)（他与 [Inguardians](https://www.inguardians.com/) 一起运营 [DEFCON K8s CTF](https://forum.defcon.org/node/241019)），以及 [Isovalent](https://isovalent.com/) 的 Field CTO [Duffie Cooley](https://twitter.com/mauilion)——游戏的长期合作者与玩家们的导师。

组织方很高兴看到参赛者享受这场比赛、在快乐中学到东西。CNCF 将继续在 KubeCon + CloudNativeCon 欧洲站与北美站的安全村（Security Village）赞助并举办 Capture the Flag 比赛。

---

## 总结

- **CTF 的价值在环境保真度**：2,500 节点、隔离账号、生产级配置，让「练习」与「上班」之间的迁移损耗尽量小。
- **赛制的设计意图是拉平起点**：不区分新手与老手，让非安全背景的工程师也能在受控环境里建立攻击者视角。
- **难度梯度覆盖真实威胁面**：容器逃逸、多阶段提权、管理员配置错误——这三类恰好是云原生环境最高频的失陷路径。
- **一个可读的信号**：69 个 flag / 27 支队伍，且「几乎所有人都走完了尝试的场景」，说明题目在可解性与挑战性之间取得了不错的平衡。
- **后续可参与**：想练手的读者可以关注 KubeCon + CloudNativeCon 各站安全村的 CTF，或参考 DEFCON K8s CTF 的题解来复现。
