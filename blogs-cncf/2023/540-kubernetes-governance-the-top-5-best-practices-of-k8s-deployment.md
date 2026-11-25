# Kubernetes 治理与 K8s 部署的五大最佳实践

> 原文标题：Kubernetes governance & the top 5 best practices of K8s deployment
> 原文链接：https://www.cncf.io/blog/2023/09/25/kubernetes-governance-the-top-5-best-practices-of-k8s-deployment/
> 发布日期：2023-09-25
> 原文作者：Joe Pelletier

---

## 核心要点

- 治理的本质是把「集群该怎么配、怎么管、怎么保安全」写成可执行的策略与流程。缺了它，平台团队每接入一个新应用或新团队，都要把同一套规则重新谈判一遍。
- 五条部署主线是安全配置、成本优化、可靠性（探针 + IaC）、策略执行（如 OPA）、监控告警。其中只有策略执行能把前四条从「建议」变成「约束」，否则它们会随时间腐化。
- 策略要分两层：集群级策略覆盖所有 workload（requests/limits、探针、`imagePullPolicy: Always`、禁止危险 capabilities）；命名空间级策略则服务于需要更高安全或效率水位的租户。
- 拦截点不只有准入控制：IaC 扫描、容器镜像扫描、弃用 API 检查、add-on 版本检查，都能在更早或更晚的位置把问题拦住。
- 成本治理落在「命名空间 / 标签 → 业务单元」的映射上，VPA 用历史用量给出 requests/limits 建议；成本归属不清时，任何优化都无从考核。
- 合规（SOC 2、HIPAA、ISO 27001、GDPR、PIPEDA）要求把条款写成策略并自动在所有集群执行——人工审计不可能随集群数量线性扩展。

## 导读

这是一篇站在平台团队视角讲 Kubernetes 治理（governance）的文章：治理不是一份文档，而是一组把「怎么配、怎么管、怎么保安全」固化成自动检查的规则。作者先用「没有治理会出什么事」清单说明痛点，再给出部署层面的五条最佳实践，最后展开到集群级与命名空间级策略、成本分摊、镜像与 IaC 扫描、合规分析等具体抓手。读完你能拿到一张可落地的分层图：哪些约束放在集群级、哪些下放到命名空间、在流水线的哪个环节执行最省事。文章偏方法论，没有引入新工具或新版本，适合当作梳理现有治理缺口的对照清单。

---

容器化应用的广泛采用，从根本上改变了组织开发、部署和管理软件基础设施的方式。Kubernetes 是这一变化的基石，因为它让规模化地管理容器化工作负载与服务成为可能。而要让 Kubernetes 高效运转，基石之一就是 Kubernetes 治理（governance）——即规定 Kubernetes 如何被配置、管理和保护的那些策略与流程。

没有 Kubernetes 治理，平台团队在接入新的应用和团队时会处处受限。治理带来一致性、可预测性与可重复性，让平台团队可以铺出通往生产环境的「铺装路」（paved roads），使工程团队能更频繁地用云原生基础设施部署应用——这正是 DevOps Research and Assessment（DORA）关注的核心指标之一。

## 什么是 Kubernetes 治理？

