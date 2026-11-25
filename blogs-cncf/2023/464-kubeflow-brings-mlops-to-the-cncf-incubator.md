# Kubeflow 进入 CNCF 孵化器：把 MLOps 带进云原生

> 原文标题：Kubeflow brings MLOps to the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2023/07/25/kubeflow-brings-mlops-to-the-cncf-incubator/
> 发布日期：2023-07-25

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，Kubeflow 成为 CNCF 孵化项目，与 Istio、Knative、OpenTelemetry、Backstage、Cilium 等 38 个孵化项目并列。
- 项目 2017 年由 Google 创建，目前有 10 个商业发行版、150+ 家公司参与贡献、28K+ GitHub Star、9,000+ Slack 成员，五年间发布了 15 个版本。
- 组件按工作组划分：Notebooks、Training Operator、AutoML（Katib）、Pipelines、Manifests 各由一个半独立工作组维护，KServe 虽是独立项目但被纳入安装与测试流程。
- 下一个版本 v1.8 定于 2023 年 10 月发布，重点是 Kubeflow Pipelines 2.0 GA，并对 Kubernetes、Kustomize、Istio、Argo、Knative 等依赖锁定版本做组合验证。
- 它把 Kustomize、Knative、Istio、Certificate Manager、Argo 打包复用，并与 gRPC、Prometheus 生态对接；KubeRay 与 MLflow 的集成正在进行中。

## 导读

Kubeflow 大概是 Kubernetes 上最有名的机器学习平台，但它长期顶着「Google 出品」的标签，企业采购时总会问一句：这东西到底谁说了算？2023 年 7 月，CNCF TOC 投票接纳它进入孵化阶段，这个问题有了答案——中立基金会治理。这篇公告交代了项目的来路、五个工作组各自负责什么、v1.8 的路线图，以及 19 位来自微软、IBM、VMware、Bloomberg、AWS、Canonical 等公司的人怎么评价这件事。如果你在评估「Kubernetes 上跑 ML」该选什么，这里能看到 Kubeflow 的能力边界和它的下一步。

---

