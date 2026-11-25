# Kyverno 1.11 发布：新增 CEL 子规则、PolicyReport 改为按资源生成

> 原文标题：Kyverno release 1.11
> 原文链接：https://www.cncf.io/blog/2023/11/23/kyverno-release-1-11/
> 发布日期：2023-11-23
> 原文作者：Shuting Zhao

---

## 核心要点

- Kyverno 1.11 开发周期约五个月，经历 8 个预发布版本、合并超过 500 个 PR，是本年度改动最集中的一次发布。
- 新增 `validate.cel` 子规则，用 CEL（Common Expression Language）表达式做资源校验，并可直接生成 Kubernetes ValidatingAdmissionPolicy 及其 binding。
- PolicyReport 从「按命名空间、按策略分组」改为**每个资源一份**，随资源删除而删除；AdmissionReport 与 BackgroundScanReport 变成一次性资源，聚合后立即回收，缓解大集群 etcd 压力。
- 镜像校验补齐 Cosign 2.0：Tlogs 与 SCT 默认校验，新增基于 TTL 的校验结果缓存，并完整支持私有 Sigstore 部署。
- 清理能力新增保留标签 `cleanup.kyverno.io/ttl`，不再依赖 CronJob；PolicyExceptions 与 Cleanup 策略从 alpha 晋级 beta，前者默认启用。
- 安全方面完成 fuzzing 审计与第三方评审，披露高危漏洞 CVE-2023-47630，另在未发布代码中修复 4 个 CVE。

## 导读

这是一篇版本发布说明，回答「1.11 到底改了什么、升级时要注意什么」。改动集中在三块：策略语言（引入 CEL）、报告模型（PolicyReport 变成按资源生成）、供应链校验（Cosign 2.0 与 Notary 的 OCI 1.1 attestation）。其中报告模型的改动直接影响 etcd 容量，是与大集群运维关系最紧密的一项。文末还列出了「从 1.10 升级且用 cosign 校验镜像」这一必读注意事项，以及两个不在 1.11.0 里、但同时发布的新子项目 Kyverno JSON 与 Chainsaw。

---

Kyverno 团队很高兴地宣布新版本 Kyverno v1.11 发布！这次发布的开发周期约五个月，包含 8 个预发布版本，合并了超过 500 个 pull request，对 Kyverno 来说是一个重要的里程碑。我们对取得的进展感到非常自豪，也迫不及待想让你体验 Kyverno 1.11 里的这些新东西。

## 新特性

### 支持 ValidatingAdmissionPolicy

