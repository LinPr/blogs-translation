# Green Reviews 工作组：迈向衡量 CNCF 项目的可持续性足迹

> 原文标题：Green Reviews Working Group: Moving towards measuring the sustainability footprint of CNCF projects
> 原文链接：https://www.cncf.io/blog/2024/03/19/green-reviews-working-group-moving-towards-measuring-the-sustainability-footprint-of-cncf-projects/
> 发布日期：2024-03-19

---

## 核心要点

- Green Reviews WG 隶属于 CNCF 的 TAG ENV，目标是为每个请求评估的 CNCF 项目发布**可持续性足迹**报告，并给出降低足迹的建议。
- 2024 年 Q1 完成的首个里程碑是一套自动化评估流水线：GitHub Action 触发 → 拉起 Equinix Metal → Flux 部署 → 跑测试用例 → Kepler 采能耗 → 发布指标。
- 基础设施已全部投入运行：Kubernetes 集群跑在社区实验室的 Equinix Metal 裸金属服务器上，选择裸金属的原因是只有这样才能拿到准确能耗读数。
- 第一个试点项目是 **Falco**，指标按 **SCI（Software Carbon Intensity）** 规范计算——它即将成为 ISO 标准。
- 当前交付的是 **v0.1**，仍有三项待改进：release 触发的 GitHub Actions 定义、按需拉起 Equinix 服务器、指标质量与数量的持续提升。
- 截至撰文时，项目已累计 100+ commits、处理 10+ issues；指标的最终发布位置尚未确定，CNCF devstats 是一个候选。

## 导读

云计算的能耗问题已经不需要再论证，缺的是「怎么量」。这篇文章介绍的是 CNCF 内部一个专门做这件事的工作组：它不写规范，而是搭一条流水线，让「某个项目的某个 release 到底消耗了多少电、排了多少碳」变成可重复、可公开的数据。文章交代了职责划分（WG 出平台与指标，项目方出配置与用例）、技术选型的原因（为什么必须裸金属、为什么用 Kepler 而不是估算），以及 v0.1 阶段还没填上的坑。对关注绿色软件或正在做能效度量的读者，这份「工程实施清单」比任何倡议书都有价值。

---

