# Kyverno 1.16 发布

> 原文标题：Announcing Kyverno release 1.16
> 原文链接：https://www.cncf.io/blog/2025/11/26/announcing-kyverno-release-1-16/
> 发布日期：2025-11-26

---

## 核心要点

- CEL 策略类型进入 **v1beta**：集群级 Validating / Mutating / Generating / Deleting / ImageValidating 五类为 v1beta1，明确路线是 1.17 出 **v1**、1.18 达到 **GA**。
- 新增 namespace 级 CEL 策略（NamespacedValidatingPolicy、NamespacedDeletingPolicy、NamespacedImageValidatingPolicy），让团队用**最小 RBAC**在自己的 namespace 内上护栏，不必改动中心配置。
- 可观测性补齐：四类 CEL 策略全部输出执行耗时直方图，指标名形如 `kyverno_validating_policy_execution_duration_seconds_bucket`，并原生发出 Kubernetes Event。
- 引入细粒度 PolicyException：支持按**镜像**、按**取值**（`allowedValues`）、按 `reportResult: pass` 定制豁免粒度，避免为了放过一个对象而削弱整条策略。
- **Kyverno Authz Server** 与首次发布的 **Kyverno SDK** 把同一套策略引擎延伸到 Envoy（External Authorization filter）与普通 HTTP 服务；官方明确 SDK 仍在活跃开发中，建议先从非关键路径切入并设置严格超时。
- 升级只需 `helm upgrade ... --version 3.6.0`，且对既有 ClusterPolicy 完全向后兼容；CEL 类型 GA 之后旧 API 才进入正式弃用流程。

## 导读

Kyverno 1.16 是这个项目从「YAML 策略引擎」转向「CEL 策略平台」的一步关键过渡：新一代策略类型开始进入 beta，并给出了 v1／GA 的明确时间表。这个版本真正值得注意的是三件事——策略的作用域被下沉到 namespace（对应最小权限）、CEL 策略终于有了成体系的指标与事件（对应可排障）、策略引擎被推到服务边缘（对应准入与运行期统一）。本文按官方原文逐节介绍这些特性，并附上可直接抄用的 YAML 示例。如果你正在评估是否把策略从 ClusterPolicy 迁到 CEL 类型，这篇的迁移节奏与兼容性说明是重点。

---

Kyverno 1.16 在 Kubernetes 的策略即代码（policy as code）能力上带来多项重要进展，核心是新一代基于 CEL 的策略进入 beta，并给出了通往 GA 的清晰路径。这个版本引入了对 namespace 级 CEL 策略的部分支持，用以收窄施行范围、最小化 RBAC，契合最小权限原则。可观测性显著增强：CEL 策略有了完整指标，并原生生成事件，从而实现精确可见性与更快的排障。安全与治理方面，通过为 CEL 策略量身定制的细粒度策略豁免，控制更精准；同时把 HTTP 授权器（HTTP authorizer）集成进 ValidatingPolicy，拓宽了校验类用例的覆盖面。最后，我们首次发布 Kyverno SDK，为生态集成与自定义工具打下基础。

### CEL 策略类型

#### CEL 策略进入 beta

