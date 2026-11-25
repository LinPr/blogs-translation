# Scaphandre v1.0 之路：IT 能耗评估的挑战与未来的改进

> 原文标题：The road to Scaphandre v1.0 : Challenges and improvements to come on IT energy consumption evaluation
> 原文链接：https://www.cncf.io/blog/2023/10/11/the-road-to-scaphandre-v1-0-challenges-and-improvements-to-come-on-it-energy-consumption-evaluation/
> 发布日期：2023-10-11
> 原文作者：Benoit Petit

---

## 核心要点

- 软件级能耗评估的两种数据来源必须分清：来自硬件传感器或电表的「primary（主数据）」，和由公式/算法推算出来的「estimation（估算）」；后者的精度取决于硬件、固件与运行时上下文。
- RAPL 的**精度**和**覆盖范围**是两个独立问题：第二代（Broadwell 之后）读数可信，但 Package 域只含 CPU Core、DRAM 与集显，「整机口径」要等 Skylake 之后的 PSYS 域。
- Scaphandre 1.0 补齐三块短板：PSYS 与 MMIO 域的采集、Windows 下的内核态 RAPL 驱动、以及面向 IoT / 旧硬件 / 公有云 IaaS 的估算模型。
- 「换新机器更省电」通常是伪命题：制造阶段的温室气体排放与非生物资源消耗会抵消运行阶段的收益，作者明确建议不要为了更好的传感器去换硬件。
- 单机口径的精确与全局口径的完整无法靠一种手段同时满足，出路是「SmartPDU 级主数据 + 组件/进程级估算模型」的混合方案，并用 Benchmark 与被动采集补足样本。

## 导读

这是一篇来自 Hubblo 联合创始人、Scaphandre 维护者 Benoit Petit 的客座文章，写于 2023 年云原生可持续性周。它不推销某个工具，而是把「一台服务器到底耗了多少电、这些电花在哪个进程上」这个问题拆成若干层次，逐层说明现有手段的精度边界。文章的论证路径是：先讲清 ICT 的环境影响与终端能耗的位置，再回顾从电表到 IPMI 再到 RAPL 的测量史，然后集中火力澄清 RAPL 的误读（精度可信 ≠ 覆盖完整），最后落到「主数据 + 估算模型」的混合路线。适合正在做能耗可观测性或碳核算的工程师作为一次「预期校准」。

---

## IT 服务器能耗评估现状

### 终端能耗在 ICT 环境影响中占多大比重？

