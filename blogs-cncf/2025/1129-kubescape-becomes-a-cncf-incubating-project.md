# Kubescape 成为 CNCF 孵化项目

> 原文标题：Kubescape becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2025/02/26/kubescape-becomes-a-cncf-incubating-project/
> 发布日期：2025-02-26

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，**Kubescape** 从 Sandbox 晋升为 CNCF 孵化（Incubating）项目，它是 CNCF 首个 Kubernetes 安全扫描器。
- 项目 2021 年由 ARMO 创建，2022 年 11 月进入 CNCF Sandbox，此后从单纯的合规扫描器扩展为**覆盖配置扫描、漏洞管理、自动加固策略、基于 eBPF 的威胁检测**的运行时安全方案。
- 形态上同时提供 **CLI 工具与 Kubernetes Operator**：CLI 面向手工扫描、脚本化与 CI/CD 集成，Operator 则是一组在集群内部做监控的微服务。
- 晋升时的项目数据：**10.4k GitHub Stars、794 位贡献者、4385 个 PR、723 个 issue、1207 个 fork**。
- 深度绑定 CNCF 生态：通过 **Inspektor Gadget** 使用 eBPF 做运行时可观测，用 **OPA** 做配置扫描，并与 ArgoCD、Prometheus、Headlamp 集成；采用方包括 Intel、AWS、Bitnami、Energi Danmark。
- 路线图三大重心：核心平台性能与资源利用率、用户体验、安全能力补齐——而不是单纯堆功能。

## 导读

