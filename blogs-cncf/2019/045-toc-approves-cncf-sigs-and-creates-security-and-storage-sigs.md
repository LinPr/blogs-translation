# TOC 批准 CNCF SIG 机制，并新设安全与存储两个 SIG

> 原文标题：TOC approves CNCF SIGs and creates security and storage SIGs
> 原文链接：https://www.cncf.io/blog/2019/06/24/toc-approves-cncf-sigs-and-creates-security-and-storage-sigs/
> 发布日期：2019-06-24

---

## 核心要点

- CNCF 技术监督委员会（TOC）今年投票创建了 CNCF SIG（Special Interest Group，特别兴趣小组）这一常设机制，由领域内公认专家主导、贡献者支撑，直接向 TOC 汇报。
- 首批规划五个 SIG 领域：Traffic（网络与服务通信）、Observability（可观测性）、Governance（治理）、App Delivery（应用交付）、Core and Applied Architectures（核心与应用架构）；名称当时仍待最终敲定。
- 可观测性 SIG 覆盖的现有项目最密集：Prometheus、OpenTracing、Fluentd、Jaeger、Cortex、OpenMetrics——监控、日志、追踪、profiling 都归这一个领域。
- 安全 SIG 已在当月获批，使命是降低云原生应用泄漏终端用户数据或允许未授权访问的风险，TOC 给它定了三个明确目标。
- 存储 SIG 于 5 月底获批，聚焦持久状态存储，特别强调三类此前未被覆盖的对象：与传统企业数据中心显著不同的存储系统、CNCF 内其他小组未充分覆盖的方案、以及块存储/文件系统/对象存储/数据库/键值存储与相关缓存。

## 导读

这篇是治理公告，不是技术文，但它把 CNCF 从「一堆托管项目」转向「按领域分层治理」的那个转折点记录了下来。它回答的问题是：项目越来越多之后，TOC 怎么避免成为瓶颈？答案是把技术判断下沉到 SIG，由 SIG 直接对 TOC 负责，同时用一组固定的评估维度（可用性、可扩展性、性能、耐用性、一致性、易用性、成本、运维复杂度）来定义「什么算适合云原生」。读完你能拿到五个 SIG 的职责边界与当时归属的项目清单，也能看懂为什么可观测性从第一天就是一个独立领域，而不是监控的子集。

---

