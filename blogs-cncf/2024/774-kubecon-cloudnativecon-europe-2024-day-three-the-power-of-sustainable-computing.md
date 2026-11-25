# KubeCon + CloudNativeCon Europe 2024 第三天：可持续计算的威力

> 原文标题：KubeCon + CloudNativeCon Europe 2024 day 3: The power of sustainable computing
> 原文链接：https://www.cncf.io/blog/2024/03/21/kubecon-cloudnativecon-europe-2024-day-three-the-power-of-sustainable-computing/
> 发布日期：2024-03-21

---

## 核心要点

- 第三天的主线是**可持续计算**：数据更多、负载更多、技术更强，云原生必须回答「怎么降低环境足迹」。
- ZEISS Group 用 Spin + WebAssembly 把镜像密度从 **400MB 降到 2MB**，成本降低 **60%**，性能提升 **43%**。
- SpinKube 已提交给 CNCF，目标是用**一套技术栈**完成 WebAssembly 负载在 Kubernetes 上的安装、运行与优化。
- 本届社群奖（Awards）冠军是 **CERN**，第二、第三名分别是 **Shopify** 与 **Expedia**；社区同时新成立了 **End User Technical Advisory Board（TAB）**。
- Deutsche Bahn 的「Building IT Green」走三层结构：以 Kubernetes 为底座 + `kube-downscaler` 做优化，用 **Kepler + Grafana** 做可见性，最后用数据驱动决策。
- 两条最直接可执行的建议：Scaleway 的「**code sobriety audits**」（复杂代码本身就是耗电源头），以及「为省心而多留的资源又贵又不可持续，工作负载应像服务器一样被 `size` 与 `scale`」。

## 导读

这是大会第三天的现场速记，主题从「AI 能做什么」转向「做这些要付多少环境代价」。几场演讲拼在一起，其实构成了一条完整的可持续性方法论：先选更轻的运行时（WebAssembly 对容器），再让平台本身可优化（Kubernetes + 定时关停），然后让它可观测（Kepler 到容器级的能耗），最后用数据反推架构决策。文中的数字——400MB 到 2MB、60% 成本下降、43% 性能提升——是这类演讲里少见的量化结果，值得记住。文章末尾那串自检式提问，比任何口号都更适合直接拿去做内部评审。

---

这是一个「更多」的时代：更多数据、更多负载、更强大的技术。因此我们必须认真问自己：云原生能如何帮助改善我们的环境足迹。以下是我们在今天的主旨演讲中听到的内容。

### **主旨演讲：革新云原生架构**