Kyverno 1.11 引入了新的子规则 `validate.cel`。这种子规则类型允许用户使用 [Common Expression Language](https://github.com/google/cel-spec)（CEL）表达式来校验资源。CEL 最早由 Kubernetes 引入用于 CustomResourceDefinition 的校验规则，现在也被 [Kubernetes ValidatingAdmissionPolicies](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) 使用。

例如，下面这条策略确保 Deployment 的副本数小于 4：

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: check-deployment-replicas
spec:
  validationFailureAction: Enforce
  background: false
  rules:
    - name: check-deployment-replicas
      match:
        any:
        - resources:
            kinds:
              - Deployment
      validate:
        cel:
          expressions:
            - expression: "object.spec.replicas < 4"
              message:  "Deployment spec.replicas must be less than 4."
```

可以从上面这条 Kyverno 策略生成 Kubernetes ValidatingAdmissionPolicy 及其 binding。有了这个能力，Kyverno 现在能为 Kubernetes ValidatingAdmissionPolicy 提供完整的策略管理，包括通过命令行（CLI）把 ValidatingAdmissionPolicy 应用到资源上，以及为它们获取 PolicyReport。

> 💡 **译注**：这里的关键不是「多了一种写策略的语法」，而是 CEL 是 Kubernetes 原生 ValidatingAdmissionPolicy 采用的同一门语言。说话方式一致，Kyverno 策略与原生 VAP 之间就能互相转换——先在一个地方写好规则，再按集群所处的 Kubernetes 版本决定用哪种载体落地，不必维护两套逻辑，也不必等集群升级才能用上新语义。

### PolicyReport 增强

在之前的版本里，PolicyReport 是按命名空间、按策略生成并分组的，AdmissionReport 与 BackgroundScanReport 会留在集群中以便后续处理。但这给大集群带来了问题：它导致 etcd 中的资源过载。

从 Kyverno 1.11 开始，每个资源都会单独创建一份 PolicyReport，并在对应资源被删除时自动删除。为了避免每条结果里重复携带元数据，报告中的 **scope** 字段被用来指明资源信息。此外，AdmissionReport 与 BackgroundScanReport 现在被视为一次性（ephemeral）资源，一旦被聚合进最终报告就会被清理掉。下面是一段 PolicyReport 的示例：

```yaml
apiVersion: wgpolicyk8s.io/v1alpha2
kind: PolicyReport
metadata:
  name: 0f8f65db-3bfa-4178-af8d-d66fc765b17e
  namespace: default
  ownerReferences:
  - apiVersion: v1
    kind: Service
    name: kubernetes
    uid: 0f8f65db-3bfa-4178-af8d-d66fc765b17e
results:
- category: Networking
  message: validation rule 'disallow-LoadBalancer' passed.
  policy: disallow-loadbalancer-service
  result: pass
  rule: disallow-LoadBalancer
  source: kyverno
  ......
scope:
  apiVersion: v1
  kind: Service
  name: kubernetes
  namespace: default
  uid: 0f8f65db-3bfa-4178-af8d-d66fc765b17e
summary:
  pass: 1
  ......
```

报告的生成与回收大致是这个流程：

{{< figure src="/images/posts/cncf/612-kyverno-release-1-11/01-policyreport-aggregation.svg"
    caption="1.11 的报告链路：AdmissionReport 与 BackgroundScanReport 作为一次性中间产物存在，被聚合器合并成「每资源一份」的 PolicyReport 后即被回收，最终只留一份随资源生命周期存活的对象。" >}}

> 💡 **译注**：注意 `ownerReferences` 指向了被检查的资源本身。这意味着 PolicyReport 的清理不需要额外的定时任务或控制器去扫——Kubernetes 的垃圾回收机制会跟着资源一起把它删掉。这正是「报告数量与资源数量同为 O(n)、而不是命名空间数 × 策略数」的实现方式，也是它能缓解 etcd 压力的原因。

### Notary 更新

Kyverno 1.11 增加了使用 Notary 验证 OCI 1.1 attestation 的支持。下面这条策略会验证 sbom/cyclone-dx attestation 上的签名，并检查 SBOM 中所有组件的许可证版本是否为 GPL-3.0：

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: check-image-attestation
spec:
  validationFailureAction: Enforce
  webhookTimeoutSeconds: 30
  failurePolicy: Fail
  rules:
    - name: verify-attestation-notary
      match:
        any:
        - resources:
            kinds:
              - Pod
      context:
      - name: keys
        configMap:
          name: keys
          namespace: kyverno
      verifyImages:
      - type: Notary
        imageReferences:
          - "ghcr.io/kyverno/test-verify-image*"
        attestations:
          - type: sbom/cyclone-dx
            attestors:
            - entries:
              - certificates:
                  cert: |-
                    -----BEGIN CERTIFICATE-----
                    <snip>
                    -----END CERTIFICATE-----
            conditions:
            - all:
              - key: "{{ components[].licenses[].expression }}"
                operator: AllIn
                value: ["GPL-3.0"]
```

### 支持 Cosign 2.0

Kyverno 1.11 还增加了对 Cosign 2.0 的支持，Cosign 2.0 中的所有行为变更在 Kyverno 中都得到了支持。Tlogs 与 SCT 现在默认会被校验，可以通过策略中的 `rekor.ignoreTlogs` 与 `ctlog.IgnoreSCT` 属性关闭。现在可以在策略里直接指定 Rekor 公钥与 ctlog 公钥，从而在不配置 Sigstore TUF、也不需要传 Rekor URL 的情况下校验 Tlog 与 SCT 的时间戳。

对私有 Sigstore 部署的完整支持也已加入。只要在 Kyverno 部署或 Helm chart 中传入 TUF root 与 mirror，就能使用私有 Sigstore 部署。

### 镜像校验缓存

镜像校验需要多次网络调用，可能相当耗时。我们为镜像校验加了缓存，会缓存成功的校验结果。这是一个基于 TTL 的缓存，缓存大小与 TTL 都可以在部署中配置。

*注意：从 Kyverno v1.10 升级到 v1.11 的用户，如果在策略中使用 cosign 做镜像校验，且当初签名时没有使用 Rekor，就必须在策略中通过 **rekor.ignoreTlogs** 和 **ctlog.IgnoreSCT** 字段显式关闭 Tlogs 与 SCT 校验。*

> 💡 **译注**：为什么要显式关闭，而不能自动判断？因为「签名时没用 Rekor」这个事实不会体现在镜像里——透明日志的存在与否属于 sigstore 服务端的配置状态。Kyverno 只能按策略声明去校验，默认从严（要求 Tlog 与 SCT 都在），于是升级后原本能通过的镜像会突然校验失败。这条注意事项是升级路径上最容易踩的坑。

### 通过 TTL 标签清理

清理能力在 Kyverno 1.9 通过 cleanup 类型的策略引入。本次发布带来另一种清理资源的方式：使用保留的 time-to-live（TTL）标签 `cleanup.kyverno.io/ttl`。把这个标签加到任意资源上（并授予 Kyverno 相应权限），资源就会在指定时间被删除。在这个版本中，cleanup 策略不再依赖 CronJob 来执行。

例如，下面这个 Pod 创建后会被 Kyverno 在两分钟后清理，且无需存在任何 cleanup 策略：

```yaml
apiVersion: v1
kind: Pod
metadata:
  labels:
    cleanup.kyverno.io/ttl: 2m
  name: foo
spec:
  containers:
  - args:
    - sleep
    - 1d
    image: busybox:1.35
    name: foo
```

因为这是一个标签，就有机会围绕它串联 Kyverno 的其他能力。例如，可以用 Kyverno 的 mutate 规则把该标签赋给匹配的资源；可以写一条 validate 规则，禁止 `infra-ops` 组的用户把该标签加到某些命名空间的资源上；或者让 Kyverno 在生成新资源时把该标签写进资源定义里。

### CLI 重构与新的测试 schema

在 Kyverno 1.11 中，我们大幅改进了 CLI，提升了稳定性与易用性。Kyverno `test` 命令引入了新的测试清单 schema，现在你可以校验 `test.yaml`，并在执行过程中获得有用的错误报告。下面是 `test.yaml` 的一段示例，以及执行结果中显示的一个错误：

```yaml
apiVerion: cli.kyverno.io/v1alpha1
kind: Test
metadata:
  name: mytest
policies:
- policy.yaml
resources:
- pod.yaml
results:
- policy: evil-policy-match-foreign-pods
  rule: evil-validatio
  resource: nginx
  status: pass
```

```
$ kubectl-kyverno test ./scratch/cli
No test yamls available
Test errors:
    failed to load test file (json: cannot unmarshal array into Go value of type api.Test)
```

此外，我们为 Kyverno CLI 增加了三个新命令：`create`、`docs`，以及一个实验性的 `fix`。`create` 命令用于创建 Kyverno CLI 可用的各种资源，包括 `test.yaml` 和 `test` 命令使用的 values 文件。有了 `fix` 命令，你可以方便地修复问题，确保 Kyverno 资源保持最新并经过优化。`docs` 命令则能自动生成 Kyverno CLI 的完整文档，让用户更容易获取所需信息、跟上 CLI 的全部能力。

### 其他新增内容

与以往的次版本发布一样，部分特性进入了下一阶段。PolicyExceptions 与 Cleanup 策略从 alpha 晋级到 beta 状态，PolicyExceptions 在 1.11 中默认启用。

Kyverno CLI 现在可以通过 [GitHub Action](https://github.com/kyverno/action-install-cli) 安装，目前支持 GitHub 提供的 Linux、macOS 与 Windows 环境。

## Kyverno JSON

Kyverno JSON 虽然不属于 1.11.0 的一部分，但 Kyverno 团队同时发布了一个新的子项目：它把 Kyverno 扩展到 Kubernetes 之外。现在，平台工程团队可以用 Kyverno 的声明式策略校验任意 JSON payload，包括 Terraform 文件、Dockerfile、云配置以及服务授权请求。

Kyverno JSON 可以作为 CLI、Golang API，或带 REST API 的 Web 服务来使用。更多内容见：<https://www.cncf.io/blog/2023/11/06/kyverno-expands-beyond-kubernetes/>。

## Kyverno Chainsaw

另一个同时发布的子项目是 Kyverno Chainsaw，一个面向 Kubernetes 控制器的端到端声明式测试工具。Chainsaw 源于一个真实需求：在持续集成环境中测试 Kyverno 控制器与策略行为。详情见：<https://kyverno.github.io/chainsaw/>。

## 安全加固

除了上述特性、增强与修复之外，Kyverno 项目还完成了一次 [fuzzing 安全审计](https://kyverno.io/blog/2023/09/06/kyverno-completes-fuzzing-security-audit/)，并在进行一轮彻底的第三方安全评审。这轮评审与 [CNCF](https://www.cncf.io/)、[Ada Logics](https://adalogics.com/)、[OSTIF](https://ostif.org/) 合作开展。

评审暴露了一个高危漏洞 [CVE-2023-47630](https://nvd.nist.gov/vuln/detail/CVE-2023-47630)，涉及用户可能拉取到来自被入侵仓库的不安全镜像。此外，在未发布的代码（即 main 分支）中发现了 4 个 CVE：[CVE-2023-42813](https://nvd.nist.gov/vuln/detail/CVE-2023-42813)、[CVE-2023-42814](https://nvd.nist.gov/vuln/detail/CVE-2023-42814)、[CVE-2023-42815](https://nvd.nist.gov/vuln/detail/CVE-2023-42815)、[CVE-2023-42816](https://nvd.nist.gov/vuln/detail/CVE-2023-42816)，攻击者可能通过利用 Notary 校验器导致 Kyverno 拒绝服务。

## 结语

Kyverno 1.11 来了，我们向所有让这次发布成为可能的贡献者表示衷心感谢！这个版本塞满了令人兴奋的新特性与改进，我们迫不及待想让你上手试试。完整的功能、变更与修复列表，请见 [GitHub 上的 release notes](https://github.com/kyverno/kyverno/releases/tag/v1.11.0)。

欢迎加入 Kubernetes Slack 上的社区、参加我们的社区会议、在 Twitter 上与我们交流。感谢你的支持，我们非常期待看到你用 Kyverno 1.11 做出什么了不起的事情！

---

## 总结

- **策略语言走向标准化**：`validate.cel` 让 Kyverno 与 Kubernetes 原生 ValidatingAdmissionPolicy 共用 CEL，策略可以在两套载体之间互相生成，这是 1.11 最有长期价值的一项改动。
- **报告模型是升级重点**：PolicyReport 变成「每资源一份 + ownerReferences 级联删除」，中间态报告一次性化。大集群里这能显著降低 etcd 对象数与体积，但依赖 PolicyReport 做聚合查询的下游工具需要适配新的 `scope` 字段与更细的粒度。
- **供应链校验默认更严**：Cosign 2.0 支持带来「Tlogs 与 SCT 默认校验」的行为变更，从 1.10 升级且签名时未用 Rekor 的用户必须显式设置 `rekor.ignoreTlogs` 与 `ctlog.IgnoreSCT`，否则校验会失败。
- **清理与准入都更轻**：TTL 标签把资源自清理变成一个纯声明式的标签，摆脱了对 CronJob 的依赖；配合 validate 规则还能限制谁能打这个标签。
- **边界提醒**：Kyverno JSON 与 Chainsaw 是同期发布的新子项目，不属于 1.11.0，升级不会带来它们；而 4 个 CVE 位于 main 分支的未发布代码中，对已发布版本用户不构成影响。
