# Kyverno 1.8 发布

> 原文标题：Kyverno 1.8 released
> 原文链接：https://www.cncf.io/blog/2022/10/24/kyverno-1-8-released/
> 发布日期：2022-10-24

---

## 核心要点

- 新增 `podSecurity` 校验子规则，内部复用 Pod Security Admission 的同一套库，一条 ClusterPolicy 即可在全集群实施 `restricted` profile，并支持 PSA 本身不具备的灵活豁免。
- 通过集成 Sigstore 的 `k8s-manifest-sigstore`，Kyverno 现在能校验 Kubernetes YAML manifest 的签名；配合 `ignoreFields` 可放行 `spec.replicas` 这类允许改动的字段。
- 新增 `cloneList`：单条 generate 规则就能从同一个源 Namespace 按 label 选择性地批量克隆多个 Secret、ConfigMap 等资源。
- Pod 规则的自动生成（autogen）默认开启并写入 `status`，不再需要 feature flag，Flux、ArgoCD 等 GitOps 工具可原样部署策略。
- Helm chart 仓库地址变更为 `ghcr.io/kyverno/charts/kyverno`，`backgroundScan` 容器参数改为布尔值，是升级前必须确认的两处破坏性变更。
- 本版本关闭超过 250 个 issue，引入新 schema 版本 `v2beta1`，示例策略库新增近 40 条、总量约 230 条。

## 导读

Kyverno 1.8 是紧接 1.7 之后的又一次大版本更新，但重点不只在功能数量，更在性能优化与大规模、严格合规环境下的可用性。文章逐条拆解了四个重点特性：Pod Security 集成、YAML manifest 签名校验、多资源克隆，以及让 GitOps 用户受益的规则自动生成转正。对已经用 Kyverno 做准入控制或租户供给的团队，这一版把不少过去要靠自定义策略拼凑的场景变成了原生能力。升级前请务必留意文末两处破坏性变更。

---

继 Kyverno 1.7 之后，Kyverno 团队很自豪地推出 1.8 版本。这一版前进的幅度同样很大：不仅是特性和功能，还包括在严格合规或大规模环境中必需的优化、性能和其他改进。除此之外，团队还投入了大量精力做重构和各项清理工作，让 Kyverno 更干净、更高效，也让后续开发和贡献变得更容易、更快速，最终更易维护。本文会逐一介绍其中最重要的几项特性。

## Kyverno 1.8 的重点新特性

### Pod Security 集成

Kubernetes 的 Pod Security Policy（PSP）的继任者是 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/)，它在 1.23 中默认启用，如今在 1.25 已进入稳定状态。这项新技术实现了一套被称为 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) 的标准。相比 PSP，Pod Security Admission 带来很多好处，但也有一些相当重要的限制。从 1.8 开始，Kyverno 新增了一个名为 `podSecurity` 的 validate 子规则，它在内部使用与 Pod Security Admission 相同的库，但让这些标准的实施变得简单得多，同时提供了 Pod Security Admission 所没有的灵活豁免能力。下面这个例子展示了新的 `podSecurity` 规则如何在整个集群范围内实施 Pod Security Standards 的完整 `restricted` profile。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: podsecurity-restricted
spec:
  background: true
  validationFailureAction: audit
  rules:
  - name: restricted
    match:
      any:
      - resources:
          kinds:
          - Pod
    validate:
      podSecurity:
        level: restricted
        version: latest
