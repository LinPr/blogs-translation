# 策略即代码：用 Kyverno 做灵活的 Kubernetes 治理

> 原文标题：Policy-as-Code: Flexible Kubernetes governance with Kyverno
> 原文链接：https://www.cncf.io/blog/2026/03/19/policy-as-code-flexible-kubernetes-governance-with-kyverno/
> 发布日期：2026-03-19
> 原文作者：Dahu Kuang、Lei Hou、Shuting Zhao（Kyverno 项目维护者）

---

## 核心要点

- Kyverno 用标准 `CRD` + `YAML` 定义策略，不需要学 Rego 这类专用策略语言，并扩展了 `CEL` 函数库以支撑复杂表达式。
- 原生覆盖 **Validate / Mutate / Generate / Cleanup** 四类能力，比只做校验的策略引擎覆盖面更宽，这是它和 `ValidatingAdmissionPolicy` 的主要区别。
- 两个生产场景最能体现差异：一个是给自定义 CRD 加删除保护（预置策略库天然不认识你的 CRD），一个是创建 Namespace 时自动生成 `NetworkPolicy`。
- 仓库里的策略用 `policies.kyverno.io/v1alpha1`（`ValidatingPolicy` / `MutatingPolicy` / `GeneratingPolicy`），即基于 CEL 的新一代策略类型。
- 报告机制对齐 Kubernetes Policy Working Group 规范，把「策略是否被遵守」变成可审计、可反馈给开发者的数据。
- 与 AI Agent 的关系是双向的：Agent 经 MCP/Skills 帮 Kyverno 生成与巡检策略，Kyverno 反过来用准入控制给 Agent 的 Pod 与 AI 网关设边界。

## 导读

这篇文章回答一个很具体的问题：当集群规模、CRD 数量和合规要求一起上涨时，「策略即代码」为什么不能只靠一个只会校验的准入引擎。Kyverno 维护者给出的答案是覆盖面与表达力——用 YAML 而非专用 DSL 降低门槛、用 Mutate/Generate 把手工运维动作变成自动化、用对齐社区规范的报告机制把治理从「拦住」变成「可观测」。文中用两个可跑通的策略片段展示了预置策略库做不到的事，最后把话题延伸到 AI：Agent 如何辅助写策略，以及 Kyverno 如何反过来约束 Agent 自己。如果你正在选型或已经上了 OPA/Gatekeeper 但卡在「预置库里没有我的 CRD」这类问题上，这篇的对比点值得逐条对照。

---

## 概述

Kubernetes 从根本上改变了企业部署和管理业务负载的方式。随着组织在 Kubernetes 上大规模构建生产应用，集群规模与复杂度持续增长——这给确保集群安全、合规与运维一致性带来了前所未有的挑战。

Kubernetes 原生就能让开发者按需以声明式方式部署负载、动态扩缩应用、快速迭代。与依赖人工审批关卡的传统 IT 治理模式不同，Kubernetes 的 DevSecOps 流程必须自动化，并直接嵌入应用开发与交付工作流，才能更好地兑现云原生的价值。Kubernetes 同时提供了基于策略的准入控制机制，例如 Admission Controller 和 `ValidatingAdmissionPolicy`。

策略治理框架基于业界标准的策略引擎提供内置安全控制。这让企业的安全与运维团队能够以代码化、自动化的方式落实通用的治理要求。此外，这类框架通常附带预置的策略规则库，用来降低策略语言的学习曲线、简化开发与运维工作流。

随着「策略即代码」在生产中被更广泛采用，人们需要更灵活的方案来覆盖更复杂的场景，并在策略强制与开发者生产力之间取得更好的平衡——**Kyverno 正是以 Kubernetes 原生的方式来应对这些挑战。**

---

## 为什么选 Kyverno？

Kyverno 是一个 Kubernetes 原生的策略引擎。它用标准 `CRD` 定义和管理策略，提供更简单、更友好的使用体验。主要优势包括：

