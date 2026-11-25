# 从数据驻留到数字主权：云原生平台的架构模式

> 原文标题：From data residency to digital sovereignty: Architectural patterns for  cloud native platforms
> 原文链接：https://www.cncf.io/blog/2026/06/16/from-data-residency-to-digital-sovereignty-architectural-patterns-for-cloud-native-platforms/
> 发布日期：2026-06-16
> 原文作者：Hrittik Roy（CNCF Ambassador）

---

## 核心要点

- 主权已经从政策话题变成平台工程问题：[EU Data Act](https://digital-strategy.ec.europa.eu/en/policies/data-act) 自 2025-01-11 全面适用，NIS-2 与 DORA 已在受监管行业支配日常决策，英国 Data Use and Access Act 2025 的可携性条款在 2026 年内逐步生效。
- 「选了法兰克福机房」不构成主权。真正的四条判据是**司法辖区内的收敛、运维自主、密钥与访问控制、可携带性**——包括控制面、etcd 内容、管理员凭证都在辖区之内。
- 单集群加 namespace 隔离在主权场景下不够：一个控制面服务全部租户、CRD 与 admission webhook 全局共享，一次配错就跨辖区泄露；兜底做法是每辖区一套物理集群，运维成本高昂且变更缓慢。
- **租户集群（tenant cluster）**把「辖区」变成一等对象：每个边界一套独立 API server、controller manager、scheduler 与后端存储，控制面本身以 Pod 形式运行在共享的底层集群之上。
- 爆炸半径被结构性收窄：辖外 CLOUD Act 式请求不再自动等于拿到 etcd 内容，一个辖区里被投毒的 webhook 到不了另一个辖区，甚至可以一个辖区跑 1.34、另一个停在 1.33 等 CVE 评审走完——**版本偏移从问题变成特性**。
- 但该模式**不改变运营方的法律辖区**：如果底层集群由美国总部公司运营，CLOUD Act 暴露依然存在；它缩减和切分暴露面，不能消除它。

## 导读

这篇文章回答的是一个很实际的问题：当合规、审计和采购团队开始追问「控制面在哪、密钥谁管、管理员谁能当」时，一个基于 Kubernetes 的平台该怎么设计。作者先把「主权」拆成四条可验证的性质，再指出单集群的失效点，然后给出以租户集群为核心的模式——一个辖区一套控制面，用 Git 声明、用 GitOps 部署，最后诚实地划出这个模式解决不了什么。对正在做多辖区 SaaS 或 AI 云平台的团队，这篇可以直接当架构讨论的起点材料。

---

## 「主权」对平台到底要求什么

当你把监管者、审计师和采购团队反复问的问题拆开看，四种性质会反复出现：

- **司法辖区内的收敛（Jurisdictional containment）。**每一个能读取租户数据的组件——包括控制面——都运行在组织能指名并为之辩护的法律辖区之内。
- **运维自主（Operational autonomy）。**运行负载的团队能够重建、迁移和审计它，而不依赖单一厂商的托管服务。
- **密码学与访问控制。**密钥、etcd 内容和管理员凭证，辖区之外的实体无法访问。
- **可携带性（Portability）。**如果底层硬件、供应商或国家必须更换，负载可以迁移而不需要重写。

对主权云的构建者来说，这些不只是合规勾选项。控制面位置、元数据存储、管理访问、加密与密钥管理归属，都必须被显式定义，同时还要有尊重辖区边界的备份策略和支持访问模型。这些都不是「我们选了法兰克福」能满足的，而是要靠一直深入到控制面的基础设施选型来满足。

## 为什么单个 Kubernetes 集群不够

构建主权平台时，这些要求很快变得无法回避，而 Kubernetes 正是把它们聚拢在一起的基础核心，为主权平台提供了合适的基底。CNCF 背书、声明式 API 与开放生态（[Kyverno](https://kyverno.io/) 做策略、[Argo CD](https://argo-cd.readthedocs.io/) 与 [Flux](https://fluxcd.io/) 做 GitOps、[KubeVirt](https://kubevirt.io/) 提供虚拟机、[Cilium](https://cilium.io/) 做网络、[SPIFFE/SPIRE](https://spiffe.io/) 做工作负载身份）正是本地受监管企业正在收敛的那套积木。发布在 architecture.cncf.io 上的 [Swisscom 主权 Kubernetes 参考架构](https://architecture.cncf.io/) 清楚地标示了行业正在往哪个方向走。

一旦你开始把真实的主权要求映射到单个集群上，缺口立刻就出现：

- 一个控制面服务所有租户。一次影响某个租户数据面的辖区事件，可能波及所有共享同一个 API server、etcd 和 controller 的人。
- namespace 不是隔离边界。即使 RBAC 很强，CRD 是共享的、admission webhook 是共享的，一个配错的 controller 就能跨集群泄露。
- 集群泛滥是常见的兜底方案。每个辖区、每个环境、每个团队一整套 Kubernetes 集群。运维沉重、昂贵、变更缓慢。

实践中，运营方常常运行共享平台，同时支撑多个受监管环境，每个环境都有自己的运维、合规与驻留要求。

例如，一个供应商可能分别运营 EU 和 UK 租户环境，各自拥有区域基础设施、存储与审计边界：

*图：Sovereign Design，但并不 Sovereign（出自 [Sovereign: What It Means](https://www.hrittikhere.com/posts/sovereign-cloud-what-it-means)）*

上面这种做法的问题在于：仅靠工作负载放置并不能建立主权。即使租户负载跑在不同区域，一个共享的 Kubernetes 控制面依然集中了管理权威、策略执行、API、控制器和关键运维决策。这个控制面位于何处、由谁治理，最终定义了平台真正的主权边界。

## 租户集群作为主权原语

这里值得学的模式是**租户集群（tenant cluster）**：为单一隔离边界切出的一套 Kubernetes 控制面，运行在一个共享的底层集群之上。每个租户集群有自己的 API server、自己的 controller manager、自己的 scheduler 和自己的数据存储。从工作负载的视角看，它在跟一个真实的、符合规范的 Kubernetes 集群通信。从平台的视角看，这个租户集群的控制面是运行在共享控制面集群（Control Plane Cluster）上的一组 Pod。

实现这个模式的一种流行方式是 [vCluster](https://www.vcluster.com/)——一个把租户集群作为 Pod 供给到既有 Kubernetes 集群里的开源项目。后续我们会用它作为贯穿例子，因为它很容易在本地试用；但这里的架构思路适用于任何「为每个隔离边界提供独立控制面」的方案。

下图是单集群隔离与租户集群隔离的对照，差别不在网络 ACL，而在于**每个边界是否拥有自己的控制面**：

{{< figure src="/images/posts/cncf/1510-from-data-residency-to-digital-sovereignty-architectural-patterns-for-cloud-native-platforms/01-tenant-cluster-vs-namespace.svg"
    caption="单集群方案把隔离寄托在 namespace 和 RBAC 上，CRD、admission webhook 与控制面仍是共享的；租户集群把隔离下沉到控制面本身，代价是每个租户多了一套需要监控、升级和备份的真实控制面。" >}}

租户集群有几个性质与主权直接相关。

**独立的控制面。**每个租户集群有自己的 API server 和自己的后端存储（内嵌 etcd、外部 etcd，或 SQL 数据库）。一个租户的 CRD、admission webhook 和审计日志不会渗透到另一个租户。独立的控制面也意味着独立的 Kubernetes 版本、独立的升级周期，以及按租户差异化的平台栈——租户越多，这一点越重要。集群级别的辖区边界因此变得有意义。

**可插拔的后端存储。**租户集群的状态可以存放在你自有硬件上的加密卷里，由你选择的运营方管理。于是「状态驻留」——不只是工作负载驻留——也成了可以设计的东西。

**租户隔离，而不是多租户 namespace。**租户集群内的工作负载无法反向访问底层集群的 API。若要在容器层获得更强的运行时隔离，常见做法是给租户集群配一个基于 user namespace 的运行时，比如 [vNode](https://www.vnode.com/)，或者在需要 VM 边界时用 [gVisor](https://gvisor.dev/) 或 [Kata Containers](https://katacontainers.io/)。这对 AI 云运营方尤其重要，因为它们的威胁模型通常同时包含容器逃逸顾虑，以及防止租户在共享硬件上互相观察彼此工作负载的需求。

**工作负载可携带性。**租户集群暴露的是符合规范的 Kubernetes API。其中的工作负载可移植到任何符合规范的 Kubernetes 上，托管或自管皆可。从超级云厂商托底的底层集群迁到主权供应商，或迁到裸金属，都不需要重写工作负载。

浮现出来的模式很直白。平台团队运行少量底层 Kubernetes 集群，租户、辖区或受监管工作负载各自拿到自己的租户集群。主权边界变成了你可以声明、审计、迁移的一等对象。用 vCluster 表达大致如下：

从架构上说，这通常意味着每个主权辖区或数据中心一套底层控制面集群，在该边界内为客户供给相互隔离的租户集群。

例如，一套 EU 控制面集群可以专属服务 EU 驻留租户，而另一套独立的 UK 控制面集群独立服务 UK 客户。这个模型让每个租户都能拥有自己的 Kubernetes 控制面，而不需要为每个客户配一整套物理集群。

## 一个实践模式：辖区即集群

设想一家服务 EU 和 UK 客户的 SaaS 公司。在 EU Data Act 之下，EU 驻留租户的客户数据、审计日志和元数据必须留在 EU 辖区并可携带。UK 客户则适用 Data Use and Access Act 2025——一个平行但不完全相同的制度。同一个产品，两条主权边界。

一种清晰的表达方式是**每辖区一个租户集群**，作为 Kubernetes 资源声明并由 GitOps 管理。无论你用哪个工具，形状都一样：一个自定义资源描述租户集群的位置、后端存储和策略姿态，一个控制器负责调谐它。

必须落在这个资源里的约束是：

- 节点选择器或拓扑约束，把租户集群中每个 Pod 都钉到带正确辖区标签的节点上，并且作为租户控制面级别的硬约束强制执行，而不是寄希望于大家守规矩。
- 租户集群自身状态的存储（它的 etcd 或等价 SQL），位于所选辖区之内。控制面的数据、API 对象、Secret，都不得经过非属地的托管服务。
- 审计日志落到辖区本地的 sink，使租户集群的审计流永远不会穿越监管者在意的边界。
- 加载进租户集群的策略包（Kyverno 或 [OPA Gatekeeper](https://open-policy-agent.github.io/gatekeeper/)），从内部强制属地、镜像来源与 SBOM 要求。

一个 UK 租户集群在结构上完全相同，只是标签不同、后端存储不同、审计目标不同。新增一个辖区是一次 pull request，而不是一次建集群。

整个定义都活在 Git 里。「租户 X 的数据为什么在辖区 Y」的审计线索是提交历史，而不是控制台截图。

## 缩小主权事件的爆炸半径

关于主权的讨论通常聚焦于驻留。更难的性质是出错时会发生什么：一张传票、一个配错的控制器、一份泄露的凭证。

租户集群以具体的方式收窄了爆炸半径。

针对底层集群运营方的 CLOUD Act 式请求，如果租户集群的 etcd 内容存在辖区本地运营方那里，就不会自动一并交出。法律目标与技术目标在设计上被解耦了。

EU 租户集群里一个被攻陷的 admission webhook 无法伸进 UK 租户集群，因为它们不共享控制面。这个 webhook 完全活在某个租户集群自己的 API server 之内。

平台范围的 CRD 升级按租户集群分批推进。你可以让一个辖区跑 Kubernetes 1.34，另一个停在 1.33，等监管者把某个 CVE 的评审走完。版本偏移从问题变成了特性。

> 💡 **译注**：为什么租户集群能做到这些而 namespace 做不到？关键在于**权威的边界**。Kubernetes 里所有隔离机制（RBAC、NetworkPolicy、ResourceQuota）都在同一个 API server 和同一份 etcd 之上执行，因此它们是「策略层」的隔离——策略配错、webhook 被劫持、controller 有提权漏洞，隔离就失效。而租户集群的隔离在「谁有权解释 API 对象」这一层：不同的 API server、不同的 etcd、不同的证书体系，跨边界需要一次真实的网络调用和一次真实的身份认证。主权合规要的正是这种可以在合同和审计报告里指认的边界，而不是一套可能被绕过或被误配的策略。

这些性质并不神奇。它们来自为每条主权边界配一套自己的控制面，而且这些性质极难事后补到单个共享集群上。

## 裸金属、AI 云，以及这件事的走向

同一个模式可以继续向下组合。如果要求是硬件主权而不只是运营方主权，底层集群本身可以跑在由 [Metal3](https://metal3.io/) 和 Ironic（或更上层工具如 [Tinkerbell](https://tinkerbell.org/)，或 [vMetal](https://www.vmetal.ai/) 这样的层）供给的裸金属之上。租户集群于是在构造上继承了那个硬件边界。技术栈中没有任何一部分运行在所选辖区之外的基础设施上。[Sovereign AI Cloud on Bare Metal GPUs 指南](https://www.vcluster.com/guides/sovereign-ai-cloud-bare-metal-gpu-guide) 完整走了一遍面向 GPU 密集构建的端到端流程。

下图把这条栈从上到下摊开，可以看出每一层如何向内继承上一层的辖区边界：

{{< figure src="/images/posts/cncf/1510-from-data-residency-to-digital-sovereignty-architectural-patterns-for-cloud-native-platforms/02-jurisdiction-stack.svg"
    caption="主权平台的纵向分层：业务侧只看到租户集群，而辖区约束要一直贯穿到存储、审计 sink、密钥管理与硬件供给，中间任何一层跨出去都会让上层的声明失效。" >}}

这一点对 AI 云浪潮尤其重要。GPU 密集负载一直是依赖超级云厂商最响亮理由，同时也是在 [EU AI Act](https://artificialintelligenceact.eu/) 第 12 条日志与治理要求下暴露最多的负载。一套「主权裸金属上的 GPU 底层集群 + 按客户或按辖区的租户集群（通过 [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/) 获得 GPU 访问）」的模式，让 AI 平台团队能同时回答两个问题：「训练跑在哪？」和「谁能传票调走权重？」

这不是假设。[Polarise](https://polarise.eu/newsroom/polarise-vcluster-labs-strategic-partnership-sovereign-ai-march-2026)——一家德国主权 AI 云供应商——就是在生产环境跑这套形状的例子：底层共享 GPU 容量，上层每客户一个租户集群，全部处于 EU 辖区。运营方会变，模式不变。

## 这个模式解决不了什么

有必要对边界保持诚实。

租户集群模式**不改变**运行底层集群的运营方所属的法律辖区。如果一家总部在美国的公司运营底层的 Kubernetes，该运营方在 CLOUD Act 下的暴露依然存在。这个模式缩减并切分暴露面，它不消除暴露。对于那些「运营方所在辖区本身就是威胁模型」的工作负载，你仍然需要主权运营方加主权硬件，然后在上面叠租户集群模式。

这个模式也**不替代** CNCF 主权技术栈的其余部分。你仍然需要策略引擎（如 Kyverno 或 OPA Gatekeeper）、SBOM 流水线（Cyber Resilience Act 不会等你）、审计日志流水线、像 SPIFFE/SPIRE 这样的工作负载身份层，以及一个 GitOps 控制器。租户集群是一个原语，不是一个平台。[DORA](https://www.vcluster.com/blog/dora-compliance-sovereign-ai-clouds-vcluster-readiness) 和 [SecNumCloud 3.2](https://www.vcluster.com/blog/secnumcloud-3-2-compliance-ai-sovereign-clouds-vcluster-readiness) 这类框架把这点说得很明确：租户集群边界只是运维韧性与主权控制的一个输入，不是全部答案。

参考：[vCluster DORA 信息图](https://www.vcluster.com/blog/dora-compliance-sovereign-ai-clouds-vcluster-readiness)

而且每租户一套集群是有运维成本的。每一个都是需要监控、升级和备份的真实控制面。只有当你在划的那条边界背后有真实的法律或风险权重时，收益才值得这份成本。给免费套餐做每客户一个租户集群属于过度设计；每辖区一个租户集群、每个辖区里放少量受监管客户，才是这个模式正对着的形状。

## 2026 年主权平台的样子

把线索收拢起来，能通过 2026 年审计的平台大致长这样：

少量底层 Kubernetes 集群，在威胁模型要求的地方跑在主权基础设施上。按辖区、按受监管工作负载或按受监管客户划分的租户集群，各自拥有自己的控制面，在 Git 里声明，通过 Argo CD 或 Flux 部署。策略由底层集群上的 Kyverno 或 Gatekeeper 执行，并在每个租户集群内部按租户再执行一层。审计日志流到辖区本地的 sink，绝不穿越监管者在意的边界。工作负载按原生 Kubernetes API 编写，随着采购、地缘政治和硬件可获得性的变化，可以在底层集群之间迁移。

在这个模型里，主权不是一条采购条款。它是集群里的一个对象，有名字、有模板、有提交历史。这正是监管者开始期待的形态，也是平台团队真正能运维的形态。

---

## 总结

**1. 把「主权」翻译成四条可验收的性质，而不是一句承诺。**辖区收敛、运维自主、密钥与访问控制、可携带性——每一条都能落到具体的组件位置和权限矩阵上。做不到这一步，架构讨论会一直停在「我们选了哪个 region」。

**2. 判断隔离是否够强，看边界背后有没有独立权威。**RBAC、NetworkPolicy、ResourceQuota 都在同一个 API server 上执行，属于策略层隔离；租户集群把 API server、etcd、证书体系一起切开，属于权威层隔离。合规要的是后者，因为前者一旦策略配错就整体失效。

**3. 租户集群的真正卖点不是多租户密度，而是「可声明、可审计、可迁移」。**辖区变成一个 CR，审计线索变成 Git 提交历史，新增辖区变成一次 PR。这些在单集群上做不到，事后补也极难。

**4. 版本偏移从运维负担变成合规工具。**能按辖区独立停在 1.33 等 CVE 评审走完，是这套架构一个容易被忽视的收益——单一共享集群不可能给某个辖区单独按暂停。

**5. 成本必须对着边界背后的法律权重量。**每个租户集群都是一套要监控、升级、备份的真实控制面。免费套餐不需要它；每辖区数个受监管客户才需要它。

**6. 它是原语，不是完整方案。**策略引擎、SBOM、审计流水线、工作负载身份、GitOps 控制器一个都不能省；而且如果运营方本身在境外，硬件主权也只是把问题往外推一层，不会自动消失。

一句话概括：**数据驻留回答「数据存在哪」，数字主权要回答「谁有权读它、谁能命令它、谁能在需要时把它搬走」——后三个问题的答案，最终都落在控制面的归属上。**
