# 用 kro 做组合来构建平台

> 原文标题：Building platforms using kro for composition
> 原文链接：https://www.cncf.io/blog/2025/12/15/building-platforms-using-kro-for-composition/
> 发布日期：2025-12-15

---

## 核心要点

- kro（Kube Resource Orchestrator）的核心是 `ResourceGraphDefinition`：把多个 Kubernetes 对象收敛到一个 API 之下，由 kro 生成 CRD 并用优化过的资源 DAG 管理请求。
- 它解决的是「组合」问题，不是「编排」问题：单集群内的资源打包与依赖排序是它的强项，跨集群、审批流、ServiceNow 这类命令式系统不在范围内。
- 平台价值由三条时间指标衡量：用户拿到新依赖服务的时延、给已有能力打补丁的时延、引入新合规能力的时延。
- 成功平台的三条设计原则：组合优于简单抽象、配置/策略/流程的封装、跨多环境的解耦交付；kro 只覆盖第一条。
- 因此 kro 的定位是与其他工具互补：调度靠 Kubernetes、策略即代码靠 Kyverno 或 OPA、IaC 靠 Crossplane、跨环境编排靠 Kratix。
- 作者提醒行业仍处于「画猫头鹰」阶段：kro 帮团队画出头部和身体的椭圆，剩下的部分还需要平台工程师自己跳过去。

## 导读

Amazon 在 EKS 新能力里纳入 kro，被作者视为一个信号：主流云厂商开始认可「Kubernetes 原生组合」这件事的战略价值。但这篇文章并不吹捧它，而是把平台工程拆成三条原则，逐一检查 kro 覆盖了哪一条、漏掉了哪两条。结论很清楚：kro 是一个很好用的组合层，但它不打算替代 Crossplane、Kratix，也不打算解决审批、跨集群与命令式集成。读完你能判断自己的平台里该把 kro 放在哪一层，以及还缺什么。

---

