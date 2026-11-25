# 用 CNF Test Suite 检验云原生最佳实践

> 原文标题：Testing cloud native best practices with the CNF Test Suite
> 原文链接：https://www.cncf.io/blog/2022/03/24/testing-cloud-native-best-practices-with-the-cnf-test-suite/
> 发布日期：2022-03-24

---

## 核心要点

- CNF Test Suite（`cncf/cnf-testsuite`）是给电信行业用的开源测试套件，回答一个具体问题：我们的 CNF 到底有多云原生。
- 2022 年初它能跑约 60 个 workload 测试，分成 7 大类：兼容/可安装/可升级、微服务、状态、可靠性/韧性/可用性、可观测与诊断、安全、配置。
- 套件复用 10 个 CNCF 托管项目，并打包 OPA Gatekeeper、Helm linter、Promtool 等上游工具，让安装、配置、版本都可重复。
- 最小安装只需一个运行中的 Kubernetes 集群加 kubectl、curl、helm，支持离线（air-gapped）环境与自建镜像仓库。
- v0.26.0（2022-02-25 发布）新增 6 个 workload 测试，并补了平台测试的文档。
- 测试输出是按类别给分与整改建议，不是布尔通过/失败——这才是它能进 CI/CD 当「渐进式改进」工具的原因。

## 导读

电信行业长期把稳定压倒一切，代价是在生产效率和新技术的采用上落后。这篇公告式文章给出了 CNCF 的应对方式：用一套可执行的测试，把「云原生最佳实践」这句口号变成七类可测量的检查项。文章讲清了套件为什么存在（VNF 到 CNF 的转型需要可信的验证）、装起来要什么（一个集群加三个命令）、测什么（7 类约 60 个测试）、以及下一步（CNF 认证计划）。读完你能判断这套东西适不适合放进自己的流水线，以及它对「云原生」的定义具体落在哪些可检查的指标上。

---

