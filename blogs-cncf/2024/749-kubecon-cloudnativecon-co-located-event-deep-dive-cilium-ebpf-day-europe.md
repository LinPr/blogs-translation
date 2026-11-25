# KubeCon + CloudNativeCon 同场活动深度解读：Cilium + eBPF Day Europe

> 原文标题：KubeCon + CloudNativeCon co-located event deep dive: Cilium + eBPF Day Europe
> 原文链接：https://www.cncf.io/blog/2024/03/08/kubecon-cloudnativecon-co-located-event-deep-dive-cilium-ebpf-day-europe/
> 发布日期：2024-03-08
> 原文作者：Bill Mulligan（联席主席）

---

## 核心要点

- Cilium + eBPF Day Europe 于 **2024 年 3 月 19 日**在巴黎举行，是 KubeCon + CloudNativeCon Europe 的同场活动（co-located event），联席主席为 Laurent Bernaille 与 Bill Mulligan。
- 议程分成三块：eBPF 的价值（benefits）、eBPF 内部机制（internals，含如何接入 Cilium），以及所谓 eBPF-powered 的真实落地用例。
- 2024 年新增了更多 eBPF 内容与更深入的内核视角，并把 **Linux 与 Windows 在 eBPF 上的收敛**列为最值得关注的交叉方向。
- 受众定位明确：平台工程师收益最大——分布式计算与网络化让「看得见发生了什么」和「保证安全」变成两个不可回避的能力。
- 联席主席推荐了两份行前功课：CNCF 出品的 eBPF 纪录片，以及 Bill Mulligan 写的儿童读物《Buzzing Across Space》。
- eBPF 之所以是构建技术产品与服务的基础构件，是因为它把可观测性与安全直接下沉到了内核层，而不是在用户态再套一层代理。

## 导读

这是一篇典型的同场活动宣传稿，但信息量比预期实在：它给出了议题结构（价值 / 内部机制 / 落地用例）、受众判断（平台工程师）、以及今年相对往年的增量（更多内核视角、Windows 上的 eBPF）。联席主席的回答方式也比较诚实——不夸大讲者阵容，而是直接告诉你「该不该来、来了听什么、来之前补什么」。如果你只在评估这一天的机会成本，读完这几段问答就够了。

---

*2024 年 3 月 19 日，巴黎*

*联席主席：Laurent Bernaille 与 Bill Mulligan*

[Cilium + eBPF Day Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/cilium-ebpf-day/) 将呈现一批最终用户故事，说明这两项技术究竟如何真正改善人们的生活。参会者能看到 eBPF 如何成为技术产品与服务的基础构件，以及它如何塑造整个行业。与此同时，Cilium 项目正在改变组织处理网络可观测性与安全的方式。把两者放到一起，就得到一份从 eBPF 内核编程深入讲解与调试，一路延伸到 Roche Pharmaceuticals 如何把它部署到全球各地药店边缘站点的议程。

## 参加 Cilium + eBPF Day Europe，谁收获最大？

平台工程师很可能从这场同场活动中获益最多。任何正在为构建明天的平台而苦恼的人，都能深入理解为什么 eBPF 值得纳入考虑、以及为什么 Cilium 是其中的关键一环。当一切都是分布式计算、一切都在网络上发生时，能够观测到正在发生什么、并且当然还要保证安全，就变得格外重要。

> 💡 **译注**：为什么平台工程师是这里的目标受众，而不是网络工程师？因为 eBPF 把「观测」和「安全」从旁路设备搬进了内核里的挂钩点：一个 kprobe / tc hook 就能同时拿到连接的五元组、进程上下文和系统调用栈，不需要在应用侧改代码、也不需要额外部署 sidecar。对平台团队来说，这意味着一层能力可以同时服务可观测性和策略执行，而不是两套彼此独立的工具链——这正是「平台」这个角色关心的成本结构。

## 今年有什么新的、不同的？

我们加入了更多 eBPF 内容，包括更深入地看内核。另一个有意思的领域是 Linux 与 Windows 在 eBPF 上的收敛——把这两者结合起来非常吸引人，它承诺了一种一致的方式来管理基础设施，无论它在哪里。

## 这一天会是什么样？

我们把议程拆成了几个板块：eBPF 的价值、eBPF 内部机制（包括如何接入 Cilium），以及我们称为 eBPF-powered 的部分——也就是 Cilium 今天正在解决的所有真实世界用例。

## 我需要提前做点功课吗？

我们有两条（大概有偏见的）建议。第一，先看看我们制作的 [eBPF 纪录片](https://www.youtube.com/watch?v=Wb_vD3XZYOA)，了解这项技术的来龙去脉。第二，Bill Mulligan 写过一本 eBPF 的儿童读物——[Buzzing Across Space](https://isovalent.com/books/children-guide-to-ebpf/)。

*本文由联席主席 Bill Mulligan 撰写，他承认自己期待着与社区一起掰法棍这件事有点俗气！*

行动号召：报名 KubeCon + CloudNativeCon Paris 2024 还不算晚，当然也别忘了参加 DoK Day。全部细节见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)！

## 总结

- **议程结构本身就是一条学习路径**：先讲「为什么值得」建立动机，再讲「内部机制 + 如何接入 Cilium」建立能力，最后用 eBPF-powered 的真实用例验证价值。三段式编排对第一次接触 eBPF 的人是有效入口。
- **Windows 上的 eBPF 是今年的新增信号**：Linux 与 Windows 在 eBPF 上的收敛意味着同一套观测与策略模型有机会跨操作系统复用，这对混合节点集群的平台团队价值最大。
- **受众判断很明确**：这不是给网络工程师的深度协议课，而是给平台工程师的能力评估——你要判断的是「要不要把 eBPF 作为平台的一层基础能力」，而不是「怎么写一个 BPF 程序」。
- **落地案例是这场的差异点**：文章特意点出 Roche Pharmaceuticals 在全球药店边缘站点部署 eBPF，说明这项技术已经越过实验阶段，进入了边缘这类资源受限且运维半径极长的场景。
- **行前功课的门槛很低**：一部纪录片加一本儿童读物，暗示的是这场的开场部分会从零讲起，资深听众可以直接关注内核与 Cilium 集成部分。