*本文转载自 [Cloud Native Sustainability 博客](https://tag-env-sustainability.cncf.io/blog/2024-green-reviews-working-group-measuring-sustainability/)，作者：Antonio di Turi、Imma Valls、Kristina Devochko、Leonard Pahlke、Niki Manoledaki、Ross Fairbanks。*

### *在本文中，我们来看 Green Reviews 工作组如何推动持续衡量 CNCF 项目的可持续性足迹*

## 认识 Green Reviews 工作组及其使命

云计算有着显著且快速增长的环境影响，这源于对云服务不断上升的需求，尤其是像生成式人工智能（GenAI）这类资源密集型应用。为了识别并应对云原生与开源领域的可持续性挑战，一些云原生社区成员发起成立了环境可持续性技术咨询组（TAG ENV），它在云原生计算基金会（CNCF）的框架下运作。你可以在我们的[官网](https://tag-env-sustainability.cncf.io/)上了解更多关于 TAG ENV 的信息。

TAG ENV 设立了称为工作组的子组，以承载范围更窄的活动。目前 TAG ENV 下有两个工作组（WG），其中之一就是本文要讨论的 **Green Reviews WG**。Green Reviews WG 产出的源代码、文档及其他相关内容都在下面这个 GitHub 仓库中：<https://github.com/cncf-tags/green-reviews-tooling>。

**[Green Reviews WG](https://github.com/cncf/tag-env-sustainability/tree/main/working-groups/green-reviews)** 的主要目标是评估 CNCF 项目的环境可持续性足迹，并就如何随时间降低该足迹提供指导与建议。通过提供一套收集此类可持续性洞察的框架，并让这些数据对所有 CNCF 项目公开可用，我们正在为持续改善 CNCF 全景的整体生态足迹做出贡献。[Green Reviews WG 章程](https://github.com/cncf/tag-env-sustainability/blob/main/working-groups/green-reviews/charter.md) 进一步阐述了该工作组的使命与愿景。

通过评估 CNCF 项目的环境可持续性足迹，工作组希望提升认知，并为项目维护者提供关于其项目可持续性状况的有意义洞察。此外，工作组还希望提供指导性支柱，帮助项目维护者在每个新版本中做出明智决策，改善项目的可持续性状况。

最后，我们相信这些数据对 CNCF 项目的最终用户与采用者同样有帮助，并有助于在云原生与开源领域形成更广泛的可持续性意识。

## 把 Green Reviews WG 的目标付诸行动

衡量软件的可持续性足迹并非易事。我们的愿景是：WG 会为每一个请求可持续性足迹评估的 CNCF 项目版本计算可持续性数据。为实现这一愿景，我们的目标是开发一套能与其它 CNCF 项目现有软件生命周期良好集成的工作流。为此，我们正在构建一套用于执行可持续性评估的自动化工作流。这正是 WG 于 2024 年第一季度、在 KubeCon + CloudNativeCon Europe 2024 前夕完成的那个[里程碑](https://github.com/cncf-tags/green-reviews-tooling/milestone/1)的主要目标。该里程碑以及[路线图](https://github.com/cncf-tags/green-reviews-tooling?tab=readme-ov-file#roadmap)都可以在项目仓库中找到。

为实现该目标，WG 需要与 CNCF 项目紧密协作，以确保正确的软件运行在正确的平台上、使用贴近真实的测试用例，并满足所有技术要求。在这方面，值得提一下 WG 与请求评估的 CNCF 项目之间的职责划分。更细粒度的信息可以在 **[Green Review WG 章程](https://github.com/cncf/tag-env-sustainability/blob/main/working-groups/green-reviews/charter.md)** 中找到。

WG 负责搭建基础设施，包括执行可持续性足迹评估所需的全部硬件与软件。它还负责定义并计算评估 CNCF 项目环境可持续性足迹所需的指标。

另一方面，CNCF 项目负责提供在 Green Reviews WG 技术平台上安装软件所需的配置。它们还需要提供用例，供 WG 对相应项目进行基准测试。

换句话说，WG 提供一个技术平台——包括必要的基础设施与工具链——供 CNCF 项目评估自身的可持续性足迹。这一过程需要大量实验。我们希望确保计算出的指标尽可能可靠。在撰写本文时，业界还没有关于如何执行软件可持续性足迹评估的既定定义或行业标准。WG 的调研在探索可用工具与方法论之间取得平衡，同时应用应用部署的最佳实践，例如采用 GitOps 实践与工具，以及平台自动化。

### 构建评估 CNCF 项目可持续性足迹的工作流

要直观理解 WG 正在设计的第一版工作流，一个好办法是看下面这张架构图：

{{< figure src="/images/posts/cncf/767-green-reviews-working-group-moving-towards-measuring-the-sustainability-footprint-of-cncf-projects/01-pipeline.svg"
    caption="评估流水线：一次 release 触发 GitHub Action，依次完成资源拉起、平台部署、用例执行与指标发布。" >}}

WG 的工作流愿景是：每一个请求可持续性足迹评估的版本，都会触发 [Green Reviews 仓库](https://github.com/cncf-tags/green-reviews-tooling)中定义的一个 GitHub Action，从而启动一条基准测试流水线。这条流水线要做的事是：

1. 拉起 Equinix Metal 资源
2. 安装 Kubernetes 及所有需要的可观测性工具
3. 安装待评估的软件
4. 执行必要的测试用例
5. 采集可持续性相关指标
6. 发布可持续性指标

我们很高兴地宣布，我们的云基础设施现已全面投入运行。我们的 Kubernetes（k8s）集群托管在社区实验室的 Equinix Metal 服务器上。集群采用 GitOps 方式，使用 Flux 部署 Kepler、Prometheus 和 Grafana 等可观测性工具。我们的基础设施搭建记录在[这里](https://github.com/cncf-tags/green-reviews-tooling/blob/main/docs/infrastructure/README.md)。这些对于开展可持续性足迹评估至关重要。尤其是 [Kepler](https://github.com/sustainable-computing-io/kepler)，它是一个 CNCF 项目，使用 eBPF 与 RAPL 在从裸金属到公有云虚拟机的各类云环境中提供准确的能耗指标，并将这些指标关联到 Pod 和其他 Kubernetes 资源上。

Flux 负责部署所有选定的可观测性工具以及 CNCF 项目。在 GitHub Action 触发所有已定义的用例之后，Kepler 将产出能耗指标，并以原生方式导出到 Prometheus。

下图把平台的职责分成四层，便于看清每一层由谁负责：

{{< figure src="/images/posts/cncf/767-green-reviews-working-group-moving-towards-measuring-the-sustainability-footprint-of-cncf-projects/02-layers.svg"
    caption="四层职责划分：触发层由项目发起，基础设施与观测层由 WG 提供，指标层统一到 SCI。" >}}

### 可持续性指标与 Software Carbon Intensity 规范

这套基础设施被用于生成初始数据，以按照 [Software Carbon Intensity](https://learn.greensoftware.foundation/measurement#software-carbon-intensity-specification)（SCI）规范计算 Falco 的碳强度。SCI 由 [Green Software Foundation](https://greensoftware.foundation/) 制定，即将成为 [ISO 标准](https://www.iso.org/standard/86612.html)。这个看板展示了 SCI 的各项因子，例如 Falco 的能耗、Equinix 所在地理位置的碳排放，以及软件所运行硬件的隐含碳。该看板是一个公开的 Grafana 看板，体现了我们对透明度与持续改进的承诺。

可持续性足迹指标并不局限于 SCI 规范，但我们把它当作北极星。这也是展示一个云原生参考架构的机会。关于这些测量的更多信息可以在项目的[文档](https://github.com/cncf-tags/green-reviews-tooling/blob/main/docs/measurement/sci.md)中找到。要访问公开的 Grafana 实例并查看看板，请按[这里的步骤](https://github.com/cncf-tags/green-reviews-tooling/blob/main/docs/infrastructure/README.md#monitoring)操作。

在撰写本文时，可持续性指标的发布位置尚未确定。[CNCF devstats](https://devstats.cncf.io/) 正被讨论为另一个可能的位置，用来让这类数据公开可用。

> 💡 **译注**：为什么要区分「能耗」和「碳强度」？因为能耗（kWh）只说明用了多少电，而同样的电量在不同电网下对应的碳排放可以差一个数量级——SCI 把能耗乘以所在区域的碳强度系数，再加上硬件制造分摊的隐含碳，才得到一个可以跨项目、跨地区比较的数值。这也解释了为什么评估必须绑死在一个具体的地理位置（这里是 Equinix 机房）上：脱离电网碳强度谈「绿色」是没有意义的。

### 可持续性足迹评估与基准测试流水线的下一步

Kubernetes 集群的持续运行引出了一个问题：这个方案本身有多可持续？有些决定是被迫的，例如必须使用裸金属服务器才能获取准确的能耗指标。但随着技术平台工作的推进，新的问题不断浮现。

我们能否在执行可持续性足迹评估时按需创建节点，而不是一直让节点运行？另一个改进机会是，目前 Falco 始终处于部署状态、内核始终在被测试，我们希望在 KubeCon + CloudNativeCon Europe 2024 之后改进这一点，让流水线本身消耗的能量尽可能少。这些问题对 WG 的使命至关重要，我们期待社区的建议与贡献。

此外，可持续性足迹评估本身将是我们需要在下一个里程碑中处理的事情。WG 的目标是让可持续性足迹评估流水线对 CNCF 项目维护者（例如 Falco 维护者）有用。随着项目进入「评审」阶段，我们将继续与各项目维护者协作。这类可持续性足迹评估的灵感来自 TAG Security 的安全评估（TSSA）等已被 CNCF 项目采用的流程。关于 Green Reviews WG 与 CNCF 项目维护者之间协作的更多信息可以在[文档](https://github.com/cncf-tags/green-reviews-tooling/tree/main/docs/cncf-projects)中找到。**有兴趣让项目接受评估的 CNCF 项目维护者，欢迎在[这里](https://github.com/cncf/tag-env-sustainability/issues/223)表明意向！**

请注意，在撰写本文时，上述愿景中只有部分组件已投入生产。如果你想了解更多 Green Reviews WG 当前工作的最新状态，请加入我们在 [Green Reviews WG Slack 频道](https://cloud-native.slack.com/archives/C060EDHN431)或 [TAG ENV Slack 频道](https://cloud-native.slack.com/archives/C03F270PDU6)的社区，或查看 GitHub 上的[文档](https://github.com/cncf-tags/green-reviews-tooling/tree/main/docs)。

## 回顾 Green Reviews WG 至今的历程

自 2023 年在 KubeCon + CloudNativeCon North America 上正式宣布以来，Green Reviews 工作组（WG）走过了一段旅程，在云原生生态的可持续性领域不断取得进展。

回顾 WG 的进展，我们想分享迄今为止达成的里程碑：通过协作努力，我们达到了最初的 **100+** 次提交，并成功处理了最初的 **10+** 个 issue。该组的 GitHub 仓库正在逐步成型，由活跃的讨论驱动并不断积聚势头，尤其是与 Falco 项目团队的首次合作——Falco 将是第一个借助 WG 技术平台执行可持续性足迹评估的试点 CNCF 项目。

过去几个月里，WG 面临了许多挑战：我们不得不同时保持多条工作流并行，并确保持续推进：设计工作流、搭建基础设施、按既定要求安装配置并运行 Falco、以及确定用于计算可持续性指标的框架。

最近的这个里程碑更加困难，因为我们必须在方案的可扩展性与「构建一套可复现的可持续性足迹评估工作流」这一现实需求之间取得平衡。项目仍然非常年轻，我们必须学会如何以透明、开源的方式最好地协作，并记录每一个步骤。

Falco 项目本身也很有挑战性，因为许多 WG 贡献者并不熟悉这款安全软件的复杂特性。确保 Falco 在正确的负载下运行、尤其是保持一个有意义的内核事件率（`kernel_event_rate`），是件困难的事，但幸运的是 Falco 的维护者与贡献者非常乐于协作。

在 KubeCon + CloudNativeCon Europe 2024 之前，WG 的目标是向社区展示可持续性足迹评估工作流的首个实现。在撰写本文时，**v0.1 版本**已经上线运行，但仍需改进，包括：

- 定义 CNCF 项目发布时将触发的 GitHub Actions 工作流；
- 按需配置 Equinix 服务器所需的步骤；
- 持续提升可持续性指标的质量与数量；

关于未来的更新与增强，请参考 WG 在 GitHub 上的[路线图](https://github.com/cncf-tags/green-reviews-tooling#roadmap)。

## Green Reviews WG 一直在寻找新的贡献者——来加入我们吧！💚

**Green Reviews 工作组**所进行的所有活动与沟通都是透明、公开、对所有人开放的。工作组完全由志愿者运营，一直在寻找新的贡献者来帮忙完成任务。仓库里总是有一些[带有「help wanted」等标签的 issue](https://github.com/cncf-tags/green-reviews-tooling/issues?q=is%3Aopen+is%3Aissue+label%3A%22help+wanted%22)，大家可以领取或者结对处理！

如果你在寻找从技术角度为云原生可持续性领域项目做贡献的方式，那你来对地方了！我们的工作组多元且包容，我们乐于欢迎每一位愿意加入并为小组做贡献的人。

开始贡献之旅的方式有很多。我们推荐看看下面这些资源，如果你想深入了解，它们应该能提供足够的信息帮你起步。或者，干脆参加一次会议，和我们一起边做边学！

- 阅读博客 [Getting started as a TAG Environmental Sustainability Contributor](https://tag-env-sustainability.cncf.io/blog/2023-getting-started-as-tag-env-contributor)。这是一份关于如何在 TAG Environmental Sustainability 中起步的通用指南，文中提供的许多步骤同样适用于 Green Reviews WG。
- 查看 [Green Reviews WG 章程](https://github.com/cncf/tag-env-sustainability/blob/main/working-groups/green-reviews/charter.md)。它概述了 WG 的动机、范围、目标、非目标与交付物。
- 阅读 green-reviews 工具仓库中的[文档](https://github.com/cncf-tags/green-reviews-tooling/tree/main/docs)。
- 加入 [CNCF Slack](https://slack.cncf.io/) 工作区中的 WG Slack 频道 [#tag-env-wg-green-reviews](https://cloud-native.slack.com/archives/C060EDHN431)，并参加小组[会议](http://bit.ly/wg-green-reviews)。
- 查看工作组的待办列表，找出适合新手的问题，并看看[贡献指南](https://github.com/cncf-tags/green-reviews-tooling/blob/main/CONTRIBUTING.md)！各类贡献都欢迎：代码、issue、产品路线图方面的建议、提问，以及文档。

**Green Reviews WG** 鼓励并欢迎任何人做贡献。如果你有想法，别犹豫，通过提交 [GitHub issue](https://github.com/cncf-tags/green-reviews-tooling/issues/new) 或在 Slack 频道发帖告诉小组。

我们正在一段激动人心的旅程上，其中充满协作、实验、研究、创新和「边做边学」的机会。我们在一起创造影响，为更可持续的云原生与开源版图铺路，我们希望这篇文章给你带来的启发能让你加入我们的旅程！

## 总结

- **它补的是「可测量」这一环**：在缺少行业标准的情况下，先跑通一条可重复的评估流水线，再谈指标体系的完善，这个顺序是务实的。
- **裸金属不是偏好而是硬约束**：RAPL 读数在虚拟化层会被遮蔽或失真，要拿到可信的能耗数据只能上裸金属；这也解释了为什么「按需拉起节点」会成为下一步优化目标。
- **SCI 是当前最好的公共坐标**：能耗 × 电网碳强度 + 硬件隐含碳，让不同项目、不同地区的碳强度可以横向比较；它将成为 ISO 标准，这让数据具备长期价值。
- **v0.1 的边界要看清**：release 触发的 Action 还没最终定义、Equinix 服务器还不能按需开通、指标质量仍在打磨，用于正式对比结论前需考虑这些限制。
- **参与门槛不高**：仓库里有大量 `help wanted` issue，从文档到工具链都有空位，无需是可持续性领域专家也能贡献。
- 一句话：Green Reviews WG 把「绿色软件」从倡议变成了可公开复现的测量工程。
