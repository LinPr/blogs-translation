# CiliumCon 重返 KubeCon + CloudNativeCon North America 2026

> 原文标题：CiliumCon is back at KubeCon + CloudNativeCon North America 2026
> 原文链接：https://www.cncf.io/blog/2026/10/07/ciliumcon-is-back-at-kubecon-cloudnativecon-north-america-2026/
> 发布日期：2026-10-07
> 原文作者：Joe Stringer（Isovalent at Cisco）、Jordan Rife（Google）

---

## 核心要点

- **CiliumCon** 将于 **2026 年 11 月 9 日（周一）**在盐湖城与 KubeCon + CloudNativeCon North America 同场举办，这是该活动**第八次**举行。
- 今年议程聚焦 AI 与 GPU 负载把 Kubernetes 网络推到设计边界之后暴露的问题：IPv6-only 集群、RDMA 策略、推理流量排障。
- 安全议题的分量明显上升：模型（如 Mythos）正在加快漏洞发现速度，CVE 出现的节奏已快过人工打补丁，**Tetragon** 被定位为运行时检测与响应手段。
- 已公布的具体案例包括 **ESnet**（IPv6-only ClusterMesh）、**OpenAI**（用 eBPF 调试推理负载）、**Datadog**（全舰队 netkit 迁移），以及维护者主讲的 sidecarless mTLS 与多集群网络专题。
- 技术栈是「一套 eBPF 底座、三层能力」：Cilium 管网络、Hubble 管可观测性、Tetragon 管运行时安全，议题都建立在共享底座上而非泛泛谈网络。
- 入门门槛不高：大多数场次只需要 Kubernetes 网络与容器编排的基本功，少数进阶场预设 ClusterMesh、netkit、NetworkPolicy 行为的知识。

## 导读

这是一篇会议预告，但议程本身就说明了 2026 年 Kubernetes 网络的痛点在哪：真正的生产难题都出现在 AI/GPU 负载把网络推到极限之后，它们分别是地址族的切换、数据面的大规模迁移、以及「策略在 RDMA 流量上到底管不管用」。安全线的逻辑同样务实——不是又讲一遍零信任，而是回应「漏洞发现被 AI 加速之后，打补丁的窗口还够不够」，答案是把检测下移到内核运行时。如果你正在评估 CNI 迁移或为 AI 集群做网络设计，这篇能帮你在出发前先把议题与自己手上的问题对齐。

---

