# 宣布 Kyverno 1.14 发布

> 原文标题：Announcing Kyverno Release 1.14!
> 原文链接：https://www.cncf.io/blog/2025/05/14/announcing-kyverno-release-1-14/
> 发布日期：2025-05-14

---

## 核心要点

- Kyverno 1.14.0 引入两种新的专用策略类型：`ValidatingPolicy` 与 `ImageValidatingPolicy`，把原本混在 `ClusterPolicy` 里的多套规则拆成各自独立的 CRD。
- 校验逻辑统一以 CEL（Common Expression Language）为主，与 Kubernetes 自身的 `ValidatingAdmissionPolicy` 路线对齐，并可从 `ValidatingPolicy` 自动生成 `ValidatingAdmissionPolicy`，交由 API server 直接执行。
- `ImageValidatingPolicy` 专做镜像供应链校验：签名、SBOM、attestation 都能验，支持 glob 与 CEL 匹配，还能从任意 JSON payload 中提取镜像。
- `PolicyException` 现在支持 CEL 表达式（`matchConditions`），可按资源名、命名空间等条件做细粒度豁免。
- 新增 6 个扩展 CEL 库（Resource、HTTP、User、GlobalContext、Image、ImageData），并支持用 CLI 对任意 JSON（例如 Dockerfile 转换结果）做 shift-left 校验。
- 本次发布含 744 处变更、60 余名贡献者（其中 40 人是首次贡献）；`ClusterPolicy` 完全向后兼容，路线图上还有 `MutatingPolicy`、`GeneratingPolicy`、`DeletingPolicy`。

## 导读

在过去，一个 `ClusterPolicy` 里可以塞 `validate.pattern`、`validate.cel`、`validate.deny` 等好几种写法的规则，同一个「不许超过 5 个副本」的意图可以有多套表达方式，用户很难判断该用哪种、维护者也很难保证行为一致。1.14 的答案是拆：一种意图对应一个 CRD，校验一律写 CEL。这会带来迁移成本，但换来的是与上游 Kubernetes 策略模型的对齐、可自动生成 `ValidatingAdmissionPolicy`、以及镜像校验这条独立路径。读完你能判断现有 `ClusterPolicy` 是否需要动、新策略类型能拿到哪些旧模型给不了的能力，以及这次升级的兼容边界在哪。

---

我们很高兴地宣布 Kyverno 1.14.0 发布。这是我们在让 Kubernetes 策略管理更模块化、更精简、更强大的道路上的一个重要里程碑。本次发布引入了两种新的策略类型——*ValidatingPolicy* 与 *ImageValidatingPolicy*——它们代表了我们对 Kubernetes 环境及更广范围内策略管理未来的设想。

## 为什么需要新的策略类型

Kyverno 的演进导致 `ClusterPolicy` 这个 CRD 内部出现了大量互相重叠的规则类型（`validate.pattern`、`validate.cel`、`validate.deny` 等），给用户带来了不必要的复杂度。与此同时，Kubernetes 自己推出了基于 CEL 表达式的 `ValidatingAdmissionPolicies` 与 `MutatingAdmissionPolicies`，这给了 Kyverno 与上游靠拢的机会。新的策略类型正是为此而来：把每种规则类型迁到各自专用的 CRD 上。这种模块化做法精简了使用体验、以 CEL 为标准提升了与 Kubernetes 的兼容性、降低了项目的维护负担，也让策略可以按其具体职能被更清晰、更聚焦地定义。

## 新的策略类型：模块化做法

Kyverno 1.14.0 为 Kyverno 翻开新的一页：引入专用策略类型，把关注点分开，也消除「校验检查到底该用哪种写法」的困惑——每种功能都有更聚焦的入口。

### ValidatingPolicy：更精简的校验

新的 `ValidatingPolicy` Custom Resource Definition（CRD）把所有校验逻辑收敛到一个专用资源类型里，从而简化校验规则的编写。这种做法有几项好处：

- **结构更简单**：干净、聚焦的结构，策略更易写、更易读
- **CEL 优先**：`ValidatingPolicy` 以 CEL（Common Expression Language）作为主要校验手段，与 Kubernetes 自身的策略管理走向一致
- **原生兼容**：可与 Kubernetes 的 `ValidatingAdmissionPolicy` 无缝配合
- **性能更好**：针对更快的校验做了优化，额外开销更低

