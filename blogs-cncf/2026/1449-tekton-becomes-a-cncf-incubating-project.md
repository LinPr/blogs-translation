# Tekton 晋升为 CNCF 孵化项目

> 原文标题：Tekton Becomes a CNCF Incubating Project
> 原文链接：https://www.cncf.io/blog/2026/03/24/tekton-becomes-a-cncf-incubating-project/
> 发布日期：2026-03-24
> 原文作者：Tekton Project Maintainers

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，Tekton 晋升为 CNCF **Incubating** 项目；核心组件 Pipelines 早已达到 **v1.0** 稳定版。
- Tekton 的定位不只是 CI/CD：它以 Step、Task、Pipeline 三种可组合原语构成一个通用、面向安全的 Kubernetes 原生工作流引擎，可编排任意串行或并行负载。
- 与生态的咬合点是它的差异化价值：Argo CD 负责 GitOps、SPIFFE/SPIRE 负责身份、Sigstore（经 OpenSSF）负责签名与验签，构成一条完整的供应链安全叙事。
- 社区规模：**11,000+** stars（全部仓库合计）、**5,000+** PR、**2,500+** issue、**600+** contributor。
- 生产用户包括 Puppet、Ford Motor Company；商业发行版包括 Red Hat OpenShift Pipelines 与 IBM Cloud Continuous Delivery；Shipwright 与 Konflux 也以 Tekton 为地基。
- 路线图七项工作：Chains 默认满足 **SLSA Level 3**、Trusted Artifacts（TEP-0139）取代共享 PVC、远程引用语法精简（TEP-0154）、与 Kueue 集成做 PipelineRun 排队、Results API 转 GA、目录迁移到 Artifact Hub、以及继续投入 Pipelines as Code。

## 导读

一个 CI/CD 项目为什么要加入 CNCF？Tekton 给出的答案不是「因为它跑在 Kubernetes 上」，而是「因为它的每一层都是 Kubernetes CRD，所以它的可组合性来自 API 而不是插件」。这篇文章宣布了 TOC 的孵化决议，梳理了 Tekton 从 v1.0 到今天的生态位置，并由两位治理委员会成员分别说明他们最看重的成果与下一步方向。读者能从中看到 Tekton 未来两年的技术重心：默认安全（SLSA L3）、跨 Task 传数据方式的替换，以及调度与历史查询能力的补齐。

---

