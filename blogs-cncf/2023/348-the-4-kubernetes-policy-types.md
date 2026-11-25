# Kubernetes 的四种策略类型

> 原文标题：The 4 Kubernetes policy types
> 原文链接：https://www.cncf.io/blog/2023/03/23/the-4-kubernetes-policy-types/
> 发布日期：2023-03-23
> 原文作者：Jim Bugwadia（Nirmata）

---

## 核心要点

- Kubernetes 里能承载「策略」的机制恰好四类：内置 API 对象、内置 admission controller、ValidatingAdmissionPolicy、动态 admission webhook；承载关键业务的生产集群通常四类都会用上。
- 内置 API 对象（NetworkPolicy、RBAC、ResourceQuota）是成本最低的起点：不需要额外组件，由 API server 与控制器 / CNI 直接执行。
- 内置 admission controller 只能靠 API server 的 `--enable-admission-plugins` / `--disable-admission-plugins` 开关进退，托管 Kubernetes 服务往往不允许改这些参数，改了还可能要重启 API server。
- ValidatingAdmissionPolicy 在 **Kubernetes 1.26** 以 alpha 引入，用 CEL 在 API server 进程内做校验，省掉一套高可用 webhook 服务；代价是只支持基础校验，mutation、generate、cleanup、报表与后台扫描全部缺席。
- Kyverno、OPA/Gatekeeper 走动态 webhook，能力最全（mutation、generation、镜像校验、cleanup、policy report，还能在 CI/CD 里用 CLI 跑），但需要自己运维一套高可用工作负载。

## 导读

策略（policy）是 Kubernetes 里最容易被含糊处理的一块：同样是「禁止明文 HTTP」，可以写成 NetworkPolicy、可以塞进一个 admission webhook、也可以写成 1.26 新引入的 CEL 校验，三者的执行位置、可用性特征和运维成本完全不同。这篇文章来自 Kyverno 社区，作者把 Kubernetes 现存的四类策略机制按「离 API server 有多远」拆开讲：谁在进程内跑、谁要外部服务、谁能改对象、谁只能读对象。读完你会知道为什么托管集群上内置 admission controller 常常用不了、为什么 alpha 的 ValidatingAdmissionPolicy 不能替代 Kyverno，以及一个生产集群为什么最终会四类全用。

---

在 Kubernetes 中，策略（policy）是一类特殊的配置资源，用来约束其他配置或运行时行为。比如一条简单的策略声明可以是：「不允许使用 HTTP（未加密）端点」。

Kubernetes 允许配置多种类型的策略。本文介绍 Kubernetes 中可用的四类策略，并给出它们各自该怎么用的建议。

下图把这四类策略按「一条 API 请求进入集群后经过的先后位置」排开：

{{< figure src="/images/posts/cncf/348-the-4-kubernetes-policy-types/01-policy-chain.svg"
    caption="四类策略的介入位置：内置 API 对象在授权层生效，内置 admission controller 与 ValidatingAdmissionPolicy 都在 API server 进程内，动态 webhook 则要经过一次外部调用。" >}}

## API 对象

Kubernetes 有若干 API 对象本身就充当策略，用来控制其他配置与运行时行为，例如 NetworkPolicy、Role、ResourceQuota、基于角色的访问控制（RBAC）配置等。以 NetworkPolicy 为例，它定义了允许进出某个应用的流量。

## Admission Controller

Kubernetes 内置了一批 admission controller，它们直接运行在 API server 中，拦截 API 请求并执行变更（mutation）与校验（validation）。例如 DefaultIngressClass admission controller 可以在创建 Ingress 的 API 请求未指定 class 时，改写该请求并填入默认的 Ingress class。内置 admission controller 可以通过 API server 的 `--enable-admission-plugins` 与 `--disable-admission-plugins` 参数启用或禁用。部分内置 admission controller 还允许通过 API server 能访问的文件做额外配置。

## ValidatingAdmissionPolicy

Kubernetes 1.26 版本引入了一个 alpha 特性：允许用一种名为 Common Expression Language（CEL）的语言编写更灵活的准入控制校验。CEL 校验定义在一个新资源 ValidatingAdmissionPolicy 中。由于这是 alpha 特性，必须同时启用 `validatingadmissionpolicy` admission controller 和 `admissionregistration.k8s.io/v1alpha1` 这个 group/version 才能使用。

> 💡 **译注**：这条路线存在的理由是「跳过一次网络调用」。webhook 形态的策略每次都要同步请求一个独立服务，于是你必须为它准备副本数、PDB、证书轮换、超时与失效策略（`failurePolicy`），服务挂了要么拒绝所有写入要么全部放行。CEL 在 API server 进程内求值、没有副作用、不发起外部调用，所以它天然做不到 mutation，也查不了集群里的其他对象——能力边界正是这种「进程内」定位的结果，而不是实现进度问题。