- **简单的策略语言：** 策略用标准 `YAML` 编写，与 Kubernetes manifest 保持一致。无需学习 Rego 这类专用策略语言，降低了入门门槛。Kyverno 还扩展了 [CEL 函数库](https://kyverno.io/docs/policy-types/cel-libraries/)，为复杂策略表达式提供额外能力。
- **功能集完整：** Kyverno 原生支持 **Validate**、**Mutate**、**Generate** 和 **Cleanup**，覆盖更广泛的自动化与「策略即代码」场景。它还提供健壮的缓存机制、外部数据调用等能力，以满足企业在特定「策略即代码」用例中的扩展需求。
- **策略库完善：** Kyverno 支持 Kubernetes 原生策略以及多种[策略类型](https://kyverno.io/docs/policy-types/)，Kyverno 社区提供了[策略库](https://github.com/kyverno/policies)，覆盖大量常见的 Kubernetes 应用场景。
- **标准化的治理报告与可观测性：** 在设置护栏的同时，企业往往更看重策略治理的「可见性」，以此作为持续改善集群安全态势的依据。Kyverno 提供与 Kubernetes Policy Working Group 规范对齐的 Reporting 机制，帮助审计集群中部署的工作负载是否符合标准，并及时向开发者反馈。Kyverno 也能与标准云原生可观测性工具集成，并可无缝接入云平台的可观测性方案。

为了说明这些能力，我们来看看 Kyverno 如何解决生产治理中的常见难题。

> 💡 **译注**：为什么「用 YAML 写策略」这件事在治理场景里比看起来重要？策略代码的读者通常不是写代码的人，而是平台团队和审计方——他们需要 review 别人放进生产准入链路里的每一条规则。Rego 这类声明式查询语言表达力强，但可读性代价高，一条「禁止删除关键数据库」的规则要写成多个 rule + 嵌套条件；而 YAML + CEL 的形式让规则结构（匹配什么、命中后做什么）与判定逻辑（CEL 表达式）分离，评审时更容易看出「这条规则会不会误伤」。这不只是入门门槛问题，而是治理链路里「谁能审计」的问题。

---

## 真实用例

Kyverno 对 Kubernetes 提供原生支持，已被多个云原生策略治理框架集成。现在可以通过标准安装方式和平台市场，正式部署到 Kubernetes 集群上。

以下示例展示了 Kyverno 如何应对常见的生产挑战。

### 用例 1：为自定义资源（CRD）加删除保护

出于业务需要，企业往往会在生产集群里部署大量 CRD 资源。防止关键生产 CR 实例被误删，是安全与运维团队的核心诉求。

在云原生策略治理框架中，预置的策略库通常无法感知用户自定义的资源定义（CRD）。这一限制要求通过 external-provider 之类机制做扩展，还要求用户自己编写并部署特定策略才能完成整个流程。

用 Kyverno，这可以靠清晰的 YAML 表达式完成——对已经熟悉 Kubernetes manifest 的集群运维人员很友好。策略还支持细粒度的资源匹配与豁免机制：

```
apiVersion: policies.kyverno.io/v1alpha1
kind: ValidatingPolicy
metadata:
  name: protect-critical-database-deletion
spec:
  autogen:
    podControllers:
      controllers: []
  matchConstraints:
    resourceRules:
      - apiGroups: ['db.example.com']
        apiVersions: ['*']
        resources: ['databases']
        operations: ['DELETE']
  matchConditions:
    - name: critical-database-instances
      expression: "oldObject.metadata.name in ['critical-db', 'prod-main-db']"
  validationActions: ['Deny']
  validations:
    - expression: "oldObject.metadata.?annotations['kyverno.io/allow-delete'].orValue('') == 'true'"
      messageExpression: '''Deletion of critical database instance '' + oldObject.metadata.name + '' is not allowed unless annotated with kyverno.io/allow-delete: "true"'''
```

### 用例 2：自动改写 `runAsNonRoot` 并生成网络策略

生产运维中，自动应用相关资源变更、添加 label/annotation、针对特定动作动态加固安全，都是常见诉求。借助策略引擎与 Kubernetes 的 mutating admission 能力，企业可以把这些流程从手工操作转为自动化。

Kyverno 提供了更友好的变更体验。开发者可以用简单的 YAML patch 操作，以直白的方式完成资源变更。它还支持：

- **覆盖存量资源：** 对集群中已存在的资源执行扫描、报告、变更与生成。
- **自动生成关联资源：** 依据策略自动创建 `NetworkPolicy`、`ConfigMap` 等关联资源，实现配置自动化。

下面是一个「默认安全基线」自动化的典型例子。使用下面的 `MutatingPolicy`，Pod 创建时会自动向 Pod 的 `securityContext` 添加 `runAsNonRoot`：

```
apiVersion: policies.kyverno.io/v1alpha1
kind: MutatingPolicy
metadata:
  name: add-pod-run-as-non-root
spec:
  matchConstraints:
    resourceRules:
      - apiGroups: ['']
        apiVersions: ['v1']
        operations: ['CREATE', 'UPDATE']
        resources: ['pods']
  mutations:
    - patchType: ApplyConfiguration
      applyConfiguration:
        expression: >-
          Object{
            spec: Object.spec{
              securityContext: Object.spec.securityContext{
                runAsNonRoot: has(object.spec.securityContext) && has(object.spec.securityContext.runAsNonRoot)
                             ? object.spec.securityContext.runAsNonRoot
                             : true          
              }
            }
          }
```

下面的 `GeneratingPolicy` 则能在 Namespace 被创建或更新时，自动创建命名空间级资源：

```
apiVersion: policies.kyverno.io/v1alpha1
kind: GeneratingPolicy
metadata:
  name: add-networkpolicy
  annotations:
    policies.kyverno.io/title: Add Network Policy
    policies.kyverno.io/subject: NetworkPolicy
    policies.kyverno.io/minversion: 1.15.0
spec:
  evaluation:
    synchronize:
      enabled: true
  matchConstraints:
    resourceRules:
      - apiGroups: ['']
        apiVersions: ['v1']
        operations: ['CREATE', 'UPDATE']
        resources: ['namespaces']
  variables:
    - name: targetNs
      expression: 'object.metadata.name'
    - name: downstream
      expression: >-
        [
          {
            "kind": dyn("NetworkPolicy"),
            "apiVersion": dyn("networking.k8s.io/v1"),
            "metadata": dyn({
              "name": "default-deny",
            }),
            "spec": dyn({
              "podSelector": dyn({}),
              "policyTypes": dyn(["Ingress", "Egress"])
            })
          }
        ]
  generate:
    - expression: generator.Apply(variables.targetNs, variables.downstream)
```

Kyverno 社区的 [policies](https://github.com/kyverno/policies) 项目提供了一批代表性策略，覆盖各类 Kubernetes 应用场景与最佳实践。感兴趣的读者可以去看看，发掘更多 Kyverno 的可能用法。

下图示意一次变更请求在 Kyverno 侧的完整准入路径——无论是校验、改写还是生成，都走同一条通道：

{{< figure src="/images/posts/cncf/1437-policy-as-code-flexible-kubernetes-governance-with-kyverno/01-admission-path.svg"
    caption="Kyverno 的准入路径：apiserver 收到变更后回调 Kyverno webhook，匹配到的策略在对象落盘前求值，返回拒绝、改写或生成结果。" >}}

> 💡 **译注**：为什么 `Generate` 这类策略必须配 `evaluation.synchronize.enabled: true`？生成出来的 `NetworkPolicy` 是一个独立的真实对象，它可能被人手工删掉或改掉——如果没有持续同步，策略就只在创建那一刻生效一次，之后集群会悄悄偏离基线。打开 synchronize 后，Kyverno 会持续把生成物对回策略声明的样子，代价是它需要持有对这些资源的所有权，手工改动会被覆盖。这正是「声明式治理」与「一次性脚本」的分界线。

---

## 智能策略 × 安全治理闭环

在云原生安全治理的演进中，Kyverno 与 AI Agent 超越单向的工具链关系——它们共同构成了构建动态「感知—决策—防护—演进」闭环的最佳搭档。

### AI Agent 赋能 Kyverno：从「策略配置」到「智能治理」

借助 Agent 内集成的 MCP/Skills，并在 LLM 驱动下，SecOps 团队可以一键部署 Kyverno 以及针对典型场景裁剪好的策略集。该方案会在指定的集群范围内自动扫描工作负载配置，对照多样化的合规与基线要求，生成可视化的安全态势报告，精确定位高风险要素（如特权容器、敏感卷挂载）与错误配置的授权。这把传统的「人工巡检」变成了「分钟级智能洞察」，让安全策略设计既有前瞻性又有精度。

现代 Kubernetes 集群已支持 [Kagent](https://www.alibabacloud.com/help/en/ack/ack-managed-and-ack-dedicated/use-cases/quickly-build-a-question-and-answer-agent-using-kagent) 的自动化安装、部署与配置能力。集群安全人员可以精简在 Kubernetes 环境中构建、部署和管理 AI Agent 的端到端生命周期。基于标准化的 MCP/Skills 规范，团队可以直接在集群内灵活开发和运营面向 Kyverno 策略的 Agent 与 MCP Server。

下图展示了一个部署在集群内的 Kyverno Agent 实例。它集成了来自 [kyverno-mcp](https://github.com/nirmata/kyverno-mcp) 的 Tools，支持在多集群环境中加载与切换上下文，并通过 kyverno CLI 完成策略治理巡检，从而快速发现安全与合规风险。配合 Kyverno 专属的 Skills，Agent 进一步优化了策略治理工作流：如交互截图所示，它能迅速调用 Tools 对照最佳实践策略集评估命名空间级风险，最终产出表格式的合规报告与汇总后的违规摘要。

{{< figure src="/images/posts/cncf/1437-policy-as-code-flexible-kubernetes-governance-with-kyverno/02-agent-loop.svg"
    caption="Kyverno × Agent 的治理闭环：Agent 负责扫描与生成策略，Kyverno 负责在准入时拦截，合规报告再回流驱动下一轮策略收敛。" >}}

### Kyverno 守护 AI Agent：从「风险预防」到「安全运行」

当 AI Agent、配套的 MCP Server 与网关容器被部署进集群时，Kyverno 策略会立即作为警惕的「安全守门人」介入：

- **实时拦截高风险配置：** 对以特权模式、root 权限、缺失 `securityContext`、或挂载敏感宿主目录方式启动的 Agent Pod，自动审计或拒绝。
- **细粒度的 AI 网关授权：** 借助 Envoy 的 [External Authorization](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/security/ext_authz_filter.html) 机制，Kyverno 策略让 AI 网关能够实施身份感知的授权，对 AI 入站流量做到细粒度访问控制。
- **闭环加固与修复：** 一旦检测到风险，Kyverno 不仅阻断不合规的部署，还会给出自动化的加固与修复模板——确保 Agent 在集群内是安全、受治理的应用单元，而不是攻击面。

在 AI 与云原生深度交融的今天，Agent 为 Kyverno 策略注入上下文智能，而 Kyverno 为 Agent 赋予运维信任——*两者合力闭合*了一个动态演进、自我强化的安全框架。

## 结语

在云原生时代，安全与效率不再是二选一的取舍。Kyverno 把校验、变更、生成与清理逻辑表达为 Kubernetes 原生资源，从而让策略治理更贴近 Kubernetes 的使用体验，让团队既能落实标准，又能保持工作流简单、可扩展。

展望未来，Kyverno 社区将持续与云厂商合作，推进跨多样环境的可互操作治理能力。通过共建开放策略库、标准化报告与可观测性、以及与厂商平台和工具链的无缝集成，组织可以建立一致的安全与合规基线——让策略治理成为云原生运维共享、可重复的基础。

---

## 总结

- **选型的分水岭是「会不会写代码的运维能不能读懂策略」**：Kyverno 用 YAML + CEL 把「匹配什么」与「怎么判定」拆开，审计成本明显低于专用 DSL，这是它在生产治理中真正的门槛优势。
- **四类能力缺一不可**：只有 Validate 的引擎会逼你把 Mutate/Generate 的活儿退回脚本或 Helm hook，治理链路因此出现不受策略约束的旁路；把四类能力收进同一个引擎，才谈得上「所有变更走同一条通道」。
- **预置策略库的天花板是 CRD 感知**：用例 1 的删除保护、用例 2 的自动生成 NetworkPolicy，都是预置库里没有、必须自己写策略的典型场景，评估任何方案时都该拿自己最特殊的那个 CRD 去试一遍。
- **Generate 必须配 synchronize**：一次性生成等于一次性脚本，只有持续对账才能防止生成物被手工改回原样后长期无人发现。
- **Reporting 比 Deny 更能推动改进**：Deny 只告诉开发者「不行」，报告才让团队看到整体安全态势在变好还是变差，这也是治理能被持续投入的前提。
- **AI 双向关系值得注意**：Agent 让策略生成与巡检的成本下降，但也引入了新的高风险负载（特权容器、敏感卷挂载），所以 Kyverno 对 Agent 的准入约束不是附加项而是配套项。

一句话概括：Kyverno 把治理从「人工关卡」搬到了**准入路径上**，代价是策略本身必须像代码一样被 review。
