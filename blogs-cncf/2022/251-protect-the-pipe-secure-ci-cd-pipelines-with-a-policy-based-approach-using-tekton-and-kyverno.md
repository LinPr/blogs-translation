# 守住流水线！用 Tekton 与 Kyverno 的策略化方案加固 CI/CD

> 原文标题：Protect the pipe! Secure CI/CD pipelines with a policy-based approach using Tekton and Kyverno
> 原文链接：https://www.cncf.io/blog/2022/09/14/protect-the-pipe-secure-ci-cd-pipelines-with-a-policy-based-approach-using-tekton-and-kyverno/
> 发布日期：2022-09-14

---

## 核心要点

- 供应链攻击激增有三个结构性原因：生产系统变难打了、IaC 让构建系统直通生产、以及应用由数百个 OSS 与商业组件拼成。
- CI/CD 流水线有自己的生命周期（编排、配置、调用、执行、完成），安全控制必须嵌入每一个阶段，而不是只守住最后一步。
- Tekton 用 Pipeline、Task 等 Kubernetes 原生资源描述流水线；Tekton Bundle 让流水线本身也能以 OCI 格式打包，从而复用镜像签名与验证机制。
- Tekton Chains 自动记录 Task 执行并生成 provenance 证明，让产物在运行时可以被验证。
- Kyverno 是不需要学新语言的 Kubernetes 原生策略引擎，可以 validate、mutate、generate，用 6 条策略覆盖 Tekton 的主要威胁。
- 关键策略包括：禁止直接创建 TaskRun、强制 Namespace 隔离、只允许已签名 bundle、镜像漏洞证明、每个 Step 必须声明 securityContext。

## 导读

这篇文章把「CI/CD 该怎么做安全」从一个模糊的口号拆成了可执行的策略清单。作者先用三个原因解释为什么攻击者的目标从生产系统转向了构建系统，然后介绍 Tekton 的资源模型与 Tekton Chains 的证明机制，再用一棵攻击树（fact → threat → mitigation）推导出六条 Kyverno 策略，最后附上两条可直接使用的策略 YAML。它的独特价值在于示范了一种方法论：先建威胁模型，再把每条威胁映射成一条可强制执行的准入策略。读完你能拿到一套能立刻落地的基线，而不只是一堆工具名。

---

## 软件供应链攻击的兴起

过去几年里，软件供应链攻击急剧增加——恶意行为者把目标对准软件的构建与部署环境，以渗透生产系统。造成这种增长的原因有三个：

第一，生产系统安全性的提升迫使攻击者寻找其他入口。这种提升可能来自云与托管服务的普及，也可能来自整体安全意识的提高与工具的可得性。

第二，随着可编程基础设施与 Infrastructure-as-Code（IaC）的采用，构建与交付系统如今可以访问生产系统。这意味着对构建系统的攻陷可以被用来获取生产系统的访问权；如果目标是软件厂商，还能进一步获得客户环境的访问权。

第三，应用越来越多地由数百个开源与商业组件组合而成。这扩大了应用的暴露面，也提供了多种向应用注入恶意代码的途径。

这些因素共同导致攻击者把焦点转向持续集成与持续交付（CI/CD）系统，把它当作渗透多个生产系统的更容易的目标。因此，组织必须像对待生产负载那样，同等重视 CI/CD 流水线的安全。

与业务应用类似，CI/CD 流水线也有自己的生命周期，包含流水线编排、配置、调用、执行、完成等阶段。要做到全面覆盖，安全控制必须嵌入并贯穿这些已定义的阶段。

可用于实现 CI/CD 流水线的框架很多，包括 Tekton、GitHub Actions、Jenkins、ArgoCD 等等。本文围绕 Tekton 展开——它是当前最流行的新兴云原生 CI/CD 方案之一。但文章的重点在于说明 Kyverno（一个 Kubernetes 原生策略引擎）的各项安全特性，以及如何有效地用它们提升 CI/CD 流水线的整体安全态势。

## Tekton：Kubernetes 原生的 CI/CD