电信行业是当今日益数字化的经济的骨干，但在演进以适配现代基础设施实践这件事上，它面临一个棘手的新挑战。电信行业是怎么走到这一步的？因为[故障或停机的风险太过严重](https://www.cncf.io/blog/2021/12/08/people-processes-and-tools-for-the-cloud-native-telco/)，这个行业几乎只关注那些能最小化风险、最大化可靠性的系统设计。对于任务关键型服务——无论是公共空中交通管制还是私有的高速银行系统——这非常好，但它把稳定性置于生产力和新技术采用之上，而那些新技术本可以让它们的运营更有韧性、性能更好。

电信行业的势头已经起来了，下游效应也开始显现。这些组织如今在企业级与 IT 领域的事实标准选择上已经落后，这意味着它们更难招到所需的顶级工程人才。在竞争日益激烈的环境中，它们需要提升生产力、更快把新的电话平台推向市场，而不是陷在内部自研的旧定制方案里。

要从「内部可信」的工具跨到「行业可信」的工具，电信组织需要确信自己正走在正确演进的路上——把虚拟网络功能（VNF）基础设施演进到能用 Kubernetes 承载云原生功能（CNF）。这正是 CNCF 想帮忙的地方。

## 为电信行业而来的 CNF Test Suite

云原生网络功能（CNF）是以云原生方式实现或承载网络功能的应用，按标准化原则开发，至少由一个微服务构成。

而 CNF Test Suite（[cncf/cnf-testsuite](https://github.com/cncf/cnf-testsuite/)）是一个面向电信运营商的开源测试套件，用来确切知道他们的 CNF 有多云原生。它为目标是用 Kubernetes 和其他云原生技术构建系统的电信开发者与网络运营商设计，用来验证他们遵循云原生原则与最佳实践的程度，比如不可变基础设施、声明式 API 和「可重复的部署流程」。

CNCF 正在把[电信用户组](https://github.com/cncf/telecom-user-group)（TUG）与[云原生网络功能工作组](https://github.com/cncf/cnf-wg)（CNF WG）聚到一起实现 CNF Test Suite。得益于测试的灵活性与优化的执行时间，它帮电信开发者与运维团队建立更快的反馈环。由于它能集成进任何 CI/CD 流水线（无论用于开发还是预生产检查），也能作为单个 CNF 的独立测试运行，电信开发团队可以一眼看清自己的新部署与云原生生态——包括 CNCF 托管的项目、技术与概念——的契合程度。

它对一个难题给出了有力的回答：**我们有多云原生？**

CNF Test Suite 借助了 10 个 CNCF 托管项目和若干开源工具。一个改造过的 [CoreDNS](https://coredns.io/) 版本被当作示例 CNF，供最终用户用[五步](https://github.com/cncf/cnf-testsuite/blob/main/README.md#installation-and-usage)熟悉这套测试；[Prometheus](https://prometheus.io/) 则用在可观测性测试里，检查 CNF 主动暴露指标这一最佳实践。它还打包了其他上游工具，比如 [OPA Gatekeeper](https://github.com/open-policy-agent/gatekeeper)、[Helm linter](https://github.com/helm/chart-testing) 和 [Promtool](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/)，让安装、配置和版本都可重复。CNF Test Suite 团队也感谢 [Kyverno](https://kyverno.io/) 在安全测试、[LitmusChaos](https://litmuschaos.io/) 在韧性测试、[Kubescope](https://github.com/hharnisc/kubescope) 在安全策略上的贡献。

CNF Test Suite 的[最小安装](https://github.com/cncf/cnf-testsuite/blob/main/INSTALL.md)只需要一个运行中的 Kubernetes 集群、kubectl、curl 和 helm，甚至支持在气隙（air-gapped）机器上、或需要自建镜像仓库的环境里跑 CNF 测试。装好之后，你可以用示例 CNF，也可以带自己的——只需提供 .yml 文件，运行 `cnf-testsuite all` 即可执行全部可用测试。甚至有一条[五步流程](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)，能在 15 分钟内完成部署并拿到建议。

> 💡 **译注**：这里「air-gapped」支持是个关键设计点，而不是一句附加功能。电信机房通常按安全域隔离，测试工具必须能在没有外网的环境里自举镜像与依赖；做不到这一点，套件在真实的电信生产环境里就只是演示品。这也是它把 OPA Gatekeeper、Helm linter、Promtool 一起打包进来的原因——版本可重复，离线才可复现。

## CNF Test Suite 覆盖什么，以及为什么

到 2022 年初，CNF Test Suite 能跑约 60 个 workload 测试，划分为 7 个类别。

[**兼容性、可安装性与可升级性**](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)：CNF 应该能在任何经过认证的 Kubernetes 产品和任何满足其功能要求的 CNI 兼容网络上工作，同时使用标准的带内部署工具，例如 Helm（version 3）chart。CNF Test Suite 会检查 CNF 能否用 `kubectl` 做水平和垂直扩缩，以确保它能用上 Kubernetes 的内建能力。

[**微服务**](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)：CNF 应当以微服务形式开发与交付，以获得更好的敏捷性，也就是缩短两次部署之间所需的开发时间。敏捷组织可以更频繁地发布新功能，也可以让多个团队按各自的功能域安全地部署补丁——比如修一个安全漏洞——而不必先和其他团队对齐。

[**状态**](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)：云原生基础设施应当是不可变的、与环境无关的、能承受节点故障的，这意味着要妥善管理配置、持久数据与状态。CNF 的配置应当是无状态的，存放在自定义资源定义（CRD）或独立于本地存储的数据库中，任何持久数据交由 StatefulSet 管理。把有状态与无状态信息分开，才能得到易于重现、一致、可丢弃、并且总以可重复方式部署的基础设施。

[**可靠性、韧性与可用性**](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)：电信基础设施里的可靠性与标准 IT 没有区别——它必须高度安全、高度可靠，*并且*支持超低时延。云原生最佳实践试图通过依赖可维护性更高（即平均恢复时间 MTTR 更短）的冗余子组件来缩短平均无故障时间（MTBF），然后用混沌工程与自愈配置去检验这些假设。Test Suite 使用一种混沌测试，确保 CNF 能承受公有云环境里不可避免的故障，或编排层的问题——比如 Pod 被意外删除或计算资源耗尽时会发生什么。这些测试确保 CNF 在非运营商级的共享云硬件/软件平台上，也满足电信行业对可靠性的标准。

[**可观测性与诊断**](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)：每一块生产环境的云原生基础设施都必须通过指标、追踪和日志让内部状态可观测。CNF Test Suite 会检查与 [Fluentd](https://github.com/fluent/fluentd)、[Jaeger](https://github.com/jaegertracing/jaeger)、[Promtool](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/)、[Prometheus](https://github.com/prometheus/prometheus) 和 [OpenMetrics](https://github.com/OpenObservability/OpenMetrics) 的兼容性——这些工具帮 DevOps 或 SRE 团队维护、调试生产环境并从中获得洞察，而这类配置必须被版本化、纳入源码管理、并且只能通过部署流水线修改。

[**安全**](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)：云原生安全需要操作系统、容器运行时、编排、应用和云平台各层的专家共同关注。虽然其中很多超出了 CNF Test Suite 的范围，它仍然会验证容器之间、容器与宿主之间是否隔离，是否不允许提权，是否定义了资源限制，以及是否针对常见 CVE 做过核查。

[**配置**](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)：团队应以[声明式](https://kubernetes.io/docs/concepts/overview/working-with-objects/object-management/)方式管理 CNF 配置——使用 ConfigMap、Operator 或其他声明式接口——去设计期望的结果，而不是描述如何达成该结果。声明式配置不必执行就能被理解，因此比命令式配置、甚至比维护得最好的 `kubectl` 命令序列都更不容易出错。

在每类里跑完一系列测试后，CNF Test Suite 会针对每个类别（若你在 CLI 里指定了，就只针对那一类）输出灵活的评分与整改建议，给你提升 CNF、更好遵循云原生最佳实践的实操下一步。对电信行业来说，这是一个强大且仍在成长的方案：它让拥抱云原生这件事变得可控、可观测，并由 CNCF 伞下所有专业知识来验证。

{{< figure src="/images/posts/cncf/199-testing-cloud-native-best-practices-with-the-cnf-test-suite/01-suite-flow.svg"
    caption="CNF Test Suite 的执行链路：以 .yml 描述的 CNF 为输入，在同一集群里跑 7 类约 60 个测试，输出分类评分与整改建议，无需通过/失败门禁也能逐类改进。" >}}

## CNF Test Suite 的下一步

Test Suite 计划将继续与[电信用户组](https://github.com/cncf/telecom-user-group)（TUG）和[云原生网络功能工作组](https://github.com/cncf/cnf-wg)（CNF WG）紧密合作，基于真实用例收集反馈并演进项目。随着 CNF WG 发布更多面向云原生电信的推荐实践，CNF Test Suite 团队会补充更多测试去验证每一条。

事实上，2022 年 2 月 25 日发布的 [v0.26.0](https://github.com/cncf/cnf-testsuite/releases/tag/v0.26.0) 就包含了 6 个新的 workload 测试、缺陷修复，以及围绕平台测试的文档改进。如果你想参与并塑造 CNF Test Suite 的未来，已经有多种方式可以反馈，或贡献代码、文档与示例 CNF：

- 在 [GitHub](https://github.com/cncf/cnf-testsuite) 上访问 CNF Test Suite
- 在 [Slack](http://slack.cncf.io) 的 #cnf-testsuite-dev 频道继续讨论
- 参加每周四 15:15 UTC 的 [CNF Test Suite 贡献者](https://github.com/cncf/cnf-testsuite#communication-and-community-meetings)电话会议
- 参加每周一 16:00 UTC 的 [CNF 工作组](https://github.com/cncf/cnf-wg)会议

## 前瞻：CNF 认证计划

CNF Test Suite 只是即将到来的 **云原生网络功能（CNF）认证计划**令人兴奋的第一步。我们期待让 CNF Test Suite 成为网络设备厂商与 CNF 开发团队的事实工具，用来证明——然后认证——他们在新产品与新服务中采用了云原生最佳实践。

对电信行业的好处很清晰：

- **厂商获得验证**：他们的云原生应用与架构遵循云原生最佳实践。
- 他们的**客户获得验证**：所采购的云原生服务或网络*确实*是云原生的。

而双方都能得到更好的可靠性、更低的风险，以及更低的资本/运营成本。

我们计划支持任何运行在认证 Kubernetes 环境中的产品，确保组织构建的 CNF 能兼容任何主流公有云或本地环境。认证要求尚未公布，但会与 [k8s-conformance](https://github.com/cncf/k8s-conformance/blob/master/instructions.md) 流程类似：通过 pull request 提交结果，并通过邮件收到认证进程的更新。

随着 CNF 认证计划的发展，TUG 与 CNF-WG 都会与重度使用 Test Suite 的组织沟通，以持续改进并跟上最新的云原生最佳实践。我们很期待看到电信行业通过采用更多云原生原则——比如松耦合系统与不可变性——而演进，并通过 CNF Test Suite 为这些努力留下证据。这样，我们才能确保一个复杂而关键的行业朝技术基础设施所能提供的最佳方向迈出正确的下一步——同时在可靠性上一寸不让。

**要与 CNF Test Suite 一起迈出下一步、为即将到来的 CNF 认证计划做好准备，请预约一场个性化的 CNF Test Suite 演示，或[参加 Cloud Native Telco Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/colocated-events/)**，这是 2022 年 5 月 16 日 KubeCon + CloudNativeCon Europe 2022 的同期活动。

---

## 总结

- **把「云原生」拆成可测项，是这套工具真正的价值。** 7 类约 60 个测试里没有一条要求你「拥抱云原生文化」，全是可执行检查：能否用 `kubectl` 扩缩、配置是否声明式、是否暴露 OpenMetrics 指标、Pod 被删后能否自愈。
- **它是评分器，不是门禁。** 输出分类得分加整改建议，可以只测一类、只测一个 CNF，所以适合放进开发期与预生产检查做渐进改进；要当发布门禁用，得自己定义阈值。
- **离线可用是电信场景的前提。** 最小安装只依赖集群 + kubectl/curl/helm，打包了 Gatekeeper、Helm linter、Promtool 保证版本可重复——这才让气隙环境里的验证成立。
- **易踩的坑：** 安全类测试的覆盖是有限的（文章明确说 OS、运行时、平台层很多超出范围），别把「测试通过」当成整体安全结论；另外示例 CNF 是改造版 CoreDNS，拿它跑通只说明工具链通了，不代表你的 CNF 也通。
- **时间线要记住：** 2022 年 2 月 25 日 v0.26.0 新增 6 个 workload 测试；认证计划当时尚未发布要求，会走类似 k8s-conformance 的 PR 提交流程。
- 一句话：先让它告诉你「现在几分」，再决定往哪一类投人力。
