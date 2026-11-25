# 探索 Kepler 的潜力：揭示云应用的功耗

> 原文标题：Exploring Kepler's potentials: unveiling cloud application power consumption
> 原文链接：https://www.cncf.io/blog/2023/10/11/exploring-keplers-potentials-unveiling-cloud-application-power-consumption/
> 发布日期：2023-10-11
> 原文作者：Marcelo Amaral、Sunyanan Choochotkaew、Eun Kyung Lee、Huamin Chen、Tamar Eilam

---

## 核心要点

- Kepler（Kubernetes-based Efficient Power Level Exporter）把功耗估算做到**进程、容器、Pod** 三个粒度，靠 BPF 程序取进程级资源利用率，再按比例拆分节点功耗。
- 裸金属上可直接读 RAPL、NVML、ACPI、Redfish/IPMI 的实时功耗；**公有云 VM 完全不暴露功耗指标**，只能退化为预训练的回归模型。
- Ratio Power 模型只拆**动态功耗**（按进程资源占比），空闲功耗按 GHG 协议**按容器大小**分摊——两者规则不同，不能混用。
- 预训练模型有四个明确误差来源：CPU 型号/架构绑定、多 VM 叠加高估（实测 6 台 16 vCore VM 虚报约 660W，实际上限 370W）、无法拆分空闲功耗、依赖 hypervisor 准确上报寄存器。
- 长期解法是**多级部署**：裸金属上的 Kepler 用「hypercall / 共享文件」把每台 VM 的真实功耗透传给 VM 内的第二级 Kepler，从而让 VM 内的估算也准。

## 导读

这篇文章回答一个很具体的问题：跑到云上的应用，究竟用了多少电？作者先讲 Kepler 的架构——用 BPF 取进程资源利用率，从 RAPL/NVML/ACPI/Redfish 取节点实时功耗，再用 Ratio Power 模型把节点功耗按比例拆到进程、容器、Pod，最后交给 Prometheus。文章最有价值的部分是它对**误差**的坦诚：裸金属上这套拆法是物理可验证的，但在公有云 VM 里连功耗指标都拿不到，只能靠预训练模型推算，而模型会因 CPU 型号差异、多 VM 叠加、空闲功耗无法分摊、hypervisor 上报不准而系统性高估。文中给出了一组具体数字：6 台各 16 vCore 的 VM，逐台估算合计约 660W，而宿主机的真实上限是 370W。最后的落点是多级部署与社区正在推进的五项工作。

---

踏入这个永不停歇的技术世界，我们会遇到各种新鲜应用，比如由生成式 AI 驱动的那些（使用 ChatGPT、Google Bard 和 IBM WatsonX 的 API）。但你是否想过背后在发生什么？数据中心为此付出大量算力，每年产生数百公吨的 CO2 [1]。

在今天的技术图景里，问题不只是「我们能拿技术做什么」，还包括「我们消耗了多少能源、多少 CO2、多少成本」。各国政府正在推动更高效的能源消耗，以尽量减少对环境的影响。这就是为什么会有如此强烈的关注点放在度量能耗、寻找省电办法上。连云厂商也加入了这场行动，按月发布客户产生的碳足迹报告。

