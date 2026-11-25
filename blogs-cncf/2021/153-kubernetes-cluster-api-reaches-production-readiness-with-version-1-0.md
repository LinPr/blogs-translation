# Kubernetes Cluster API 达到生产就绪，发布 1.0 版本

> 原文标题：Kubernetes Cluster API reaches production readiness with version 1.0
> 原文链接：https://www.cncf.io/blog/2021/10/06/kubernetes-cluster-api-reaches-production-readiness-with-version-1-0/
> 发布日期：2021-10-06
> 原文作者：Cluster API Maintainers

---

## 核心要点

- Cluster API v1.0 宣布生产就绪，API 正式进入 **v1beta1**，从 alpha 阶段直接跳到「生产可用」的定位。
- 判断生产就绪的核心依据不是语义版本号，而是用户反馈：项目此前已被大量公司用于生产，团队也早已按生产级保障在运作。
- 过去一年的投入集中在代码、API、文档的稳定性，以及为 Kubernetes 发布提供输入的测试信号；同时提供 API 版本间的自动转换，并可用 `clusterctl` 自动升级。
- 已有的 API 版本均维持一年以上支持期；v1.0 不会拖慢开发速度，新特性仍通过 feature flag 与 experimental 目录孵化。
- 下一代重点是 ClusterClass 与 managed topologies，用声明式方式大幅简化多集群的创建、升级与运维；路线图上还有 cluster autoscaler 集成、可插拔负载均衡、托管外部 etcd、可插拔运行时扩展。
- 用户名单覆盖 Twilio（裸金属上 100+ 生产集群）、Daimler TSS（约 700 个集群、3,500 台机器）、Deutsche Telekom、美国陆军、AWS EKS Anywhere、Azure、Red Hat、VMware 等。

## 导读

这篇文章是 Cluster API 项目组的 v1.0 发布公告，回答一个问题：为什么这个长期挂在 alpha 标签下的项目，此刻宣布自己生产就绪。答案不是「版本号终于涨了」，而是「用户早就在生产里用了很久」，版本号只是追上事实。文章主体是十几家公司的实践证言——Twilio、Giant Swarm、Daimler TSS、美国陆军、Microsoft Azure、AWS、Red Hat、VMware 等，各自说明自己在什么规模、什么基础设施上跑 Cluster API。末尾的 FAQ 解释了从 alpha 跳到 1.0 的理由、生产就绪的判断标准、开发速度会不会变慢，以及接下来的 ClusterClass 与路线图。读完你能判断自己的集群规模是否落在 Cluster API 已验证的范围内。

---

