# KubeCon + CloudNativeCon Europe 2026 同场活动深度解读：CiliumCon

> 原文标题：KubeCon + CloudNativeCon Europe 2026 Co-located Event Deep Dive: CiliumCon
> 原文链接：https://www.cncf.io/blog/2026/03/18/kubecon-cloudnativecon-europe-2026-co-located-event-deep-dive-ciliumcon/
> 发布日期：2026-03-18
> 原文作者：Hemanth Malla、Mahé Tardy（联合主席）、Katie Meinders（Isovalent）

---

## 核心要点

- 2026 年是第七届 CiliumCon，地点回到首届举办地阿姆斯特丹，时间紧随 Cilium 首次提交十周年。
- 活动落在 Cilium v1.19 发布之后不久，多个场次会讲新特性：Microsoft 讲 flow aggregation（1.19 的头部可观测性能力），Roche 讲 DNS 策略通配符支持的扩展。
- 议程主线从「怎么落地 Cilium」转向「怎么用高级特性大规模运营」，覆盖 Tetragon 策略扩展、数百集群的多集群组网、替换传统硬件负载均衡器。
- 全部安排在 3 月 23 日周一下午：开幕致辞 + 5 场技术场次 + 3 场闪电演讲 + Bill Mulligan 关于 Cisco 押注 Cilium 与 eBPF 的主题演讲。
- Cilium 正在把自己定位为 AI 工作负载的网络数据平面，Tetragon 则瞄准运行时安全；安全线贯穿全天（含 DPU 上的硬件加速安全策略）。
- 目标听众是生产环境跑 Kubernetes 的平台与基础设施团队，尤其是正在评估用 Cilium 替换旧 CNI 或硬件负载均衡的团队。

## 导读

CiliumCon 走到第七届，恰好赶上 Cilium 首个 commit 的十周年，也赶上这个项目从「实验性的容器网络方案」变成云原生事实上的 CNI。今年的议程透露出一个信号：社区已经过了「要不要用」的阶段，问题变成了「几百个集群怎么统一管网、Tetragon 策略怎么在大规模下不失控、十年历史的硬件负载均衡器怎么下掉」。这篇是三位组织者的召集说明，讲了给谁办、新在哪、一天怎么排、要不要提前补课。如果你的团队正在做多集群网络或 eBPF 安全，这一天值得排进日程。

---

三年之后，CiliumCon 回到了它起步的地方——阿姆斯特丹的 KubeCon + CloudNativeCon Europe。这将是第七次举办该活动，而它紧随 Cilium 首次提交十周年之后。过去十年间，这个项目从实验性的容器网络项目，演变成了云原生生态事实上的 CNI。

这场活动举办之时，项目正在为下一个十年找到方向：把自身定位为 AI 工作负载的网络数据平面，而 Tetragon 则准备重新定义运行时安全格局。

## 谁最适合参加这场活动？

在生产环境运行 Kubernetes 的平台工程师与基础设施团队会从 CiliumCon 收获最多——尤其是那些在管理多集群环境、处理大规模安全策略，或者正在评估用 Cilium 替换遗留网络硬件、其他 CNI 的团队。

CiliumCon 2026 还有一条很强的安全线贯穿其中，从基于 Tetragon 的按工作负载策略执行，到 DPU 上的硬件加速安全策略。

## 今年有什么新的、不一样的地方？

议程反映了生态的成熟：演讲主题已经从「我们怎么采用 Cilium」推进到「我们怎么用高级特性把它大规模跑起来」。话题包括扩展 Tetragon 策略、横跨数百个集群的多集群组网，以及替换遗留的硬件负载均衡器。

这场活动还紧接在 Cilium 最新版本（v1.19）发布之后，多个场次会涉及其最新特性与升级。Microsoft 会讲解 flow aggregation——1.19 的头部可观测性能力之一；Roche 则会讨论扩展后的 DNS 策略通配符支持。

> 💡 **译注**：这里的「替换硬件负载均衡器」不是一句豪言，而是 Cilium 的架构决定的。Cilium 用 eBPF 在内核里做 L3/L4 转发与 L7 策略，配合 BGP 或 L2 announcement 把 Service IP 通告出去，就能让外部流量直接进入节点，不必再经过 F5/A10 这类专用设备——省掉的不只是设备成本，还有「集群里改了 Service，负载均衡那边还得有人同步」这条人工链路。这也是为什么今年议程里「大规模运营」比「怎么上手」更受关注：真正难的是迁移路径和爆炸半径。

## 这一天会是什么样？

Cilium 与 eBPF 社区将在 3 月 23 日周一下午聚在一起，由联合主席 Mahé Tardy 与 Hemanth Malla 的开幕致辞开场。之后有来自项目维护者与终端用户的五场技术场次，以及三场聚焦新特性与高级配置的闪电演讲。

我们还会听到 Bill Mulligan 的主题演讲，讲为什么 Cisco 正在大力押注 Cilium 与 eBPF，以及 Tetragon 如何在多云世界里重新定义网络、安全与可观测性。

## 我需要提前做功课吗？

无论你是资深实践者还是刚入门，对 Kubernetes 网络与容器编排有基本理解，都会帮你从场次里收获更多。

如果你是 eBPF 新手，有一些不错的资源：*eBPF 纪录片* 讲了这项技术为什么是游戏规则改变者的完整来龙去脉；儿童向的 eBPF 入门读物 *Buzzing Across Space* 是一个有趣的开场；Liz Rice 的 *Learning eBPF* 则是一份全面的指南。

如果打算重点跟 Tetragon 与多集群场次，对基于 eBPF 的安全工具与服务网格概念有一些了解会有帮助——但这不应该成为门槛。如果你想在活动前动手实践，可以看看 Cilium 的动手实验，或者读一读 *Cilium: Up and Running*。

## 找到你的社区！

CiliumCon 为 Cilium 社区提供了一个在 KubeCon 喧嚣之外聚在一起的专属空间，把终端用户、贡献者与维护者放进同一个房间，分享生产环境里真正有效的做法。

来自 Roche、Etraveli Group、Ledger、SUSE 等组织的终端用户演讲，印证了这是一个经过真实世界检验的项目。来自贡献者与维护者的演讲，则帮助社区成员跟上快速演进的进展。

两者合在一起，这场活动帮助新采用者向有经验的实践者学习，也让贡献者直接拿到「社区最需要什么」的反馈。

[别忘了注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/) KubeCon + CloudNativeCon Europe 2026。

## 总结

- **十周年是一个分水岭**：从首个 commit 到「事实上的 CNI」，Cilium 的讨论重心已经从「能不能用」变成「怎么在数百集群规模上稳定运营」。
- **v1.19 的可观测性是真话题**：flow aggregation 直指 eBPF 数据平面长期被诟病的「数据量太大、看不清」问题，这是从「能抓」到「能分析」的一步。
- **替换硬件负载均衡是最大变量**：它牵动的不是技术选型，而是组织结构——网络团队与平台团队的职责边界会因此改变。
- **安全线越来越具体**：从 Tetragon 的策略执行到 DPU 上的硬件加速，安全不再是附加模块，而是数据平面的一部分。
- **AI 工作负载的定位是战略叙事**：把 Cilium 说成「AI 的网络数据平面」，意味着接下来的性能与可观测性优化会围绕大流量、低延迟的推理场景展开。
- **准备建议务实**：不需要精通 eBPF，但了解 Service/Ingress 与 netfilter 的基本机制，能让大部分场次从「听名词」变成「听懂取舍」。
