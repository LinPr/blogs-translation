# 用 Weave Policy Engine 在 GitOps 管道中实现自动化安全

> 原文标题：Automated security in GitOps pipelines with Weave Policy Engine
> 原文链接：https://www.cncf.io/blog/2023/08/31/automated-security-in-gitops-pipelines-with-weave-policy-engine/
> 发布日期：2023-08-31

---

## 核心要点

- GitOps 管道的安全强度取决于最弱的一环：源码仓库、第三方依赖、测试阶段是最常见的三个突破口。
- 传统合规检查是人工的、无法规模化；policy-as-code 把安全与合规策略变成可版本化、可自动执行的代码。
- CIS Kubernetes Benchmark 覆盖控制面配置、`kubelet`、`etcd`、RBAC、网络策略与准入控制，可用 policy-as-code 自动化检查。
- 2018–2019 年间云上错误配置导致影响 334 亿条记录的数据泄露，代价接近 5 万亿美元——错误配置是主要风险源。
- Weave Policy Engine 基于 Open Policy Agent（OPA）构建，与 Flux CD 和 Weave GitOps 深度集成，可按环境、工作负载、地域配置策略。
- 策略库分档：Assured 含 50 条聚焦 Flux CD 安全与配置的策略，Enterprise 含数百条覆盖 HIPAA、PCI-DSS、SOC2 等基准的策略。

## 导读

这篇文章的立场很明确：DevSecOps 不是往管道里塞一个扫描器，而是把「什么样的配置算合规」写成代码，让它在提交、同步、准入三个位置反复评估同一份规则。作者先列出 GitOps 管道最脆弱的三个环节，再解释为什么人工合规审查注定失败，最后落到具体产品——基于 OPA 的 Weave Policy Engine 如何与 Flux CD 集成。

如果你在评估「策略即代码」该放在管道的哪个位置、CIS Benchmark 到底能自动化到什么程度、以及开源版与商业版策略库的边界在哪里，这篇给了一份来自厂商视角的答案，其中引用的市场规模与泄露数据也便于做内部立项论证。

---