今年早些时候，技术监督委员会（TOC）投票决定创建 [CNCF 特别兴趣小组（SIG）](https://github.com/cncf/toc/pull/194)。CNCF SIG 目前正在各个重点领域逐步孵化，主要由公认的专家领导、由贡献者支持。它们直接向 TOC 汇报，我们鼓励开发者与最终用户参与组建：

| **名称（待最终敲定）** | **领域** | **当前 CNCF 项目** |
| --- | --- | --- |
| **Traffic** | 网络、服务发现、负载均衡、服务网格、RPC、pubsub 等 | Envoy, Linkerd, NATS, gRPC, CoreDNS, CNI |
| **Observability** | 监控、日志、追踪、profiling 等 | Prometheus, OpenTracing, Fluentd, Jaeger, Cortex, OpenMetrics, |
| **Governance** | 认证、授权、审计、策略执行、合规、GDPR、成本管理等 | SPIFFE, SPIRE, Open Policy Agent, Notary, TUF, Falco, |
| **App Delivery** | PaaS、Serverless、Operators、…CI/CD、一致性（Conformance）、混沌工程、可扩展性与可靠性度量等 | Helm, CloudEvents, Telepresence, Buildpacks, (CNCF CI) |
| **Core and Applied Architectures** | 编排、调度、容器运行时、沙箱技术、打包与分发，以及其上的专用架构（例如边缘、IoT、大数据、AI/ML 等） | Kubernetes, containerd, rkt, Harbor, Dragonfly, Virtual Kubelet |

TOC 与 CNCF 员工将开始为上述 SIG 起草一套初步章程，并征集合适的主席人选。更多信息请访问 CNCF SIG 页面（[链接](https://github.com/cncf/toc/pull/194)）。

> 💡 **译注**：SIG 与 CNCF 的项目毕业流程是两条并行的治理线，别混为一谈。项目（如 Prometheus、Envoy）的成熟度走 sandbox → incubating → graduated，评审主体是 TOC；而 SIG 是「按技术领域横向切」的常设组织，负责给 TOC 提供该领域的技术判断、章程和跨项目协调。换句话说，以前 TOC 要同时读懂所有领域，现在把「判读」外包给 SIG，TOC 保留「裁决」。这也是为什么同一张表里的项目会横跨多个 SIG——一个项目只属于一个成熟度阶段，但可能同时和多个领域相关。

**安全 SIG**

安全 SIG 本月早些时候获 TOC 批准，其[使命](https://github.com/cncf/sig-security/tree/master/governance)是降低云原生应用泄漏终端用户数据、或允许其他未授权访问的风险。

尽管存在许多开源安全项目，但安全总体上获得的关注少于云原生全景中的其他领域。这些项目的内部实现可见性有限，它们与云原生工具的集成同样有限。生态内也缺少专注的安全专家。所有这些因素叠加，导致人们在「如何安全地搭建与运维云原生架构」上缺乏确定性。

设计通用架构模式以提升云原生系统的整体安全性，是至关重要的一环。

TOC 为该 SIG 定义了三个目标，这些目标将补齐 CNCF 安全相关项目目前正在做的工作：

- 保护异构、分布式、快速变化的系统，同时提供所需的访问权限
- 建立共识并沉淀通用工具，帮助开发者满足安全要求
- 提供用于审计与推理系统属性的通用工具

安全必须在技术栈的所有层级、并跨越整个生态来解决。因此，安全 SIG 希望吸纳来自不同角色、行业、公司和组织的参与与成员。更多信息请参阅[安全 SIG 章程](https://github.com/cncf/sig-security/blob/master/governance/charter.md)。

TOC 联络人：[Liz Rice](https://twitter.com/lizrice) 和 [Joe Beda](https://twitter.com/jbeda)

联合主席：[Sarah Allen](https://twitter.com/ultrasaurus?lang=en)、[Dan Shaw](https://twitter.com/dshaw)、[Jeyappragash JJ](https://twitter.com/pragashjj?lang=en)

**存储 SIG**

[存储 SIG](https://github.com/cncf/sig-storage) 于 5 月底获批，目标是让持久状态在云原生环境中被广泛且成功地存储。该小组聚焦于适合现代云原生环境、并在此类环境中常用的存储系统与方法，包括：

- 与传统企业数据中心环境此前常用系统和方法显著不同的存储系统，
- CNCF 内其他小组尚未充分覆盖的方案
- 块存储、文件系统、对象存储、数据库、键值存储，以及相关的缓存机制。

存储 SIG 致力于理解不同存储方案在可用性、可扩展性、性能、耐用性、一致性、易用性、成本和运维复杂度等方面的基本特征，进而明确它们对各类云原生用例的适用性。

如果你有兴趣参与存储 SIG，请查看[章程](https://github.com/cncf/sig-storage/blob/master/storage-charter.md)了解更多信息。

TOC 联络人：[Xiang Li](https://twitter.com/xiangli0227?lang=en)

联合主席：[Alex Chircop](https://twitter.com/chira001?lang=fr)、[Quinton Hoole](https://twitter.com/quintonhoole?lang=en)

## 总结

- 这次调整的实质是把 TOC 的「领域判读」下沉：SIG 负责章程、专家意见与跨项目协调，TOC 保留最终裁决，缓解项目数量增长带来的评审瓶颈。
- 五个领域的划分方式值得记住：Traffic / Observability / Governance / App Delivery / Core and Applied Architectures——它反映的是 2019 年 CNCF 对「云原生技术栈」的横向切法，而不是按项目成熟度切。
- 可观测性从一开始就是独立 SIG，而不是监控的子集：同一张表里监控（Prometheus）、追踪（Jaeger、OpenTracing）、日志（Fluentd）、指标格式（OpenMetrics）被放在一起协调，这正是后来 OTel 要统一的那片领域。
- 安全 SIG 的三个目标里，第三个（审计与推理系统属性的通用工具）最容易被忽略，但它决定了策略执行能否从「配置正确」走到「可验证正确」。
- 存储 SIG 的判断标准很务实：不是「新不新」，而是相对于传统企业数据中心是否有本质差异、是否被其他小组漏掉；评估维度固定为可用性、可扩展性、性能、耐用性、一致性、易用性、成本、运维复杂度八项。