先说清楚：这篇文章不能被解读为任何形式的解决方案。面对我们正在经历的事情，「解决方案」这个词本身就不成立。地球的 [9 条行星边界](https://en.wikipedia.org/wiki/Planetary_boundaries) 已经越过了 6 条，这基本上意味着我们至少有 6 个理由相信，人类当前在地球上的活动有可能让人在地球上的可居住性变得不确定。这 6 个理由是：气候变化、[海洋酸化](https://en.wikipedia.org/wiki/Ocean_acidification)、[氮（N）循环](https://en.wikipedia.org/wiki/Nitrogen_cycle) 与 [磷（P）循环](https://en.wikipedia.org/wiki/Phosphorus_cycle) 中的[生物地球化学](https://en.wikipedia.org/wiki/Biogeochemical_cycle)流、全球淡水使用、土地系统变化、生物圈完整性的侵蚀，以及[化学污染](https://en.wikipedia.org/wiki/Pollution)。

ICT 在这些影响中占多大分量？就导致气候变化的温室气体排放而言，据称 2020 年它占[全球排放的 2.1% 到 3.9%](https://www.cell.com/patterns/fulltext/S2666-3899%2821%2900188-4)。更重要的是趋势：面向 2025 年的预测谈到了全球排放的 6% 到 8%。此外，IT 还加剧了对自然资源的压力，尤其是非生物/矿产类资源（这与化学污染相关）、淡水使用等。如果所用电力的碳强度较高，那么使用阶段及其相关的终端能耗，可能就是一台服务器或一台网络设备碳足迹中最主要的部分。但对终端用户设备、甚至对运行在低碳电网上的服务器来说，这并不成立——在这些场景里，制造才是影响的大头（你可以用 [Datavizta 的图表](https://datavizta.boavizta.org/manufacturerdata?lifetime=5&region=belgium&subcategory=Server) 感受一下）。话虽如此，这里谈的只是直接的环境影响，即「一阶效应」；[「二阶」和「三阶」效应](https://link.springer.com/chapter/10.1007/978-3-319-09228-7_1) 是另一套复杂的叙事，很可能才是冰山藏在水下的最大部分。

有了这段铺垫就能明白：更好的 IT 能耗测量并不是解决方案，它只是必要研究中的一部分——帮助我们理解 IT 对电网造成的压力，并找到降低这种压力的线索。远不是 IT 该做的全部。ICT 使用阶段的电力（终端能源）消耗，不仅仅关乎直接的环境影响，也关乎「在需要把化石能源用途转为电力用途的时代，给电网施加了多大压力」。

### 一点历史：如何测量 IT 资源的能耗

多年来，测量一台 IT 服务器能耗的唯一办法是把它插到功率计上，也就是用一个物理设备专门读取机器的功率。1998 年情况稍好一些：[IPMI](https://en.wikipedia.org/wiki/Intelligent_Platform_Management_Interface) 出现后，我们可以通过 Web 界面或 API 来评估机器的能耗。[SmartPDU](https://www.vertiv.com/en-emea/about/news-and-insights/articles/educational-articles/what-is-a-smart-pdu/) 也是一次不错的改进，它让这些指标能进入监控工具、时序数据库和报表看板。

这两种方式有一个共同问题：我们只能拿到一台机器的总消耗。除了更换硬件、改 UEFI/BIOS 配置、升级固件之外，还能依据什么来决定该采取哪些降耗动作？如何把基础设施的指标变成对产品和研发团队——更进一步说，对不在机房工作的所有人——有用的东西？还有一个问题：我们怎么知道机器功率里各部件的占比？软件级能耗评估就是为回答这些而生的。

### 评估手段与其覆盖范围

我们先以一张图俯瞰评估机器各部件能耗的不同方式，以及它们各自覆盖的范围。

> 原文此处有一张「评估服务器及其组件能耗的方式图谱」，staging 中未保留该图。下图按原文语义重绘：左侧是能给出主数据的手段，右侧是模型/估算类手段。

{{< figure src="/images/posts/cncf/564-the-road-to-scaphandre-v1-0-challenges-and-improvements-to-come-on-it-energy-consumption-evaluation/01-eval-map.svg"
    caption="能耗数据的两个来源：左侧主数据由传感器/电表直接提供，右侧估算由模型推算；两类手段覆盖的粒度与可信度互补，不能互相替代。" >}}

必须区分两类指标：一类来自硬件厂商提供的低层传感器，或来自功率计 / SmartPDU 这样的专用测量设备，我们称之为「自下而上（bottom-up）」或「主数据（primary）」；另一类是通过模型生成的。说清楚一点，模型指的是一个公式或算法，它基于能拿到的某些主数据去推测真实的指标，这类我们称为「估算（estimation）」或「模型（models）」。一些高层/用户态工具会同时提供「主数据」和「估算」两类指标。

要评估**整台服务器**的能耗，你可以用**模型**，也可以用**物理功率计 / SmartPDU**。模型的精度取决于很多参数，如你所料，这属于纯估算的范畴。物理功率计或 SmartPDU（大概率）能非常精确地给出整机功率，用来评估整个机房或整个机柜的全局能耗也很好，甚至可以用来评估一组为同一服务工作的机器；但它无法用于判断哪些部件、应用或进程要为这其中的大头负责，也无法把某个服务的消耗与同机其他服务区分开。

在中高端服务器上，评估整机能耗的另一种方式是 IPMI/[DCMI](https://en.wikipedia.org/wiki/Data_Center_Manageability_Interface) 兼容的管理卡（例如 Dell 的 iDRAC、HPE 的 iLO）。这些卡通过网络暴露指标，形式可以是 Web 界面、HTTP API，有时还有可从宿主机操作系统访问的 CLI 工具。取决于具体实现，你可能拿到足够细的信息来判断「测得的总额定功率」里是否已计入直流供电损耗。就个人而言，我找不到也没能构建出一份针对各厂商管理卡功率评估方法的评测。乍看之下它们似乎都基于主数据，但更多测试似乎表明并非所有厂商都是如此……

要往下去拿各部件功耗，就会感觉棘手一些。Intel 和 AMD 的 x86（x86_64）架构 CPU，2012 年之后生产的（AMD 更晚一些）大多会提供一项叫 RAPL（Running Average Power Limit）的特性。该特性让用户态软件可以对 CPU、RAM 和集成/封装 GPU 设置功率上限。既然能做功率封顶，也就能做这些部件的功率监控。我们会在专门的一节里看到，这对 RAPL 的「历史版本」成立；而对更新的 CPU，它覆盖的范围会变化——见「RAPL 生存指南」一节。

直到最近，ARM CPU 都没有类似 RAPL 的特性。我读到的一些文档似乎表明非常新的 ARM 板卡上有类似的东西，但还没能验证这个猜想。Nvidia GPU 的功率可以用 [nvidia SMI](https://developer.nvidia.com/nvidia-system-management-interface) 测量。写作本文时，我还不知道 AMD GPU 有等价特性（如果你知道，请联系我！）。

## 软件评估的偏差与未来的改进

软件评估工具是有意识的 IT 从业者工具箱里极好的补充，但没有一个是能覆盖所有场景的完美方案。要同时获得对基础设施功耗完整且精确的视图，组合使用多种手段几乎是必然的。

### Powercap 很好用，Windows 上没有等价物？

能访问正确的传感器是必要的，但还不够。我们在为 Scaphandre 构建 Windows 支持时深有体会。在 GNU/Linux 上，从用户态访问 RAPL 指标很容易，这要感谢 Powercap 框架与内核模块。有意思的指标就放在 `/sys/class/powercap` 目录下：每个 CPU socket（物理 CPU 封装）一个目录，里面是该 socket 上 PKG 的能耗；每个 RAPL Domain（Core、Uncore 或 Dram）也各有一个目录。PSYS 和 MMIO 域则有独立的目录。一切皆文件，Unix 的方式，所以一切都很简单。

在 Windows 世界里，我们找到的每个能读 RAPL 指标的方案（Intel Power Gadget 和 CPU-Z）都自带驱动。必须有一个内核态驱动（在 Linux 世界里 powercap 和 sysfs 替我们抽象掉了这一层），因为 `__readmsr` 指令只能在内核态执行，所以我们[写了一个](https://github.com/hubblo-org/windows-rapl-driver/)。顺带一提，MSR 是 Model Specific Register 的缩写，就是存放 RAPL 指标的那些 CPU 寄存器。

从驱动拿到指标之后，还要确保是针对正确的 CPU socket 去查询：如果你想处理双路或四路机器，就需要做 CPU 绑核。

> 原文此处有一张 Scaphandre 的「GNU/Linux 与 Windows 实现对比」图，staging 中未保留。下图按原文要点重绘。

{{< figure src="/images/posts/cncf/564-the-road-to-scaphandre-v1-0-challenges-and-improvements-to-come-on-it-energy-consumption-evaluation/02-linux-vs-windows.svg"
    caption="同一份 RAPL 数据在两种系统上的取数路径：Linux 靠 powercap/sysfs 把 MSR 抽象成文件，Windows 需要自备内核态驱动并自行处理多路机器的绑核。" >}}

### RAPL 生存指南

由于它是许多能耗评估软件使用的接口，RAPL 在某些 IT 与 ESG 圈子里颇有名气。在我看来，它有时仍被误解。**RAPL 的精度**和**它覆盖的范围**是两个不同的话题。

根据我对文献的梳理，RAPL **是准确的**，前提是从它的**第二代**（Broadwell 之后）开始算；但它**并不**覆盖**完整的口径**。正如你在示意图中看到的，「Package」（或「Pkg」）只包含 CPU（Core）、内存（DRAM）和集成 GPU（Uncore）的功率。如果你把 Pkg 与基于 IPMI/DCMI 或基于 SmartPDU 的评估放在一个像样的时间窗口里比较，结果很可能会让你失望。当时间窗口取在 CPU 最活跃的时段，两者应该更接近；而当机器接近空闲时，差异会更大。

> 💡 **译注**：为什么 Package 域和整机差这么多？因为 PKG 只统计 CPU 封装内部的功耗域，主板上的供电模块（VRM）转换损耗、内存条之外的硬盘与网卡、风扇、PSU 的 AC/DC 转换损耗全都不在内。CPU 越闲，这部分「平台固定开销」占比越高，所以空闲时 PKG 与整机的差距最大；而当 CPU 满载时，封装功耗成为主导，两者反而靠拢。

在来自 PSYS（或「Platform」）域的功率测量上，RAPL 会**更完整**一些：按文档说法，PSYS 在 Skylake 之后的 CPU 上可用，能提供整块主板或 SoC（及所连组件）的功耗。我们还在对这些指标做实验，它将以 Scaphandre 1.0 的形式落地。我们未来工作的一部分，就是根据主板上实际可用的硬件，把它的行为记录得更清楚。

由于 PSYS 只涉及较新的机器，它不太可能成为覆盖整个基础设施的完美方案。此外请记住：与通常的说法相反，用新服务器替换现有 IT 服务器通常**不是**一个可持续的策略。更新的机器可能更省电，但它们制造阶段的影响（温室气体排放、非生物资源耗竭……）确实会抵消掉预期的「节省」（这一点取决于具体场景、确切的硬件配置与服务所在地，是有争议的）。在这方面，意识到新机器有更好的测量能力，可能会诱使人去搞一套更现代的基础设施——我强烈建议你**不要**这么做。

MMIO 域呢？它似乎与内存的输入输出活动有关。这些天我们正在对它做实验，将在 Scaphandre 1.0 中（以特定 label 的形式）提供，并希望在不久的将来把它记录得更清楚。

此外你还会发现：取决于你依赖哪个用户态工具去取这些指标，指标被提供的方式也可能不同。这里也有很多可说的，但那应该是 [hubblo.org](https://hubblo.org/blog) 上另一篇博客的主题了。对 Scaphandre 而言，我们现在维护着一个[兼容性页面](https://hubblo-org.github.io/scaphandre-documentation/compatibility.html)，你在那里也能找到一些通用的 RAPL 相关信息。

最后但同样重要的一点：使用 RAPL 指标虽然会让你觉得自己掌握了机器的部件级能耗、很有掌控感，但这里有个陷阱。应该说，这份能耗画像很可能**高度依赖**你的硬件**与**配置。如果你要评估某个软件或服务的能耗，它所在的运行时上下文同样关键。取决于运行时——原生运行、跑在虚拟机里（此时 hypervisor 配置也很重要），还是跑在容器里；以及取决于物理宿主机上同时运行的其他服务及其行为——评估结果受到的影响可能或多或少。此外，即使硬件相同，机器与机器之间你也至少要留意：超线程、turbo boost、能效模式……

## 结论

你可能已经明白：要既精确又完整地理解一台服务器的能耗，进而去优化一切可优化之处，我们离「万事俱备」还很远。那能做什么？如何弥补这道鸿沟——一头是来自 SmartPDU 的、精确但全局的能耗指标，另一头是颗粒度更细、但不完整的部件级或进程级功耗评估？

如你所料，我们除了主数据测量之外，还需要构建并使用功率估算模型。即使厂商提供的传感器集合越来越完整，老旧的 IT 设备也不太可能消失；而我不认为只靠硬件创新就是答案（历史已经证明不是）。

要得到更通用、更完整、精度又足够好的模型——在完全没有物理设备或传感器可用的情况下算出一台机器的功率——据我们所知，这条路第一步是对现有功率评估方式有更好的理解和记录；第二步，我们需要详细的、与硬件相关的数据，然后才能提供模型，让功率评估能在不同或更困难的场景中实现，包括但不限于：IoT、老旧硬件、公有云 IaaS（这一项需要更多补充工作，[Boavizta](https://datavizta.boavizta.org/cloudimpact) 已经开始）。

要拿到这些指标，我们需要你。我们需要更多数据，来自更多样的机器和硬件配置：要么在上面跑基准测试，要么在它们照常运行时尽可能被动地采集这些指标。你可以通过 [Energizta 项目](https://boavizta.github.io/Energizta/intro.html)帮助我们。

除了参与 Energizta 项目之外，如果你发现本文有不准确之处，或有任何你认为相关的建议，也请不要犹豫联系我们。这是开放协作式的知识构建。我们知道我们可能理解错了某些东西，知道这是一份带有偏见的呈现，知道还有很多事要做，而我们想和每一位愿意帮忙的人一起做。

## 作者简介

Benoit Petit，[Hubblo](https://hubblo.org) 联合创始人。Hubblo 是一家咨询与开源编辑器公司，专注 ICT 环境影响的评估与削减。也因此，我是本文所述开源能耗监控 agent [Scaphandre](https://github.com/hubblo-org/scaphandre/) 的维护者，同时也是 [Boavizta](https://boavizta.org/en) 的贡献者——后者是一家非营利组织，通过数字公共品推动私营与公共机构协作，让 ICT 与行星边界相容。

## 致谢

感谢 Victorien Molle 对 Scaphandre 所依赖的 Windows 驱动的巨大贡献，感谢 Guillaume Subiron 在 Energizta 上的出色工作，感谢优秀的 Scaphandre 贡献者社区，感谢 David Ekchajzer、Leonard Pahlke 和 Guillaume Subiron 对本文的审阅。

## 参考资料

- <https://en.wikipedia.org/wiki/Planetary_boundaries>
- <https://www.cell.com/patterns/fulltext/S2666-3899%2821%2900188-4>
- <https://gauthierroussilhe.com/en/articles/explaining-the-environmental-footprint-of-the-digital-sector>
- <https://link.springer.com/chapter/10.1007/978-3-319-09228-7_1>
- <https://developer.nvidia.com/nvidia-system-management-interface>
- <https://www.vertiv.com/en-emea/about/news-and-insights/articles/educational-articles/what-is-a-smart-pdu/>
- <https://hubblo-org.github.io/scaphandre-documentation/explanations/rapl-domains.html>
- <https://hubblo-org.github.io/scaphandre-documentation/compatibility.html>
- <https://github.com/hubblo-org/windows-rapl-driver/>
- <https://datavizta.boavizta.org/cloudimpact>
- <https://boavizta.github.io/Energizta/intro.html>

---

## 总结

- **先分清数据来源再谈精度**：电表 / SmartPDU 给的是整机主数据，RAPL 给的是部件级主数据，任何「进程级功耗」都是估算——把三者混在一个数字里比较，结论必然失真。
- **RAPL 的边界要背下来**：Package = Core + Uncore（含集显）+ DRAM，不含主板 VRM、风扇、硬盘、网卡与 PSU 损耗，所以它是「CPU 负载的自变量」而不是「服务器功耗」；要更完整的口径得上 PSYS，但 PSYS 只存在于较新的平台。
- **别为了测量能力去换硬件**：制造阶段的环境代价通常吃掉运行阶段省下的电，这是全文立场最强的一句工程建议。
- **混合是唯一现实的路线**：SmartPDU 提供精确的全局值，估算模型提供可归因的分解值，两者互相校准；单靠任何一侧都得不到既完整又可行动的视图。
- **上下文即变量**：同一份程序在裸机、虚拟机、容器里的能耗画像不同，超线程、turbo、能效模式都会改写读数，做跨机器对比前先把这些变量对齐。