```

> 💡 **译注**：为什么 Kyverno 要重新实现一遍 PSA，而不是直接让用户去开 PSA？因为 PSA 的豁免只能在 Namespace 这一层生效，而且不能按资源类型、用户、字段做细粒度区分。Kyverno 复用同一个 `pod-security-admission` 库保证判定结果与上游一致，但把施加入口换成了策略引擎——于是「哪些 Namespace 豁免到 `baseline`、哪些字段允许例外」变成了可审计的策略，而不是集群级配置。

### YAML Manifest 校验

虽然 Kyverno 集成 [Sigstore](https://www.sigstore.dev/) 工具链已有一段时间，提供了[容器镜像签名校验与 attestation 校验](https://kyverno.io/docs/writing-policies/verify-images/)等能力，但 Kyverno 1.8 又往前推了一步：开始支持 Sigstore 的 [manifest 项目](https://github.com/sigstore/k8s-manifest-sigstore)。借助这一集成，Kyverno 现在还能校验 Kubernetes YAML manifest 上的签名，从而像对待容器镜像一样，确保它们没有被篡改。一旦 manifest 用用户自己选择的私钥完成签名，就可以编写一条新的 Kyverno 策略来校验签名，并把已签名（原始）的 manifest 内容与当前内容做对比。下面这条策略校验的是用于签署 Deployment 的密钥。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-manifest-integrity
spec:
  validationFailureAction: audit
  background: true
  rules:
    - name: verify-deployment-allow-replicas
      match:
        any:
        - resources:
            kinds:
              - Deployment
      validate:
        manifests:
          attestors:
          - count: 1
            entries:
            - keys:
                publicKeys: |-
                  -----BEGIN PUBLIC KEY-----
                  MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEStoX3dPCFYFD2uPgTjZOf1I5UFTa
                  1tIu7uoGoyTxJqqEq7K2aqU+vy+aK76uQ5mcllc+TymVtcLk10kcKvb3FQ==
                  -----END PUBLIC KEY-----
          ignoreFields:
          - objects:
            - kind: Deployment
            fields:
            - spec.replicas
```

对 manifest 签名是加固集群安全的好办法，但它也需要一定的灵活性。团队经常需要修改某些字段的取值（此外 Kubernetes 自身有时也需要改）。正因如此，这个新规则类型里提供了一个对象，让你指定在校验 manifest 时忽略哪些字段。在上面的策略中，它给 Deployment 的 replicas 字段开了例外，只允许该字段的值偏离最初签名的内容。

> 💡 **译注**：manifest 签名校验最容易卡住的地方就是「合法漂移」——HPA 会改 `spec.replicas`，各种 controller 会补 `status`、加 annotation。如果不提供 `ignoreFields`，签名校验在真实集群里几乎必然误报，用户很快就会把 `validationFailureAction` 从 enforce 降回 audit。这也是为什么签名类策略通常要先用 audit 跑一段时间，把漂移字段摸清楚再收紧。

### 克隆多个资源