[CNCF 技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）已投票通过，接纳 Tekton 成为 CNCF 孵化项目。

### Tekton 是什么？

Tekton 是一个强大而灵活的开源框架，用于构建持续集成与持续交付（CI/CD）系统。它把底层实现细节抽象掉，让开发者能够跨多个云服务商与本地部署环境进行构建、测试和部署。

虽然 Tekton 在 CI/CD 领域已被广泛采用，但它本质上是一个通用的、面向安全的 [Kubernetes](https://www.cncf.io/projects/kubernetes/) 原生工作流引擎。它提供的可组合原语（Step、Task 与 Pipeline）让开发者能在 Kubernetes 上编排任意类型的串行或并行工作负载。Tekton 为定义这些工作流提供了标准的 Kubernetes 原生接口，使其可移植、可复用。

> 💡 **译注**：为什么「Kubernetes 原生」在这里是个实质差别，而不只是营销词？因为 Step、Task、Pipeline 都是 CRD，一次执行就是一组 Pod。这意味着调度、资源配额、RBAC、NetworkPolicy、节点亲和这些集群既有能力全部自动生效，不需要 Tekton 自己再实现一套权限与并发模型。代价是它强绑定 Kubernetes——这正是 Tekton 需要一个中立基金会归属的原因。

### Tekton 的关键里程碑

该项目已成长为 Kubernetes 原生 CI/CD 的领先框架，核心组件 Pipelines 达到 **v1.0** 稳定版发布。

加入 CNCF 让 Tekton 与它所支撑的生态更紧密地站在一起。它与多个 CNCF 项目深度集成，例如 [Argo CD](https://www.cncf.io/projects/argo/)（用于 GitOps）与 [SPIFFE/SPIRE](https://www.cncf.io/projects/spire/)（用于身份），并通过 OpenSSF 与 [Sigstore](https://openssf.org/projects/sigstore/) 集成（用于签名与验证），从而构建出一条健壮的供应链安全叙事。

Tekton 在业界被广泛采用，Puppet 与 Ford Motor Company 等公司都在使用。此外，Tekton 还支撑着多个主流商业 CI/CD 产品，包括但不限于：Red Hat OpenShift Pipelines 与 IBM Cloud Continuous Delivery。

### 来自 Tekton 团队的话

「我最自豪的成果之一，是 Tekton 在开源项目、商业产品和内部平台上的广泛采用。看到各个团队在生产环境中依赖它、并在自己的生态里基于它构建，特别有成就感。作为一个 Kubernetes 原生项目，Tekton 能与其他 CNCF 技术自然集成，也得益于 Cloud Native Computing Foundation 社区内的紧密协作。我期待深化这些伙伴关系、向 CNCF 各项目的同行学习，并结识更多正在塑造云原生交付实践的 Tekton 用户。」

**— Andrea Frittoli，Tekton 治理委员会成员**

「我最自豪的是，Tekton 证明了 CI/CD 可以成为真正的 Kubernetes 原生原语，而不只是叠在上面的一层。看着 Shipwright（本身也是 CNCF 项目）和 Konflux 以 Tekton 为地基构建，验证了这个愿景。与 Red Hat、Google、IBM 以及众多个人贡献者组成的多元、多厂商社区一起把这些做出来，是我职业生涯中最有收获的开源经历之一。我期待接下来的进展：Tekton 的未来是 Trusted Artifacts 改变任务之间共享数据的方式，是通过 Pipelines as Code 带来更简单的开发者体验，以及与 Sigstore、Argo CD 等 CNCF 项目更深入的合作。Tekton 从根本上就是一个 Kubernetes 项目，而 CNCF 是它天然的家。」

**— Vincent Demeester，Tekton 治理委员会成员**

### TOC 赞助人的支持

[CNCF 技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）为云原生社区提供技术领导。它定义并维护基金会的技术愿景，批准新项目，并在各成熟度层级上对项目进行治理。TOC 还负责把项目对齐到整体生态中，制定跨领域的标准与最佳实践，并与最终用户合作以确保长期可持续性。按其章程，TOC 会评估并支持项目满足孵化要求、继续向毕业推进。

「Tekton 已经证明自己是 Kubernetes 原生交付的核心基础设施。它进入孵化阶段，反映了强有力的多厂商治理，以及与专注 GitOps、身份和软件供应链安全的 CNCF 项目之间的深度契合。」

**— Chad Beaudin，TOC 赞助人，Cloud Native Computing Foundation**

「Tekton 的可组合设计与广泛采用，使其成为云原生工作流版图中的重要一环。TOC 的投票认可了它健康的贡献者社区和清晰的路线图。」**— Jeremy Rickard，TOC 赞助人，Cloud Native Computing Foundation**

### Tekton 的主要组件

- **Pipelines**：定义 CI/CD 工作流的核心构件（Task、Pipeline、Workspace）。
- **Triggers**：允许基于事件（如 Git push 或 pull request）实例化流水线。
- **CLI**：用于操作 Tekton 资源的命令行界面。
- **Dashboard**：用于可视化与管理流水线的 Web UI。
- **Chains**：供应链安全工具，自动为 Tekton 构建出的产物签名并生成证明（attestation）。

下图是这些组件对应的执行模型分层：

{{< figure src="/images/posts/cncf/1449-tekton-becomes-a-cncf-incubating-project/01-layers.svg"
    caption="Tekton 的执行模型：PipelineRun 实例化 Pipeline，Pipeline 编排 TaskRun，TaskRun 展开为若干 Step 容器，数据通过 Workspace 或 Trusted Artifacts 在 Step 之间传递。" >}}

### 社区亮点

这些社区指标说明项目势头强劲、开源治理健康。对一个 CNCF 项目而言，这种参与度能为采用方建立信任、保证长期可持续性，也体现了定义云原生生态的协作式创新。Tekton 的显著里程碑包括：

- 11,000+ GitHub Stars（全部仓库合计）
- 5,000+ Pull Request
- 2,500+ Issue
- 600+ Contributor
- Pipelines 的 1.0 稳定版发布

### Tekton 的未来

Tekton 的路线图聚焦稳定性、安全性与可扩展性。项目看板与增强提案（TEP）中的关键工作包括：

- **供应链安全**：让 Tekton Chains 默认满足 SLSA Level 3 要求，包括为构建产物提供更好的来源证明（provenance）。
- **Trusted Artifacts**：引入一种安全、高效的方式在任务之间传递数据，不再依赖共享存储（PVC），显著提升性能与隔离性（TEP-0139）。
- **精简语法**：探索更简洁的语法来引用远程 task 与 pipeline，改善开发者体验（TEP-0154）。
- **高级调度**：与 Kueue 集成，为 PipelineRun 提供更好的作业排队与优先级管理。
- **Tekton Results**：把 Results API 推进到稳定版，为 PipelineRun 与 TaskRun 提供长期历史记录与查询能力。
- **Catalog 演进**：把可复用的 task 迁移到 Artifact Hub，以获得更好的可发现性与标准化分发。
- **Pipelines as Code**：持续投入基于 Git 的工作流，改善定义与管理流水线的「as code」体验。

更多细节请参阅 [Tekton 项目看板](https://github.com/orgs/tektoncd/projects/34) 与已批准的 [TEP（Tekton Enhancement Proposals）](https://github.com/tektoncd/community/tree/main/teps)。

作为 CNCF 托管的项目，Tekton 致力于开源、中立与协作的原则。我们邀请全球开发者与生态伙伴加入我们，让数据在任何时间、任何地点都能自由流动并被高效使用。关于各成熟度层级的详细要求，请参阅 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

## 总结

- **Tekton 的定位比「CI/CD 工具」更宽**：它卖的是「Kubernetes 原生的可组合编排原语」，CI/CD 只是这些原语最常见的用法。因此进入 CNCF 之后，它与其他 CNCF 项目的集成（Argo CD、SPIFFE/SPIRE、Sigstore）反而是最有分量的战略资产。
- **孵化说明的是治理，不是功能**：v1.0 已经稳定，但多厂商治理（Red Hat、Google、IBM 加个人贡献者）与中立归属才是 TOC 投票的实质依据。
- **最值得跟踪的两项技术变更**：Trusted Artifacts 想替换掉「用 PVC 在 Task 之间传数据」这个老大难模式——共享 PVC 既要求 RWX 存储，又破坏了隔离性；以及 Chains 默认满足 SLSA Level 3，这直接影响产物的可验证性。
- **注意 TEP-0139 与 TEP-0154 还处于提案阶段**：路线图里的语法精简与数据传递改造尚未定型，现在写死的流水线不必急于迁就它们。
- **规模信号可作为选型参考**：600+ 贡献者、5000+ PR 说明社区活跃，但也意味着版本演进速度快，锁定版本与关注弃用（deprecation）通知是必要的运维动作。
