# GitOps 策略即代码：用 Argo CD 与 Kyverno 加固 Kubernetes

> 原文标题：GitOps policy-as-code: Securing Kubernetes with Argo CD and Kyverno
> 原文链接：https://www.cncf.io/blog/2026/04/02/gitops-policy-as-code-securing-kubernetes-with-argo-cd-and-kyverno/
> 发布日期：2026-04-02
> 原文作者：Ivan Roussev（Igtix）

---

## 核心要点

- Kyverno 是 CNCF 毕业项目，以标准 Kubernetes YAML 定义准入策略，支持 Validate、Mutate、Generate、Cleanup 四类，覆盖资源全生命周期。
- 与 Argo CD 组合的关键在于：策略本身也是 Git 里的 YAML，从 Audit 切到 Enforce 只是一次 Git 提交。
- App-of-Apps + sync-wave 是安装顺序的保证：Kyverno 用 `sync-wave: "1"`，策略用 `"2"`，确保策略生效前引擎已就绪。
- 三个必须加的参数：`ServerSideApply=true`（Kyverno CRD 过大，超出客户端 apply 的 annotation 上限）、`ServerSideDiff=true` 与 `IncludeMutationWebhook=true`（避免 mutating webhook 导致持续 OutOfSync）。
- 教程用官方 chart 3.7.1，`policyType: ValidatingPolicy` + `podSecurityStandard: baseline` + `validationFailureAction: Audit` + `podSecuritySeverity: Medium` 作为起步配置。
- 示例策略 `restrict-external-ips` 针对 CVE-2020-8554：禁止 Service 设置 `externalIPs`，堵住中间人攻击面。

## 导读

手里已经有 Argo CD 的团队，通常已经把集群期望状态放进了 Git——但「部署什么」由 Git 决定，「允不允许部署」却往往还留在某个人的脑子里。这篇文章补齐后半句：把 Kyverno 也当作 Git 管理的一个 Application，用 App-of-Apps 装进集群，用 sync-wave 保证顺序，用官方 policies chart 提供 baseline，再在 `templates/` 里叠加自己的规则。文中的 YAML 可以直接照抄，几个踩坑点（CRD 太大、mutating webhook 导致 diff 漂移）也都给了对应开关。

---

*一份把 Kyverno 与 Argo CD 部署起来、并强制执行自定义策略的实战指南*

随着 Kubernetes 环境不断演进，用 Argo CD 做 GitOps 已成为声明式、自愈式基础设施的标准做法。但如果部署没有护栏，配置错误、不安全或不合规的资源很容易一路进到生产。

本文探讨如何把 Kyverno 与 Argo CD 一起部署，使用官方 Kyverno Policies Helm chart 提供的 baseline 策略，并演示如何在其之上叠加自己的自定义策略。

### 什么是 Kyverno？

Kyverno 是一个 CNCF 毕业项目，充当 Kubernetes 的策略引擎。它让你定义集群里什么允许、什么不允许，全部用标准 Kubernetes YAML 书写。Kyverno 工作在准入控制器层面：它在资源请求真正进入集群之前拦截，并根据你的策略对其采取动作。

你可以把 Kyverno 理解为 manifest 创建之前的一道检查站：它们必须符合你在集群中设定的一组策略。

它支持四类策略：

- **Validate**：阻断或审计不符合规则的资源
  - Block：如果资源不合规，就不会被创建
  - Audit：如果资源不合规，仍会被创建，但会记录「该资源因策略而不合规」的日志
- **Mutate**：不是拒绝资源，而是在创建之前自动把它改成符合规则的样子。
- **Generate**：按策略自动创建已定义的资源
- **Cleanup**/deleting：按计划清理陈旧或不想要的资源

它覆盖了集群中一个资源的完整生命周期。

### 为什么是 Kyverno 加 Argo CD？