[CNCF 技术监督委员会（TOC）](https://www.cncf.io/people/technical-oversight-committee/)已投票通过，接纳 [Kubeflow](https://www.kubeflow.org/) 成为 CNCF 孵化项目。

> 💡 **译注**：CNCF 的项目成熟度分 Sandbox、Incubating、Graduated 三级。进入孵化意味着项目已通过 TOC 对治理结构、社区健康度和采用情况的审查，并把商标与决策权交给中立基金会——对企业来说，这是「不会因为某家厂商战略调整就断供」的实质保障，也是很多团队敢把它放进生产的前提。

Kubeflow 是一个开源、社区驱动的项目，用于在 Kubernetes 上部署和管理机器学习（ML）技术栈。Kubeflow 社区为那些用 TensorFlow、PyTorch、XGBoost、Apache MXNet 等主流框架开发和部署分布式机器学习的用户，持续开发并维护着 Kubernetes 原生的 MLOps 能力。

Kubeflow 于 2017 年由 Google 创建。今天，基于 Kubeflow 的商业发行版有十个，这些发行版团队又反哺了 Kubeflow 数以百计的贡献者，支撑起数以千计的用户。Kubeflow 社区涵盖 150 多家公司，自五年多前首次发布以来已交付 15 个主要版本，帮助用户利用 Kubernetes 原生的可扩展性、安全性、资源分配和声明式运维能力，更快、更省地交付模型。

「Kubernetes 环境提供了可重复性、可扩展性和快速交付能力，是运行 AI 与 ML 项目的理想场所，」TOC 赞助人 Ricardo Rocha 表示。「Kubeflow 填补了一块空白：它交付机器学习流水线与 MLOps，同时与庞大的社区以及其他工具和项目紧密协作，让生态更加完整。我们很期待看到 Kubeflow 在 CNCF 内成长，也期待 MLOps 领域接下来的进展。」

项目与 CNCF 及 ML 社区的集成已经相当深入。为了强化 Kubernetes 这一底座，Kubeflow 把 Kustomize、Knative、Istio、Certificate Manager 和 Argo 的能力集成打包，用它们简化安装、可扩展性、服务网格、安全与工作流管理。它同时与 gRPC、Prometheus 等社区对接，与 KubeRay、MLflow 的集成工作也在进行中。

## 主要组件

- Kubeflow 整合了来自五个半独立工作组的软件，用 Kubernetes 原生的效率简化机器学习模型开发与部署的端到端流程。这些工作组包括：
  - **Notebooks 工作组**构建 Jupyter、VSCode 和 R-Studio 笔记本中的交互式开发环境，加速模型开发与实验。该工作组还开发 Kubeflow 的中央 Dashboard 和 Web 应用，让用户更容易地可视化数据。
  - **Training Operator 工作组**开发 Training Operator 软件，在 Kubernetes 上实现分布式 ML 训练。它利用多种分布式策略，在多 GPU 上训练大规模深度神经网络（DNN）模型。Training Operator 允许使用多种调度技术（例如 Volcano）和弹性训练，为 ML 训练节省算力；它支持所有主流 ML 框架，并为数据科学家提供简单的 SDK，让他们在 Kubernetes 上训练模型。
  - **AutoML 工作组**开发名为 Katib 的自动化模型开发软件，包含超参数调优以及神经架构搜索（NAS）等模型优化特性。Katib 提供多种优化算法来评估 ML 模型的最佳参数，并通过各种 Early Stopping 技术节省算力；它还允许用户测试模型配置参数的多种组合，并通过实验追踪 UI 或 SDK 评估结果，挑出性能最优的方案。
  - **Kubeflow Pipelines 工作组**开发把 Python ML 脚本转换成稳定工作流模板的软件。工作流模板可复用，Kubeflow Pipelines 让实验和管理负载都变得简单。执行期间，Kubeflow Pipelines 借助先进的 workflow 管理和监控能力，以及高效的 Kubernetes 运维，简化分布式工作流自动化。
  - **Manifests 工作组**开发 Kubeflow 的安装流程，既覆盖单个组件，也覆盖全部组件。由于 Kubeflow 运行在 Kubernetes 底座上，它的安装流程使用 Kustomize。
  - **KServe 项目**开发基于 Kubernetes、高度可扩展且标准化的模型推理平台。KServe 虽然是一个独立项目，但被纳入 Kubeflow 的安装和测试流程。KServe 在顺畅的端到端 MLOps 工作流中扮演关键角色，极大简化了机器学习模型在生产环境中的服务化。

项目既可以作为独立组件部署，也可以组成完整的端到端系统。

{{< figure src="/images/posts/cncf/464-kubeflow-brings-mlops-to-the-cncf-incubator/01-components.svg"
    caption="Kubeflow 的组件构成：五个工作组各自维护一个组件，KServe 作为独立项目被纳入安装与测试流程；组件可单装，也可拼成端到端流水线。" >}}

## 重要里程碑

- GitHub Star 28K+
- 参与贡献的公司 150+
- 累计 committer 15K+
- 累计 GitHub 贡献 55K+
- Slack 成员 9,000+
- 自 2017 年以来发布 15 个版本

展望未来，Kubeflow 项目的重心是实现 v1.8 路线图，该版本将于 2023 年 10 月发布。新特性包括 Kubeflow Pipelines 2.0 GA、提升规模指标的新 AutoML 实验特性，以及 Training Operator 在高级模型并行技术和自定义 gang 调度器支持方面的增强。1.8 版本将针对 Kubernetes、Kustomize、Istio、Certificate Manager、Argo 和 Knative 的确定依赖版本组合进行测试。

作为 CNCF 托管的项目，Kubeflow 归属于一个与其技术利益一致的中立基金会，同时也是更大的 Linux 基金会的一部分——后者提供治理、市场支持和社区外联。该项目加入了另外 38 个[孵化](https://www.cncf.io/projects/)技术，包括 Backstage、Cilium、Istio、Knative、OpenTelemetry 等。关于每个成熟度等级的要求，请查看 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

## 各方寄语

> 「在微软，我们致力于开源和云原生技术，尤其是当它们能支撑新一代 AI 驱动的智能应用时。我们已经看到 Kubeflow 的力量——它让数据科学家和工程师能够快速、轻松地在 Kubernetes 上开发、部署和管理机器学习负载，尤其是通过 [Kubeflow on AKS](https://azure.github.io/kubeflow-aks/main/) 项目。如今 Kubeflow 成为 CNCF 的一部分，我们期待继续与社区协作，进一步推动 Kubeflow 的创新。」
>
> —— Lachie Evenson，Microsoft 首席产品交付经理

> 「Kubeflow 被接纳为 CNCF 孵化项目，我非常激动。我们当初启动 Kubeflow 时，设想的是打造最简单、最可靠、最可扩展的 Kubernetes 机器学习平台。在社区的帮助下，我们取得了长足进步。但只有一个公开、透明治理的平台，我们才算真正成功。有 CNCF 的支持，我们现在确信这一点能够实现。我期待这个平台在成长与成熟的下一个阶段带来的种种可能。」
>
> —— David Aronchick，Expanso CEO

> 「2018 年我们启动 Kubeflow 时，核心原则之一就是做一个开放的 ML 平台。作为孵化项目加入 CNCF，是朝着这个目标迈出的一大步。我深深感谢那些不辞辛劳把项目推到这一里程碑的众多贡献者。」
>
> —— Jeremy Lewi，软件工程师

> 「Kubeflow 让从业者能用开源工具规模化地运行 AI。它面向工作流自动化、可移植性和代码可复现性这些紧迫的行业挑战而设计，让用户能够开发并部署机器学习模型，简化运维。Canonical 很高兴看到 Kubeflow 加入 CNCF。我们期待通过 Charmed Kubeflow 发行版扩大产品采用，与社区一起把 MLOps 带给全世界更多的人。」
>
> —— Andreea Munteanu，Canonical MLOps 产品经理

> 「Kubeflow 今天加入 CNCF，是过去五年众多贡献者倾力付出的结果，也是项目激动人心的新篇章的开始！我期待看到社区在厂商中立的治理模式下成长和成熟。」
>
> —— Mathew Wicks，Kubeflow maintainer

> 「Kubeflow 项目诞生于简化 Kubernetes 上 AI/ML 生命周期部署与管理的初衷。凭借可以自由选择使用 Kubeflow 生态中的哪些组件、以及构建自己的发行版的能力，Kubeflow 支撑起广泛的机器学习用例。作为新的 CNCF 孵化项目，我很期待有机会壮大 Kubeflow 社区，为项目带来更多用户、贡献者和领导者。」
>
> —— Andrey Velichkevich，KubeFlow AutoML 与 Training 工作组联合主席

> 「多年来 Kubeflow 发展迅猛，已经成为 Kubernetes 上事实上的 MLOps 平台。随着生成式 AI（ChatGPT）的快速进步，训练、微调和部署自定义大语言模型（LLM）的需求巨大，而这需要海量算力和数据。Kubeflow 提供了一个高性能、经过优化的平台，来管理这些基础模型的整个 ML 生命周期。借助先进的数据并行和模型并行机制，它可以在大型 GPU 集群上无缝扩展。我对 Kubeflow 的孵化之旅感到兴奋，也期待它在 CNCF 生态中成长。」
>
> —— Johnu George，KubeFlow Training 与 AutoML 工作组联合主席、Nutanix 资深工程师

> 「2018 年，我们相信 Kubeflow 会成为在 Kubernetes 上运行分布式机器学习负载的事实选择，于是把绝大部分分布式模型训练任务迁移到了 Kubeflow。回过头看，我们采用并维护 Kubeflow 的决定是对的。祝贺整个 Kubeflow 社区取得这一重大成就！我们由衷感谢多年来投入无数小时把项目推到这一里程碑的众多贡献者和 maintainer。我们期待看到项目在 CNCF 生态中继续繁荣。」
>
> —— Yuan Tang，Kubeflow 与 Argo 项目负责人、Akuity 创始工程师

> 「对我们 MavenCode 来说，Kubeflow 帮助培育了一种协作文化，让数据科学家、工程师和其他利益相关方之间能够顺畅互动。它提供了我们团队处理大规模 ML 工作流和数据集所需的弹性算力扩展框架，从而能快速解锁 AI 之旅中的新可能。看到 Kubeflow 这些年的成长非常棒，而如今它成为 CNCF 社区的一部分，我们对未来更感兴奋。」
>
> —— Charles Adetiloye，MavenCode 首席 AI 与 MLOps 平台工程师

> 「多年来，Kubeflow 一直是企业级开源 MLOps 的核心组成部分。随着它在 MLOps 生态中走向成熟，我们很高兴看到它在 CNCF 中进一步发展。」
>
> —— Josh Patterson，Patterson Consulting CEO

> 「祝贺 Kubeflow 社区进入 CNCF。自项目早期起，IBM 就是长期贡献者，并把 Kubeflow 引入我们的 Watson Pipelines 产品。我们通过支持它在 Red Hat OpenShift 平台和 IBM Power 上的采用，帮助壮大了 Kubeflow 社区。」
>
> —— Brad Topol，IBM 杰出工程师、开放技术总监

> 「与其他 Kubeflow 社区成员合作，VMware 很高兴参与项目加入 CNCF 的旅程。这项共同努力体现了我们对机器学习领域开放协作与创新的承诺。通过继续参与社区，我们很兴奋能成为项目下一个里程碑的一部分，也期待它对塑造机器学习未来的积极影响。」
>
> —— Anna Jung，VMware 资深 ML 开源工程师

> 「Kubeflow 的目标是成为机器学习的 Kubernetes，让 ML 平台像 Kubernetes 对容器平台所做的那样，人人可用——不仅是研究机构，还有金融、医疗这类受监管行业，以及注重隐私的组织。我正在努力让项目默认就是安全的，确保用户数据保持私密。」
>
> —— Julius von Kohout，Kubeflow 开发者

> 「活跃的 Kubeflow 社区和用户对项目加入 CNCF 的反馈压倒性地积极。这会给项目一个中立的空间去生长，也会带来更多代码和领导力层面的贡献者。它还会给项目带来更多组织化运作和指导，让其他基于 Kubeflow 的发行版和相关技术能在 Kubernetes 生态中成长。」
>
> —— Amber Graner，Kubeflow 社区成员、开源布道者、社区成长与领导力专家

> 「随着 AI 在 Bloomberg 产品中扮演越来越重要的角色，为工程师提供支持分布式训练和生产服务（尤其是基于 GPU）的内部基础设施变得至关重要。Kubeflow 的 Training Operator 以及与 KServe 的集成，在我们云原生机器学习基础设施中发挥着重要作用——它为我们的数据科学家和 AI 工程师在规模化训练与部署模型时管理机器学习模型的生命周期。我们很自豪自项目诞生起就是 Kubeflow 社区的一员，并持续做出贡献推动 Kubeflow 生态发展，让它成为一个全面的解决方案，为所有人优化并简化端到端 ML 工作流。」
>
> —— Yuzhui Liu 与 Dan Sun，Bloomberg 云原生计算运行时工程团队负责人

> 「Aurora 采用 Kubeflow，是因为我们看到这个平台在构建训练流水线方面功能丰富且灵活。我们很高兴成为 Kubeflow 社区的一员，也乐于庆祝 Kubeflow 被接纳为 CNCF 孵化项目。这对 Kubeflow 是一个重大里程碑，我们期待它进一步成熟，成为云上 MLOps 的事实平台。」
>
> —— Vinay Anantharaman，MLOps 负责人

> 「DKube 是最早采用 Kubeflow 的公司之一，为全球客户提供面向本地部署、气隙环境和混合安装的企业级 MLOps 产品。过去几年，基于 DKube 的 Kubeflow 实现已在生物制药、航空航天、国防、政府和零售分析等众多行业投入商用。DKube 团队很高兴看到 Kubeflow 成为 CNCF 项目，这会进一步提升采用率。」
>
> —— Ajay Tyagi，DKube.IO 高级总监

> 「Kubeflow 帮助客户加速 Kubernetes 原生 AI/ML 平台开发：它让客户保持负载的可移植性、构建混合工作流以利用云上特有的创新，并通过满足自身需求的定制配置最大化部署灵活性。[Kubeflow on AWS](https://awslabs.github.io/kubeflow-manifests/) 让选择在全组织统一标准化到 Kubernetes 的客户，能够在 Amazon EKS 之上构建这样的 ML 平台，解决广泛的机器学习用例。过去几年 Kubeflow 取得了巨大进步，我很高兴看到它加入 CNCF 生态并进一步发展。」
>
> —— Suraj Kota，AWS 高级软件开发工程师

---

## 总结

1. **这是一次治理层面的迁移，不是技术发布**：Kubeflow 的代码和组件没有变，变的是决策权归属——从 Google 交给 CNCF 的中立治理，企业采用时不再需要担心单一厂商的路线图。
2. **组件是松耦合的，可以只取所需**：需要交互式开发就装 Notebooks，需要编排就装 Pipelines，需要推理就上 KServe；Manifests 工作组用 Kustomize 负责把这些拼起来。
3. **v1.8 的关键词是「可组合版本」**：Pipelines 2.0 GA、Training Operator 的模型并行与 gang 调度、以及对 Kubernetes/Istio/Argo/Knative 的锁定版本组合测试——后者才是生产落地的真正门槛。
4. **适用边界要想清楚**：Kubeflow 的价值建立在「已经在用 Kubernetes」这个前提上；如果只是跑一次训练、没有多租户和流水线诉求，它的复杂度会变成负担。
5. **大模型时代它押注在分布式训练**：官方叙事已经把 LLM 的数据并行/模型并行能力放到台前，这也解释了为什么 Training Operator 和 KServe 是后续投入重点。