Kyverno 的一大标志性能力，是用简单的方式[生成新的 Kubernetes 资源](https://kyverno.io/docs/writing-policies/generate/)，而不只是做校验或修改（validate/mutate）。我们看到这种基于策略的能力在各类软件团队和用户中得到了大量采用。这种 generate 能力最常见的用例之一，是多租户或 Namespace-as-a-Service 的供给流程。但我们清楚地听到一个反馈：用户需要一次克隆多个资源，而不只是一个。通常，在供给一个新 Namespace 时，交付前需要准备好多种资源，例如 Secret、ConfigMap、自定义资源等。在 Kyverno 1.8 中，我们把这项能力带给了你：现在单条 generate 规则就能以选择性方式，从同一个源 Namespace 克隆多个资源。从下面的策略可以看到，每当有新 Namespace 创建，`staging` Namespace 中所有打了 `allowedToBeClone=true` 标签的 Secret 和 ConfigMap 都会被克隆进新 Namespace。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: provision-namespaces
spec:
  rules:
  - name: sync-secrets-configmaps
    match:
      any:
      - resources:
          kinds:
          - Namespace
    generate:
      namespace: "{{request.object.metadata.name}}"
      synchronize: true
      cloneList:
        namespace: staging
        kinds:
          - v1/Secret
          - v1/ConfigMap
        selector:
          matchLabels:
            allowedToBeCloned: "true"
```

### 对 GitOps 友好的规则自动生成将长期保留

在 1.7 版本中，我们引入了新概念：把 Pod 规则的自动生成结果从 `spec` 移到 `status`，以便更贴合 GitOps 用户的习惯。现在到 1.8，这个特性默认开启，不再需要任何 feature flag，因此使用 Flux、ArgoCD 等主流 GitOps 工具的用户可以直接通过这些工具部署 Kyverno 策略，而不必为了这些变化去小幅调整自己的定义。

> 💡 **译注**：为什么一条自动生成的结果写在 `spec` 里会让 GitOps 工具抓狂？因为 ArgoCD/Flux 判断「集群是否与 Git 一致」靠的是比对 live 对象的 spec。如果控制器不断往 `spec` 里写回自动生成的规则，Git 里的那份声明就永远对不上，界面会一直显示 OutOfSync，甚至触发自我修复循环把控制器写的规则删掉。移到 `status` 是唯一干净的解法：status 属于运行时观测结果，GitOps 不参与比对。

## 其他新增与增强

Kyverno 1.8 的内容太多，很难一次覆盖全部特性，这里再列几项值得注意的。

对于想找 Prometheus 替代方案的用户，新增了 OpenTelemetry 支持。

CLI 现在支持对 generate 策略做测试，与长期存在的 validate、mutate 规则测试能力并齐。

在 JMESPath 方面，我们新增了两个过滤器：`random` 和 `x509_decode`。`random` 让 Kyverno 能够生成随机字符串，而且方式完全可组合、易于使用。`x509_decode` 则允许 Kyverno 解析 PEM 编码的 X509 证书，并基于证书内容做策略判定，非常适合检查证书 subject、过期时间等场景。

本版本对报告系统做了彻底重构，使其更省内存、生成策略报告更快，也更可靠。

随着 Kyverno 的开发速度不断提升，我们陆续新增了许多字段，也改动了一些。Kyverno 1.8 引入了新的 schema 版本 `v2beta1`，这也是我们近期会开始使用的版本，因为它让各类规则类型都全面对齐到最新最好的形态。

在示例策略库方面，新增了近 40 条策略，包括针对 Istio、Linkerd 等常见服务网格、Tekton 等 CI/CD 工具的最佳实践实现等。这让总量达到约 230 条，使 Kyverno 成为[示例数量最多](https://kyverno.io/policies/)的策略引擎，帮助你更快、更容易地上手。

## 潜在的破坏性变更

升级前有两件事需要注意。第一，Helm chart 仓库地址已变更为 `ghcr.io/kyverno/charts/kyverno`，请务必更新你的 Helm 仓库。第二，由于我们重构了 Kyverno 的报告与后台扫描能力，你之前可能传过的 `backgroundScan` 容器参数已改为 `true` 或 `false` 取值，只是简单地开启或关闭后台扫描。

## 结语

与之前几个版本一样，Kyverno 1.8 是一次大版本发布，[关闭了 250 多个 issue](https://github.com/kyverno/kyverno/releases/tag/v1.8.0)。过去几个月里，维护者和贡献者一直在努力为社区带来更多价值，希望你觉得这个版本有用。一如既往，我们热爱这个社区，也希望你在我们的任一渠道上与我们互动。

---

## 总结

- **准入控制能力补齐**：`podSecurity` 子规则把 Pod Security Standards 变成了策略引擎里可审计、可细粒度豁免的规则，而不是只能按 Namespace 粗放开启的集群级开关。
- **供应链校验向下延伸到清单**：容器镜像签名之外，现在还能校验 YAML manifest 本身；`ignoreFields` 是让这项能力在真实集群里可用的关键，否则 HPA 之类的合法改动会造成大量误报。
- **租户供给更实用**：`cloneList` 让「新建 Namespace 后要准备好多个 Secret/ConfigMap」这一高频场景从多条规则收敛成一条，且通过 label selector 控制克隆范围。
- **GitOps 兼容性从实验转正**：autogen 结果写入 `status` 且默认开启，Flux/ArgoCD 用户不再需要为同步状态做额外处理。
- **升级风险点只有两个但必须处理**：Helm 仓库地址换成 `ghcr.io/kyverno/charts/kyverno`，`backgroundScan` 从原先的参数形态改为布尔值。
- 一句话：1.8 的核心不是「多了几个规则类型」，而是把 Kyverno 推到能在严格合规、高规模环境里长期运行的位置——性能、报告系统、schema（`v2beta1`）都在为这个目标让路。
