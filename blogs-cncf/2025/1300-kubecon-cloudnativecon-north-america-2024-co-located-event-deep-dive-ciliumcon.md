# KubeCon + CloudNativeCon North America 2025 同场活动深度解读：CiliumCon

> 原文标题：KubeCon + CloudNativeCon North America 2025 Co-Located Event Deep Dive: CiliumCon
> 原文链接：https://www.cncf.io/blog/2025/09/22/kubecon-cloudnativecon-north-america-2024-co-located-event-deep-dive-ciliumcon/
> 发布日期：2025-09-22

---

## 核心要点

- CiliumCon 已是第六届：首届于 2023 年在阿姆斯特丹的 KubeCon + CloudNativeCon Europe 期间举办，本届为 11 月 10 日 9:00–12:30 EST 的半天议程。
- 议题范围从 Cilium 本身扩展到 Hubble 与 Tetragon，并埋了「为 AI 负载扩展网络」的伏笔。
- 半天里有 6 场技术分享、Liz Rice 的主题演讲，以及一场「现场修一个 Cilium bug」的闪电演讲。
- 分享覆盖 CiliumEndpointSlice 在 AKS 上解锁更高规模、SeatGeek 90 天上线 Cilium Mesh、ESnet 的 IPv6-first Kubernetes、Google 的多集群安全策略。
- 参会门槛不高：熟悉 Kubernetes 网络与容器编排即可，eBPF 新手可从纪录片与入门读物补课。

## 导读

CiliumCon 是 Cilium 与 eBPF 社区一年一度的线下聚会，2025 年随 KubeCon + CloudNativeCon North America 来到亚特兰大，也是这个同场活动的第六届。两位联合主席 Bill Mulligan 与 Hemanth Malla 在这篇问答里交代了议程设计思路：为什么今年的重点从「Cilium 是什么」转向「十年生产实践里它到底解决了什么」，以及为什么 DNS 策略、多集群安全、IPv6-only 集群这些偏运维的题目会占据大半时间。文末还列出参会前的「预习清单」——如果你打算去现场听那场在 BPF SNAT 的 LRU 淘汰策略里找 bug 的分享，最好先把内核编程和 NetworkPolicy 的基本概念捡回来。

---

[CiliumCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/ciliumcon/?ajs_aid=b4cbcea8-db3a-48a5-b9ca-81b8469a1e6a) 始于 2023 年在阿姆斯特丹举办的 KubeCon + CloudNativeCon Europe，今年将是我们第六次举办。和 Cilium 本身一样，这个活动自诞生以来规模显著增长，从最初的关注点扩展到如今也涵盖 Hubble 与 Tetragon。或许还会有些向「为 AI 需求扩展网络」致意的内容。

## 你希望参会者从这个活动里带走什么？

CiliumCon 是 Cilium 与 eBPF 社区聚在一起分享真实世界经验、彼此学习的地方。在这里，你能见到一整年里和你协作或关注的 GitHub 账号背后的真人——谁知道呢，说不定你还能带走一只 eBee。

平台团队能带走的，是从在生产环境落地 Cilium Mesh、到高级 DNS 策略管理、再到多集群安全策略与运行 IPv6-only Kubernetes 集群的完整知识。资深贡献者会了解到「在内核里解析 DNS 到底可不可行」，而所有人都会一起把 Cilium 的热度炒起来。

## 今年有什么新的、不一样的东西？

今年我们在庆祝 Cilium 走过近 10 年！随着项目成熟，我们终于能展示十年生产落地的经验。参会者将听到：CiliumEndpointSlice 如何帮助 Microsoft 在 AKS 上解锁更高规模；SeatGeek 如何用 Cilium Mesh 在 90 天内从零走到生产；ESnet 开创性的 IPv6-first Kubernetes 部署；以及 Google 用 Cilium、Tetragon 和 Hubble 构建的多集群网络安全策略。我们还会深入探讨内核级 DNS 解析的改进，并学习如何解决 Cilium 基于 BPF 的 SNAT 及其 LRU 淘汰策略中一个真实存在的 bug。