今天我们宣布 [Cluster API v1.0 **生产就绪**](https://github.com/kubernetes-sigs/cluster-api/releases/tag/v1.0.0)，并正式切换到 **v1beta1** API。从一个 alpha 项目走到今天这个成熟度，Cluster API 证明了自己不断增长的采用率、特性成熟度，以及对社区和包容性创新的坚定承诺。

Cluster API 是一个 Kubernetes 项目，它为 Kubernetes 带来声明式管理能力：用 API 就能轻松创建、配置和更新集群。这是一套端到端的方法，可以简化 Kubernetes 生命周期中那些重复性工作，同时在统一的基础设施之上保持一致性与可重复性。

从项目诞生之初，Cluster API 就收到了大量公司的贡献，[包括](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=Last%202%20years&var-metric=contributions&var-repogroup_name=SIG%20Cluster%20Lifecycle%20(Cluster%20API)&var-repo_name=kubernetes%2Fkubernetes&var-country_name=All&var-companies=All) VMware、Microsoft、Weaveworks、Google、Mattermost、IBM、Red Hat、D2iQ、Equinix、Apple、Talos Systems、Spectro Cloud、Daimler TSS、Ericsson、Giant Swarm、AppsCode、Intel、Twilio、New Relic、Amazon 等等。

Cluster API 的主要目标是让集群生命周期管理变得「无聊」。我们的 API 与可扩展模型已有经过验证的生产记录；接下来我们会进一步夯实基础，并构建抽象来简化最终用户的体验。

**Twilio —— 本地裸金属上的 Cluster API**

在 Twilio，我们把 Cluster API 用于 SendGrid 邮件基础设施的生产环境。我们在分布于多个地理数据中心的裸金属服务器上运行着 100 多个生产 Kubernetes 集群。

我们看重 Cluster API 的整体拓扑，尤其是「管理集群（management cluster）」这一范式。我们把管理集群当作专用基础设施，团队可以在其上构建、管理和加固那一整套用于管理公司不断增长的 Kubernetes 集群队伍的应用。

我们为 Cluster API v1.0 的发布感到兴奋，它标志着我们对项目下一阶段承诺的开始，未来还会有更多贡献。

*Twilio —— Kris Nóva —— Senior Principal Engineer*

*Twilio —— J. Brandt Buckley —— Principal Engineer*

**Giant Swarm —— 云上与本地并行的 Cluster API**

在 Giant Swarm，我们决定全力投入 Cluster API，用上游等价实现替换掉自研的 controller 与 API。我们把它与我们分布式的管理集群方案结合起来，管理数百个工作负载集群（workload cluster），并一路把经验回馈给上游。

Cluster API 的模块化架构与声明式特性，与我们对基础设施应如何被管理的原则和愿景完全契合，也进一步推动了「Kubernetes 作为平台之平台」的理念。加入社区、与大家一起为所有人构建更好的集群管理未来，是一段非常激励人、也非常有回报的经历。

我们对 Cluster API v1.0 的发布非常兴奋，因为我们正在让基于 Cluster API 的产品迭代做好准备，以便明年初让不同供应商上的客户平滑迁移。

*Giant Swarm —— Puja Abbassi —— VP Product*

**Spectro Cloud**

Cluster API 是我们平台的基础开源组件之一，它让客户能够在任意位置、以任意类型、大规模地管理集群。随着企业对生产环境的要求发生变化，整体性地管理 Kubernetes 基础设施正成为一种必需。Cluster API 大概是社区中最重要的项目之一，也是让 Kubernetes 乃至整个开源生态更易用、更易管理的关键。

我们对即将到来的 Cluster API v1.0 发布无比兴奋，也期待更多客户与厂商采用它。

*Spectro Cloud —— Jun Zhou —— Chief Architect*

**Talos Systems**

在 Talos，我们从第一天起就是 Cluster API 的粉丝。我们有若干客户（包括我们自己）用 CAPI 在各类裸金属与云环境中开通并维护 Talos 集群。

CAPI 项目的模块化设计与通盘考虑，让我们能够构建针对 Talos OS 的 provider，从而把 Kubernetes 的声明式范式延伸到集群开通与操作系统层面。也正因如此，基于 CAPI 我们得以在这个坚实基础之上构建其他项目。有了这样一套处理 Talos 集群的框架，我们产品的易用性大幅提升。

看到 v1.0 发布我们非常高兴，我们会继续在这个出色的项目之上工作。

*Talos Systems —— Spencer Smith —— Senior Principal SW Engineer*

**Daimler TSS —— 本地 OpenStack 上的 Cluster API**

作为 Daimler TSS 的平台团队，我们在全球的本地数据中心里运行并运维约 700 个 Kubernetes 集群、3,500 台机器。通过迁移到 Cluster API，我们替换掉了原有的开通方案——那套方案由 Terraform、自研工具和 Kubernetes operator 拼成。

我们把云原生思维放在心里，目标是提供大量完全托管的 Kubernetes 集群，并带来出色的客户体验。

Cluster API 扩展了我们的产品组合，使我们能够管理非本地（off-premise）的云厂商。同时，它简化了既有基础设施的开通与升级。用 Kubernetes 的方式管理集群感觉是最自然的做法，也与现有工作流完美契合。

在把本地集群迁移到 Cluster API 之后，我们期待下一步：为其他供应商开通集群，并更深入地参与 Kubernetes 社区。

*Daimler TSS —— Christian Schlotter —— Software Engineer*

*Daimler TSS —— Tobias Giese —— Software Engineer*

*Daimler TSS —— Sean Schneeweiss —— Software Engineer*

**New Relic —— 为 New Relic One 可观测性平台管理基础设施**

Cluster API 是 New Relic 的 Kubernetes 集群队伍管理系统中令人兴奋的一环。这套系统帮助我们的工程师更好地管理部署在公有云中的大量 Kubernetes 集群的生命周期。Cluster API 为创建、配置和升级 Kubernetes 集群及其节点池提供了统一、简单、声明式的 API，从而简化了集群队伍的自动化。除此之外，Cluster API 还让我们更容易为工程师提供统一的自助式基础设施管理界面。因为有了 Cluster API，我们的工程师很少需要去看底层云厂商的控制台和 API，而是直接在 Kubernetes 里以 Cluster API 资源的形式管理基础设施。我们为能对 Cluster API 项目有所贡献而自豪，也为 1.0 发布及更远的未来感到兴奋！

*New Relic —— Dane Thorsen —— Lead Software Engineer*

**Red Hat**

在 Red Hat，我们从 Cluster API 项目最早的日子起就参与其中，把 Machine API 组件纳入了 Red Hat OpenShift 4 的集群自动伸缩、节点自动恢复以及临时/竞价实例能力。把 OpenShift 基础设施管理的核心组件建立在这条共同的上游血脉之上，是一段成功的经历。我们期待未来通过 HyperShift 这类项目引入 Cluster API 的更多能力，让用户能把控制面与管理关注点从生产工作负载中分离出来。看到 Cluster API 达到 1.0 我们很兴奋，祝贺所有贡献者达成这一里程碑！

*Red Hat —— Michael McCune —— Principal Software Engineer*

**Deutsche Telekom Technik**

在 Deutsche Telekom Technik，我们的任务是为 4G/5G Core、IMS、FTTH、RAN、Edge 等电信工作负载提供 Kubernetes 集群，此外还有一批相关的管理应用（OSS）。这些工作负载不仅需要部署在大型数据中心，还要部署在德国各地数百个小型本地站点。从 2019 年一开始，我们就确信 CAPI 是我们的正确选择；2020 年初我们用 v1alpha2 上了生产，但很快切换到 v1alpha3，那一版在易用性和可管理性上有重大突破。我们的集群主要跑在 vSphere（CAPV）和裸金属（Metal3）上，使用集中式的管理集群。

Cluster API 帮了我们大忙，让「在大量数据中心里管理种类繁多的基础设施」这件事，由一个规模不大但专注的 SRE 团队就能完成。尤其是它的声明式方法——与 GitOps 天然契合——在这方面帮了我们很多。

随着我们越来越多地把关键电信服务放到 CAPI 管理的集群队伍上，我们很高兴看到 Cluster API 走向稳定。不过从迄今的经验看，我们可以放心地说：在软件稳定性方面的体验堪称卓越。非常感谢所有参与者！

*Deutsche Telekom —— Maximilian Rink —— Senior SRE*

*Deutsche Telekom —— Vuk Gojnic —— Teamlead of Kubernetes Engine Squad*

**美国陆军**

陆军 CIO 下属的企业云管理机构（Enterprise Cloud Management Agency）与陆军软件工厂（Army Software Factory）把 Cluster API 用于生产环境的上游集群自动化。我们在众多影响级别（impact level）与环境中运行 Kubernetes 集群。我们需要一种方式，把这些集群声明为符合合规与安全默认值，同时提供一个能够强制执行这些默认值的区域控制面。

我们发现 Cluster API 的管理集群恰好可以充当这个区域控制面，帮助我们快速拉起更多集群，供不同服务和组件快速安装。正因如此，Cluster API 成为了 DoD Enterprise DevSecOps Reference Design 中多集群 CNCF Kubernetes 部分的基础。

ECMA 与陆军软件工厂期待 Cluster API v1.0 的发布，它将让我们扩展并自动化流程，把企业级能力交付到陆军客户手中。

*US Army —— Paul Puckett —— Director, Enterprise Cloud Management Agency*

*US Army —— LTC Vito Errico —— Director, Army Software Factory*

**Microsoft —— Azure**

Microsoft 大约两年前正式开始参与 Cluster API，目的是为各地自管理 Kubernetes 集群的用户（包括 Azure 上的用户）提供更好的开源方案。在 Azure 上 Kubernetes 的早期，开通集群用的是 AKS Engine。它的源码放在 Azure 的 GitHub 组织下，而不在 CNCF。用 AKS Engine，用户可以在 Azure 上创建自管理集群，但 Azure 与其他基础设施供应商之间的体验几乎没有一致性。Cluster API 改变了这一切：现在跨供应商构建基础设施有了一套共享接口。

过去一年，Azure Container Upstream 团队把上游 Kubernetes 测试迁移到了 Cluster API 生态，因此 Azure Kubernetes 场景的验证只使用开源、CNCF 的工具。这对社区和 Microsoft 都是巨大的胜利。我们得以用社区拥有、协作维护的工具来验证 Azure 上的 Kubernetes。不久的将来，Azure 的所有 Kubernetes 验证测试都会用 Cluster API 来跑。

*Microsoft —— David Justice —— Principal Engineering Lead*

**AWS —— Amazon EKS Anywhere 的 Cluster API**

Amazon EKS Anywhere 的目标之一，是让客户用 Amazon EKS Distro 在自己选择的基础设施供应商上开通 Kubernetes 集群。另一个目标是提供声明式的方式来管理这些集群。Cluster API 的几条原则——基础设施无关、提供可插拔模型以便按需接入新 provider、以声明式方式管理 Kubernetes 集群与节点——与我们的目标高度一致，因此我们决定在 Amazon EKS Anywhere 中用它来完成集群开通与生命周期管理操作，包括伸缩、升级和删除。

在 Amazon EKS Anywhere 中，我们还进一步发挥了 Cluster API 的声明式风格，提供 Flux 集成以实现 GitOps 驱动的集群生命周期与配置管理。在达成这些目标的过程中，与 Cluster API 社区的互动非常有价值。

我们为 v1.0 发布感到兴奋，期待与社区更多协作，并为项目做出贡献。

*AWS —— Chandler Hoisington —— General Manager EKS Anywhere*

*AWS —— Jackson West —— Software Development Manager*

*AWS —— Rajashree Mandaogane —— Software Development Engineer II*

**D2iQ**

D2iQ 认识到集群生命周期管理是一个复杂问题，需要一个灵活但可靠的方案，而同时推进这两个目标最好在社区中完成。我们的软件帮助客户跨不同基础设施管理大量集群。我们使用多个 Cluster API Infrastructure Provider，并向社区维护的 provider 回馈贡献。Cluster API 的架构让我们能就共性问题与社区协作，并在需要的地方插入专用组件。

对我们来说，v1.0 发布印证了我们自己对 Cluster API 的体验：它的设计随时间演进并成熟，实现已生产就绪，项目社区拥有丰富的专业知识和多元视角。我们期待这次发布，也期待未来更多版本。

*D2iQ —— Daniel Lipovetsky —— Staff Software Engineer*

*D2iQ —— Deepak Goel —— Chief Technology Officer*

**Samsung SDS**

Samsung SDS 从早期就关注 Cluster API 项目，目前把 Cluster API 作为 SDS Cloud 中托管 Kubernetes 服务的核心技术。我们实现了自己的 provider，以便以更适合 SDS Cloud 的方式使用 Cluster API。Cluster API 让 Kubernetes 集群开通在各种 IaaS 上都能保持一致且可扩展。我们正利用这些优势，把服务扩展到多云与混合云环境中的 Kubernetes 服务。

我们相信，Cluster API 会沿着 Kubernetes 的路径，成为云原生生态中管理集群生命周期的基础。v1.0 发布让我们对自己前进的方向更有信心，衷心感谢每一位贡献者。我们期待通过社区的各类活动做出更多贡献。恭喜！

*Samsung SDS —— Hansol Park —— Senior Engineer*

*Samsung SDS —— Kangsub Song —— Senior Engineer*

*Samsung SDS —— Moonhyuk Choi —— Senior Engineer*

**SK Telecom**

在 SK Telecom，我们把 Kubernetes 服务作为面向金融、媒体、广电行业大型企业客户的多云、混合云产品的一部分提供。从 2019 年初起，我们就相信 Cluster API 是抽象集群生命周期管理复杂性的正确方式。我们充分运用了 Cluster API 的 Kubernetes 原生与声明式特性，配合 Kustomize、Helm 和 Argo 工具链。现在，我们在公有云上以 GitOps 风格通过 Argo CD 开通企业级 Kubernetes 集群及其附加服务。我们计划把它扩展到本地环境。

我们为 v1.0 发布非常兴奋。我们从社区的每个人身上学到很多，也一定会尽可能回馈社区。我们期待与这个出色的社区一起做更多事！

*SK Telecom —— Jaesuk Ahn —— Cloud Native Development Lead**SK Telecom —— Seungkyu Ahn —— Senior SW Engineer & Korea Kubernetes Community Lead*

**VMware**

Cluster API 项目是 VMware 把云原生工具带给更广泛受众这一努力的核心。VMware 帮助企业在转型旅程中赋能，而 Cluster API 在多云世界里为跨基础设施供应商提供了一致的体验。通过与社区中广泛的伙伴合作，我们可以让 Kubernetes 集群在各种基础设施上——从 vSphere 到公有云再到裸金属——以一致的方式轻松部署和管理。新发布的 ClusterClass 特性通过为定义和共享集群模式提供更简单的接口，进一步简化了事情。为平台团队打造更好的工具集，他们就能反过来为应用团队提供更自动、更快速、更简单的内部产品。最终结果是应用团队交付得更快、更安全。

*VMware —— Joe Beda —— Principal Engineer —— Tanzu*

在 VMware，我们相信竞争让我们个体更强，而协作让世界更好。我们很自豪能与 Kubernetes 社区一起，从 CAPI 的诞生走到今天生产就绪的形态。作为一个系统，它从根本上重新定义了部署和维护 Kubernetes 集群的模型，把 Kubernetes 的控制模式带到了大规模基础设施管理领域。衷心祝贺社区达成 v1.0 发布。我们期待这个项目的未来——它不仅是 Tanzu 产品线的基础组成部分，也正日益成为充满活力的 Kubernetes 生态的基础组成部分。

*VMware —— Craig McLuckie —— Vice President —— Modern Apps and Management*

**常见问题（FAQ）**

**为什么要从 *alpha* 直接到 1.0？**

迁到 v1.0/v1beta1 是一种认可：Cluster API 早已被许多公司用于生产，这反映的事实是，无论此前代码库使用什么语义版本、API 前面挂什么标签，项目团队早就在以生产级别运作。

**是什么让它生产就绪？**

过去一年，Cluster API 社区在代码、API、文档的稳定化上投入了大量精力，也投入了大量用于为 Kubernetes 发布提供信息的测试信号。

此外，我们提供 API 版本之间的自动转换、通过 `clusterctl` 工具实现的自动升级，而且我们近期所有 API 版本的支持期都超过一年。

但真正重要的、标志项目生产就绪的主要信号，是来自用户的反馈。

**这会影响开发速度吗？**

生产就绪不会影响 Cluster API 的开发速度，因为项目团队的组织方式本就已经在提供生产级保障的前提下运作。

实践中，项目已有一套孵化新特性的机制，例如 feature flag 或 experimental 目录，而 Machine Pools、ClusterClass 等新特性都已在按这种方式开发。

反过来说，在晋升到 v1.0/v1beta1 之后，我们预计用户群会扩大，随之而来的是新用例与新特性需求涌入，从而推动我们的路线图。

前方还有大量出色的想法和机会！

**在哪里可以进一步了解这个项目？**

在 Kubernetes [Slack](http://slack.k8s.io/) 上与我们交流：[#cluster-api](https://kubernetes.slack.com/archives/C8TSNPY4T)

加入 SIG Cluster Lifecycle 的 [Google Group](https://groups.google.com/g/kubernetes-sig-cluster-lifecycle)，获取日历邀请与文档访问权限。

参加我们每周三太平洋时间上午 10 点在 Zoom 上举行的社区[例会](https://docs.google.com/document/d/1P2FrRjuCZjGy0Yh72lwWCwmXekSEkqliUVTmJy_ETIk/edit#)。

**项目下一步是什么？**

Cluster API 社区目前正努力交付 ClusterClass 与 managed topologies——这个特性将大幅简化以声明式方式开通、升级和运维多个 Kubernetes 集群的方式。

但路线图上还有更多：与 cluster autoscaler 项目更好的集成、允许可插拔负载均衡方案的新扩展点、托管外部 etcd 集群、可插拔运行时扩展，等等。

敬请关注！

—— Cluster API Maintainers

## 总结

- **版本号追上事实，而不是事实追上版本号**：Cluster API 在 v1alpha3 时代就被 Deutsche Telekom、Daimler TSS 等用于生产，v1.0/v1beta1 是对既有使用状况的追认。判断一个项目能不能上生产，看的是用户证言与支持窗口，不是那个数字。
- **适用边界是「集群队伍」而非「单个集群」**：所有证言的共同点是集群数量从数十到数百、跨多个数据中心或云。三五个集群时，Terraform 加脚本的维护成本可能低于引入管理集群范式；规模上去后，声明式与 GitOps 的收益才显现。
- **管理集群是这套模型的支点**：Twilio 称其为「专用基础设施」，美国陆军称其为「区域控制面」。它既是收益来源，也是新的单点——管理集群自身的高可用、备份与升级策略必须单独设计，不能当成普通工作负载集群对待。
- **`clusterctl` 与 API 自动转换降低了升级成本**：v1alpha2 → v1alpha3 的迁移经验（Deutsche Telekom）说明跨版本升级是可行的，但仍需逐版本验证 CRD 与 provider 的兼容矩阵，不能假设「自动转换」等于「无需测试」。
- **ClusterClass 是下一个分水岭**：它把「集群长什么样」从每份 YAML 重复描述变成可共享的模式（VMware 语），这决定了平台团队能否把集群开通做成真正的自助服务。

> 💡 **译注**：为什么「management cluster 管 workload cluster」这件事值得单拿出来讲？因为它在拓扑上引入了一个新的层次：管理集群里跑的是 Cluster API 的 controller 与各 provider 的 CRD，被管理的集群里跑的是业务。这个分层让「声明一个集群」变成「往管理集群提交一个对象」，从而天然适配 GitOps——但也意味着管理集群的 API Server 成了所有集群生命周期的咽喉。Twilio 与 Daimler TSS 都强调「多个管理集群分布式部署」，正是为了避开这个单点，而不是为了性能。