云原生全景图正在快速演进，并且在扩张过程中消耗更多资源。Cloud Native Computing Foundation 生态负责人 Taylor Dolezal 邀请最终用户上台讲述他们在可持续计算方面的故事，开场是[一次对 WebAssembly 的审视](https://kccnceu2024.sched.com/event/1YhJM/keynote-panel-discussion-revolutionizing-cloud-native-architectures-with-webassembly-ralph-squillace-principal-product-manager-microsoft-michelle-dhanani-principal-software-engineer-fermyon-technologies-kai-walter-distinguished-architect-zeiss?iframe=no&w=100%&sidebar=yes&bg=no)。Fermyon 首席软件工程师 Michelle Dhanani 用拳击打了个比方：云计算就像拳击，虚拟机是云里的重量级选手——强大，但慢；容器是中量级，兼顾速度与力量；WebAssembly 则是「轻量级」的第三波，因为它足够轻快，能在毫秒级完成工作。而现在有了 [SpinKube](https://www.spinkube.dev/) 这个开源栈，就有可能把在 Kubernetes 上开发与部署 WebAssembly 负载的体验理顺，更快、更可持续地释放这份算力。

如果你只想用一套技术栈呢？SpinKube 已提交给 CNCF，它能让你用单一技术栈完成安装、运行与优化。

Dolezal 邀请 ZEISS Group 的杰出架构师 Kai Walter 讲述：当公司被要求在若干严格约束下运行时——数据量持平或更高、资源更少、成本更低，同时还要复用既有技能与环境——他们是如何学会「用更少做更多」的。使用 Spin 与 WebAssembly，ZEISS Group 把密度从 400MB 降到 2MB，成本下降 60%，同时性能提升 43%。

Microsoft 首席产品经理 Ralph Squillace 讲述了开源基金会如何让创新成为可能，包括：

- Kubernetes：它的成熟与稳定让我们可以在它周围做创新。
- ContainerD 项目让贡献者能够做改进，而不影响已经在运行的容器。
- RunWasi 让工作负载可以和容器跑在同一个 Pod 里。
- KWASM 用来方便地安装 spin-shim。

> 💡 **译注**：这里「密度从 400MB 降到 2MB」指的是单个工作负载的镜像/运行时体积量级，不是内存占用——WebAssembly 模块只打包代码与能力声明，不需要整个操作系统用户空间，所以体积能降两个数量级。这也是它在冷启动与部署密度上占优的根本原因；代价是生态与系统调用兼容性仍在补齐，并非所有负载都适合迁移。

### [**主旨演讲：颁奖典礼**](https://kccnceu2024.sched.com/event/1YhJa/keynote-awards-ceremony?iframe=yes&w=100%&sidebar=yes&bg=no)

CNCF 社区由三大支柱构成：Governing Board、Technical Oversight Community 与最终用户。来自 Apple、负责 AIML 可观测性工程的 Alolita Sharma 宣布了新成立的 [End User Technical Advisory Board（TAB）](https://github.com/cncf/tab)。典礼上还颁发了奖项，表彰生态中表现卓越的最终用户。第三名与第二名分别由 Expedia 与 Shopify 获得。

今年的冠军是 CERN！在获奖感言中，来自 CERN 的 Ricardo Rocha 讲述了转向云原生如何成为一次游戏规则改变。他感谢了所有让开源成为可能的贡献者、维护者与最终用户。

**主旨演讲：Building IT Green**

Deutsche Bahn 平台战略与赋能方向首席顾问 Gualter Barbas Baptista 分享了 [Building IT Green](https://kccnceu2024.sched.com/event/1YhJk/keynote-building-it-green-a-journey-of-platforms-data-and-developer-empowerment-at-deutsche-bahn-gualter-barbas-baptista-lead-consultant-for-platform-strategy-and-enablement-deutsche-bahn?iframe=no&w=100%&sidebar=yes&bg=no)。Deutsche Bahn 想让货运与客运的铁路运输更可持续，而这件事无法靠基础设施本身完成。公司必须数字化，但数字化需要海量能源。于是他们启动了一项计划来回应这个问题，并借助开发者的自下而上推动。可怎么知道这些努力是否奏效？他们基于云的努力需要基于云的工具来度量足迹，而当时并不存在这样的工具。因此他们只能自己想办法度量效率与一致性。

公司采取了分三层的做法：

- Technology Platforms（技术平台）：以 Kubernetes 为底座，用标准化的优化手段构建平台，实现高效的云上运维。他们加入 [kube-downscaler](https://github.com/hjacobs/kube-downscaler) 做调度，按需管理与关停工作负载。
- Visibility（可见性）：Kepler 与 Grafana 让他们能从集群级一路评估到容器级的能耗统计，从而理解单个组件的消耗。他们确实需要为安全性与企业就绪度做更新，并且成功地把这些更新贡献了回去。
- Data（数据）：数据非常重要，仪表盘很漂亮。监控一切！

下图是这三层的关系：

{{< figure src="/images/posts/cncf/774-kubecon-cloudnativecon-europe-2024-day-three-the-power-of-sustainable-computing/01-green-three-layers.svg"
    caption="Deutsche Bahn 的可持续性三层：技术平台先做到可优化，Visibility 让能耗可见到容器级，Data 层再把观测结果变成决策依据。" >}}

Deutsche Bahn 在「如何度量能耗」这件事上仍处在早期阶段。Barbas Baptista 建议处于类似境况的公司从小处着手，把重点放在赋能开发者、让他们做出最好的决策上。

### **主旨演讲：负责任地创新**

Shopify 生产工程总监 Aparna Subramanian 触及了一个重要话题：如何在高效、可持续地扩容的同时，最大化利用既有基础设施。在这场题为[「负责任地创新：在 Kubernetes 时代如何驾驭可持续性」](https://kccnceu2024.sched.com/event/1YhJv/keynote-innovating-responsibly-how-to-navigate-sustainability-in-the-era-of-kubernetes-aparna-subramanian-shopify-david-meder-marouelli-11-mail-media-gmbh-todd-ekenstam-intuit-adrienne-jan-scaleway?iframe=no&w=100%&sidebar=yes&bg=no)的主旨演讲中，他介绍了 Shopify 大规模扩张其电商基础设施的经历，以及他们一直在思考的问题：最终用户与平台运维者各自如何看待这件事、可持续性看起来是什么样，以及为什么它必须成为一项共同责任。

Subramanian 邀请了来自全栈云厂商 Scaleway 的 Adrienne Jan。在 Scaleway，最大的碳排放来源是数据中心——让服务器保持凉爽是一项高资源消耗的活动。云厂商必须高效管理电力与水，才能变得更可持续。Scaleway 通过建议云用户执行他们称之为「code sobriety audits」（代码节制审计）的动作，成功显著降低了用量。这类审计针对的是「复杂代码消耗过多电力」这一问题。

1&1 Mail & Media GmbH 的 David Meder-Marouelli 与 Intuit 的 Todd Ekenstam 讨论了各自的可持续性做法。按 Meder-Marouelli 的说法，低效的最大来源是服务器：每一台跑着 Kubernetes 的服务器在空闲时都在耗电。答案是更大、利用率更高的机器，他还举例说明了如何更好地优化所需服务器数量。他建议先度量现状，然后编写自动化来按需创建与释放需要优化的资源。

Ekenstam 谈到了自动伸缩的威力：应对最重的负载，并在不再需要时释放资源。关键在于像对待服务器那样为工作负载设定规格并伸缩。为「省心」而多留的资源既昂贵又不可持续。Kubernetes 提供了自动、动态伸缩工作负载的方式，但配置这些机制可能相当复杂。为了解决这个问题，Intuit 正在用 AI 构建一种智能自动伸缩的方式。

Subramanian 认同「算力是很好的起点」，并以几条值得考虑的额外效率思路结束了演讲：

- 数据库：多少个数据库副本算太多？
- 存储桶是否配置了生命周期管理策略？
- 机器人流量与用户流量的延迟要求是否相同？
- 我们还能撤掉多少个自动伸缩的变通方案？
- 更大的集群是否比更小的集群更高效？

让我们一起努力，把云的可持续性变成可执行的行动！

另外，请关注近期[CNCF 与 Udemy 达成合作](https://www.cncf.io/announcements/2024/03/21/cncf-and-udemy-announce-partnership/)的公告！这项新合作将背书相关内容，服务于 CNCF 超过 **233,000** 名项目贡献者以及全球数百万现任与准云原生开发者，帮助他们为各类 CNCF 认证考试做准备。

---

## 总结

- **可持续性的第一步是换更轻的运行时**。WebAssembly + SpinKube 给出的量化收益（400MB→2MB、成本 −60%、性能 +43%）说明，运行时选择对能耗的影响可以是一个数量级。
- **「可优化」先于「可观测」**。Deutsche Bahn 的做法是先让平台本身能被关停、被调度（kube-downscaler），再谈度量能耗——顺序反了就会陷入「测出来也没法改」的困境。
- **能观测到容器级才有行动价值**。Kepler 提供的是能耗指标，Grafana 负责把它降到单组件粒度；只有到这个粒度，优化才对应到具体的 workload 而不是整台机器。
- **空闲是最容易被忽略的浪费**。Meder-Marouelli 的判断——每台跑着 Kubernetes 的服务器在 idle 时都在耗电——直指「大机器 + 高利用率」优于「多台小机器」。
- **为「省心」预留的资源是隐性成本**。Ekenstam 的这条经验与 Subramanian 的清单相互印证：多留的资源既不便宜也不可持续，应当用自动伸缩替代。
- **一句话**：这一天的核心不是某个新项目，而是把「环保」翻译成了工程上可执行的动作——换运行时、关空闲、看到容器、撤掉变通方案。
