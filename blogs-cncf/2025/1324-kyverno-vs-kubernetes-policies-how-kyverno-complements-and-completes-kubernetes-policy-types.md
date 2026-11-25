# Kyverno vs Kubernetes 策略：Kyverno 如何补充并补全 Kubernetes 的策略类型

> 原文标题：Kyverno vs Kubernetes policies: How Kyverno complements and completes Kubernetes policy types
> 原文链接：https://www.cncf.io/blog/2025/10/16/kyverno-vs-kubernetes-policies-how-kyverno-complements-and-completes-kubernetes-policy-types/
> 发布日期：2025-10-16
> 原文作者：Jim Bugwadia（Nirmata）

---

## 核心要点

- Kubernetes 新增的 ValidatingAdmissionPolicy 与 MutatingAdmissionPolicy 把 CEL 逻辑嵌进策略声明、直接在 API server 执行，但只在资源发生**变更**时生效，并不取代 Kyverno。
- Kyverno 现在支持 **5 种**策略类型：ValidatingPolicy、ImageValidatingPolicy、MutatingPolicy、GeneratingPolicy、DeletingPolicy；其中 ValidatingPolicy 与 MutatingPolicy 分别是两种 Kubernetes 原生策略类型的扩展。
- 原生策略的四个盲区——已存在资源、策略自身变更后的重新应用、集群外（CI/IaC）校验、子资源匹配——正是 Kyverno 补位的方向。
- 复杂逻辑（跨资源查询、外部数据、扩展 CEL 库）在 API server 内做不了，必须在准入口之外执行，这是 Kyverno 存在的结构性理由。
- Kyverno 内置基于 Sigstore Cosign 与 Notary 的 OCI 镜像与制品签名校验，可直接支撑 SLSA 供应链安全目标。
- 落地建议：先从 Kubernetes 原生策略起步，用 Kyverno 托管它们以获得扫描、报告与异常管理，复杂场景再升级为 Kyverno 策略——两者混用是官方推荐的常态。

## 导读

这是一篇回应式文章：Kubernetes 自己有了准入策略类型之后，为什么还需要一个外部策略引擎？作者 Jim Bugwadia 是 Kyverno 的创建者（Nirmata），他没有把两者对立起来，而是逐条列出 Kyverno 在「策略即代码」生命周期里补上的十个缺口——从对已存在资源生效、策略变更后重新应用，到集群外校验、测试工具、报告、细粒度异常、复杂逻辑、镜像验签与跨对象类型的策略执行。读完你会清楚哪些事 API server 内做不了、为什么做不了，以及在自己的平台上该怎么分阶段引入。

---

## Kyverno 如何扩展并集成 Kubernetes 策略

随着 Kubernetes 引入 ValidatingAdmissionPolicy 与 MutatingAdmissionPolicy，还需要 Kyverno 吗？本文用十条理由回答这个问题：即便你已经在使用 Kubernetes 的策略类型，Kyverno 依然不可或缺。

## 引言

在 Kyverno 之前，Kubernetes 里的策略管理复杂而笨重。虽然「策略即代码」（Policy as Code）的必要性很清楚，但早期实现需要学习复杂的语言，而且没有覆盖策略即代码的完整生命周期。

Kyverno 由 Nirmata 创建，并于 2020 年 11 月捐赠给 CNCF。它迅速流行起来，原因在于：用 Kubernetes 资源本身来声明策略、语法易用，以及覆盖策略即代码各个方面的功能广度。

最近，Kubernetes 也引入了原生策略类型，可以直接在 Kubernetes API server 中执行。这一变化印证了策略已是 Kubernetes 的必备能力，同时也让关键策略能够直接在 API server 内执行。

