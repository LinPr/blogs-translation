# Kepler 重架构：功耗精度提升，以及一份社区行动号召

> 原文标题：Kepler, re-architected: Improved power accuracy and a community call to action!
> 原文链接：https://www.cncf.io/blog/2026/06/30/kepler-re-architected-improved-power-accuracy-and-a-community-call-to-action/
> 发布日期：2026-06-30
> 原文作者：Niki Manoledaki（Grafana Labs）、Sunyanan Choochotkaew（IBM），CNCF Ambassadors

---

## 核心要点

- 按 IEA《Energy and AI》报告，数据中心 2024 年占全球用电 1.5%，预计到 2030 年翻倍至约 945 TWh，AI 负载是主要推手。
- Kepler 放弃 eBPF，改为只读访问标准 `/proc` 与 `/sys`：权限要求从 `CAP_BPF` + `CAP_SYSADMIN` 降下来，也不再漏掉短命进程，配置可通过一份 Helm values 完成。
- 功耗指标不再假设硬编码的 RAPL 结构（core + DRAM + other），改为运行时动态发现主机真实的功耗表拓扑，避免把数据归因到不存在的「真值」。
- 三个实验验证：新版 `kepler_node_cpu_watts` 比旧版 joules 计数器更贴合 IPMI 负载曲线，消除了旧版超过 IPMI 真值的多 kW 尖峰；进程归因缺口接近于 0 W，仅波动几毫瓦。
- 测试覆盖率提升到 90%，同时新增集成测试与单元测试，以保障功耗指标长期可维护、可信。
- 下一步聚焦裸机 CPU 功耗归因，再扩展到 VM；社区可参与的四个方向是 GPU 功耗验证、VM 功耗建模、精度校验、以及重写后被暂时去掉的 idle 功耗归因。

## 导读

Kepler 把硬件功耗表读数归因到 Linux 进程、再关联到 Kubernetes Pod，从而回答「这个工作负载用了多少电」。加入 CNCF 时它建立在 eBPF 之上，几年下来生产反馈指向同一个结论：权限门槛高、短命进程漏采、代码难扩展。维护者选择重写而不是打补丁——这篇文章解释为什么、改了什么，以及两组对照实验的结果：新旧版本同时跑在同一台裸机上，与 IPMI 硬件功耗表比对。文末的行动号召很具体，如果你手上有 IPMI 或 GPU 硬件，那几条正是项目现在最缺的。

---