[Tekton](https://github.com/tektoncd) 是一个强大而灵活的 Kubernetes 原生开源框架，用于构建 CI/CD 系统。它通过抽象掉底层实现细节，让你可以跨多个云厂商或本地系统进行构建、测试与部署。

[Tekton Pipelines](https://github.com/tektoncd/pipeline) 项目让我们可以用声明式风格、以 Kubernetes 原生资源来定义完整的 CI/CD 流水线。构建一条流水线需要以下主要资源：

- **Pipeline**：构建流水线的整体编排，主要包含允许的 `tasks` 列表及其执行顺序。Pipeline 还声明跨 Task 共享的资源（secret、workspace、configmap 等）。
- **Task**：承载一个或多个执行动作（即 `steps`）、执行这些动作所需的资源（例如容器镜像、环境属性等），以及预期的结果路径。

通常，这些资源定义由各自独立的 manifest 文件管理（一般是 YAML 文件），甚至通过 [Tekton Hub](https://hub.tekton.dev/) 这样的开源目录共享。

此外还有一种新的打包与分发方式：`bundle`，它让我们可以把一个或多个资源 manifest 以 OCI 格式存储。[Tekton Bundle](https://tekton.dev/docs/pipelines/tekton-bundle-contracts/) 把流水线与生产应用统一到标准 OCI 格式中打包，这带来了一致性；同时让我们可以实施统一的安全框架，包括对 OCI bundle 施加 Kyverno 的镜像验证规则，以及对 Tekton 资源做校验检查。

还有另一个名为 [Tekton Chains](https://github.com/tektoncd/chains) 的倡议，它自动监控 Task 的执行，并为流水线操作与生成的产物（如容器镜像）提供经过证明的 [provenance 记录](https://slsa.dev/provenance/v0.1)。这些证明随后被用于在运行时验证产物。

## Kyverno：Kubernetes 原生的策略管理

[Kyverno](https://kyverno.io/) 是为 Kubernetes 设计的策略引擎。Kyverno 可以校验 Kubernetes 配置，并拦截那些会创建不安全或不合规配置的 API 请求。除校验之外，Kyverno 还能为新资源或已有资源变更（mutate）与生成（generate）配置。这组特性使 Kyverno 成为自动化 Kubernetes 安全问题的有力工具。最棒的是，Kyverno 用 Kubernetes 资源来表达策略与策略结果，不需要学习一门新语言。

## Tekton 的威胁模型

Kelly Shortridge [写过关于安全决策树](https://swagitda.com/blog/posts/security-decision-trees-with-graphviz/)的文章，把它作为组织安全威胁、排列缓解措施优先级的一种方法。[Deciduous](https://swagitda.com/blog/posts/deciduous-attack-tree-app/) 是一个帮助构建攻击树的 Web 应用。

原文用一棵针对 Tekton 的基础攻击树来组织威胁，读法如下：

- 灰色方框代表事实。例如「Pipeline 执行 Task」只是在陈述一个看似显然的事实：在 Tekton 中，Pipeline 资源会执行一个或多个 Task。
- 粉色方框代表威胁。「攻击者运行了一个未知的 Pipeline」代表由前一条事实引入的潜在威胁。
- 蓝色方框代表缓解措施。「要求 Pipeline bundle 必须签名」为前一条威胁提供了缓解手段。

> 💡 **译注**：为什么用「事实 → 威胁 → 缓解」这种树，而不是直接列一条条策略？因为策略清单只告诉你「要做什么」，攻击树则保留了「为什么」——每条威胁都由一条具体事实推导而来，所以当 Tekton 的资源模型发生变化（比如新增一种 CRD）时，你可以顺着树重新推导出需要补的威胁，而不是等出了事再回补策略。这也是本文六条策略能一一对应到具体攻击路径的原因。

## 用 Kyverno 策略缓解威胁

基于这个威胁模型，我们为 Tekton 流水线确定了以下策略检查：

1. 阻止直接执行 Task（即用户不能直接创建 TaskRun 资源）。
2. 要求 PipelineRun 与 TaskRun 资源必须指定 Namespace，因为在 Kubernetes 中 Namespace 提供了隔离与分段。
3. 为新 Namespace 生成默认配置。包括 Secret、Role、限制出入向流量的默认 NetworkPolicy，以及为在该 Namespace 内执行的任务生成共享卷的 PersistentVolumeClaim。
4. 要求流水线与任务来自使用可信机构签名的 [Tekton bundle](https://tekton.dev/docs/pipelines/tekton-bundle-contracts/)。不来自已签名 bundle 的 Task 与 Pipeline 会被拦截。
5. 通过要求提供扫描报告且不存在 Critical 或 High 级别漏洞的证明，来检查所有 Task 镜像的漏洞。
6. 要求每个 Task 的 step 都定义了 security context。这可以防止执行特权容器或拥有 root 权限的容器，从而缓解容器逃逸。

上述每一项检查与动作都由一条 Kyverno 策略实现。

下面这条 Kyverno 策略要求流水线必须从 bundle 执行：

```
---
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: require-bundle
spec:
  validationFailureAction: enforce
  background: true
  rules:
  - name: check-pipeline-run
    match:
      resources:
        kinds:
        - PipelineRun
    validate:
      message: "a bundle is required"
      pattern:
        spec:
          pipelineRef:
            bundle: "?*"
```

这条 Kyverno 策略要求所有 Tekton bundle 都必须由可信机构签名：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: signed-pipeline-bundle
spec:
  validationFailureAction: enforce
  webhookTimeoutSeconds: 30
  rules:
  - name: check-signature
    match:
      resources:
        kinds:
        - PipelineRun
    imageExtractors:
      PipelineRun:
        - name: "pipelineruns"
          path: /spec/pipelineRef
          value: "bundle"
          key: "name"
    verifyImages:
    - imageReferences:
      - "*"
      attestors:
      - entries:
        - keys: 
            publicKeys: |-
              -----BEGIN PUBLIC KEY-----
              MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEahmSvGFmxMJABilV1usgsw6ImcQ/
              gDaxw57Sq+uNGHW8Q3zUSx46PuRqdTI+4qE3Ng2oFZgLMpFN/qMrP0MQQg==
              -----END PUBLIC KEY-----
```

完整的策略集可以在该 Git 仓库中找到：<https://github.com/nadgowdas/protect-the-pipe-demo>。

下图概括了这些策略在流水线生命周期中的作用位置：

{{< figure src="/images/posts/cncf/251-protect-the-pipe-secure-ci-cd-pipelines-with-a-policy-based-approach-using-tekton-and-kyverno/01-guardrail-flow.svg"
    caption="策略化的防护链：PipelineRun 在准入阶段被 Kyverno 拦下校验签名与上下文，执行阶段由 securityContext 约束收敛权限，最后由 Tekton Chains 生成可在部署时验证的 provenance。" >}}

## 结论

随着供应链攻击变得越来越复杂，为构建与部署工具落实安全最佳实践是重要的。Tekton 为 CI/CD 提供了强大的框架，配合 Tekton Chains 这类扩展，如今已经可以保护构建产物的安全。

然而，保护 Tekton 本身同样至关重要。由于 Tekton 构建于 Kubernetes 之上，Kyverno 就成为保护 Tekton、并自动化缓解关键威胁的理想策略引擎。

借助 Kyverno，我们可以管理策略，要求基于 Namespace 的隔离，并为 Tekton 流水线生成安全资源。Kyverno 还能强制最佳实践，要求使用 Tekton bundle 这类已签名的 OCI 产物。

Tekton 与 Kyverno 这一强大组合，为软件构建与交付系统带来了新层次的安全性与自动化。

想进一步了解这个主题，可以看[我们在 KubeCon 的演讲](https://www.youtube.com/watch?v=zVkumUImIao)及对应幻灯片：

- 幻灯片：[KubeCon\_EU\_2022\_Protect\_the\_Pipe\_v2.pptx](https://docs.google.com/presentation/d/1EunH6JbMVXY1kwlarkFGXb24SLvMOSJk/edit#slide=id.p1)
- 视频：[Protect the Pipe! A Policy-based Approach for Securing CI/CD Pipe… Shripad Nadgowda & Jim Bugwadia](https://www.youtube.com/watch?v=zVkumUImIao)

---

## 总结

- **威胁模型的起点是「构建系统现在能碰生产」**：只要 IaC 让流水线握有生产凭据，攻陷流水线的收益就和攻陷生产系统等同。这是所有后续策略的前提假设。
- **两层防护缺一不可**：Tekton Chains 负责让产物「可被验证」（provenance、签名），Kyverno 负责让流水线「只能按规矩跑」（准入拦截）。只有前者，攻击者仍可在构建时注入；只有后者，无法证明最终镜像的来源。
- **Bundle 是关键的设计杠杆**：一旦流水线本身变成 OCI 产物，镜像签名、漏洞扫描、attestation 这些为容器建立的能力就可以原样复用，不必为「流水线代码」另造一套供应链。
- **策略要落在「不能绕过」的位置**：`validationFailureAction: enforce` 与 webhook 拒绝是硬约束；如果只做审计（audit）模式，攻击者照样能创建未签名的 PipelineRun。
- **注意 Kyverno 策略的维护成本**：公钥硬编码在策略里意味着密钥轮转要同步改策略；`webhookTimeoutSeconds: 30` 这类参数在集群负载高时需要按实际调优，否则可能影响正常提交。
- 一句话概括：把供应链安全从「检查产物」推进到「约束生产过程」，才是 Tekton + Kyverno 这套组合的真正价值。