> 💡 **译注**：CiliumEndpointSlice 之所以能「解锁规模」，关键在于它改变了控制面与数据面之间的通信方式。原本每个 Cilium agent 都要 watch 集群里全部 CiliumEndpoint 对象，节点数上万时 apiserver 的 watch 压力与内存占用会先崩；CES 把同 namespace 的 endpoint 打包成少数几个 slice 对象，agent 只 watch 自己需要的 slice，watch 数量随节点数增长的曲线被压平。AKS 这类托管集群节点规模大、租户密集，正是这个优化收益最明显的地方。

## 这一天会是什么样？

Cilium 与 eBPF 社区将在 11 月 10 日（周一）9:00 至 12:30 EST 共度半天。开场由议程委员会联合主席 Bill Mulligan 与 Hemanth Malla 致辞，随后是 6 场技术分享，以及 Liz Rice 一场覆盖更广泛社区方向与愿景的主题演讲。收尾部分是一场「动手修 Cilium bug」的实用闪电演讲，以及关于如何在 KubeCon + CloudNativeCon 余下时间里继续参与 Cilium 社区的闭幕致辞。

## 我需要先做点功课吗？

熟悉 Kubernetes 网络概念与容器编排，能让你从技术分享里收获更多。如果你是 eBPF 技术的新手，我们建议先复习内核编程与网络策略的基础。不错的材料包括：[eBPF 纪录片](https://www.youtube.com/watch?v=Wb_vD3XZYOA)，讲清了这项技术为何是游戏规则改变者的完整来龙去脉；以及面向儿童的 eBPF 入门读物 [*Buzzing Across Space*](https://ebpf.io/books/buzzing-across-space-illustrated-childrens-guide-to-ebpf.pdf)，可以当有趣的入门。理解多集群部署与服务网格概念也会有帮助，但不该成为门槛。如果你想在会前动手实践，记得看看 Cilium 的 [labs](https://cilium.io/labs/categories/getting-started/)。

## 来认识你的社区！

Cilium 已经快十岁了，今年的 CiliumCon 标志着 eBPF 驱动的基础设施走向成熟的一个里程碑。演讲者们正在你能想象到的最苛刻的生产环境里落地 Cilium——从 60,000 节点的集群到 IPv6-only 的骨干网络。想知道云原生行业如何在规模下解决最复杂的网络与安全挑战，CiliumCon 就是该去的地方。

## 联合主席 Bill Mulligan 的一段话

除了有机会吃到地道的南方菜，我最期待的就是重回 Atlanta Beltline。作为一个骑行爱好者，我很喜欢看到那些不依赖汽车的都市出行支持案例。Atlanta Beltline 已经成为一条把城市串联起来的绿色带——就像 Cilium 把 Kubernetes 集群乃至更远的地方连接起来一样。

---

## 总结

- **这是一个「第六届」的成熟社区活动，不是新产品发布场**：CiliumCon 的议程重点已经转向十年生产经验的复盘，因此选题偏运维细节（DNS 策略、SNAT LRU 淘汰、多集群安全）而非入门科普。
- **覆盖面从 Cilium 扩到 Hubble + Tetragon**：这说明 eBPF 数据面的讨论重心正从「连通性」走向「可观测性 + 运行时安全」，三者共用同一套内核 hook 是它们被放进同一个活动的前提。
- **规模数字是今年最硬的论据**：60,000 节点集群、AKS 上的 CiliumEndpointSlice、ESnet 的 IPv6-only 骨干，说明 eBPF 网络已经从「实验室可行」跨到「超大规模默认选项」。
- **参会准备的门槛是网络基础而非 eBPF 细节**：主办方明确说多集群与服务网格概念「有帮助但不是门槛」，真正需要补的是内核编程与 NetworkPolicy 的基本面。
- **议程只有半天**：9:00–12:30 EST，6 场分享 + 1 场 keynote + 1 场闪电演讲，属于高密度、低成本的同场活动，适合已在用 Cilium 的团队按需挑选。