API server 是极其关键、必须保持高效的资源。为了安全地在 API server 中执行策略，Kubernetes 作者选择了 [CEL（Common Expressions Language）](https://github.com/google/cel-spec) 把逻辑嵌进策略的 YAML 声明。除了语法熟悉之外，CEL 程序还可以预编译，执行成本可以预先计算。

随着 Kubernetes 的这些变化，Kyverno 也在演进，以坚守它的使命：为 Kubernetes 原生策略即代码提供最好的策略引擎与工具。

Kyverno 现在支持五种新的策略类型，其中 ValidatingPolicy 与 MutatingPolicy 分别是 Kubernetes 的 ValidatingAdmissionPolicy 与 MutatingAdmissionPolicy 的扩展。

> 注意：下文用「Kubernetes 策略」指代 ValidatingAdmissionPolicy 与 MutatingAdmissionPolicy。

以下是 Kyverno 策略类型的汇总：

- **ValidatingPolicy**：检查资源配置是否符合预定义规则，可以**强制**（enforce）或**审计**（audit）合规性。该策略类型是 Kubernetes ValidatingAdmissionPolicy 的扩展。
- **ImageValidatingPolicy**：专门做校验的策略，验证容器镜像的**签名**与**attestation**，确保其完整性与可信度。
- **MutatingPolicy**：在资源创建或更新时**修改**其配置，例如添加标签、注解或 sidecar 容器。该策略是 Kubernetes MutatingAdmissionPolicy 的扩展。
- **GeneratingPolicy**：响应触发事件**创建或克隆**新资源，例如新建 Namespace 时自动生成 NetworkPolicy。
- **DeletingPolicy**：按预定调度自动**删除**符合特定条件的既有资源，常用于垃圾回收或执行保留期策略。

那么，什么时候该用 Kyverno 策略、什么时候用 Kubernetes 策略类型？正确答案是：如果你相信声明式的策略即代码是管理 Kubernetes 配置复杂度的正确方式，那么你**两者都需要**！

下面你会看到，Kyverno 提供了 Kubernetes 策略所缺失的关键能力，同时帮助你把策略管理扩展到规模化。

> 💡 **译注**：CEL 被选中的真正原因是「执行成本可预估」——API server 是所有写操作的必经关口，不能容忍一段策略在准入路径上做网络调用或全量列表查询。预编译 + 成本上限让原生策略只能作用于「本次请求的对象本身」，这从架构上划定了能力边界：凡是需要查别的资源、查外部数据、查镜像签名的判断，都做不进去。理解了这条边界，下面十条理由其实都是它的推论。

{{< figure src="/images/posts/cncf/1324-kyverno-vs-kubernetes-policies-how-kyverno-complements-and-completes-kubernetes-policy-types/01-policy-scope.svg"
    caption="左列是原生策略的固有约束，右列是 Kyverno 在同一份声明之上补出的能力；两者的交点只有「准入判定」本身。" >}}

### 1. 对已存在的资源应用策略

新建策略时，它需要被应用到已经存在的资源上。Kubernetes 策略只在资源发生变更时生效，因此已存在资源上的违规不会被报告出来。

Kyverno 会对所有资源应用策略，包括 Kubernetes 策略类型本身。

### 2. 策略变更后重新应用

策略和代码一样会随时间变化：可能为了适配更新或新增的特性，也可能为了修复策略里的缺陷。策略一旦变化，就必须重新应用到所有资源上。Kubernetes 策略内嵌在 API server 中，不会在策略变更时重新应用。

### 3. 在集群外应用策略（左移）

在部署流水线里尽可能早地给开发者反馈，收益很实在——省时间也省钱。Kyverno CLI 可以在 CI/CD 和 IaC 流水线里应用 Kyverno 与 Kubernetes 策略类型。

### 4. 把策略当作代码来测试

和所有软件一样，策略在部署前必须充分测试。Kyverno 提供了测试 Kyverno 与 Kubernetes 策略类型的工具：单元测试用 Kyverno CLI，端到端行为测试用 Kyverno Chainsaw。

### 5. 报告策略结果

Kyverno 提供集成式报告：报告本身就是带命名空间的 Kubernetes 资源，因此可以通过 Kubernetes API 以及其他工具交付给应用负责人。Kyverno 对 Kyverno 策略与 Kubernetes 策略类型都会生成报告。

下图把策略在准入链路上的执行位置画出来，原生策略只占中间两段：

{{< figure src="/images/posts/cncf/1324-kyverno-vs-kubernetes-policies-how-kyverno-complements-and-completes-kubernetes-policy-types/02-policy-lifecycle.svg"
    caption="一次准入请求自上而下穿过 mutating、validating 两道关口，Kyverno 还能在入口前（CLI 预检）和落盘后（后台扫描、报告）介入。" >}}

### 6. 管理细粒度的策略异常

Kyverno 允许配置策略异常（exception），把某些资源从策略中排除。Kyverno 的异常本身也是 Kubernetes 资源，因此可以用标准工具通过 Kubernetes API 查看和管理。

Kyverno 异常可以指定镜像，于是你能排除 Pod 里的某些容器，同时让策略继续作用于其他容器。异常也可以声明允许的特定取值，还可以带 TTL（time to live）做成有时效的例外。

这些能力让「先强制策略、再用异常排除某些资源」成为可行做法，甚至连资源声明里的某个片段都能被排除。

### 7. 复杂的策略逻辑

Kubernetes 策略是为简单检查设计的，只能作用于准入请求的 payload。这往往不够用，因为策略可能需要查询其他资源甚至引用外部数据。这类检查在 Kubernetes 策略里做不到。此外，Kubernetes MutatingAdmissionPolicy 无法匹配子资源后再应用到资源上。

Kyverno 支持复杂策略所需的能力，包括 API 查询与外部数据管理。Kyverno 还提供扩展的 CEL 库，内置复杂策略所需的有用函数。

### 8. 镜像校验

Kyverno 内置对 [OCI（Open Container Initiative）](https://opencontainers.org/) 镜像与制品签名的校验，支持 [Sigstore 的 Cosign](https://github.com/sigstore/cosign) 与 [CNCF 的 Notary](https://notaryproject.dev/) 项目。这让你能落地软件供应链安全用例，并达到较高等级的 [SLSA（Supply-chain Levels for Software Artifacts）](https://slsa.dev/)。

### 9. 基于策略的自动化

除了校验与修改资源，策略还是自动化复杂平台工程任务的核心工具。例如，策略可以在灵活的触发器上自动生成安全默认配置或 NetworkPolicy 这类资源——触发器可以是创建 Namespace，也可以是添加某个标签。这样形成紧闭环控制，可以用声明式、可扩展的策略即代码替代自研控制器。

### 10. Kyverno 无处不在

Kubernetes 策略类型只能作用于 Kubernetes 资源，而 Kyverno 策略可以作用于任何 JSON 或 YAML payload，包括 Terraform 或 OpenTofu 清单、CDK 等其他 IaC 清单，以及 Dockerfile 这类构建产物。

Kyverno 带来统一的策略即代码方法，这对同时管理 Kubernetes 集群与 CI/CD、IaC 流水线的平台工程团队至关重要。

## 结论

Kyverno 与 Kubernetes 策略完全兼容，其设计目标是无缝地支持并扩展 Kubernetes 策略类型。它把 Kubernetes 策略应用到已存在的资源上，也能为 Kubernetes 策略提供报告与异常管理。

与 Kubernetes 策略一样，Kyverno 策略同样使用 CEL，并在 Kubernetes 策略声明之上扩展了额外字段与扩展 CEL 库，以满足复杂策略与高级策略即代码用例的需要。

这让你可以在 Kyverno 管理之下混用 Kubernetes 策略与 Kyverno 策略：可以先从 Kubernetes 策略起步，再为高级用例升级到 Kyverno 策略。

如果你已经有 Kubernetes 策略，可以用 Kyverno 把它们应用到已存在资源、产出报告、在集群外执行，并做单元测试与行为测试。

如果你是刚开始，可以直接使用 Kyverno 的策略类型。凡是能做的场合，Kyverno 会自动生成并管理 Kubernetes 策略以获得最优性能；对于 API server 内处理不了的复杂策略，Kyverno 会在准入阶段执行它们，并按周期做后台扫描。

无论从哪里起步，Kyverno 都能给你一套强大而完整的策略即代码方案，覆盖 Kubernetes 以及你所有基于策略的授权需求。

## 总结

- **两者不是替代关系**：Kubernetes 原生策略解决「准入关口上的低成本强制」，Kyverno 解决「策略的完整生命周期与集群外场景」，官方立场是混用。
- **边界由 CEL 的执行成本决定**：预编译、成本可预估是原生策略能被放进 API server 的前提，代价是无法跨资源查询、无法引用外部数据、无法验签。
- **最容易踩的坑是「策略只对未来的变更生效」**：新建策略后既有工作负载静默违规，必须靠 Kyverno 的全量扫描或一次强制重放才能暴露。
- **治理能力比判定能力更稀缺**：报告、异常、TTL 异常、子资源匹配这些机制，决定了策略在真实组织里能否长期维护下去。
- **渐进路径清晰**：原生策略起步 → Kyverno 托管（获得扫描/报告/异常）→ 复杂场景用 Kyverno 策略并在准入或后台扫描中执行。
- 一句话概括：Kubernetes 给了策略一个「快而窄」的执行位，Kyverno 补的是它周围那一圈不得不做的事。