## 动态准入控制

除内置 admission controller 之外，Kubernetes 还允许把准入决策放到独立进程中执行，这些进程被称为 admission webhook。这样一来，就可以用 CNCF 的策略引擎（如 Kyverno、OPA/Gatekeeper）扩展 API server 的能力，这些引擎用 Custom Resource 来管理策略制品。

## 应该使用哪种 Kubernetes 策略类型？

首先应该学习并正确使用 Kubernetes 内置的 API 对象，例如 NetworkPolicy 与 RBAC 资源。

内置 admission controller 同样值得了解。但不同类型的 admission controller 该在何时、以何种方式使用，往往并不清楚。对于托管 Kubernetes 服务，可能无法修改 API server 配置或它做额外配置所需的文件，这就把内置 admission controller 的适用范围限制在自己能配置 API server 的集群里。即便在这些集群上，重新配置 API server 也是一次可能造成停机的操作，并不是启用和执行策略最灵活的方式。

ValidatingAdmissionPolicy 更灵活，因为它允许用 Common Expression Language（CEL）编写自定义校验。由于这些校验直接运行在 API server 内，ValidatingAdmissionPolicy 免去了为执行策略而维护一套独立的、高可用（HA）工作负载的复杂度。不过该特性目前仍处于 alpha 阶段，只支持对 API 请求内的数据做基础校验，外加对 namespace 标签这类少量参数的查询；不支持调用额外的 API server 或外部服务。此外，mutation 规则、generate 规则、cleanup 策略等其他策略类型目前也不支持，报表与后台扫描同样不支持。

Admission webhook 以及 Kyverno、OPA/Gatekeeper 这类策略引擎，需要维护一套高可用工作负载来拦截 API 请求并执行策略，这对运维是个挑战，需要像对待其他关键工作负载一样谨慎管理。好处是这些引擎支持复杂的校验，可以对 API server 和外部服务做灵活查询，从而做出数据驱动的策略决策。除校验之外，Kyverno 这类策略引擎还提供 mutation、generation、镜像验证与 cleanup 策略。而且，策略除了在准入环节执行，还可以通过命令行接口在 CI/CD 流水线中运行。报表方面，Kyverno 等引擎会产出策略报告（policy report），可以直接作为 Kubernetes API server 资源来消费。

## 结论

由于可扩展性和通用性，Kubernetes 正被广泛用作「构建平台」的平台。策略对 Kubernetes 的正确运行至关重要，它让平台工程团队能够提供必要的护栏（guardrail）。

与其他关键组件一样，Kubernetes 在策略管理上提供了很大的灵活性与选择空间。对于承载关键业务的生产集群，四种 Kubernetes 策略类型很可能都会用上。

如果你希望进一步了解 Kubernetes 的策略与治理，包括对这四种策略类型的深入对比，可以免费领取我们的新电子书：[The Ultimate Guide to Policy-based Governance, Security & Compliance for Kubernetes.](https://info.nirmata.com/guide-kubernetes-policy-governance-management)

---

## 总结

- **先分清执行位置，再选工具。** 内置 API 对象在授权 / 控制器层生效；内置 admission controller 与 ValidatingAdmissionPolicy 都在 API server 进程内；动态 webhook 是进程外的一次网络调用。位置决定了能力上限，也决定了故障模式。
- **托管集群上内置 admission controller 基本不可用。** 你改不了 API server 启动参数，也没有权限往它的配置目录塞文件；即便能改，重配也要承担停机风险。
- **ValidatingAdmissionPolicy 不是「更轻的 Kyverno」。** alpha 阶段它只做「读取请求内容 + 少量标签查询」的校验，mutation、generate、cleanup、报表、后台扫描都没有，不要指望用它替换策略引擎。
- **策略引擎的成本主要在运维。** Kyverno / OPA Gatekeeper 的能力覆盖校验、变更、生成、镜像验证与清理，但你要为它准备副本、PDB、证书与失效策略；把它当作生产关键组件来对待。
- **准入与 CI/CD 是两道不同的闸。** 准入环节面对的是「正在进集群」的对象，策略引擎的 CLI 则可以在流水线里拦住「还没进集群」的清单，两者互补——这也是策略引擎比纯 CEL 校验更早被平台团队采纳的原因之一。
- 一句话：策略的选型不是「哪个功能多选哪个」，而是看你能接受哪种故障模式——进程内失败会让写入受 API server 影响，进程外失败会让集群卡在一次外部调用上。