但关键问题在于：这些跑在云里的应用，究竟用了多少能源？我们能不能做得更细，细到按秒度量？答案是可以。[Kepler 项目](https://sustainable-computing.io/)登场了，它让我们能度量应用消耗了多少功率。当然，在不同场景下也有各种挑战与限制需要考虑。本文会深入 Kepler 的架构，探讨不同场景。请跟我们一起，仔细看看这个强大的工具在裸金属或虚拟机上究竟是怎么在背后工作的。

## Kepler 架构

Kepler，全称 Kubernetes-based Efficient Power Level Exporter，提供了一种在进程、容器和 Kubernetes Pod 三个层级估算功耗的方法。它的架构被设计成可扩展的，以便工业界与研究界的项目能为各种不同的系统架构贡献新的功耗模型。

更具体地说，Kepler 利用一个嵌入内核路径的 BPF 程序来提取与进程相关的资源利用率指标。Kepler 还通过多种 API 从节点组件采集实时功耗指标：CPU 与 DRAM 功耗用 Intel RAPL（Running Average Power Limit），GPU 功耗用 NVIDIA Management Library（NVML），平台功耗（即整节点功耗）用 ACPI（Advanced Configuration and Power Interface），也可以用 Redfish/IPMI（Intelligent Power Management Interface）取平台功耗；当系统里没有实时功耗指标时，则退化为基于回归的训练功耗模型。

一旦与能耗和资源利用率相关的数据被收集齐，Kepler 就能计算每个进程消耗的能量。做法是：按进程资源利用率与系统资源利用率之比，把某个资源所用的功率拆开。我们稍后会在本文中详述这个模型。随后，凭借各进程的功耗，Kepler 把功率聚合到容器和 Kubernetes Pod 层级。为容器采集与估算出的数据随后由 Prometheus 存储。

Kepler 通过 BPF 程序采集的进程 ID（PID）信息来判断某个进程属于哪个容器，再借助容器 ID 关联到 Pod 名称。更具体地说，容器 ID 来自 `/proc/PID/cgroup`，而 Kepler 使用 Kubernetes APIServer 维护一份该节点上创建与删除的 Pod 的最新列表。无法与某个 Kubernetes 容器关联的进程 ID 会被归类为「系统进程」（包含 PID 0）。未来，运行 VM 的进程会与 VM ID 关联，这样 Kepler 也能导出 VM 指标。

云基础设施（比如大多数云应用常跑的 Kubernetes）提供两种部署形态：裸金属（BM）环境，或公有云上的虚拟机（VM）。选择哪种取决于客户想要的控制程度。

在度量能耗这件事上，裸金属与公有云 VM 之间有一个显著区别。裸金属节点直接由硬件组件（如 CPU 与 DRAM）提供功耗指标，例如 x86 机器上使用 RAPL 或 ACPI。相比之下，VM 不暴露功耗指标。根本原因是缺少让这些指标可用的机制（未来 Kepler 也许能帮云厂商做到这一点！）。这一差异导致 Kepler 对这两种场景采用不同的方法，我们下面解释。

下图示意 Kepler 的数据采集与聚合路径：

{{< figure src="/images/posts/cncf/562-exploring-keplers-potentials-unveiling-cloud-application-power-consumption/01-kepler-architecture.svg"
    caption="Kepler 的数据路径：BPF 取进程资源利用率，节点组件提供实时功耗，Ratio Power 模型按占比拆分后逐级聚合到容器与 Pod，最终由 Prometheus 存储。" >}}

## 采集系统功耗——VM 与 BM 之别

取决于 Kepler 部署在什么环境，系统功耗指标的采集方式会不同。例如，Kepler 既可以部署在 BM 环境，也可以部署在 VM 环境。

**在允许直接采集实时系统功耗指标的裸金属环境中**，Kepler 可以用 Ratio Power 模型拆分某个系统资源的功耗。但在解释 Ratio Power 模型之前，我们先引入几个与功耗指标有关的概念。暴露实时功耗指标的 API 导出的都是**绝对功耗**，即动态功耗与空闲功耗之和。更具体地说，动态功耗与资源利用率直接相关，而空闲功耗是不变的恒定功率，无论系统处于静息还是带载状态都不改变。这个概念之所以重要，是因为空闲功耗与动态功耗在所有进程之间的拆分规则并不相同。现在可以描述 Ratio Power 模型了：它把动态功耗分摊到所有进程。

Ratio Power 模型计算某个进程的资源利用率与整个系统资源利用率之比，再用这个比例乘以某个资源的动态功耗。这让我们能基于真实资源利用率准确估算功率，确保「某程序用了 10% 的 CPU，就消耗总 CPU 功率的 10%」。空闲功耗的估算遵循温室气体（GHG）协议指南 [2]，其中规定恒定的宿主机空闲功耗应按各进程/容器的大小（相对于宿主机上其他容器总大小）分摊。此外要注意，在 Kepler 里不同资源的利用率是用不同方式估算的：在裸金属环境中我们用硬件计数器评估资源利用率——用 CPU instructions 估算 CPU 利用率，采集 cache misses 评估内存利用率，用 Streaming Multiprocessor（SM）利用率评估 GPU 利用率。

**在公有云的 VM 环境中**，目前没有直接办法测量一台 VM 消耗的功率。因此我们需要用训练出来的功耗模型去估算，而它有一些影响模型精度的限制，本文稍后会进一步详述。不过还有一种做法，可以让 Kepler 帮云厂商把 VM 功耗指标暴露出来，从而在 VM 内部准确估算工作负载的功耗。在这个做法里，Kepler 先部署在裸金属节点上（也就是云的控制面），持续用 BM 的实时功耗指标测量每台 VM 消耗的动态与空闲功耗。然后 Kepler 把这份功耗数据随 VM 一起暴露出来。这些信息可以通过「hypervisor Hypercall」[3] 传给 VM，或把数值写进 VM 能访问的特殊文件（例如挂载进 VM 的 cGroup 文件）。接着，凭借这份 VM 功耗数据，VM 内部的另一个 Kepler 实例就能应用 Ratio Power 模型，估算驻留在该 VM 中的各进程所用功率。

不过，在这条透传路径尚未可用之前，Kepler 仍可用训练好的功耗模型估算 VM 的动态功耗。在估算出每台 VM 的功耗之后，Kepler 再应用 Ratio Power 模型估算各进程的功耗。然而，由于 VM 通常不提供硬件计数器，Kepler 改用 eBPF 指标而不是硬件计数器来计算比例。需要强调的是，公有云 VM 上使用的预训练功耗模型无法拆分某个资源的空闲功耗，因为我们无法知道宿主机上还跑着多少台其他 VM。本文的限制章节会给出更多细节。因此，对于跑在 VM 之上的容器，Kepler 不暴露其空闲功耗。

功耗模型是通过对基准测试期间采集的数据做回归分析（如线性回归或基于机器学习（ML）的回归）训练出来的。这些数据同时包含某个裸金属节点上的资源利用率与功耗，构成功耗模型估算的基础。我们接下来深入看这些功耗模型是如何训练的。

## Model Server 的功耗模型训练

Model Server 用于训练功耗模型，它可以选择性地与 Kepler 一起部署，帮 Kepler 针对给定环境选择最合适的功耗模型——例如考虑 CPU 型号、可用指标以及所需的模型精度。未来 Kepler 也将能以与 Model Server 相同的逻辑自行选择功耗模型。

Model Server 使用来自某个特定裸金属节点的 Prometheus 指标来训练模型。它记录该节点消耗了多少能量，以及容器和系统进程（操作系统与其他后台进程）的资源利用率。容器指标来自运行各种小测试、压不同资源（CPU、内存、缓存等）的结果，比如使用 stress-ng 这样的工具。创建功耗模型时，Model Server 使用一种回归算法，持续训练直到精度达到可接受水平。训练完成后，Model Server 把这些模型发布到 GitHub 仓库，任何 Kepler 部署都可以从那里下载模型。随后 Kepler 依据资源被使用的方式，用这些模型计算某个节点（VM）消耗了多少功率。用于构建模型的指标类型可以因系统环境而异。例如它可能用硬件计数器，也可能用 eBPF 或 cGroups 之类的工具产出的指标，取决于将要使用该模型的系统里有什么可用。

现在我们深入看 Model Server 训练功耗模型的流水线过程。下图展示了创建这些模型所涉及的步骤。一切从通过各类查询从 Prometheus 采集数据开始。这些数据包含来自节点的功耗相关指标，其 source 标签标明 RAPL 这类组件以及来自 ACPI 的平台功耗，还包含 CPU 型号与架构这类节点规格。此外，它还会采集与节点、容器以及 OS/系统后台进程的资源利用率相关的指标。数据采集之后，下一步是数据提取。数据提取涉及用 Prometheus 的 *irate* 与 *rate* 这类函数，把 counter 指标转换成带每秒值的 gauge 指标——这些函数可以按指定区间对数据做平滑。我们把这个数据集称为 absolute data（绝对数据），因为它同时包含动态功耗与空闲功耗，以及所有进程聚合后的资源利用率。

{{< figure src="/images/posts/cncf/562-exploring-keplers-potentials-unveiling-cloud-application-power-consumption/02-training-pipeline.svg"
    caption="功耗模型的训练流水线：从 Prometheus 取数，counter 转 gauge，用 isolator 剥离空闲与后台功耗，归一化后以多种回归算法训练，取均方误差最小者发布到 GitHub。" >}}

在完成 gauge 指标提取之后，出于训练目的，动态功耗会从绝对数据中被隔离出来。因此，在数据隔离之后创建的模型被称为动态功耗模型（DynPower）。请注意，不进行这种数据隔离而创建的模型被称为绝对功耗模型（AbsPower），它估算的是绝对功耗：空闲 + 动态功耗。使用动态功耗模型的好处是估算动态功耗的精度更好。

在跑基准测试之前，系统处于只有 OS 与后台进程运行的状态，尽管可能同时还有一些其他用户工作负载在跑。在数据采集期间，我们会分别在基准测试执行之前和执行期间捕获功耗与资源利用率信息。之后，为了隔离出与基准测试相关的动态功耗，我们可以采用三种不同的技巧：

1. ProfileIsolator：这个隔离器使用基准测试之前采集的初始样本（称为 pre-profiling），计算该阶段功耗与资源利用率的中位数。然后把这些 pre-profiling 值从数据集的绝对值中减去，以提取基准测试特有的动态功耗。
2. MinIdleIsolator：这个隔离器从数据集的绝对值中提取基准实验期间观测到的最小值。但要注意，提取出的值里可能包含训练中操作系统与后台进程的若干数据，因为它取的是所有测量中的最低值，而这些其他进程也有动态利用率。
3. TrainIsolator [4]：TrainIsolator 走了一条不同的路。它先用数据集的绝对值（包含空闲与动态功耗数据）训练一个功耗模型。这个训练好的模型随后被用来估算真实空闲功耗（资源利用率为零时）以及操作系统与后台进程消耗的功率。再把这些估算值从整体数据集中减去，只留下与基准测试直接相关的功耗和资源利用率数据。这就确保了动态功耗成分被隔离出来用于训练。

请注意，我们的隔离器是一个进行中的项目，我们预期未来会做改进与扩展。一个可能的增强是引入 IEEE Cloud WIP 论文 [5] 中描述的那种隔离器，它还会考虑激活功耗（activation power）。

数据隔离之后、训练功耗模型之前，数据会被归一化，因为不同指标处在不同量纲上。一种简单的归一化是拿指标除以最大值。最后，处理好的数据被用来以多种回归算法训练模型，并选择均方误差最小的那个投入使用。创建出的功耗模型不仅能在没有实时功耗指标的系统上供 Kepler 使用，还能供 PEAKS（Power Efficiency Aware Kubernetes Scheduler）[6] 或 CLEVER（Container Level Energy-efficient VPA Recommender for Kubernetes）[7] 等工具使用。这些工具借助功耗模型，以更节能的方式对功耗与资源分配做出有依据的决策。最后，创建出的功耗模型可以通过 GitHub 仓库 [8] 公开共享。

## 预训练功耗模型的局限

需要指出的是，与使用实时功耗指标的功耗模型相比，**预训练功耗模型有其局限**。

**第一**，预训练功耗模型是绑定系统架构的。不同 CPU 型号与架构表现出独特的功耗曲线 [9]，比如 Intel Xeon Platinum 8260、Intel Xeon E5-2697 v4 与 E5-2667 v3（这些机器每台都有 2 个 socket）。这意味着不同系统需要不同的功耗模型。尽管如此，即便一个通用功耗模型不能 100% 反映物理宿主机的真实情况，它也能提供一些关于应用功耗的洞察，帮助优化工具做出整体上更节能的决策。

**第二**，把裸金属功耗模型用在单台 VM 上会导致功耗高估。公有云的典型场景是：一台裸金属节点上跑着多台 VM，每台 VM 只代表整节点资源利用率的一小部分。问题在于，节点上的这些 VM 会基于 BM 功耗曲线的起始段来估算功耗。举个例子，考虑一台 16 vCPU（vCore）的 VM 跑在 Intel Xeon Platinum 8260 节点上。按功耗模型，当它所有 CPU 都以全速工作（比如跑 stress-ng 的 cpu 工作负载）时，这台 VM 会消耗 110W 动态功耗（205W 绝对功耗 − 95W 空闲功耗）。现在，如果把这份功耗模型应用到两台各 16 vCore、CPU 全满的 VM 上，它们会各报 110W，合计 220W。然而 BM 功耗曲线给出的是另一种答案：机器在用更多 CPU 时实际耗电更少。所以当这两台 VM 合计使用 32 个 CPU 时，它们消耗最多 180W，而不是 220W。

这个问题还会更复杂，因为功耗模型可能有平台期（plateau），即再加工作负载也不会显著增加功耗的拐点。以 Intel Xeon Platinum 8260 为例，这个平台期出现在 48 个 CPU、约 350W 处（注意该节点有 48 个物理 CPU，带 2 个超线程）。假设现在有六台各 16 vCore 的 VM（合计 96 vCPU）。受平台期影响，真实功耗最高约 370W，但如果每台 VM 各自套用自己的功耗模型，它们可能错误地合计报出约 660W（6 × 110W）。因此，在不知道宿主机总资源利用率的情况下，很难估算宿主机总功耗，而聚合后的 VM 功耗会被高估。

**第三**，还有空闲功耗的问题。按 GHG 协议，恒定的宿主机空闲功耗应按各 VM 的大小（相对于宿主机上其他 VM 的总大小）分摊。然而在公有云的 VM 内部，目前无法确定宿主机上并发运行着多少台 VM。这使得恰当拆分空闲功耗很困难。注意我们不能直接把宿主机空闲功耗拿去用而不在所有运行中的 VM 之间分摊，否则每台运行中的 VM 都会把宿主机空闲功耗重复计算一遍，从而对各 VM 与宿主机的实际空闲功耗给出错误认知。结果是，面向 VM 的预训练功耗模型只能估算动态功耗。由于动态功耗与资源利用率直接相关，Kepler 的功耗模型能有效估算 VM 的动态功耗。

**第四**，需要强调 Kepler 面向 VM 的预训练功耗模型依赖 hypervisor 对 CPU 寄存器值的准确上报。这一依赖对 Kepler 的计算至关重要，前提是分配给节点上各 VM 的资源被恰当管理且未超卖。然而公有云上有些 VM 的资源是超配的，这会影响在 VM 内部采集的资源利用率指标的准确性。

## 进行中的挑战

Kepler 社区正在努力加入令人兴奋且有用的功能，并提升 Kepler 的性能。目前进行中的挑战如下：

- **额外数据导入支持**：Kepler 社区的一个关键关注点是拓宽视野，提供额外的功耗数据导入支持，例如来自基板管理控制器（BMC）的电源、IPMI 支持 [10] 与 RedFish 支持 [11]，用于功耗估算/建模。Kepler 正在准备以更高精度处理更多数据源来估算能量，从而更通用、更能适配用户需求。
- **厂商与架构无关的 Kepler 支持**：另一项新增能力是对各种厂商/硬件架构的支持。这意味着使用 Kepler 时你不再被特定硬件厂商绑定（如 CPU、GPU、服务器厂商）。这是为了确保用户无论使用何种架构/硬件厂商都能获得能量估算。这项支持会让 Kepler 在社区中更通用、更具包容性。
- **通过理解开销来提升性能**：Kepler 社区也致力于提升 Kepler 的性能。为增强性能，Kepler 正在进行细致的开销分析。开销分析会检查 Kepler 与系统的每个方面，以定位并解决瓶颈，例如 kepler-exporter 的抓取频率、eBPF 采样频率、Prometheus 数据导入开销，以及节点/Pod 的可扩展性。通过理解系统在何处变慢或出现低效，可以优化 Kepler，带来更顺畅、更灵敏的用户体验。
- **开销治理**：Kepler 社区也在积极推进开销治理方案。这包括自适应、可调采样技术，以及延迟补偿方案这类创新解法。这些策略将帮助 Kepler 上报系统/平台能量，确保用户在不出现性能抖动的前提下获得实时能耗洞察。
- **多级 Kepler 部署**：为应对准确估算每台虚拟机（VM）功耗的挑战，我们可以采用多级部署的方式来使用 Kepler。在这个做法里，Kepler 先部署在裸金属节点上（即云的控制面），持续用 BM 的实时功耗指标测量每台 VM 消耗的动态与空闲功耗。然后 Kepler 把这份功耗数据共享给 VM。这些信息可以通过「hypervisor Hypercall」传给 VM，或把数值写进 VM 能访问的特殊文件（例如 cGroup 文件）。接着在 VM 内部，第二级 Kepler 可以用这份暴露出来的功耗信息估算 VM 内的容器用了多少功率。我们希望，随着工业界与政府对准确功耗指标的需求增长，公有云会借助 Kepler 把 VM 功耗指标暴露出来。

> 💡 **译注**：多级部署的价值不只是「更准」，而是把不可观测变成可观测。VM 内部看不到宿主机功耗，本质是虚拟化层刻意隐藏了物理资源归属——这是隔离性的一部分。Kepler 的做法是在控制面测量、再通过边信道（hypercall 或共享文件）把归属信息下推给租户，等于在不破坏隔离的前提下重建了「谁用了这台机器多少电」的映射。这也解释了为什么它必须先有云厂商配合：边信道需要 hypervisor 侧实现。

## 试一试

在 [IBM Cloud](https://cloud.ibm.com/) 或 [AWS Cloud](https://aws.amazon.com/) 上获取 VM 或 BM，创建一个 Kubernetes 集群；或者创建一个 [OpenShift](https://www.ibm.com/cloud/openshift) 集群，在那里部署 Kepler。也请看看：

- 如何在你的 Kubernetes 集群中[安装 Kepler](https://sustainable-computing.io/installation/kepler/)
- [深入了解文档](https://sustainable-computing.io/design/architecture/)

### 参考文献

1. Data Centres and Data Transmission Networks, <https://www.iea.org/energy-system/buildings/data-centres-and-data-transmission-networks>
2. ICT Sector Guidance built on the GHG Protocol Product Life Cycle Accounting and Reporting Standard. 2017. <https://www.gesi.org/research/ict-sector-guidance-built-on-the-ghg-protocol-product-life-cycle-accounting-and-reporting-standard>
3. KVM Hypercalls. <https://docs.kernel.org/virt/kvm/x86/hypercalls.html>
4. Advancing Cloud Sustainability: A Versatile Framework for Container Power Model Training. IEEE MASCOTS Workshop 2023. (in press)
5. Kepler: A framework to calculate the energy consumption of containerized applications. IEEE CLOUD WIP 2023. <https://research.ibm.com/publications/kepler-a-framework-to-calculate-the-energy-consumption-of-containerized-applications>
6. PEAKS github. <https://github.com/sustainable-computing-io/peaks>
7. CLEVER github. <https://github.com/sustainable-computing-io/clever>
8. Kepler github. <https://github.com/sustainable-computing-io/kepler>
9. Intel Xeon W Review. <https://www.anandtech.com/show/13116/the-intel-xeon-w-review-w-2195-w-2155-w-2123-w-2104-and-w-2102-tested/2>
10. IPMI document: <https://www.ibm.com/docs/en/power9/0009-ESS?topic=ipmi-overview>
11. Redfish document: <https://www.dmtf.org/standards/redfish>

---

## 总结

- **Kepler 的核心是一个拆账问题。** 节点功耗是已知量，要回答的是「哪个进程占了多少」。动态功耗按资源利用率占比拆，空闲功耗按容器大小拆——两套规则来自不同依据（实用近似 vs GHG 协议），实现时不能混。
- **裸金属与 VM 的差距是量级上的。** BM 有 RAPL/NVML/ACPI 这类硬件计数器，比例可以验证；VM 只有 eBPF 估算的利用率，且功耗本身要靠回归模型外推。
- **高估是系统性的，不是偶然误差。** 功耗曲线非线性且有平台期，逐台 VM 独立套模型会把同一份宿主功耗重复计入，6×110W 对 370W 这个例子就是典型。凡是「把聚合量拆给子项」的模型都要小心这一点。
- **精度受限于两个前提。** 一是模型与 CPU 型号/架构绑定，换机器就得重训；二是依赖 hypervisor 准确上报且资源未超卖，而公有云恰恰经常超卖。
- **多级部署是目前最合理的方向。** 让控制面测、让租户算，通过 hypercall 或共享文件传归属数据；代价是需要云厂商配合实现边信道，短期内难以普遍落地。