这是一篇项目晋升公告，主角是 Kubernetes 安全扫描器 Kubescape。文章由两部分构成：前半段解释它为什么能升——从 2021 年的配置合规检查器，长成了同时管配置、漏洞、加固与运行时威胁检测的完整方案；后半段是典型 CNCF 公告会带的内容：TOC 赞助人的评价、社区里程碑数字、采用方名单、以及下一阶段的路线图。对评估安全工具链的人来说，最有价值的不是「它毕业了」这个事实，而是文中反复出现的那条技术脉络——**配置扫描靠 OPA、运行时靠 eBPF（Inspektor Gadget）、交付靠 Operator**，这三者决定了它能覆盖生命周期的哪一段，以及它和 Falco、Kyverno 这类项目的分工在哪里。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 [Kubescape](https://kubescape.io/) 成为 CNCF 孵化项目。

Kubescape 是一个开源 Kubernetes 安全项目，目标是在整个开发与部署生命周期中提供全面的安全覆盖。它提供配置态势（posture）与漏洞管理，以及自动加固策略。此外，它还基于 eBPF 提供威胁检测能力，用于发现云工作负载的异常与可疑行为。Kubescape 以 CLI 工具和 Kubernetes Operator 两种形态提供：CLI 工具用于手工扫描、脚本化和 CI/CD 集成；Kubescape Operator 则是一组从集群内部监控集群的微服务。

> 💡 **译注**：为什么 Kubescape 要同时保留 CLI 和 Operator 两种形态？因为它们对应两个不同的决策时机。CLI 用在 CI/CD 流水线里，此时集群还不存在（或即将被创建），你能检查的是 Helm chart、YAML 和 RBAC 这些**声明**；Operator 跑在集群里，看到的是**运行时事实**——哪个 Pod 真的发起了可疑连接、镜像里真的有那个 CVE。很多安全工具的盲区就在这里：只查声明会漏掉漂移，只查运行时会失去在合入代码前拦截的机会。两者都覆盖，才能把「防止错误进集群」和「发现集群里已经发生的坏事」连起来。

{{< figure src="/images/posts/cncf/1129-kubescape-becomes-a-cncf-incubating-project/01-cli-vs-operator.svg"
    caption="Kubescape 的两个使用现场：CLI 在 CI/CD 里检查声明，Operator 在集群内查运行时事实，分别以内嵌的 OPA 与 eBPF（Inspektor Gadget）为内核。" >}}

Kubescape 由 ARMO 于 2021 年创建，ARMO 是一家专注云运行时安全的网络安全公司。自诞生以来，Kubescape 一直是增长最快的开源安全项目之一，在云原生社区获得了可观的采用。

Kubescape 是 CNCF 第一个 Kubernetes 安全扫描器。在 2022 年 11 月加入 CNCF Sandbox 之后，Kubescape 达成了众多里程碑：来自不断壮大的开发者社区的贡献，以及采用该平台的最终用户在稳步增加。

「安全是所有计算环境的地基，而 CNCF 旗下有许多出色的安全项目。像 Kubescape 这样的项目为采用方提供了一整套强健的安全能力，它不止于漏洞扫描，而是把 Kubernetes 环境中的方方面面安全考量都纳入进来。Kubescape 晋升孵化阶段，既说明采用方已经准备好、也有意愿去用安全框架测试与加固这类方案，也说明这个项目在走向成熟，以及云原生领域对功能丰富的安全工具与项目的持续投入——这些工具要解决的是采用方今天和未来面临的多重安全关切。Kubescape 的孵化公告，以及它让采用方更简单地处理安全的承诺，会让它获得更广泛的采用者认可，加速贡献者构成的多样化，并为走向毕业（Graduation）铺好路。」——Emily Fox，Red Hat 组合安全架构师、TOC 赞助人

Kubescape 的第一个版本是一个 CLI 工具，用来把集群与工作负载的配置（例如 Helm、YAML、RBAC 等）对照 CISA-NSA Kubernetes 加固指南做检查。这个项目的人气增长极快，Kubescape 也随之演进，以满足 Kubernetes DevOps 与网络安全社区不断增长的安全需求。为此，Kubescape 引入了配置扫描、加固建议，以及针对更多知名安全框架（例如 MITRE ATT&CK® 与 Kubernetes CIS Benchmark）的漏洞扫描等关键特性。它还增加了基于 eBPF 的可达性分析（reachability analysis）、Kubernetes 网络策略建议，以及基于异常的威胁检测。为了提升易用性与采用率，Kubescape 增加了与 IDE、CI/CD 流水线以及 Prometheus 这类监控系统的集成。Kubescape 社区以创业式、创新型的心态著称。正是这种思路把 Kubescape 从简单的合规扫描器转变成了完整的运行时安全方案，并具备先进的异常检测能力。

> 💡 **译注**：文中列的这些框架值得区分一下它们的定位，否则容易看成一堆「靶子」的名称。CISA-NSA 加固指南和 **CIS Benchmark** 是**清单式的配置基线**——你能逐条打勾，适合初次上线和合规审计；**MITRE ATT&CK** 是**攻击者行为的知识库**——它描述的是 TTP（战术、技术与过程），用来衡量「检测能力覆盖了哪些攻击阶段」，不是用来打勾的。同一句里既说「对照它扫描漏洞」又说「加固建议」，正是因为 Kubescape 把两类能力做进了同一套报告：一条是「你的配置偏离基线」，另一条是「你的环境里出现了 ATT&CK 里描述的某种行为」。

Kubescape 与 CNCF 生态深度集成：它通过 Inspektor Gadget 使用 eBPF 做运行时可观测，用 Open Policy Agent（OPA）做配置扫描。它与 ArgoCD、Prometheus、Headlamp 这类工具集成，让用户能加强监控、自动化部署，并获得对 Kubernetes 集群的实时洞察。通过与 CNCF 开放协作的愿景保持一致，Kubescape 在保护 Kubernetes 工作负载的同时，也在云原生社区内推动创新与互操作性。

> 💡 **译注**：这里值得补一句 OPA 与 Kubescape 的关系，因为很多人会把两者当成竞争品。OPA 是**通用策略引擎**（Rego 语言 + 决策接口），它本身不知道 Kubernetes 长什么样；Kubescape 是**把 Kubernetes 的检查知识（各类框架、控制项、评分规则）打包**，并把 OPA 当作执行扫描的内核。所以二者是「引擎」与「产品」的关系——你当然可以自己用 OPA 写一套检查规则，代价是要自己维护那几百条控制项和它们随框架版本变动的映射。同理，Kyverno 走的是另一条路线：它把策略直接定义为 Kubernetes 资源，做准入控制（admission），侧重「不准坏的进来」，而 Kubescape 侧重「看看现在有多坏」。

Kubescape 一直是 DevOps 工程师的心头好，持续帮助各行业数以百计的团队提升安全水位。值得一提的采用案例包括：

- Intel 用 Kubescape 做[安全优先级排序](https://youtu.be/1iCW1KboypY?si=OjmnshWbpFNVPGJT)
- AWS 在安全[教学材料](https://catalog.workshops.aws/containersecurity/en-US/module2)中使用它
- [Bitnami](https://kubescape.io/blog/2024/07/16/kubescape-study-bitnami-charts/) 用 Kubescape 提升 Helm chart 的安全性
- ARMO 把 Kubescape 作为其云运行时安全平台 [ARMO Platform](https://hub.armosec.io/docs/armo-platform#how-armo-platform-works) 的基础
- [Energi Danmark](https://www.armosec.io/energi-danmark-business-support/) 从采用 Kubernetes 的早期就把 Kubescape 嵌入到 CI/CD 流水线中

「我们为这个充满活力的社区感到无比自豪——它从一个小圈子成长为超过 130 位贡献者，其中很多人是第一次参与开源。我们一起攻克了艰难的技术挑战，用前沿的运行时检测、扎实的配置扫描与漏洞管理能力推进了 Kubernetes 安全。展望未来，我们很期待迎来更多贡献者、开展更深入的合作，并通过展现持续增长、广泛采用与健全治理，向 CNCF 毕业迈进。」——Matthias Bertschy，ARMO 高级 Kubernetes 开发者、Kubescape 核心 Maintainer

「我们决定与 CNCF 合作，是因为它拥有活跃的贡献者与用户社区，以及清晰的项目毕业路径。团队成员在 CNCF 的参与也是我们做这个决定的关键因素。」——Ben Hirschberg，ARMO CTO、Kubescape 核心 Maintainer。他补充道：「CNCF 对云原生技术的重视与强大的社区，使它成为 Kubescape 理想的归宿。」

**重要里程碑：**

- 10.4k GitHub Stars
- 4385 个 pull request
- 723 个 issue
- 794 位贡献者
- 1207 个 fork

[Kubescape 的路线图](https://github.com/kubescape/project-governance/blob/main/ROADMAP.md)反映了项目的成熟度，其内容已不止于「加更多功能」。目前它有三个重点方向：

- 核心平台增强，目标是改善资源利用率等性能指标。
- 用户体验改进。
- 增加安全特性。

作为 CNCF 托管项目，Kubescape 属于一个与自身技术利益一致的中立基金会，同时也属于更大的 Linux Foundation——后者提供治理、市场支持与社区外联。Kubescape 加入了这些孵化阶段的技术：Artifact Hub、Backstage、Buildpacks、cert-manager、Chaos Mesh、CloudEvents、Container Network Interface（CNI）、Contour、Cortex、CubeFS、Dragonfly、Emissary-Ingress、Falco、Flatcar、gRPC、in-toto、Keptn、Keycloak、Knative、Kubeflow、KubeVela、KubeVirt、Kyverno、Litmus、Longhorn、NATS、Notary、OpenCost、OpenFeature、OpenKruise、OpenMetrics、OpenTelemetry、Operator Framework、Thanos、Volcano 与 wasmCloud。关于各级别的成熟度要求，请参阅 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

## 总结

- **里程碑意义大于技术变化**：晋升孵化不改变 Kubescape 的功能，改变的是治理与预期——它由中立基金会托管，路线图不再由 ARMO 单方决定，这对担心供应商锁定的采用方是关键信号。
- **它的能力边界由三个内核决定**：OPA 负责配置与合规检查、eBPF（经 Inspektor Gadget）负责运行时行为、Operator 负责在集群内持续跑。理解这三点就能推断它能查什么、查不到什么。
- **和 Falco / Kyverno 不是替代关系**：Kyverno 偏准入阶段的「拦截」，Falco 偏运行时的「告警」，Kubescape 的差异点是把「扫描 → 建议 → 加固 → 运行时检测」串成一条链，并提供多框架（CIS、NSA、ATT&CK）的映射报告。
- **CLI 与 Operator 是两套使用现场**：前者用在流水线里查声明，后者在集群里查事实；只上其中一个，就会在「漂移」或「前置拦截」上留缺口。
- **下一阶段的看点不在功能数量**：路线图把「资源利用率等性能指标」放在第一位，说明它当前的真实痛点是 Operator 自身在规模集群上的开销，而不是检测能力不够。

一句话概括：Kubescape 的晋升说明 CNCF 认可了「扫描器 + 运行时检测」这种一体化安全方案的价值，但它能否毕业，取决于 Operator 的规模化开销和社区贡献者的多样性这两件更硬的事。