CEL 策略类型以 v1beta 形式引入。晋级计划提供了一条清晰、非破坏性的路径：**v1 将在 1.17 提供，GA 目标为 1.18**。本版本包含集群级系列（Validating、Mutating、Generating、Deleting、ImageValidating）的 v1beta1，并新增了用于校验、删除和镜像校验的 namespace 级变体；namespace 级的 Generating 与 Mutating 将在 1.17 跟进。PolicyException 与 GlobalContextEntry 会同步晋级，以保持版本对齐；晋级路线图见[这个跟踪 issue](https://github.com/kyverno/kyverno/issues/14276)。

> 💡 **译注**：Kyverno 把策略迁到 CEL 上，动机不只是「换一种表达式语言」。原生 CEL 策略（ValidatingPolicy 等）走的是 Kubernetes 的 CEL 求值路径，可以被 API server 侧的 ValidatingAdmissionPolicy 机制理解，也让策略本身成为一个有 schema、有 status 的 CRD；而旧的 ClusterPolicy 是一套自定义的 YAML 规则 DSL，只能由 Kyverno 自己的 webhook 解释。这决定了未来策略能不能跨工具复用，也是它愿意付出两三个版本做平滑迁移的原因。

#### Namespace 级策略

Kyverno 1.16 引入 namespace 级 CEL 策略类型——*NamespacedValidatingPolicy*、*NamespacedDeletingPolicy* 和 *NamespacedImageValidatingPolicy*——它们与集群级对应类型形态一致，但只在策略所在的 namespace 内生效。这让团队能用最小权限的 RBAC 自行上护栏，无需改动中心配置，从而改善多租户场景与灰度期间的安全性。团队自有的 namespace 适合用 namespace 级类型，全局控制则用集群级类型。

#### 可观测性升级

CEL 策略现在具备全面、原生的可观测性，便于更快定位问题：

- Validating 策略执行耗时指标：*kyverno\_validating\_policy\_execution\_duration\_seconds\_count, …\_sum, …\_bucket*
  - 度量内容：每次准入／后台执行时求值 validating 策略所花的时间，以 Prometheus histogram 形式暴露。
  - 主要标签：policy\_name、policy\_background\_mode、policy\_validation\_mode（enforce/audit）、resource\_kind、resource\_namespace、resource\_request\_operation（create/update/delete）、execution\_cause（admission\_request/background\_scan）、result（PASS/FAIL）。
- Mutating 策略执行耗时：*kyverno\_mutating\_policy\_execution\_duration\_seconds\_count, …\_sum, …\_bucket*
  - 度量内容：执行 mutating 策略（准入／后台）所花的时间，以 Prometheus histogram 形式暴露。
  - 主要标签：policy\_name、policy\_background\_mode、resource\_kind、resource\_namespace、resource\_request\_operation、execution\_cause、result。
- Generating 策略执行耗时指标：*kyverno\_generating\_policy\_execution\_duration\_seconds\_count**, …\_sum, …\_bucket*
  - 度量内容：在求值请求或后台扫描期间执行 generating 策略所花的时间。
  - 主要标签：policy\_name、policy\_background\_mode、resource\_kind、resource\_namespace、resource\_request\_operation、execution\_cause、result。
- Image-validating 策略执行耗时指标：*kyverno\_image\_validating\_policy\_execution\_duration\_seconds\_count**, …\_sum, …\_bucket*
  - 度量内容：求值与镜像相关的 validating 策略（例如镜像校验）所花的时间，以 Prometheus histogram 形式暴露。
  - 主要标签：policy\_name、policy\_background\_mode、resource\_kind、resource\_namespace、resource\_request\_operation、execution\_cause、result。

CEL 策略现在会为通过、违规、错误以及编译／加载问题发出 Kubernetes Event，并携带丰富上下文（策略／规则、资源、用户、模式）。这提供了立即可见、可直接用 kubectl 查看的反馈，也便于在灰度与排障时把事件与准入裁决、指标关联起来。

#### 细粒度策略豁免

**基于镜像的豁免**

这种豁免允许 `ci` namespace 中的 Pod 使用匹配给定模式的镜像（通过 `images` 属性），同时对其他所有镜像继续执行 no-latest 规则。它把绕过范围收窄到特定 namespace 与团队，便于审计。

```
apiVersion: policies.kyverno.io/v1beta1
kind: PolicyException
metadata:
 name: allow-ci-latest-images
 namespace: ci
spec:
 policyRefs:
   - name: restrict-image-tag
     kind: ValidatingPolicy
 images:
   - "ghcr.io/kyverno/*:latest"
 matchConditions:
   - expression: "has(object.metadata.labels.team) && object.metadata.labels.team == 'platform'"
```

下面的 ValidatingPolicy 引用了 *exceptions.allowedImages*，对白名单中的镜像跳过校验检查：

```
apiVersion: policies.kyverno.io/v1beta1
kind: ValidatingPolicy
metadata:
name: restrict-image-tag
spec:
rules:
  - name: broker-config
    matchConstraints:
      resourceRules:
        - apiGroups:   [apps]
          apiVersions: [v1]
          operations:  [CREATE, UPDATE]
          resources:   [pods]
    validations:
     - message: "Containers must not allow privilege escalation unless they are in the allowed images list."
       expression: >
         object.spec.containers.all(container,
          string(container.image) in exceptions.allowedImages ||
          (
            has(container.securityContext) &&
            has(container.securityContext.allowPrivilegeEscalation) &&
            container.securityContext.allowPrivilegeEscalation == false
          )
        )
```

**基于取值的豁免**

这种豁免通过 *allowedValues* 提供一个取值列表，供 CEL 校验在受限的目标集合上使用，这样团队可以继续推进，而不必削弱整条策略。

```
apiVersion: policies.kyverno.io/v1beta1
kind: PolicyException
metadata:
 name: allow-debug-annotation
 namespace: dev
spec:
 policyRefs:
   - name: check-security-context
     kind: ValidatingPolicy
 allowedValues:
   - "debug-mode-temporary"
 matchConditions:
   - expression: "object.metadata.name.startsWith('experiments-')"
```

下面这条策略就利用了上述 allowed values。只要注解值不在 *exceptions.allowedValues* 中，它就会拒绝该资源。

```
apiVersion: policies.kyverno.io/v1beta1
kind: ValidatingPolicy
metadata:
 name: check-security-context
spec:
 matchConstraints:
   resourceRules:
   - apiGroups:   [apps]
     apiVersions: [v1]
     operations:  [CREATE, UPDATE]
     resources:   [deployments]
 variables:
   - name: allowedCapabilities
     expression: "['AUDIT_WRITE','CHOWN','DAC_OVERRIDE','FOWNER','FSETID','KILL','MKNOD','NET_BIND_SERVICE','SETFCAP','SETGID','SETPCAP','SETUID','SYS_CHROOT']"
 validations:
   - expression: >-
       object.spec.containers.all(container,
      container.?securityContext.?capabilities.?add.orValue([]).all(capability,
      capability in exceptions.allowedValues ||
      capability in variables.allowedCapabilities))
     message: >-
       Any capabilities added beyond the allowed list (AUDIT_WRITE, CHOWN, DAC_OVERRIDE, FOWNER,
      FSETID, KILL, MKNOD, NET_BIND_SERVICE, SETFCAP, SETGID, SETPCAP, SETUID, SYS_CHROOT)
      are disallowed.
```

**可配置的报告状态**

这种豁免把 *reportResult* 设为 `pass`，因此当它命中时，Policy Report 显示的是「pass」而不是默认的「skip」，在计划内的豁免窗口期间能改善仪表板与 SLO 信号。

```
apiVersion: policies.kyverno.io/v1beta1
kind: PolicyException
metadata:
 name: exclude-skipped-deployment-2
 labels:
   polex.kyverno.io/priority: "0.2"
spec:
 policyRefs:
 - name: "with-multiple-exceptions"
   kind: ValidatingPolicy
 matchConditions:
   - name: "check-name"
     expression: "object.metadata.name == 'skipped-deployment'"
 reportResult: pass
```

### Kyverno Authz Server

除了丰富准入期的校验之外，Kyverno 现在把策略裁决延伸到了你的服务边缘。Kyverno Authz Server 把 Kyverno 策略用于授权请求：对 Envoy（通过 External Authorization filter）可用，对普通 HTTP 服务则作为独立的 HTTP 授权服务器使用，基于你在 Kubernetes 里用的同一套策略引擎返回 allow/deny 裁决。这让准入、网关与服务三处的策略施行统一起来，无需重复实现逻辑，即可获得一致的护栏并加快采用。详见项目页面：[kyverno/kyverno-authz](https://github.com/kyverno/kyverno-authz)。

下图展示同一套策略引擎如何同时服务准入与服务边缘两条路径：

{{< figure src="/images/posts/cncf/1358-announcing-kyverno-release-1-16/01-unified-enforcement.svg"
    caption="准入期的 ValidatingPolicy 与边缘的 Authz Server 共用同一套 CEL 策略引擎：策略只写一次，裁决点从 API server 一路延伸到 Envoy 与普通 HTTP 服务。" >}}

### 推出 Kyverno SDK

除了把 CEL 策略求值嵌入控制器、CLI 和 CI 之外，现在还多了一个面向服务边缘授权的配套 SDK。该 SDK 让你加载 Kyverno 策略、编译它们、对传入请求求值以产出带结构化结果的 allow/deny 裁决——为 Envoy External Authorization 和普通 HTTP 服务提供动力，而不必重复策略逻辑。它面向网关、sidecar 和应用中间件设计，提供简洁的 Go API、可选的指标／钩子，并通往准入期与运行期施行的统一。注意 kyverno-authz 仍处于活跃开发中；请从非关键路径开始，并在评估时加上严格的超时。详见 SDK 包：[kyverno SDK](https://github.com/kyverno/kyverno-authz/tree/main/sdk)。

### 其他特性与增强

#### 基于标签的报告配置

Kyverno 现在支持基于标签的报告抑制。给任意策略——*ClusterPolicy*、CEL 策略类型、*ValidatingAdmissionPolicy* 或 *MutatingAdmissionPolicy*——加上标签 *reports.kyverno.io/disabled*（任意值，例如 "true"），即可阻止该策略产生所有报告（包括临时报告与 PolicyReports）。这让团队可以静默噪音大的策略或 staging 策略，而不改变施行行为；移除该标签即可恢复报告。

#### 在策略 matchConditions 中使用 Kyverno CEL 库

Kyverno 1.16 允许在策略的 *matchConditions* 中使用 Kyverno CEL 库，而不仅限于规则体内，这样你就能用更丰富、带上下文的判断来定位规则何时运行。这些表达式由 Kyverno 求值，但不会用于构建准入 webhook 的 *matchConditions*——webhook 的路由行为保持不变。

### 入门与向后兼容

#### 升级到 Kyverno 1.16

要升级到 Kyverno 1.16，可以用 Helm：

```
helm repo update
helm upgrade --install kyverno kyverno/kyverno -n kyverno --version 3.6.0
```

#### 向后兼容

Kyverno 1.16 与既有的 ClusterPolicy 资源完全向后兼容。你可以继续运行当前策略，并逐步采用新的策略类型；一旦 CEL 策略类型达到 GA，旧的 ClusterPolicy API 将按照我们标准的非破坏性节奏进入正式弃用流程。

### 路线图

我们在 1.16 的基础上继续推进，前方路径清晰且阻力很低。在 1.17 中，CEL 策略类型将以 v1 形式提供，迁移工具与文档会把升级变成常规操作。我们会继续扩充 CEL 库、样例并做性能优化。随着 SDK 与 kyverno-authz 的成熟，准入期与运行期的施行路径将统一起来。进行中的工作与时间线见发布看板：[Release 1.17.0 Project Board](https://github.com/orgs/kyverno/projects/9)。

### 结语

Kyverno 1.16 是迈向统一的、由 CEL 驱动的策略平台的关键一步：你今天就可以采用 beta 版的新策略类型，用 namespace 级策略把施行推到离团队更近的位置，并通过原生 Event 与细粒度的耗时指标获得更锐利的可见性。细粒度豁免让灰度更安全而不削弱护栏，基于标签的报告抑制和 *matchConditions* 中的 CEL 则减少噪音、让你精确地定位策略执行。

向前看，通往 v1 与 GA 的路径是清晰的，生态也在扩张——Kyverno Authz Server 与 SDK 把同一套策略引擎带到网关和服务上。准备好的时候就升级，在有价值的地方先从审计模式开始，并告诉我们你构建了什么——你的反馈将塑造最后的打磨和通往 GA 的旅程。

---

## 总结

- **这是一次「过渡版本」而非「功能堆叠」**：CEL 类型的 v1beta 与 1.17/1.18 的时间表，才是 1.16 最重要的信息。
- **namespace 级策略的价值在权限模型**：团队不需要集群级写权限也能上护栏，多租户平台的策略治理因此可以从中心下发转为自助。
- **指标与事件是灰度期的基础设施**：`execution_duration_seconds` 直方图配 `result` 标签，能把「策略变慢／开始拒」这类问题在灰度阶段就暴露出来。
- **豁免要窄**：按镜像、按取值、按 `reportResult` 三档粒度，比「直接开 audit」精确得多，也不会让整条策略失效。
- **边缘授权仍是评估阶段**：kyverno-authz 与 SDK 处在活跃开发中，从非关键路径切入并设置严格超时，是官方给出的保守用法。
- **升级风险很低**：对 ClusterPolicy 完全兼容，且旧 API 的弃用要等 CEL 类型 GA 之后才启动。