按国际能源署（IEA）2025 年发布的[《Energy and AI》](https://www.iea.org/reports/energy-and-ai)报告，数据中心在 2024 年占全球电力需求的 1.5%，预计到 2030 年将翻倍至约 945 TWh，其中一部分由 AI 工作负载的快速增长驱动。在 Kubernetes 集群里，并没有一个容易使用的内建方法来按工作负载分摊功耗。Kepler 解决了这个问题：它读取硬件功耗表，把功耗归因到 Linux 进程，再关联到集群中运行的 Pod，并导出 Prometheus 指标。

自 2023 年以 sandbox 项目加入 CNCF 以来，Kepler 的采用率持续增长。然而最初的架构依赖 eBPF，这在带来更细粒度的同时也制造了问题。第一，它需要 `CAP_BPF` 与 `CAP_SYSADMIN` 权限，这对许多生产环境是硬门槛。第二，在如此精度下追踪细粒度的内核级进程时，eBPF 被证明容易出错。这个层面的数据不准，会卡住我们为了在虚拟机（VM）上部署 Kepler 而必须训练的功耗估算模型。除了更高的权限与精度问题，eBPF 集成还让学习曲线更陡：它引入了复杂的抽象，使代码库难以扩展与维护。

团队决定正面解决这些挑战。我们希望让 Kepler 更易配置、更易部署、更少出错，也让社区更容易扩展代码库。

维护者团队做了一个很大但令人兴奋的决定：重写 Kepler。本文会梳理改了什么、为什么改，以及你可以怎么参与。关于这个决定的更多内容，Vimal Kumar 在[这期播客](https://www.youtube.com/watch?v=IWxwRmS2RYo)里讲述了重写过程。

## 重架构 Kepler

要运行 Kepler，需要两样东西：容器化 Linux 进程的利用率信号，以及对功耗表的访问。[功耗归因](https://sustainable-computing.io/kepler/usage/power-attribution/)文档指南解释了 Kepler 如何测量功耗，并把它归因到进程、Pod 与其他 Kubernetes 内部对象。

此前 Kepler 依赖 eBPF 捕获利用率信号，而这占据了用户报告问题的大多数。与此同时，它还会漏掉短命的、已终止的进程，导致能耗足迹被少报、不准确。

为了优先保证易采用性与精度提升，我们不再走 eBPF，回到基本面。重架构后的方案利用对标准 `/proc` 与 `/sys` 的只读访问。由于这两者在 Linux 系统上普遍可用，所需权限显著更低，配置也极少。通过消除复杂的配置开销，我们让 Kepler 可以直接通过一份配置好的 Helm 开箱部署。

在功耗指标方面，此前 Kepler 假设了一种硬编码的功耗结构（例如 RAPL 由 core、DRAM 与其他部分组成）。然而我们发现，实际硬件拓扑差异很大，这意味着旧设计是在把数据归因到一个并不存在的真值上。重架构后的 Kepler 会在运行时动态发现主机的功耗表结构。通过适配底层硬件的实际布局，Kepler 现在能依据真实的可用性，在多样化的环境中报告精确的能耗指标。

{{< figure src="/images/posts/cncf/1523-kepler-re-architected-improved-power-accuracy-and-a-community-call-to-action/01-arch-compare.svg"
    caption="重写前后采集路径的差别：旧版靠 eBPF 在内核探针里跟踪进程生命周期，新版只读 /proc 与 /sys 并在采样时刻做快照对齐；后者权限更低，也不会漏掉在上报前就退出的短命进程。" >}}

## 验证精度提升

我们跑了两组实验来验证 Kepler 重写带来的精度提升。

### 实验一：对比重写前后的版本

第一组测试由 Laura Llinares（CERN）主导，对比重写前后的 Kepler 版本。我们在同一台裸机节点上同时部署了两个 Kepler 版本：

- kepler-old：旧版本，指标带 `old_` 前缀发布。
- kepler-new：重架构版本，发布不带前缀的干净指标。
- 智能平台管理接口（IPMI）：硬件 BMC 的功耗表读数。

然后我们对比了节点级 CPU 能耗与容器级 CPU 能耗。

两个 Kepler 版本都读取 RAPL 的 Package domain（整个 CPU socket）。较新的 Kepler 版本既以瓦特 gauge 暴露功耗（`kepler_node_cpu_watts`），也以焦耳计数器暴露功耗（`kepler_node_cpu_joules_total` 与 `kepler_container_cpu_joules_total`）。在下面展示的 Grafana dashboard 面板中，用 PromQL 的 `rate()` 从旧的焦耳计数器推导瓦特，使所有 series 共享同一单位。

1. 节点级 CPU 能耗

| | |
| --- | --- |
| **指标** | **版本** |
| `kepler_node_package_joules_total` | old |
| `kepler_node_cpu_watts` | new |

两个计数器都随节点级 CPU Package RAPL domain 消耗的能量递增。

2. 容器级 CPU 能耗

| | |
| --- | --- |
| **指标** | **版本** |
| `kepler_container_package_joules_total` | old |
| `kepler_container_cpu_joules_total` | new |

IPMI 是来自 BMC 的整机功耗。它在 CPU 之上还包括 DRAM、风扇、网卡与电源损耗，所以 Kepler 的数值预期是 IPMI 的 40–70%。由于 IPMI 测的是整台节点而 Kepler 只测 CPU，我们把 IPMI 当作负载形状的参照。在叠加面板中，IPMI 作为背景参照显示。当压测负载逐步升高时，IPMI 与两个 Kepler 版本应当一起上升。一个能随 IPMI 同步涨落的 Kepler 估算器，就是在正确跟踪负载。

*Dashboard（[源码](https://github.com/sustainable-computing-io/kepler/blob/f6e275fee21e785c6034d86043e1bbd27604ca09/compose/dev/grafana/dashboards/dev/old-vs-new-accuracy.json)）展示了新旧 Kepler 与 IPMI 的跟踪对比*

新的 Kepler `node_cpu_watts` 指标紧密跟随 IPMI 的走势，并消除了旧版 `node_pkg_joules` 与 `full_node_joules` 计数器出现的多 kW 尖峰——那些尖峰超过了 IPMI 的真值。

### 实验二：可忽略的归因缺口

第二组测试由 Vimal Kumar（Red Hat）主导，展示在对比节点功耗与通过进程归因模型推导出的功耗时，归因缺口可忽略不计，从而验证了 Kepler 新设计的精度。系统测试使用逐步加压的 stress-ng 负载。得到的 Grafana dashboard 面板显示，core 与 package 能耗的进程功耗归因缺口（Process Power Attribution Gap）实质上为 0 瓦。

*Dashboard（[源码](https://github.com/sustainable-computing-io/kepler/blob/main/compose/dev/grafana/dashboards/dev/dashboard.json)）面板展示了**进程**能耗变化与归因缺口*

*Dashboard（[源码](https://github.com/sustainable-computing-io/kepler/blob/main/compose/dev/grafana/dashboards/dev/dashboard.json)）面板展示了**core** 能耗变化与归因缺口*

此外，详细的差值图表明，节点总活跃能耗与分配给各进程的能耗之间的差异极小，仅在几毫瓦范围内波动。这一可忽略的偏差证明了该架构在进程级别准确跟踪与分配功耗的能力。

最后同样重要的是，我们增加了大量集成测试与单元测试，使测试覆盖率达到 90%。这提升了长期可维护性与对结果的信任度。这对验证 Kepler 导出的功耗指标的准确性至关重要。项目将继续改进测试与验证框架，以持续提升 Kepler 的精度。

## 下一步：行动号召

重写打下了基础。我们当前的优先事项是先改进裸机上的 CPU 功耗归因，然后再扩展到 VM。把这件事做对很关键，它决定了后续一切能走多远。

展望未来，有很多让我们兴奋的方向，也有很多可以帮忙的空间。我们在三个具体领域寻找贡献（译注：原文此处写「三个」，但实际列出四项）：

1. **试用 GPU 功耗监控**：我们有一个用于 GPU 功耗监控的实验性开关，这在当下对 AI 与加速器密集型负载至关重要。我们需要运行 AI/ML 负载的最终用户来测试并验证 Kepler 的 [GPU 功耗监控](https://github.com/sustainable-computing-io/kepler/blob/304d236299b2ed13e047b0fcf254c309e8f93b8a/docs/developer/design/architecture/gpu-power-monitoring.md)能力。
2. **训练 VM 功耗模型**：我们需要有机器学习经验的社区成员（重新）训练那个在硬件计数器不可用的虚拟化环境中估算功耗的模型。这将弥合虚拟化环境与物理能耗信号之间的差距。
3. **校验数据精度**：我们需要最终用户用物理功耗测量来测试 Kepler，既包括裸机上的 CPU 归因，也包括 GPU 功耗监控。如果你有带 IPMI 或外接功耗表的硬件，你的结果将直接塑造我们改进模型的方式。
4. **改进 idle 功耗归因**：重写之后，Kepler 只按工作负载归因活跃 CPU 使用量。然而这过度简化了功耗估算。虽然这样做是为了避免 idle 状态与动态状态之间的混淆，但它应该被加回来，并以更好的方式表达。

要测试 Kepler，可以用 [Helm](https://github.com/sustainable-computing-io/kepler#-quick-start-kubernetes-with-helm) 或 [Kepler Operator](https://github.com/sustainable-computing-io/kepler-operator) 安装。可以通过 [Grafana dashboard](https://github.com/sustainable-computing-io/kepler/tree/main/compose/dev/grafana/dashboards/dev) 探索这些指标。

如果你想贡献，可以浏览并认领 [good first issue](https://github.com/sustainable-computing-io/kepler/issues?q=label%3A%22good+first+issue%22)、新开一个 issue，或者[审阅开放的 PR](https://github.com/sustainable-computing-io/kepler/pulls)。对于特性与更大的工作流，我们已经转向[增强提案](https://github.com/sustainable-computing-io/kepler/blob/main/docs/developer/proposal/index.md#creating-a-new-enhancement-proposal-ep)。这为社区提供了更清晰的途径，在进入实现之前讨论想法、评审设计、就更大的变更协作。

> 💡 **译注**：为什么放弃 eBPF 反而是精度提升？关键在于「归因链路越短，误差来源越少」。eBPF 版本要在内核探针里跟踪进程的生命周期，短命进程（比如编译器的子进程、一次性的初始化脚本）可能在探针上报之前就已经退出，于是它的能耗被漏掉——这恰好是「少报」而非「多报」，因为漏掉的量没有任何地方承接。改读 `/proc` 与 `/sys` 之后，功耗表读数与进程列表都来自同一个稳定视图，归因模型只要在采样时刻做一次快照并对齐即可，链路上少了事件丢失这一环。代价是采样粒度受限于读取间隔，所以文中才会把「短命进程不再漏」与「仍需改进 idle 归因」这两件事并列——前者修好了，后者是重写时为了减少歧义而暂时牺牲的。

加入我们每两周一次的[社区会议](https://zoom-lfx.platform.linuxfoundation.org/meetings/kepler?view=month)，以及 [CNCF Slack](https://slack.cncf.io) 上的 **#kepler-project** 频道，让这股势头继续下去！💚

---

## 总结

- **换掉 eBPF 是一次交易**：用「采样粒度」换「权限门槛 + 短命进程不漏采 + 代码可维护」，而精度提升主要来自后者——旧架构漏掉的短命进程导致系统性少报。
- **动态发现硬件拓扑修掉了一个隐性错误**：硬编码 RAPL 结构（core / DRAM / other）在真实硬件上并不成立，旧版一直在把数据归因到不存在的真值。
- **验证方法值得借鉴**：新旧版本同时跑在同一节点上，用 IPMI 作为负载形状参照（而非绝对值参照，因为 IPMI 含 DRAM、风扇、网卡与电源损耗，Kepler 只测 CPU，合理区间是 IPMI 的 40–70%）。
- **归因缺口接近 0 W 是核心论证**：节点总活跃能耗与分配给进程的能耗差值仅波动几毫瓦，这是「按进程归因」这个前提成立与否的直接证据。
- **重写留下了已知缺口**：idle 功耗暂时没有被归因（重写时刻意去掉，以免 idle 与动态状态混淆），GPU 功耗监控仍是实验性开关，VM 场景还依赖一个尚未在真实硬件上充分验证的估算模型；投产前需按自己的场景确认。
- 一句话：Kepler 用更低的权限做更准的按工作负载功耗归因，但 GPU 与 VM 这两块最需要验证的地方，仍在等社区补数据。