企业从 DevOps 迈向 [DevSecOps](https://www.weave.works/blog/what-is-devsecops-and-why-is-it-important)、在 CI/CD 管道中加入持续的安全校验，已经不算新闻。这个模式在「让应用在早期就被保护起来、使生产发布携带最少漏洞与缺陷」上大体是成功的。尽管它对产品有诸多长期收益，开发者却常常倾向在开发过程中忽略安全这一面。

组织正在积极地把 [CI/CD 管道](https://www.weave.works/technologies/ci-cd-for-kubernetes/)自动化，以压缩开发投入与上市时间。因此维护产品完整性变得至关重要，尤其当开发者希望专注于核心任务、把运维职责交出去的时候。

本文探讨 policy-as-code 在保护 [GitOps](http://www.weave.works/technologies/gitops) 管道中的意义，讨论组织今天面临的常见安全威胁，并探索用 [Weave Policy Engine](https://github.com/weaveworks/policy-agent) 这一开源策略执行引擎来防止安全缺陷的实践步骤。

## 保护 GitOps 管道

先从今天的各类安全威胁说起，以及我们如何缓解它们。

### 安全威胁

就像一条链的强度取决于最弱的一环，GitOps 管道的安全性取决于最薄弱的阶段。构建、测试、配置管理这些以代码为中心的流程容易遭到攻击与恶意代码注入。而任何有耐心的攻击者，只要时间足够就能渗透进管道。以下是 GitOps 管道中漏洞的常见成因：

不安全的源码仓库：不安全的源码仓库会让攻击者利用薄弱或已被攻破的访问控制流程，随意修改代码。

第三方或开源库：使用第三方或开源库可能引入恶意代码，使构建过程可被利用。

不安全的测试阶段：如果测试阶段不安全，攻击者就能利用代码隐藏已有恶意软件或漏洞的存在。

要确保 GitOps 管道稳固且安全，关键在于主动处理这些漏洞，并在整个开发过程中落实恰当的安全措施。

### 落实安全控制

软件开发服务与工具构成了抵御安全入侵的第一道防线，我们还需要牢固的基础设施控制来发现这些攻击，并保护源码与管道。访问控制以防未授权访问、加密以维持机密性、哈希以防未授权修改，这些都是保护源码完整性的标准手段。此外，软件测试应覆盖代码中的漏洞，并用模式匹配来检测恶意代码。

### 安全最佳实践

虽然 GitOps 管道对每个组织都是见仁见智的，但应对关键威胁有一些通用的最佳实践：

- 所有应用与工具都需要及时打上安全补丁。

- 所有对 GitOps 管道不可或缺的第三方实体，都必须按安全标准接受审计。
- 把威胁映射到管道上，扫描所有接入管道的设备；如果它们不走 TLS 连接，或不满足其他策略要求，就阻断它们。
- 对管道访问执行权限管控，决定谁可以创建容器、把代码部署到不同环境、以及把代码提交到仓库。

遵循这些安全控制与最佳实践，组织可以增强 GitOps 管道的韧性，建立安全的开发环境。主动防御潜在安全威胁，不仅守护了管道的完整性，也让开发过程更有底气，从而带来更可靠、更安全的软件发布。

## 用 policy-as-code 实现安全自动化

传统上，确保产品安全与合规在很大程度上是人工流程。它一直很枯燥，也一直无法有效规模化。而借助 policy-as-code，你现在可以在自动化管道操作的同时，用策略来管理安全与合规，保护 GitOps 流程。这能防止开发者绕过安全控制，并大幅改善管道流转。

### 保护 Kubernetes

Kubernetes 为开发者提供了在集群层面落实各种安全最佳实践的机会。这项云原生技术正在各行业快速普及。根据一份新的市场研究报告，云计算市场预计在 [2025 年达到 8321 亿美元](https://www.prnewswire.com/news-releases/cloud-computing-market-worth-832-1-billion-by-2025--exclusive-report-by-marketsandmarkets-301106529.html)。而部分正因如此大规模的采用，安全成为处理 [Kubernetes 集群](https://www.weave.works/blog/kubernetes-cluster)的企业的主要关切。根据《容器与 Kubernetes 安全状况报告》，[55% 的受访者因安全原因不得不推迟运维](https://www.redhat.com/en/resources/kubernetes-adoption-security-market-trends-2021-overview)。

### 执行云原生安全

作为安全加固手段，你可以实施一系列针对网络、IT 系统与云基础设施的安全配置建议，即面向 Kubernetes 的 CIS 基准。它涵盖以下内容：

- 控制面配置，包括日志、认证与授权、审计策略
- Kubernetes 控制面组件的配置，包括 Master Node 配置、API server、Controller Manager 与 Scheduler
- 针对 Kubernetes 工作节点配置文件与 Kubelet 的建议
- etcd 的配置
- 针对 Kubernetes 的 RBAC 与服务账号策略、网络策略与 CNI、以及广泛的准入控制等方面的建议

上述 CIS Kubernetes 基准可以用 policy-as-code 自动化，从而减少不合规资源的使用。但这还不是全部好处——它有助于降低人为错误的可能、节省实施时间，并精确定位不安全的配置。

### 防御错误配置

2018 到 2019 年间，云上错误配置导致影响 [334 亿条记录](https://divvycloud.com/misconfigurations-report-2020/)的数据泄露，让企业损失接近 5 万亿美元。Kubernetes 网络策略是集群网络安全的新标准，而这方面的错误配置会带来巨大的安全风险。而借助 policy-as-code，组织现在可以管理 Kubernetes 集群资源，通过自动化整个工作流来限制这类错误配置。

## 用 Weave Policy Engine 执行安全与合规标准

[Weave Policy Engine](https://github.com/weaveworks/policy-agent) 是一个健壮的开源 policy-as-code 引擎，构建在 [Open Policy Agent（OPA）](https://www.openpolicyagent.org/)之上。它的主要职能是强化 Kubernetes 应用的安全性、合规性与对最佳实践的遵循。通过与 GitOps 工作流无缝集成——尤其是 [Flux CD](https://www.weave.works/technologies/what-is-flux-cd/) 与 [Weave GitOps](https://www.weave.works/product/gitops/)——它让用户能把高度细化的策略应用到 Flux CD 应用与租户上。这为所有 Kubernetes 部署提供了有韧性的隔离与合规框架。

Weave Policy Engine 让组织能够自动化安全、增强合规、加速部署，并在云原生环境中维持稳固的治理框架。它允许用户按环境、工作负载、地域等指定条件创建并实施策略。通过自动修复（auto-remediation）能力，它还能发现未配置的安全设置以及不合规或配置错误的资源。

> 💡 **译注**：为什么强调「同一份策略复用」而不是每个阶段各写一套？因为策略一旦分叉，就会出现「CI 里过了、集群里被拒」的扯皮，而这类不一致往往比缺策略更耗人力。把策略当代码放进 Git，等于给了安全团队一个唯一的真相来源，也让策略变更可以走 PR 评审与回滚。

下图示意策略在 GitOps 管道的哪些位置参与评估：

{{< figure src="/images/posts/cncf/502-automated-security-in-gitops-pipelines-with-weave-policy-engine/01-policy-gates.svg"
    caption="同一条 policy-as-code 策略可以在 CI 构建、Flux CD 同步与集群准入三个阶段复用：越靠左失败越早、修复成本越低，越靠右则越接近最终裁决。" >}}

此外，Weave Policy Agent 提供了专门针对 Flux CD 应用的高级策略配置。它支持细粒度访问控制与租户感知策略，从而在多租户环境中实现隔离与合规。这确保安全策略被精确应用到 Flux CD 应用上，提供更细的控制粒度并降低未授权访问的风险。关于 Weave Policy Engine 的功能、能力与收益，可以看[这篇博客](https://www.weave.works/blog/weave-policy-engine-is-now-open-source)。

要上手 Weave Policy Agent，请按这份[入门指南](https://github.com/weaveworks/policy-agent/blob/master/docs/getting-started.md)操作。

## 用 Weave GitOps 与 Weave Policy Engine 加速安全与合规

希望把安全与合规护栏集成进 GitOps 管道的团队，可以用我们的 GitOps 方案来做：[Weave GitOps Assured](https://www.weave.works/product/gitops/) 与 [Weave GitOps Enterprise](https://www.weave.works/product/gitops-enterprise/)。Weave Policy OSS 自带针对 Kubernetes 与 Flux CD 的示例策略，方便用户起步。扩展策略库则只对 Weave GitOps Assured 与 Weave GitOps Enterprise 客户开放。

Assured 策略库包含 50 条策略，聚焦 Flux CD 的安全与配置最佳实践；Enterprise 策略库则有数百条策略，覆盖 HIPAA、PCI-DSS、SOC2 等关键合规基准。

除了引擎的策略执行能力，团队还可以用 Weave GitOps UI 做可观测性，了解已执行的策略、合规状态与审计结果。这套新方案为希望加速云原生之旅的组织提供了专家指导、专业服务与客户支持。[联系我们获取免费咨询](http://www.weave.works/contact)。

---

## 总结

- **先补最弱的一环，而不是先买工具**：源码仓库访问控制、第三方依赖审计、测试阶段完整性，这三处的投入产出比高于再加一层扫描。
- **policy-as-code 的真正价值是可审计与可回滚**：策略进 Git 之后，「谁在什么时候放宽了哪条限制」有迹可循，这比策略本身写得多漂亮更重要。
- **CIS Benchmark 能自动化的部分是「检查」而非「修复」**：控制面参数、`kubelet` 配置、`etcd` 设置可以批量比对，但要不要改、怎么改仍需人判断；auto-remediation 应先在非生产环境验证。
- **开源版与商业版的边界在策略库规模**：引擎（OPA）与执行机制是开源的，Assured 提供 50 条 Flux CD 相关策略，Enterprise 提供覆盖 HIPAA、PCI-DSS、SOC2 的数百条策略。
- **一个容易被忽略的前提**：策略执行依赖管道本身可信。如果攻击者已经能改 CI 配置或直接改集群，策略引擎拦不住——它防的是「无意的错误配置」和「绕过评审的变更」，不是已失陷的管道。
