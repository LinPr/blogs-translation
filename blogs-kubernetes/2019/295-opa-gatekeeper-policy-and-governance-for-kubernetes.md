# OPA Gatekeeper：Kubernetes 的策略与治理

> 原文标题：OPA Gatekeeper: Policy and Governance for Kubernetes
> 原文链接：https://kubernetes.io/blog/2019/08/06/opa-gatekeeper-policy-and-governance-for-kubernetes/
> 发布日期：2019-08-06

---

## 核心要点

- Gatekeeper v3.0 把策略从 ConfigMap 里的 Rego 搬到 **CRD**：`ConstraintTemplate` 定义 Rego 逻辑与参数 schema，`Constraint` 实例只声明作用范围（`match`）与参数值（`parameters`），因此策略可以被**可靠地共享而不是复制粘贴**。
- 它是一个**可配置的准入 webhook**，真正的判定交给 CNCF 托管的策略引擎 **Open Policy Agent（OPA）**；api-server 只负责把 `AdmissionReview` 送过去，返回 deny 则整个请求被拒绝。
- 所有 Constraint **按逻辑 AND 求值**，只要有一条不满足，请求就整体失败；这也是 Gatekeeper 与「多个独立 validating webhook 各自返回失败」的关键差别。
- v3.0 补齐了 **审计**：周期性把集群里已存在的资源与生效的 Constraint 比对，把历史违规以 `violations` 写进对应 Constraint 的 `status` 字段，从而不只管「新写入」，也能发现存量配置漂移。
- 审计与跨对象策略都依赖 **数据复制**：通过 `Config` 资源的 `syncOnly` 把指定资源（如 Namespace、Pod）预先同步进 OPA 的缓存，让「ingress 主机名全局唯一」这类需要看到其他对象的规则成为可能。
- 项目演进线清晰：v1.0 由 Styra 捐赠（OPA + kube-mgmt sidecar）、v2.0（Microsoft）加上审计、v3.0 由 Google / Microsoft / Red Hat / Styra 联合推进，接入 OPA Constraint Framework 与 kubebuilder。

## 导读

Kubernetes 的 RBAC 只回答「谁能对什么资源做什么动作」，回答不了「这个对象长什么样才算合规」。这篇文章讲的是 Gatekeeper 如何把后半截补上：它把策略判定从代码搬进声明式的 CRD，再用 OPA 的 Rego 做真正的求值。文章依次交代动机、三代版本演进与 v3.0 的四个能力（校验、策略与约束、审计、数据复制），并给出可照抄的 YAML。读完你应能判断自己的准入控制该用原生 webhook、还是该上 Gatekeeper，以及为什么审计必须先做数据复制。

---