记好日程。**11 月 9 日（周一）**，[CiliumCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/ciliumcon/) 在盐湖城的 [KubeCon + CloudNativeCon North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 拉开帷幕。这是活动第八次举办，今年的议程直奔主题：当 AI 与 GPU 负载把 Kubernetes 网络推到它当初并非为此设计的程度，问题就开始出现了。

### 为什么是现在？

AI 与 GPU 负载正在拉扯 Kubernetes 网络，今年 CiliumCon 的议程覆盖的正是规模化之后才开始浮现的那批问题。

安全同样是叙事的一部分。同一批 AI 能力也在改变漏洞发现的节奏——正如 Mythos 这类模型所展示的——CVE 浮出水面的速度可以远超团队手工修补的速度。这让运行时安全被推到台前，而 Tetragon 给了团队在威胁发生当时就能检测并响应的手段。

> 💡 **译注**：「漏洞发现被 AI 加速」并不是说攻击者更聪明了，而是缩短了**从代码合入到公开漏洞**的时延。传统节奏里，维护者的发版周期（周/月）与漏洞公开周期大致匹配；一旦模型能在数小时内扫出可达的缺陷，从 CVE 公开到被利用之间的窗口就会短于你的发版窗口。这正是运行时检测的价值所在——它不依赖「你已经升级了」，而是在被利用的那一刻从内核行为上识别异常。这也解释了为什么 CiliumCon 把 Tetragon 和网络议题放在同一场活动里。

### 这一切从哪里开始

CiliumCon 最初是 2023 年在阿姆斯特丹举办的 KubeCon + CloudNativeCon Europe 上的半日同场活动。它被创建出来的目的，是给不断壮大的 Cilium 社区一个专门的空间去互相连接、分享生产用例、并在大会之外对齐技术路线图。它把最终用户、维护者与贡献者聚到一起，聚焦生产洞见、eBPF 增强与社区协作。

### 为什么值得来 CiliumCon？

没有其他活动能像它一样深入 Cilium、其子项目以及它们的 eBPF 基础。

- **一个栈，一个底座。** 整个 Cilium 技术栈都跑在 eBPF 上：Cilium 负责网络、Hubble 负责可观测性、Tetragon 负责运行时安全。议题是在这个共享底座上逐层展开的，而不是把网络当作一个泛泛的话题来谈。
- **为规模而生。** Cilium 是云原生生态事实上的 CNI；随着负载需求增长，用户需要理解如何在规模下运行它、以及如何处理随之冒出的新问题。

下图是这套栈的关系：

{{< figure src="/images/posts/cncf/1625-ciliumcon-is-back-at-kubecon-cloudnativecon-north-america-2026/01-stack.svg"
    caption="Cilium 技术栈共享同一套 eBPF 内核数据路径：Cilium 提供网络与策略，Hubble 在其上做可观测，Tetragon 在内核层做运行时安全。" >}}

### 议程上有什么

CiliumCon 在 11 月 9 日（周一）全天进行，开场与闭幕由联合主席 Joe Stringer 和 Jordan Rife 致辞。中间时段你会听到来自最终用户与维护者的分享：

- **ESnet** 讲 IPv6-only 的 ClusterMesh
- **OpenAI** 讲用 eBPF 调试推理负载
- **Datadog** 讲全舰队范围的 netkit 迁移
- **维护者主导的技术专场**，主题为 sidecarless mTLS 与多集群网络

### 云原生主题

CiliumCon 与两个云原生主题对齐：**Cloud Native AI** 与 **Security**。

**Cloud Native AI：** 若干场次直接处理 AI 与 GPU 负载特有的网络与安全约束，从 IPv6 地址规划到 RDMA 策略执行，再到推理流量的排障。

**Security：** 安全场次覆盖内核层的策略执行，从无需改动应用即可认证 Pod 流量的 sidecarless mTLS，到 Tetragon 的运行时策略。随着漏洞浮出越来越快、AI 集群需要与其他任何负载同等的隔离，这些内容的重要性只会上升。

> 💡 **译注**：sidecarless mTLS 的关键在于「用不着改应用」。传统 Istio 的 mTLS 靠注入 sidecar 代理来做加密与证书轮换，代价是每 Pod 多一个容器、多一跳；Cilium 把这段加密搬进内核 eBPF 与节点上的 agent，应用容器完全无感。代价是它绑定在内核与底层网络栈上——所以上面的 netkit 迁移和 ClusterMesh 议题并非炫技，它们是这条路线能否在规模下成立的前提。

### 你能带走什么

你会带走一批「许多团队还没撞上」的问题的实用做法，包括：

- 只跑 IPv6 的 Kubernetes
- 大规模 CNI 数据面迁移期间，到底是什么真的会坏
- 对 AI 集群的 RDMA 流量执行网络策略
- 用 eBPF 追踪延迟敏感负载里的丢包

这些收获来自真实生产使用，所以你回家时手里是可以直接落地的策略。

### 谁应该来？

- **在生产中运行 Cilium、Hubble 或 Tetragon 的平台与基础设施工程师。** 你们收益最大，尤其是在权衡 CNI 迁移、或为支持 AI 负载而调整网络的时候。
- **第一次评估 Cilium 的工程师。** 你会得到一份关于采用到底涉及什么的诚实叙述，外加已经解决过同类问题的人给出的技巧。
- **贡献者。** 有机会与维护者面对面。

大多数场次只需要 Kubernetes 网络与容器编排的可用知识。少数更进阶的分享预设你对特定 Cilium 能力（ClusterMesh、netkit、既有 NetworkPolicy 行为）已有了解。新来的人可以先看 eBPF 纪录片、讲 eBPF 的儿童读物《Buzzing Across Space》及其 Cilium 续作《Buzzing Beyond Clouds》，或者 Liz Rice 的 *Learning eBPF*。

### 来和社区见面

在 CiliumCon，用户可以当面告诉维护者生产里什么坏了，维护者也可以解释为什么它要这样工作，而不用等一个 GitHub issue 线程来回拉扯。它同样是新贡献者当面认识维护者的便捷途径——问一个 PR 或一个设计决定，把一直协作的 GitHub handle 与真人对应起来。

**11 月 9 日（周一）上午，来盐湖城的 CiliumCon，作为 [KubeCon + CloudNativeCon North America 2026](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 的一部分。**

[立即注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026)

---

## 总结

- **议程即诊断书**：三个主案例分别对应 IPv6-only 地址族、netkit 数据面迁移、eBPF 调试推理流量——这不是凑议题，而是 AI 集群落地时按顺序会撞上的三道墙。
- **安全线的真正论点是「窗口」**：AI 加快漏洞发现速度后，打补丁的窗口可能短于发版周期，所以重心从「尽快升级」转向「运行时就地检测」，这也是 Tetragon 出现在网络会议上的原因。
- **「一套 eBPF 底座」是理解 Cilium 的关键**：网络、可观测、安全不是三个独立产品，而是同一内核数据路径上的三层能力。评估它时不该分项比价，而要看这个共享底座是否被三条线同时吃满。
- **容易踩的坑**：sidecarless mTLS 免去了 sidecar 的开销与绕行，但它绑定内核与网络栈版本，升级路径要一并规划；netkit 这类数据面变更也不是「改个配置」，Datadog 整场分享的就是迁移中真实会坏的部分。
- **参会建议**：如果目标是评估迁移，优先去 Datadog 的 netkit 场与维护者的多集群场；如果目标是跑 AI 集群，ESnet 的 IPv6-only 与 OpenAI 的推理排障更有直接价值。
- **一句话**：CiliumCon 的第八年，主题已经从「Cilium 怎么用」变成「当网络被 AI 负载逼到极限时，eBPF 这套底座还能撑住什么」。