下面是一个校验 Deployment 副本数的例子（确保 Deployment 不超过最大副本数）。

旧的 `ClusterPolicy` 写法：

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: check-deployment-replicas
spec:
  validationFailureAction: Enforce
  rules:
    - name: check-replicas
      match:
        resources:
          kinds:
            - Deployment
      validate:
        message: "The number of replicas must not exceed 5"
        pattern:
          spec:
            replicas: "<= 5"
```

新的 `ValidatingPolicy` 写法：

```yaml
apiVersion: policies.kyverno.io/v1alpha1
kind: ValidatingPolicy
metadata:
  name: check-deployment-replicas
spec:
  validations:
    - expression: "object.spec.replicas <= 5"
      message: "The number of replicas must not exceed 5"
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        resources: ["deployments"]
```

#### 生成 ValidatingAdmissionPolicy

本次发布还提升了策略的灵活性：可以从 `ValidatingPolicy` 自动生成 Kubernetes 的 `ValidatingAdmissionPolicy`，让校验直接由 Kubernetes API server 执行，而不是走 Kyverno 的 admission controller。这样既利用了 Kubernetes 原生的校验能力来提升性能与韧性，又保留了 Kyverno 提供的丰富功能与易用性。关于自动生成 `ValidatingAdmissionPolicy` 的更多内容，见[官方文档](https://main.kyverno.io/docs/policy-types/validating-policy/#autogen)。

下面的图示意这两种执行路径的差别：

{{< figure src="/images/posts/cncf/1212-announcing-kyverno-release-1-14/01-vap-generation.svg"
    caption="Kyverno 1.14 的两条校验路径：既可以由 Kyverno 的 admission webhook 执行 ValidatingPolicy，也可以自动生成 ValidatingAdmissionPolicy 与 Binding，让 kube-apiserver 在 CEL 中就地求值。" >}}

与 `ValidatingAdmissionPolicy` 的对比：

|  |  |  |
| --- | --- | --- |
| **特性** | **K8s ValidatingAdmissionPolicy** | **Kyverno ValidatingPolicy** |
| 生效方式 | Admission | Admission、Background、Pipeline 等 |
| 处理的 Payload | Kubernetes | Kubernetes，以及任意 JSON 或 YAML |
| 分发方式 | Kubernetes API server | Helm、CLI、Web Service、API、SDK |
| CEL 库 | 基础 | 扩展 |
| 绑定（Bindings） | 手工 | 自动 |
| 自动生成 | ⛔ | Pod 控制器、ValidatingAdmissionPolicy |
| 外部数据 | ⛔ | Kubernetes 资源或 API 调用 |
| 缓存 | ⛔ | Global Context、镜像校验结果 |
| 后台扫描 | ⛔ | 周期性，以及策略创建或更新时 |
| 例外（Exceptions） | ⛔ | 细粒度排除 |
| 报告 | ⛔ | Policy WG Reports、Policy Reporter、etcd offload |
| 测试 | ⛔ | Kyverno CLI（单元）、Chainsaw（端到端） |

`ValidatingPolicy` 的更多细节见[官方文档](https://main--kyverno.netlify.app/docs/policy-types/validating-policy/)。

> 💡 **译注**：为什么「自动生成 VAP」值得单独讲？admission webhook 本质上是 API server 在写 etcd 之前多打一跳网络请求，这条路径上有两个长期痛点：一是 webhook 不可用时只能靠 `failurePolicy` 二选一，选 `Ignore` 就等于在故障期间放弃策略、选 `Fail` 就等于让整个集群写不进去；二是每创建一次 Pod 都要付一次往返延迟。把规则编译成 `ValidatingAdmissionPolicy` 后，CEL 在 API server 进程内求值，没有外部依赖、没有网络跳数，策略的可用性不再受 Kyverno 控制器存活状态影响。代价是 VAP 只能用 API server 内置的那套 CEL 与参数，用不到 Kyverno 的 HTTP 调用、外部数据查询和后台扫描——所以 1.14 是「两条路径都留着」，而不是用 VAP 取代 webhook。

### ImageValidatingPolicy：进阶的供应链安全

`ImageValidatingPolicy` 是专门做容器镜像校验的策略类型，显著增强了软件供应链安全能力。它把镜像校验规则从 `ClusterPolicy` 里解耦出来、独立成 CRD，从而对镜像安全提供更模块化、更精简的管理方式。这种策略类型还能从任意 JSON payload 中提取镜像，让镜像校验既全面又灵活。

关键特性包括：

- **全面的镜像校验**：验证签名、软件物料清单（SBOM）、attestation 以及其他制品，确保容器镜像的完整性与真实性。
- **灵活匹配**：用 glob 模式或强大的 CEL 表达式匹配镜像，校验条件的定义方式更灵活。
- **增强的 CEL 函数**：利用专用的 CEL 函数校验镜像签名与 attestation，复杂的校验逻辑更容易实现。

下面这个 `ImageValidatingPolicy` 会在 Pod 创建之前校验所有来自 `ghcr.io` 的容器镜像都满足严格的供应链安全要求，确保所有镜像都已正确签名。

```yaml
apiVersion: policies.kyverno.io/v1alpha1
kind: ImageValidatingPolicy
metadata:
  name: ivpol-sample