[Open Policy Agent Gatekeeper](https://github.com/open-policy-agent/gatekeeper) 项目可以帮助你在 Kubernetes 环境中强制执行策略、加强治理。本文会梳理这个项目的目标、历史和当前状态。

下面这些 KubeCon EU 2019 的演讲录像是上手 Gatekeeper 的好起点：

- [Intro: Open Policy Agent Gatekeeper](https://youtu.be/Yup1FUc2Qn0)
- [Deep Dive: Open Policy Agent](https://youtu.be/n94_FNhuzy4)

## 动机

如果你的组织已经在运行 Kubernetes，你大概一直在寻找两种手段：控制终端用户能在集群上做什么，以及确保集群符合公司策略。这些策略可能是为了满足治理与法律要求，也可能是为了落实最佳实践与组织约定。那么在 Kubernetes 上，如何在**不牺牲开发敏捷性与运维独立性**的前提下保证合规？

举例来说，你可能想强制这些策略：

- 所有镜像必须来自已批准的仓库
- 所有 ingress 主机名必须全局唯一
- 所有 Pod 必须设置资源限制
- 所有 Namespace 必须带一个标明联系人的 label

Kubernetes 允许通过 [admission controller webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/) 把策略决策从 API server 中解耦出来，在请求被持久化为 Kubernetes 对象之前拦截它。[Gatekeeper](https://github.com/open-policy-agent/gatekeeper) 正是为此而生：让用户通过**配置而非代码**来定制准入控制，并且让它感知整个集群的状态，而不只是准入那一刻被评估的单个对象。Gatekeeper 是一个可定制的 Kubernetes 准入 webhook，它强制执行的策略由 [Open Policy Agent（OPA）](https://www.openpolicyagent.org) 执行 —— OPA 是 CNCF 托管的一个面向云原生环境的策略引擎。

## 演进

在深入 Gatekeeper 的现状之前，先看看这个项目是怎么演进的。

- Gatekeeper v1.0 —— 用 OPA 作为准入控制器，配 kube-mgmt sidecar 强制执行基于 ConfigMap 的策略。提供 validating 与 mutating 两种准入控制。由 Styra 捐赠。
- Gatekeeper v2.0 —— 用 Kubernetes policy controller 作为准入控制器，配 OPA 与 kube-mgmt 两个 sidecar 强制执行基于 ConfigMap 的策略。提供 validating 与 mutating 准入控制以及审计功能。由 Microsoft 捐赠。
- Gatekeeper v3.0 —— 准入控制器与 [OPA Constraint Framework](https://github.com/open-policy-agent/frameworks/tree/master/constraint) 集成，用于强制执行基于 CRD 的策略，并让以声明式方式配置的策略可以被可靠地共享。它用 kubebuilder 构建，提供 validating 准入控制（mutating 尚未实现、之后会补上）与审计功能。这带来三件事：可以为 [Rego](https://www.openpolicyagent.org/docs/latest/how-do-i-write-policies/) 策略创建策略模板、可以把策略创建为 CRD、可以把审计结果存到策略 CRD 上。这个项目是 Google、Microsoft、Red Hat 与 Styra 合作的成果。

## Gatekeeper v3.0 的特性

下面更仔细地看看 Gatekeeper 的现状，以及如何用上这些最新特性。设想一个组织要求集群里所有对象都必须通过 label 携带部门信息。用 Gatekeeper 怎么做？

### 校验准入控制（Validating Admission Control）

一旦所有 Gatekeeper 组件都已[安装](https://github.com/open-policy-agent/gatekeeper)到集群中，每当集群里的资源被创建、更新或删除，API server 就会触发 Gatekeeper 准入 webhook 来处理这次准入请求。

在校验过程中，Gatekeeper 充当 API server 与 OPA 之间的桥梁。API server 会强制执行 OPA 执行的所有策略。

{{< figure src="/images/posts/kubernetes/295-opa-gatekeeper-policy-and-governance-for-kubernetes/01-admission-path.svg"
    caption="Gatekeeper v3 的准入校验路径：api-server 把请求包成 AdmissionReview 交给 webhook，webhook 按 Constraint 的 match 范围与参数组装 input，由 OPA 执行 Rego；任一 Constraint 不通过，请求整体被拒绝。" >}}

### 策略与约束（Policies and Constraints）

借助 OPA Constraint Framework 的集成，**Constraint** 是「其作者希望系统满足某组要求」的声明。每个 Constraint 都用 Rego 编写 —— Rego 是 OPA 使用的声明式查询语言，用来枚举违反系统预期状态的数据实例。所有 Constraint 按逻辑 AND 一起求值：只要有一个 Constraint 不满足，整个请求就被拒绝。

在定义 Constraint 之前，你需要先创建 **Constraint Template**（约束模板），它允许人们声明新的 Constraint。每个模板既描述强制执行该 Constraint 的 Rego 逻辑，也描述该 Constraint 的 schema —— 其中包括 CRD 的 schema，以及可以传入 Constraint 的参数（很像函数的参数）。

例如，下面这个 Constraint template CRD 要求任意对象上必须存在某些 label。

```
apiVersion: templates.gatekeeper.sh/v1beta1
kind: ConstraintTemplate
metadata:
  name: k8srequiredlabels
spec:
  crd:
    spec:
      names:
        kind: K8sRequiredLabels
        listKind: K8sRequiredLabelsList
        plural: k8srequiredlabels
        singular: k8srequiredlabels
      validation:
        # Schema for the `parameters` field
        openAPIV3Schema:
          properties:
            labels:
              type: array
              items: string
  targets:
    - target: admission.k8s.gatekeeper.sh
      rego: |
        package k8srequiredlabels

        deny[{"msg": msg, "details": {"missing_labels": missing}}] {
          provided := {label | input.review.object.metadata.labels[label]}
          required := {label | label := input.parameters.labels[_]}
          missing := required - provided
          count(missing) > 0
          msg := sprintf("you must provide labels: %v", [missing])
        }
```

Constraint template 部署到集群之后，管理员就可以按模板定义创建一个个 Constraint CRD。例如下面这个 Constraint CRD 要求所有 Namespace 都带 `hr` 这个 label。

```
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: ns-must-have-hr
spec:
  match:
    kinds:
      - apiGroups: [""]
        kinds: ["Namespace"]
  parameters:
    labels: ["hr"]
```

同理，另一个要求所有 Namespace 带 `finance` label 的 Constraint CRD，可以很方便地从同一个 Constraint template 创建出来。

```
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: ns-must-have-finance
spec:
  match:
    kinds:
      - apiGroups: [""]
        kinds: ["Namespace"]
  parameters:
    labels: ["finance"]
```

可以看到，借助 Constraint 框架，我们可以通过 Constraint template 可靠地共享 Rego，用 `match` 字段界定强制执行的范围，并给 Constraint 传入用户自定义参数，从而让每个 Constraint 具有定制化的行为。

{{< figure src="/images/posts/kubernetes/295-opa-gatekeeper-policy-and-governance-for-kubernetes/02-template-constraint.svg"
    caption="一份模板、多个实例：Rego 逻辑与参数 schema 写在 ConstraintTemplate 里，具体「管什么范围、传什么参数」由 Constraint 实例声明，逻辑因此只需维护一处。" >}}

> 💡 **译注**：这正是 v3.0 与 v1/v2 最本质的差别。基于 ConfigMap 的旧做法里，策略文本和策略参数混在一起、散落在各个 ConfigMap 里，改一条规则就要改动所有副本，也无法用 RBAC 精确授权。把模板（逻辑）与 Constraint（参数与作用域）拆开后，逻辑是「一群人共同维护的资产」，而每个团队只写自己那几行 YAML——这也是「策略可以像 CRD 一样被分享」的真正含义。

### 审计（Audit）

审计功能支持周期性评估：把复制到 OPA 的资源与集群中生效的 Constraint 做比对，从而发现**已经存在**的错误配置。Gatekeeper 会把审计结果作为 `violations` 存进相关 Constraint 的 `status` 字段。

```
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: ns-must-have-hr
spec:
  match:
    kinds:
      - apiGroups: [""]
        kinds: ["Namespace"]
  parameters:
    labels: ["hr"]
status:
  auditTimestamp: "2019-08-06T01:46:13Z"
  byPod:
  - enforced: true
    id: gatekeeper-controller-manager-0
  violations:
  - enforcementAction: deny
    kind: Namespace
    message: 'you must provide labels: {"hr"}'
    name: default
  - enforcementAction: deny
    kind: Namespace
    message: 'you must provide labels: {"hr"}'
    name: gatekeeper-system
  - enforcementAction: deny
    kind: Namespace
    message: 'you must provide labels: {"hr"}'
    name: kube-public
  - enforcementAction: deny
    kind: Namespace
    message: 'you must provide labels: {"hr"}'
    name: kube-system
```

### 数据复制（Data Replication）

审计需要先把 Kubernetes 资源复制到 OPA 中，然后才能拿它们与生效的 Constraint 做比对。那些需要访问「被评估对象之外的其他对象」的 Constraint 同样需要数据复制。例如，一个强制 ingress 主机名唯一性的 Constraint，必须能访问集群里所有其他 ingress。

要配置 Kubernetes 数据的复制，需要创建一个 sync config 资源，列出要复制进 OPA 的资源。例如下面的配置把所有 Namespace 与 Pod 资源复制到 OPA。

```
apiVersion: config.gatekeeper.sh/v1alpha1
kind: Config
metadata:
  name: config
  namespace: "gatekeeper-system"
spec:
  sync:
    syncOnly:
      - group: ""
        version: "v1"
        kind: "Namespace"
      - group: ""
        version: "v1"
        kind: "Pod"
```

> 💡 **译注**：为什么非要复制一份数据，而不是让 OPA 实时去问 api-server？因为准入路径对延迟极度敏感——每个 create/update 请求都要等 webhook 返回。若 Rego 在判定过程中发起 API 调用，既会拖长每一次准入，也让 api-server 与 OPA 互相依赖、形成环路。复制（把 watch 到的对象维持在本地缓存）把跨对象的「查询」变成内存里的集合运算，代价是缓存有一定滞后，所以审计结果里的时间戳（`auditTimestamp`）值得关注。

## 未来计划

Gatekeeper 项目背后的社区接下来会聚焦于：提供 mutating 准入控制以支持变更类场景（例如在创建新资源时自动为其打上部门信息的 annotation）、支持外部数据以便把集群外的上下文注入准入决策、支持 dry run 以便在真正强制执行之前先看策略对集群存量资源的影响，以及更多审计功能。

如果你想进一步了解这个项目，请看 [Gatekeeper](https://github.com/open-policy-agent/gatekeeper) 仓库。如果你想参与定义 Gatekeeper 的方向，加入 OPA Slack 上的 [#kubernetes-policy](https://openpolicyagent.slack.com/messages/CDTN970AX) 频道，并参加我们的[每周例会](https://docs.google.com/document/d/1A1-Q-1OMw3QODs1wT6eqfLTagcGmgzAJAjJihiO3T48/edit)来讨论开发、issue、用例等等。

---

## 总结

- **定位**：Gatekeeper 是「可配置的准入 webhook」，不是策略引擎本身；判定逻辑始终在 OPA 里，Gatekeeper 负责把 Kubernetes 对象翻译成 OPA 的 input，并把 deny 翻译成准入拒绝。
- **对象模型**：`ConstraintTemplate`（Rego 逻辑 + 参数 schema）→ `Constraint`（`match` 作用域 + `parameters` 参数值）。模板共享、实例个性化，这才是「策略即代码」可维护的前提。
- **求值语义**：所有 Constraint 逻辑 AND。想让某个对象豁免，正确做法是用 `match` 缩小作用域，而不是在 Rego 里写例外分支。
- **审计补的是存量**：准入只管新写入，审计周期性扫描已存在对象，结果落在 Constraint 的 `status.violations`；它和准入共用同一套 Rego，因此不存在「两套规则不一致」的问题。
- **复制是审计的前提**：`Config.syncOnly` 决定哪些资源进入 OPA 缓存；跨对象规则（唯一性、引用完整性）必须显式声明依赖的资源，否则规则看到的只是残缺视图。
- 一句话：如果你需要的是「用 YAML 声明、跨对象、可审计」的集群级约束，Gatekeeper v3 是 2019 年时 Kubernetes 生态里最完整的答案；如果只是「拦截某一个对象的某一个字段」，原生 validating webhook 更轻。