[Kubernetes 治理](https://www.fairwinds.com/blog/what-is-kubernetes-governance)规定了你所在 Kubernetes 环境中的运行规则，确保对集群的管理是统一且受控的。它涵盖 Kubernetes 资源的管理、[基于角色的访问控制](https://kubernetes.io/docs/concepts/security/rbac-good-practices/)、调度以及升级。治理还包括与 Kubernetes 相关的决策流程，例如如何处理功能请求、安全问题与缺陷修复。

之所以必须把治理落到实处，是因为 Kubernetes 为开发、运维和安全团队引入了新技术与新的复杂度。缺少治理时，会出现这些问题：

- 对 Kubernetes 集群的活动与增长缺乏足够的可见性
- 难以在组织范围内管理多个软件版本
- 跨多个团队与环境时，难以跟踪用户角色、职责与权限
- 识别角色越权、评估治理风险、执行合规检查需要耗费大量时间
- 在跨团队推行策略与流程时遇到阻力

Kubernetes 治理举措帮助确保 Kubernetes 满足组织的策略要求、遵循最佳实践，并符合相关的监管规定。

## Kubernetes 部署的最佳实践

要让 Kubernetes 实施收益最大化，请遵循以下五条最佳实践：

**1. [安全配置](https://www.fairwinds.com/blog/kubernetes-misconfigurations)**

安全配置必须由你的安全团队制定并强制执行，最好通过自动化与健壮的策略来实现。

**2. [成本优化](https://www.fairwinds.com/blog/6-kubernetes-cost-control-strategies-you-need-for-2023)**

为工作负载设置资源 requests 与 limits，在确保应用性能的前提下最大化基础设施利用率。

**3. [可靠性](https://www.fairwinds.com/blog/you-can-establish-reliable-kubernetes-clusters-without-losing-sleep)**

确保工作负载配置了 [liveness 探针](https://www.fairwinds.com/blog/a-guide-to-understanding-kubernetes-liveness-probes-best-practices)与 [readiness 探针](https://www.fairwinds.com/blog/increase-kubernetes-reliability-a-best-practices-guide-for-readiness-probes)，并遵循 [基础设施即代码](https://www.fairwinds.com/blog/why-infrastructure-as-code-kubernetes)（IaC）的最佳实践。IaC 让基础设施可审计且保持一致。

**4. [策略执行](https://www.fairwinds.com/blog/why-kubernetes-policy-enforcement)**

一旦 Kubernetes 部署不再只承载单个应用，执行策略就变得至关重要。工具与自动化可以帮助你预防常见错误配置、满足 IT 合规要求。它还能推动服务所有权模型：用户在部署时之所以安心，是因为知道有护栏在强制策略。云原生环境中的一个开源选择是 [Open Policy Agent](https://www.openpolicyagent.org/)（OPA），它提供基于策略的控制能力。

**5. [监控](https://www.fairwinds.com/blog/building-a-kubernetes-platform-what-you-need-to-monitor-and-why)与告警**

在 Kubernetes 这样短生命周期（ephemeral）的环境中，确认基础设施与应用仍在正常运行非常重要。可用来优化监控的工具相当多。

## Kubernetes 治理中的重要策略

### 集群级策略

组织可以同时部署[集群级](https://insights.docs.fairwinds.com/first-steps/policy-enforcement/)策略和命名空间级（或应用级）策略。通常，集群级策略适用于所有工作负载，可能涉及安全、效率与可靠性等类别。几条重要的策略包括：

- 应当设置内存与 CPU requests
- 应当设置 liveness 与 readiness 探针
- [镜像拉取策略](https://www.fairwinds.com/blog/kubernetes-basics-tutorial-how-to-set-image-pull-policy-to-always)应设为 `Always`
- 容器不应持有[危险 capabilities](https://www.fairwinds.com/blog/fairwinds-insights-basics-tutorial-avoid-containers-running-with-dangerous-capabilities)

### 命名空间级策略

当你需要更高的安全、效率或可靠性水位时，命名空间级策略会为特定的应用团队或服务强制执行相应标准。你可以用[命名空间](https://www.fairwinds.com/blog/kubernetes-governance-what-is-opa)在共享的 Kubernetes 集群里为各团队划出不同的「租户」；这些团队必须遵守一套共同的最佳实践，以避免影响集群里的其他租户，例如耗尽资源或造成安全违规。

### 执行点

[策略的执行](https://www.fairwinds.com/enforce-kubernetes-policy)可以发生在多个环节。Kubernetes 治理的做法是：在工程师需要反馈的时刻，用他们正在使用的工具把反馈送到。

下图把「一条策略在流水线里可以拦在哪几层」串了起来：

{{< figure src="/images/posts/cncf/540-kubernetes-governance-the-top-5-best-practices-of-k8s-deployment/01-enforcement-points.svg"
    caption="同一条策略的四个拦截点：IaC 模板审查、CI 阶段的镜像扫描、准入控制（OPA 等策略即代码），以及运行期的持续偏离检测。" >}}

越早拦截越省成本：IaC 阶段的违规只需改一行模板，运行期才发现则要走一次回滚与事故复盘。

> 💡 **译注**：把策略写在准入控制（admission）这一层是有代价的——被拒绝的请求已经走到了 API server，用户已经等待了一整个往返。所以「执行点」这个词的重点不是「在最严格的地方拦」，而是**在最早能拦住的地方拦**：模板里能查的规则不必留给准入控制，而准入控制能查的（比如实际提交的 Pod spec）也不该留到运行期才发现。OPA 的价值在于同一套策略可以同时被 IaC 扫描器和准入控制器复用，规则只写一遍。

### 成本分摊

Kubernetes 的开销与集群数量、应用与服务的部署位置、以及它们的配置方式成正比增长。平台工程团队需要以业务可理解的口径来分摊与回摊（showback）成本，从而[管理支出](https://www.fairwinds.com/blog/how-to-implement-finops-and-increase-your-kubernetes-cost-avoidance)。

### 资源打标

用命名空间或标签把成本映射到具体的 Kubernetes 组件，可以帮助你把成本分摊到各个业务单元。Kubernetes Vertical Pod Autoscaler（VPA）会结合工作负载的历史内存与 CPU 用量以及当前 Pod 用量，为[资源 requests 与 limits](https://www.fairwinds.com/blog/how-to-correctly-set-resource-requests-and-limits)生成建议。

### 成本规避与优化

成本规避意味着降低用量并[优化成本](https://www.fairwinds.com/blog/how-to-accelerate-your-kubernetes-cost-journey)，以拿到更好的云上费率。平台工程团队可以通过更快交付应用、优化云资源用量、降低风险来达成这些目标。

### 基础设施即代码扫描

[IaC](https://www.fairwinds.com/blog/why-infrastructure-as-code-kubernetes)让你用一门配置语言来创建和管理基础设施，把现代软件开发的可重复性、透明性与可测试性带到基础设施管理中。IaC 减少错误与[配置漂移](https://www.fairwinds.com/blog/configuration-drift-kubernetes)，让工程师能把精力放在对业务目标更有贡献的工作上。

### 容器镜像扫描

[基础镜像](https://www.fairwinds.com/blog/introducing-base-image-finder-an-open-source-tool-for-identifying-base-images)里的漏洞，会存在于每一个包含该基础镜像的容器中。及时跟进基础镜像的补丁、控制权限、清理掉不需要部署到生产环境的镜像，都有助于提升容器镜像的安全性。

### 弃用的 API

Kubernetes 会弃用某些 API 版本，以减少维护旧 API 的负担，并推动组织使用更安全、更新的版本。当一个应用或服务涉及[已弃用或已移除的 API 版本](https://www.fairwinds.com/blog/find-deprecated-and-removed-apis)时，要把它们找出并更新到最新的稳定版本。

### 升级 add-on

[Add-on](https://www.fairwinds.com/kube-clinic-installing-addons-reg)为 Kubernetes 提供额外功能。有时 add-on 需要升级，但重要的是先确认最新版本与你的集群兼容。如果没有能[自动检测 add-on 变更](https://www.fairwinds.com/blog/gonogo-checks-kubernetes-add-ons)的工具，这个过程会既慢又难。

### 策略执行与护栏

在由多个 Kubernetes 集群和多支开发团队构成的环境中，定义好策略并具备[自动执行策略](https://www.fairwinds.com/enforce-kubernetes-policy)的方法是不可或缺的。这些护栏能阻止那些会弄坏生产环境、导致数据泄露、或带来无法扩展的配置的变更被部署上线。

### 合规分析

大多数组织都要遵守多项安全与隐私法规，例如 [SOC 2](https://www.fairwinds.com/kubernetes-compliance-soc2-paper-reg)、[HIPAA](https://www.fairwinds.com/hubfs/Datasheets/Fairwinds_Insights_Healthcare_Datasheet.pdf)、[ISO27001](https://www.fairwinds.com/blog/now-available-automated-compliance-evidence-collection-in-fairwinds-insights)、[GDPR](https://www.fairwinds.com/blog/5-ways-cloud-native-guardrails-help-your-development-team-deliver)、PIPEDA 等等。要达到合规目标，关键在于采纳定义清晰的 [Kubernetes 合规](https://www.fairwinds.com/kubernetes-compliance)要求策略，并在所有集群上自动执行；同时把合规分析自动化，以评估自己是否满足了不断变化的要求。

## 落地 Kubernetes 治理

Kubernetes 治理与云原生计算战略是一致的：它让平台团队以自动化的方式施加护栏，从而实施并执行策略。这些策略帮助你以可靠、安全、成本高效的方式运行 Kubernetes，让你能最大化在 K8s 平台上的投入回报，而不必担心是否满足了组织的策略要求。

下图把治理的三个层次摆在一起看，可以更清楚地看到「集群级」与「命名空间级」的分工：

{{< figure src="/images/posts/cncf/540-kubernetes-governance-the-top-5-best-practices-of-k8s-deployment/02-policy-layers.svg"
    caption="治理策略的三层结构：集群级覆盖所有 workload，命名空间级面向租户加严，应用级跟随单个服务的生命周期。" >}}

越往下层，策略越贴近具体服务，收益更精确，但维护成本也随团队与服务数量线性上升——这也是为什么作者主张优先把能在集群级或命名空间级解决的事情固化在平台侧。

---

## 总结

- **治理不是文档，是可执行的检查。** 文中列出的五条实践里，只有「策略执行」具备把其余四条钉住的能力；没有它，安全配置、成本优化、可靠性要求都会沦为一篇写得很好的 wiki。
- **「执行点」是一个成本概念。** IaC 扫描、镜像扫描、准入控制、运行期监控构成一条拦截链，越靠左越便宜；把规则放在准入控制，不是因为它最严格，而是因为它能拦到模板里看不到的东西（真实的 Pod spec）。
- **集群级与命名空间级的分界线是「谁负责」。** 全局通用的约束（探针、limits、拉取策略）交给平台团队放在集群级；需要加严的部分（租户隔离、配额、安全基线）下放到命名空间，避免把每个团队的特例都堆进全局规则。
- **成本治理的前提是可归属。** 命名空间与标签是成本分账的最小单位，VPA 给的是 requests/limits 的量化建议；没有归属，就没有可考核的优化。
- **合规是治理的强制项而非加分项。** SOC 2、HIPAA、ISO 27001、GDPR、PIPEDA 这些要求必须写成策略并在所有集群自动执行，靠人工审计无法随集群数量扩展。
- **弃用 API 与 add-on 升级是最容易被忽略的两类技术债。** 它们不会立刻炸，但会在下一次集群升级时集中爆发，因此适合放进周期性扫描而不是等到升级当天再查。

一句话概括：Kubernetes 治理的产出不是「规矩」，而是让平台团队敢把部署权交给开发者的那套护栏。