spec:
  webhookConfiguration:
    timeoutSeconds: 20
  failurePolicy: Ignore
  validationActions:
    - Deny
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE"]
        resources: ["pods"]
  matchImageReferences:
    - glob: ghcr.io/*
  attestors:
    - name: notary
      notary:
        certs:
          value: |-
            -----BEGIN CERTIFICATE-----
            …
            …
            -----END CERTIFICATE-----
  attestations:
    - name: sbom
      referrer:
        type: sbom/cyclone-dx
  validations:
    - expression: >-
        images.containers.map(image, verifyImageSignatures(image, [attestors.notary])).all(e, e > 0)
      message: failed to verify image with notary cert
```

下面这个策略则通过从 ConfigMap 动态读取 Notary 证书来提升安全姿态：

```yaml
apiVersion: policies.kyverno.io/v1alpha1
kind: ImageValidatingPolicy
metadata:
  name: check-images
spec:
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE"]
        resources: ["pods"]
  variables:
    - name: cm
      expression: >-
        resource.Get("v1", "configmaps", object.metadata.namespace, "keys")
  matchImageReferences:
    - glob: ghcr.io/*
  attestors:
    - name: notary
      notary:
        certs:
          expression: variables.cm.data.certificate
  validations:
    - expression: >-
        images.containers.map(image, verifyImageSignatures(image, [attestors.notary])).all(e, e > 0)
      message: failed to verify image with notary cert
```

`ImageValidatingPolicy` 的更多细节见[官方文档](https://main.kyverno.io/docs/policy-types/image-validating-policy/)。

## 其他特性与增强

### CEL PolicyExceptions

Kyverno 1.14.0 把强大的 [PolicyException](https://kyverno.io/docs/exceptions/#policyexceptions-with-cel-expressions) 能力扩展到新的策略类型上，使其可以无缝配合。这项增强让策略执行有了更细粒度的控制：管理员可以在需要时，为某条策略规则定义具体的豁免。

策略例外让团队能够：

- 为特定工作负载或资源创建有针对性的豁免
- 精确界定策略不应被应用的条件
- 在严格的安全控制与实际运维需求之间取得平衡
- 支撑迁移路径与特殊用例

例如，你可以创建一条例外，把某个特定的 Deployment 从 `ImageValidatingPolicy` 中排除：

```yaml
apiVersion: policies.kyverno.io/v1alpha1
kind: PolicyException
metadata:
  name: exclude-skipped-deployment
spec:
  policyRefs:
  - name: "ivpol-report-background-sample"
    kind: ImageValidatingPolicy
  matchConditions:
    - name: "check-name"
      expression: "object.metadata.name == 'skipped-deployment'"
```

在这个例子里，`PolicyException` 让任何名为 `skipped-deployment` 的资源豁免于 `ivpol-report-background-sample` 这条 `ImageValidatingPolicy`。`matchConditions` 字段用 CEL 表达式精确界定例外何时生效，从而把策略执行的细粒度控制交给管理员。

### 高级 CEL 库

Kyverno 1.14.0 内置了超出 Kubernetes 标准能力的 CEL 库。这些库与新策略类型无缝配合，同时对既有的 Kyverno 特性保持向后兼容。

下面列出各库的函数签名示例，完整列表见[这里](https://main.kyverno.io/docs/policy-types/validating-policy/#kyverno-cel-libraries)：

#### Resource 库

Resource 库用于拉取 Kubernetes 资源，以便针对集群当前状态做实时校验。

```
resource.Get("v1", "configmaps", "default", "my-config")
resource.List("apps/v1", "deployments", "default").items
```

#### HTTP 库

HTTP 库让策略可以发起外部 API 调用，把第三方校验结果纳入策略决策。

```
http.Send("GET", "https://api.example.com/data", {}).body
http.Post("https://audit.api/log", {"kind": object.kind}, {"Content-Type": "application/json"}).logged == true
```

#### User 库

User 库包含 `parseServiceAccount()` 这类函数，用于从触发 admission 请求的用户或 ServiceAccount 中提取元数据。这些表达式帮助策略按用户身份、命名空间归属或 ServiceAccount 的命名约定来执行。

```
parseServiceAccount(request.userInfo.username)
```

#### GlobalContext 库

GlobalContext 库提供对缓存数据的访问，这些数据在多个策略之间共享，从而避免重复的 API 调用、提升性能。

```
globalcontext.Get("gctxentry-apicall-correct", "") != 0
globalcontext.Get("allowed-registries", "").registries.exists(r, image.registry == r):
```

#### Image 库

Image 库解析容器镜像引用，从而可以校验镜像的各个组成部分，例如 registry、repository、tag 与 digest。

```
image("nginx:latest").registry == "docker.io"
image("ghcr.io/company/app:v1.2.3").containsDigest()
```

#### Image Data 库

ImageData 库支持从 OCI registry 深入检查容器镜像的元数据，包括架构、操作系统、层与 manifest 细节。

```
image.GetMetadata("nginx:1.21").config.architecture == "amd64"
image.GetMetadata("my-image:latest").manifest.layers.size() > 0
```

### CLI 与报告

Kyverno 1.14.0 增强了 CLI 体验：CLI 现在支持新的 `ValidatingPolicy` 与 `ImageValidatingPolicy` 类型，因此在策略应用到集群之前就更容易测试与校验。对于开发阶段或 CI/CD 流水线中的策略 shift-left 测试，CLI 非常有用。

例如，你可以在构建镜像之前，用安全策略校验一个（以 JSON 表示的）Dockerfile。下面这段 `ValidatingPolicy` 用 CEL 表达式检查 Dockerfile 的结构，扫描 `curl` 这类被禁用的命令。完整 manifest 见[这里](https://github.com/kyverno/kyverno/tree/v1.14.0/test/cli/test-validating-policy/json-check-dockerfile)。

```yaml
validations:
  - message: "curl is not allowed"
    expression: >-
      !object.Stages.exists(s,
        s.Commands.exists(c,
          has(c.CmdLine) && c.CmdLine.exists(cmd, string(cmd).contains('curl'))
        )
      )
```

除了 CLI 能力之外，Kyverno 还把新的策略类型接入了 `PolicyReport` 框架。CLI 帮你在开发阶段校验资源，PolicyReports 则持续提供整个环境的合规状态可见性。这些报告会清楚标明结果由哪种策略类型产生（`source: KyvernoImageValidatingPolicy`），通过 owner reference 链接到被评估的资源，并给出可据以修复的提示信息。

```yaml
apiVersion: wgpolicyk8s.io/v1alpha2
kind: PolicyReport
metadata:
  labels:
    app.kubernetes.io/managed-by: kyverno
  ownerReferences:
  - apiVersion: apps/v1
    kind: Deployment
    name: test-deployment
scope:
  apiVersion: apps/v1
  kind: Deployment
  name: test-deployment
results:
- message: failed to verify image with notary cert
  policy: ivpol-report-admission-sample
  result: fail
  scored: true
  source: KyvernoImageValidatingPolicy
...
```

新的策略类型也在 Kyverno [Playground](https://playground.kyverno.io/next/#/) 中得到完整支持，用户可以在 Web 界面里试验和测试这些策略，再部署到生产环境。[Policy Reporter](https://github.com/kyverno/policy-reporter) 也做了增强，可以可视化并管理这些策略类型生成的专用报告，提供直观的仪表盘与告警，帮助团队在集群范围内监控镜像校验状态与校验结果。

## 上手与向后兼容

### 升级到 Kyverno 1.14

用 Helm 升级到 Kyverno 1.14：

```
helm repo update
helm upgrade kyverno kyverno/kyverno -n kyverno --version v1.14.0
```

### 向后兼容

Kyverno 1.14 与既有的 `ClusterPolicy` 资源完全向后兼容。你可以继续使用当前的策略，同时按需逐步迁移到新的策略类型。原有的 `ClusterPolicy` 类型会继续被支持，你有足够时间按自己的节奏评估并采纳新的专用策略类型。

## 路线图

`ValidatingPolicy` 与 `ImageValidatingPolicy` 只是我们愿景的开端——让 Kubernetes 里的策略管理更模块化、更精简、更强大。接下来，我们计划补齐整个策略家族：用于定向修改资源的 `MutatingPolicy`、用于创建依赖资源的 `GeneratingPolicy`、用于受控清理资源的 `DeletingPolicy`——每一个都在特定职能上做到最好，同时保持一致的使用体验。这种模块化做法将简化策略的定义与管理，在扩展能力的同时降低复杂度。我们还在增强横切能力，例如事件生成，以提供策略动作的详细审计轨迹，并补齐指标支持，让运维人员能看到策略的性能与效果。

下图示意这个策略家族的拆分方向：

{{< figure src="/images/posts/cncf/1212-announcing-kyverno-release-1-14/02-policy-family.svg"
    caption="左侧是 1.13 的 ClusterPolicy 单体：多套校验写法与镜像校验挤在一个 CRD 里；右侧是 1.14 起按职能拆分的策略家族，其中 MutatingPolicy、GeneratingPolicy、DeletingPolicy 仍在路线图上。" >}}

## 结语

Kyverno 1.14.0 是 Kubernetes 策略管理的一次重要演进，提供了更聚焦、更高效的策略实现方式。新的 `ValidatingPolicy` 与 `ImageValidatingPolicy` 类型在简化策略编写与管理的同时，带来了强大的能力。

这个发布周期里有 [744 处变更](https://github.com/kyverno/kyverno/compare/release-1.13...v1.14.0)，体现了项目投入的大量工作与改进。我们非常感谢参与本次发布的 60 余名贡献者，其中 40 人是首次贡献。这说明 Kyverno 背后的社区充满活力、仍在成长，我们也很高兴看到这样协作的成果。向所有贡献者致以诚挚的谢意，同时也希望有更多人参与进来——你们的贡献对 Kyverno 的持续成功与演进至关重要。

我们很期待看到社区如何利用这些新能力，也欢迎大家在 Kyverno 策略管理能力持续增强的过程中给我们反馈。完整变更列表见 [GitHub](https://github.com/kyverno/kyverno/releases/tag/v1.14.0) 上的 release notes。欢迎一起塑造 Kubernetes 策略管理的未来。

---

## 总结

- **拆分的动因是歧义而非功能**：`ClusterPolicy` 里同一个校验意图有多种写法（pattern、CEL、deny），1.14 的做法是让「一种意图 = 一个 CRD」，校验统一走 CEL。这既是简化，也是与上游 Kubernetes 策略模型的主动对齐。
- **两条执行路径各有权衡**：Kyverno webhook 保留了外部数据、HTTP 调用、后台扫描与报告生态；自动生成的 `ValidatingAdmissionPolicy` 则消除了 webhook 这一跳，把可用性从「控制器活着」变成「API server 活着」。选择取决于你是更需要能力还是更需要韧性。
- **镜像校验值得单独成 CRD**：`ImageValidatingPolicy` 把签名、SBOM、attestation 的验证从通用校验里摘出来，配合 `matchImageReferences` 的 glob/CEL 匹配与专用 CEL 函数，链路比在 `ClusterPolicy` 里写 pattern 清晰得多。
- **升级不需要动存量**：`ClusterPolicy` 完全兼容，1.14 是「增量并轨」而不是破坏性迁移。真正需要提前规划的是：新写的策略从哪一类开始，以及是否要为新策略类型准备例外（`PolicyException`）与报告消费方。
- **最容易踩的坑在例外与失败策略**：`failurePolicy: Ignore` 加上没配好的 `PolicyException`，会让校验在实际故障时静默放行；把例外条件从对象名改成 CEL 表达式后，务必先用 CLI 跑一遍再上集群。
- 一句话：Kyverno 1.14 把「策略该怎么写」的争论收敛成一个答案——CEL，并按职能把 CRD 拆开。