如果你在跑 Argo CD，集群状态已经住在 Git 里了。Kyverno 把同样的结构延伸到策略执行上。两者合起来，就能实现完全由 GitOps 驱动的安全与治理。

它们配合得如此之好的原因如下：

#### 策略即代码

Kyverno 策略用标准 Kubernetes YAML 定义，结构与 Kubernetes manifest 一致（`apiVersion`、`kind`、`spec`）。这让策略可以用熟悉的 Git 工作流做版本化、评审和跨环境晋级。

#### 一致性的强制执行

策略一旦提交到 Git，Argo CD 就会自动把它们同步到集群。Kyverno 在准入时执行这些策略，确保所有资源无论以何种方式创建，都符合你的规则。

#### 借助 Audit 与 Enforce 模式安全上线

Kyverno 策略可以运行在 Audit 模式下只报告违规而不阻断，也可以运行在 Enforce 模式下直接阻断不符合策略的资源。在 Argo CD 下，把策略从 audit 切到 enforce 只是一次 Git 变更。

#### 配置与安装：Kyverno 配上 Argo CD

本教程的部署结构基于 ITGix ADP（Application Development Platform），由我们 **ITGix**（[https://www.itgix.com](https://www.itgix.com/)）团队构建。它提供了一套开箱即用的 App-of-Apps 模式，用于通过 Argo CD 管理集群基础设施。在 ADP 上，启用 Kyverno 只需在平台的环境特定配置里设置 **enabled: true**，其余由平台处理。

话虽如此，你并不需要 ADP 才能跟着做。这套结构使用标准的 App-of-Apps 模式，适用于任何 Argo CD 安装。思路很简单：一个根 Argo CD application 指向 Git 仓库中某个目录，该目录包含每个服务各自的 Application manifest。根应用同步时创建出所有子应用，每个子应用管理自己的 Helm chart。一切都由 Git 驱动，初始 bootstrap 之后不需要任何手工 `kubectl apply`。

最终仓库结构如下：

```
global-infra/
  infra-services/  # 包含 Kyverno 与策略的 Application manifest
    kyverno.yaml
    kyverno-policies.yaml
  kyverno/              # kyverno 子应用指向这里
    Chart.yaml
    values.yaml
  kyverno-policies/     # kyverno-policies 子应用指向这里
    Chart.yaml
    values.yaml
    templates/          # 你自定义的策略 YAML 放在这里
```

从这里开始，我们假设你已经安装了 Argo CD，并且有一个根应用在监视你的 **infra-services/** 目录。你只需要把下面这些 Application manifest 放进该目录，剩下的交给 Argo CD。

### 步骤 1：把 Kyverno 加为一个 Argo CD application

这会把完整的 Kyverno 安装包（Kyverno 的「大脑」）装进你的集群，包括：

– 所有 Kyverno 控制器（policy engine、mutate、generate、cleanup 等）

– Kyverno 所需的 Custom Resource Definitions（CRD）

– Helm chart 提供的默认配置

在 **infra-services/** 下创建 **kyverno.yaml**。它定义把 Kyverno 部署进集群的 Argo CD Application。该文件使用一个本地 Helm chart 包装器，把官方 Kyverno chart 作为依赖拉进来。sync-wave 注解保证 Kyverno 总是在任何策略之前安装。

### infra-services/kyverno.yaml

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: kyverno
  namespace: argocd
  annotations:
    argocd.argoproj.io/sync-wave: "1"
    argocd.argoproj.io/compare-options: ServerSideDiff=true,IncludeMutationWebhook=true
spec:
  project: default
  source:
    repoURL: https://github.com/demo-infra.git
    targetRevision: main
    path: kyverno
    helm:
      valueFiles:
        - values.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: kyverno
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
      - ServerSideApply=true
```

这里有几处值得说明：

– **ServerSideApply=true**

  对 Kyverno 来说这是必需的，因为它的 CRD 很大，可能超过客户端 apply 所用的 annotation 大小上限。

– **IncludeMutationWebhook=true**

  这个 compare option 告诉 Argo CD 在计算 diff 时把 Kyverno 的 mutating webhook 考虑进去，从而避免那些被 Kyverno 改写的资源持续报 out-of-sync 警告。

– **ServerSideDiff=true**

  这告诉 Argo CD 用资源的服务端表示而不是本地 manifest 来计算 diff。它对 Kyverno 这类在准入时改写资源的工具更友好，能避免嘈杂或错误的 diff。

### 步骤 2：包装官方 Kyverno Helm chart

**Helm repository** 位于 <https://kyverno.github.io/kyverno/>

**Chart**：kyverno

### kyverno/Chart.yaml

`kyverno/Chart.yaml` 把官方 chart 作为依赖包装进来，从 Kyverno 仓库拉取

```
apiVersion: v2
name: kyverno
description: Helm Chart for Kyverno
type: application
version: 1.0.0
dependencies:
 - name: kyverno
   version: "3.7.1"
   repository: https://kyverno.github.io/kyverno/
```

### kyverno/values.yaml

**注意**：如果想用 Deleting/Cleanup Controller 自动清理资源，请在 **kyverno/values.yaml** 中加入以下内容。如果你不打算使用任何清理/删除类策略，官方 chart 的默认设置就够用。

```
kyverno:
 cleanupController:
   rbac:
     clusterRole:
       extraResources:
         - apiGroups:
             - ""
           resources:
             - pods
           verbs:
             - get
             - list
             - watch
             - delete
```

### 步骤 3：在 Argo CD UI 确认 Kyverno application 已创建

推送这些变更之后，Argo CD 会把 **kyverno** 部署到集群：

**注意**：如果 kyverno 卡在 unsynced，请确认你在 Application 里加了注解：

```
argocd.argoproj.io/compare-options: ServerSideDiff=true,IncludeMutationWebhook=true
```

### 步骤 4：把 Kyverno 策略也加为一个 Argo CD Application

这一步安装你真正想让 Kyverno 执行的**策略**。

它会给你一组起步策略，后续你可以通过 values.yaml 定制，或者在 templates/ 里写自己的。

Kyverno 跑起来之后，在 **infra-services/** 下创建 **kyverno-policies.yaml** 来部署策略。它遵循同样的模式，指向 **kyverno-policies/** 目录，并运行在 sync-wave `"2"`，确保它总在 Kyverno 自身就绪之后才执行：

### infra-services/kyverno-policies.yaml

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
 name: kyverno-policies
 namespace: argocd
 annotations:
   argocd.argoproj.io/sync-wave: "2"
spec:
 project: default
 source:
   repoURL: https://github.com/demo-infra.git
   targetRevision: main
   path: kyverno-policies
   helm:
     valueFiles:
       - values.yaml
 destination:
   server: https://kubernetes.default.svc
   namespace: kyverno
 syncPolicy:
   automated:
     prune: true
     selfHeal: true
   syncOptions:
     - CreateNamespace=true
```

下图是两个 Application 在 App-of-Apps 里的层次与安装顺序：

{{< figure src="/images/posts/cncf/1459-gitops-policy-as-code-securing-kubernetes-with-argo-cd-and-kyverno/01-app-of-apps.svg"
    caption="App-of-Apps 结构与 sync-wave 顺序：根应用先创建 kyverno（wave 1），再创建 kyverno-policies（wave 2），保证策略生效时引擎已经就绪。" >}}

### 步骤 5：包装并配置 Kyverno policies Helm chart

这一步我们为 Kyverno 的官方 policies chart 定义一个 Helm 包装器。这样可以：

- 安装由 Kyverno 项目维护的、生产可用的 baseline 策略
- 通过 values.yaml 配置策略行为（Audit vs Enforce、severity、PSS 等级）
- 在同一条 GitOps 工作流里，把自定义策略与官方策略放在一起

上一步创建的 kyverno-policies 子应用指向这个目录。

**Helm repository** 位于 <https://kyverno.github.io/kyverno/>**Chart**：kyverno-policies

### kyverno-policies/Chart.yaml

**kyverno-policies/Chart.yaml** 把官方 kyverno-policies Helm chart 作为依赖包装进来。该 chart 直接从 Kyverno Helm 仓库拉取。

```
apiVersion: v2
name: kyverno-policies
description: Helm Chart for Kyverno Policies
type: application
version: 1.0.0
dependencies:
 - name: kyverno-policies
   version: "3.7.1"
   repository: https://kyverno.github.io/kyverno/
```

### kyverno-policies/values.yaml

而 kyverno-policies/values.yaml 设置这些库策略的 pod security standard 与默认校验模式：

```
kyverno-policies:
 policyType: ValidatingPolicy
 podSecurityStandard: baseline
 validationFailureAction: Audit
 podSecuritySeverity: Medium
```

– **policyType: ValidatingPolicy**：告诉 chart 生成校验类策略（按规则检查资源的策略），而不是改写类策略。这些策略会阻断或报告不符合既定标准的资源。

– **podSecurityStandard: baseline**：选择安装哪一组 Pod Security Standard 策略。Kubernetes 定义了三个等级：**privileged**（不受限）、**baseline**（阻止已知的权限提升）、**restricted**（严格锁定）。baseline 是不错的起点，它挡住了 privileged 容器、host networking 这类东西，又不至于严格到把常见工作负载弄坏。

– **validationFailureAction: Audit**：控制资源违反策略时发生什么。Audit 意味着违规被记录并体现在 policy report 里，但资源仍允许被创建。把它设为 **Enforce** 则会完全阻止不合规资源被创建。从 Audit 起步，你能先看到哪些东西会坏，再开始阻断。

– **podSecuritySeverity: Medium**：设置检测到违规时报告的严重级别。这会出现在 Kyverno 的 policy report 中，可用于过滤与排序。可选值有 **Low**、**Medium**、**High**、**Critical**。

推送这些变更之后，Argo CD 会把 **kyverno-policies** 部署到集群：

### 步骤 6：支持自定义 Kyverno 策略（可选）

到这里我们已经安装了：

- Kyverno 本体
- 一套通过 Helm 管理的官方 Kyverno baseline 策略

在很多真实场景里，你还会想强制执行**组织特有的规则**，而默认策略库并不覆盖这些。为此，我们加一个存放自定义策略 manifest 的目录。

在仓库中创建以下目录：

**kyverno-policies/templates/**

放进这个目录的任何 Kyverno 策略 YAML，都会在 Helm chart 渲染时被自动包含。提交到 Git 之后，Argo CD 检测到变更，Kyverno 执行该策略，无需任何手工步骤。

这样内置策略库与自定义策略保持清晰分离，同时仍走同一条 GitOps 工作流。

### 步骤 7：使用自定义策略

各类策略的优秀示例可以在 Kyverno 官网找到：<https://kyverno.io/policies/>

作为本文的示例，这里是一条我从 Kyverno 官方站找到的策略，你可以把它加到 **kyverno-policies/templates/** 目录。

#### 校验策略：限制外部 IP 的使用

**类型**：Validate | **模式**：Audit | **严重级别**：Medium

**描述**：在 Service 上设置 externalIPs 是已知的中间人攻击向量（CVE-2020-8554）。它允许发往任意 IP 的流量被拦截并重定向，这在任何多租户集群里都是严重风险。这条策略校验没有任何 Service 设置了 `externalIPs` 字段，从而彻底堵住这个攻击面。

kyverno-policies/templates/clusterpolicy-restrict-external-ips.yaml

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
 name: restrict-external-ips
 annotations:
   policies.kyverno.io/title: Restrict External IPs
   policies.kyverno.io/category: Best Practices
   policies.kyverno.io/minversion: 1.6.0
   policies.kyverno.io/severity: medium
   policies.kyverno.io/subject: Service
   policies.kyverno.io/description: "Service externalIPs can be used for a MITM attack (CVE-2020-8554). Restrict externalIPs or limit to a known set of addresses. See: https://github.com/kyverno/kyverno/issues/1367. This policy validates that the `externalIPs` field is not set on a Service."
spec:
 validationFailureAction: Audit
 background: true
 rules:
 - name: check-ips
     match:
       any:
         - resources:
             kinds:
               - Service
     validate:
       message: externalIPs are not allowed.
       pattern:
         spec:
           X(externalIPs): "null"
```

> 💡 **译注**：为什么这条策略值得单独讲？`externalIPs` 是 Service 上很容易被忽略的一个字段——它让 kube-proxy 把发往任意 IP 的流量也按 Service 转发，等于把集群变成一个开放代理，攻击者可以把原本发往某个外部地址的流量劫持进来。它的危险之处在于「合法配置」与「攻击配置」长得一模一样，没有任何字段能区分，所以只能在准入阶段一律禁止。

### 查看策略违规

Kyverno 策略在集群中运行之后，就能轻松看出某个资源何时违反了它们。具体行为取决于策略里配置的 validationFailureAction。如前所述，策略可以跑在 **Audit** 模式（报告违规）或 **Enforce** 模式（完全阻断资源）。

#### Argo CD UI

如果某个 manifest 违反了运行在 **Enforce** 模式的策略，Argo CD 同步该资源就会失败。在 Argo CD UI 中，受影响的 application 会显示为 **OutOfSync** 或 **Degraded**，同步错误里会包含策略中定义的 Kyverno 校验消息。

这让「Git 中的某次变更违反了集群策略」在 GitOps 工作流中立刻可见。

### Kyverno 策略报告

当策略运行在 **Audit** 模式时，资源仍会被创建，但违规会被记录在 Kyverno 的 **PolicyReport** 或 **ClusterPolicyReport** 资源中。

可以用以下命令查看：

- kubectl get policyreport -A
- kubectl get clusterpolicyreport

要查看某条违规的细节：

- kubectl describe clusterpolicyreport

这些报告会显示：

- 违反策略的**资源**
- **策略名**
- 失败的**规则**
- **严重级别**
- 策略中定义的**消息**

这样团队就能先从 **Audit 模式**开始，观察策略对工作负载的影响，再切换到 **Enforce 模式**主动阻断不合规资源。

## 总结

- **Argo CD 管「部署什么」，Kyverno 管「允不允许部署」**：只上 GitOps 不上策略，等于把未经验证的 YAML 自动、可靠、快速地推进生产，自动化本身放大了错误。
- **顺序是这套方案最容易踩的坑**：用 sync-wave 把 Kyverno 排在策略之前，否则首次同步时策略会因找不到 CRD 而失败——这不是可选优化，而是能否一次成功的前提。
- **三个 Argo CD 参数不是可选调优**：`ServerSideApply=true` 解决 CRD 超出 annotation 上限的硬失败，`ServerSideDiff` 与 `IncludeMutationWebhook` 解决 mutating webhook 造成的永久 OutOfSync 假象；缺了后两个，你会去排查一个并不存在的漂移。
- **从 baseline + Audit 起步**：baseline 挡住了 privileged 容器、host networking 这类高置信度风险，误伤面小；Audit 让你先用 PolicyReport 收集真实命中，再决定哪些规则值得切到 Enforce。
- **自定义策略放在 `templates/`，与官方策略分离**：官方 chart 可以独立升级，你的组织规则也不会在 `helm upgrade` 时被覆盖，两者生命周期互不干扰。
- **报告的真正价值在于「优先级」**：PolicyReport 同时给出 severity、策略名与失败规则，让安全团队能按风险排序处理，而不是对着几百条违规平均用力。