近期的行业动向，例如 Amazon 公布的 EKS 新能力，凸显出一个趋势：用托管 GitOps、云资源 operator 和组合工具来支撑平台。尤其值得注意的是 [Kube Resource Orchestrator（kro）](https://github.com/kubernetes-sigs/kro)——一个年轻的、跨云的倡议——的加入，它反映出生态对「简化 Kubernetes 原生资源分组」的兴趣正在增长。它被纳入能力组合这件事本身，说明主流云厂商已经认可这个由 [SIG Cloud Provider](https://www.kubernetes.dev/blog/2024/03/01/sig-cloud-provider-spotlight-2024/) 维护的项目及其在未来平台工程工作流中的潜在作用。

这对平台工程师是好消息。随着声明式基础设施即代码（IaC）工具不断扩张我们所管理的对象数量，Kubernetes 资源的组合变得越来越重要。例如，CNCF 毕业项目 [Crossplane](https://www.cncf.io/announcements/2025/11/06/cloud-native-computing-foundation-announces-graduation-of-crossplane/)，以及云厂商各自的替代品（例如随 EKS Capabilities 一起打包的 AWS Controller for Kubernetes，即 ACK），都可能往集群里加入数百甚至数千个新 CRD。

当组合能力可以以托管服务的形式获得，平台团队就能专注于自己的使命：构建那些「对业务独特、但对团队通用」的东西。他们实现这一点的方式，是把组合与所有相关流程的封装结合起来，并让交付在任意目标环境上解耦。

### Kubernetes 原生组合的崛起

kro 的核心价值在于 [ResourceGraphDefinition](https://kro.run/docs/getting-started/deploy-a-resource-graph-definition/) 这一概念。每个定义都把许多 Kubernetes 对象抽象到一个单一 API 之后。这个 API 规定了：用户在请求一个实例时可以配置什么、每次请求会创建哪些资源、这些子资源之间如何相互依赖，以及应当向上暴露给用户和依赖资源什么样的状态。随后 kro 充当控制器，响应这些定义：它会创建一个面向用户的新 CRD，并通过优化过的资源 DAG 来管理针对该 CRD 的请求。在构建一致的模式时，这种抽象可以减少对 Helm、Kustomize 或手写 operator 这类工具的依赖。

下图展示 kro 如何把一张资源图折叠成一个 API：

{{< figure src="/images/posts/cncf/1371-building-platforms-using-kro-for-composition/01-rdg.svg"
    caption="ResourceGraphDefinition 同时承担两件事：向用户暴露一个简化的 CRD，向集群展开成多个受管对象；kro 控制器按资源 DAG 的拓扑顺序创建它们，并把状态回写到实例上。" >}}

云厂商对 kro 的协作与投入，对整个行业是个积极信号。然而，终端用户采纳这些框架仍有挑战。人们常常感觉自己卡在「如何画一只猫头鹰」的段子里：kro 帮团队画出了头部和身体的椭圆，但要把平台这只猫头鹰的其余部分画完，对承担这项工作的平台工程师来说仍是一个巨大的跨越。

### kro 在平台设计中的位置

有效的平台会在三个与交付时间相关的结果上体现价值：

- 用户拿到他们所依赖的新服务所需的时间
- 为已有服务或能力的所有实例打补丁所需的时间
- 引入一个新的、符合业务合规要求的能力所需的时间

在整个行业里，我们看到平台不仅改善了这些指标，还从根本上改变人们对「什么可能」的认知。用户拿到了他们需要的工具，可以在几分钟而不是几个月内把新想法带到生产环境。少数几个工程师就能管理持续合规与定期打补丁。专家可以直接把他们的要求交付给用户，而不必经过中心团队的瓶颈。

普遍成功的平台在设计上遵循三条原则：

#### 组合优于简单抽象

组合让团队能够从低层组件出发，通过公共的抽象 API 构建出高价值能力。kro 的 ResourceGroups 在 [Crossplane compositions](https://docs.crossplane.io/latest/composition/compositions/)、[Helm charts](https://helm.sh/) 和 [Kratix Promises](https://docs.kratix.io/main/reference/promises/intro) 之外，提供了另一种 Kubernetes 原生路径。

#### 配置、策略与流程的封装

企业级平台必须提供资源之外的东西。它们需要清晰的方式来承载多年来积累的那些「古怪而精彩」的（业务关键的）需求与流程。是的，这可能意味着声明式代码，但也意味着命令式 API 调用、包含人工步骤的运维工作流、与离线系统的遗留集成，当然还有与非 Kubernetes 资源的交互。安全的组合，取决于能否用一个可测试的变更覆盖所有受影响的系统。

#### 跨多环境的解耦交付

规模和复杂度足够大的组织需要支持复杂的拓扑，包括多集群 Kubernetes 和非 Kubernetes 的基础设施。平台需要能够在其整个拓扑上及时升级以降低 CVE 风险，同时管理多样且专用的算力——包括 GPU、Functions-as-a-Service（FaaS）这类现代选项，以及大型机或 Red Hat Virtualization 这类传统选项。

要实现整体的可扩展性、可审计性与韧性，需要在恰当的语境下分别为它们排优先级。集中式规划带来控制力，去中心化交付带来规模。平台应当支持在中心编排器中定义规则与执行方式，然后依靠分布式部署引擎把能力以正确的形态交付到正确的位置。这避免了紧耦合编排的局限，并降低了规模化带来的运维负担。

kro 在第一条原则上很强。它提供了清晰的、Kubernetes 原生的组合方式，让团队可以打包复杂部署、隐藏不必要的细节、把组织默认值编码进去。[CEL 模板](https://docs.cloud.google.com/certificate-authority-service/docs/using-cel)这类特性，说明它在帮助工程师构建更高层抽象时，确实在认真处理 Kubernetes 对象之间的依赖管理。

### 平台为什么需要 kro 之外的东西

需要承认的是，kro 并不打算解决第二条和第三条原则。这不是批评。它反映的是一个聚焦的范围，遵循 Unix 哲学：把一件事做好，同时与更广泛的生态干净地集成。

kro 是一个强大的机制，用于打包资源定义并在单个集群内编排它们。它不试图跨集群管理资源，不处理审批之类的工作流，也不与 ServiceNow、大型机或需要命令式操作的专有 API 集成。它的威力来自 Kubernetes 原生设计，这使它很容易与调度工具、做策略即代码（PaC）的 [Kyverno](https://www.cncf.io/projects/kyverno/) 或 [OPA](https://www.cncf.io/projects/open-policy-agent-opa/)，以及 Crossplane 这类 IaC 控制器集成。

更难的挑战是：如何以可持续的方式同时满足这三条原则？如何让平台变更既快又安全？最简单的答案是提供封装好、可测试的包，让基础设施、配置、策略与流程的变更可以在同一份实现里一起完成。

平台编排框架——例如 [Kratix](https://www.kratix.io/) 以及生态中的其他项目——旨在解决这些工作流与多环境需求。Kratix 提供了一个 Kubernetes 原生框架，用于交付体现组织标准的托管服务，支持长时间运行的工作流、与企业系统集成，以及向集群、气隙硬件或大型机的托管交付。kro 提供的是组合而非编排，这让这些工具可以彼此互补。

> 💡 **译注**：为什么「组合」和「编排」必须分开？组合回答的是「一个请求要变成哪些对象、按什么顺序创建」，它是声明式的、幂等的、可以放进一个 CRD；编排回答的是「跨集群、跨系统、跨人的流程怎么推进」，它天然涉及状态、审批、超时与重试，边界模糊得多。把两者塞进一个控制器，最后往往会得到一个既不适合自助服务、又难以审计的巨型 operator——这也是 Kratix 与 kro 各自存在的理由。

### 展望一个成长的生态

kro 的多厂商贡献与 Kubernetes SIG 治理，反映出围绕它的社区参与度在上升。许多贡献者强调了可移植、Kubernetes 原生的资源分组与编排模型的价值，以及减少平台团队手工依赖管理的重要性。

对组织来说，下一个阶段是理解 kro 如何嵌入自己更宏大的架构。kro 是组合方面的重要工具。但归根结底，平台价值来自把这种组合与那些能封装配置、策略、流程工作流，并能跨多样环境解耦部署的能力绑在一起。

正在形成中的标准将帮助组织满足平台价值的核心考验：安全的自助服务、一致的合规、简单的集群舰队升级，以及可扩展的贡献模式。有了标准，就会有工具，让平台工程师持续复用能力、更有效地协作，并在各集群与各云之间交付可预期的行为。

---

## 总结

- **先分清组合与编排**：kro 解决的是「一个 API 展开成一组对象」，不解决「一个变更如何在多环境、多系统、带审批地推进」；把这两件事混在一层，平台很快会变成不可审计的巨型 operator。
- **三条时间指标是最好的平台验收标准**：新服务到位时间、全量打补丁时间、新合规能力上线时间——它们比「用了多少 CRD」更能说明平台是否真的在创造价值。
- **kro 的强项在原则一，且它自己不打算覆盖二三**：单集群资源打包、依赖排序、组织默认值内建，这些做到位已经能替掉不少 Helm chart 与手写 operator。
- **补齐短板靠生态组合**：Kyverno/OPA 补策略、Crossplane 补 IaC、Kratix 补跨环境编排与长流程，这个分工比期待某个项目全包更现实。
- **「画猫头鹰」的提醒值得警惕**：演示里能跑通的 ResourceGraphDefinition，离生产级平台还差封装、测试、升级、审计一整套工程投入。
