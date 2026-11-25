# Kyverno 1.10 预发布公告

> 原文标题：Announcing the Kyverno 1.10 Pre-Release
> 原文链接：https://www.cncf.io/blog/2023/04/18/announcing-the-kyverno-1-10-pre-release/
> 发布日期：2023-04-18

---

## 核心要点

- Kyverno 1.10 预发布，合并了**近 400 个 pull request**，是项目历史上规模最大的版本之一。
- 核心变化是**控制器拆分**：validation、mutation、generation、报表被拆成各自独立的控制器，可以按需部署、独立扩缩容、单独授予权限。
- 新增 **Notary v2 格式的镜像签名验证**，写法与已有的 Cosign 签名验证同等简单，后续会继续扩展支持范围。
- 现在可以调用**任意 Kubernetes Service**（只要返回 JSON），并支持发送 POST 请求，把 Kubernetes 之外的系统纳入策略决策。
- 过去 24 个月 GitHub star 从 **832 增至 3733**（+350%），下载量突破 **15 亿次**。
- mutation 与 generation 双双重构：存量资源的 mutation 支持 context 变量与 preconditions；generation 产出的资源会随触发条件消失而自动回收。

## 导读

这是一份版本预发布说明，重点不在「加了几个功能」，而在解释 Kyverno 为什么要从「一个二进制干所有事」转向「按功能拆成多个控制器」——这决定了它能否在大集群里只部署需要的那部分，并按最小权限授权。四个新特性里最有分量的两个是 Notary v2 签名验证（把镜像供应链的另一种事实标准接进来）和对任意 Kubernetes Service 的调用（把策略决策的输入从 API server 扩展到集群内的其他系统）。下文逐条给出改动动机与示例。

---

Kyverno 是一个为 Kubernetes 构建的策略引擎，用来加固并自动化 Kubernetes 配置。在 Kubernetes 里，策略是管理其他资源之配置与运行时行为的配置。Kubernetes 的声明式配置管理系统很强大，但也可能很难管理。Kyverno 用 Kubernetes 原生的策略与报表来解决这个痛点。

过去 24 个月里，Kyverno 项目的 GitHub star 数从 832 增长到 3733，增幅 350%，下载量突破 15 亿次，在 Kubernetes 社区与生态中获得了大量采用。

Kyverno 团队很自豪地宣布 Kyverno 1.10 预发布——这是 Kyverno 历史上最大的版本之一。从重要的新功能到重构与增强，内容非常多。

## Kyverno 1.10 的关键新功能

### 通过控制器拆分改进可扩展性

Kyverno 是为 Kubernetes 设计的功能最丰富的策略引擎。校验（validation）、变更（mutation）、生成（generation）以及更多特性让 Kyverno 成为一个极其多面的工具。到目前为止，这些功能大部分都被塞进同一个二进制、跑在同一个 Deployment 里。这让扩缩容和细粒度权限都变得困难，而且我们不断从用户那里听到：他们可能只想用 Kyverno 的某一个方面。现在在 Kyverno 1.10 中，我们把 Kyverno 按主要功能块拆成了独立的控制器，你可以自行选择部署哪些部分，并独立扩缩容。

{{< figure src="/images/posts/cncf/376-announcing-the-kyverno-1-10-pre-release/01-controller-split.svg"
    caption="Kyverno 从单一二进制改为按功能拆分的多个控制器：部署粒度、扩缩容粒度、RBAC 粒度三者同时变细。" >}}

> 💡 **译注**：为什么「拆控制器」会被放在新功能之前讲？因为单一 Deployment 带来的是三个绑在一起的问题：一是资源，报表这种周期性全量扫描的负载和校验这种在准入链路上的负载混在同一份副本里，扩谁都会连带扩另一个；二是权限，Kyverno 需要读取大量资源类型，全部塞进一个 ServiceAccount 就只能一次授全套权限；三是可用性，准入 webhook 是集群的关键路径，而报表控制器出问题不该影响它。拆开之后这三件事各自独立，代价是部署清单变多、运维复杂度上升——这也是为什么作者把它当成「架构层面的大版本」而不是功能叠加。

### Notary 支持

Kyverno 很早就采用了 Sigstore 的 Cosign，并获得了大量采用。但 CNCF 的 Notary 项目对镜像签名与工件提出了略有不同的做法。

Kyverno 1.10 增加了对以 Notary v2 格式验证镜像签名的初步支持，并计划扩展支持范围。以 Notary 格式验证镜像签名，和验证 Cosign 签名一样简单直观。

```
apiVersion: kyverno.io/v2beta1
kind: ClusterPolicy
metadata:
  name: check-image-notary
spec:
  validationFailureAction: Enforce
  webhookTimeoutSeconds: 30
  failurePolicy: Fail  
  rules:
    - name: verify-signature-notary
      match:
        any:
        - resources:
            kinds:
              - Pod
      verifyImages:
      - type: NotaryV2
        imageReferences:
        - "jimnotarytest.azurecr.io/jim/net-monitor*"
        attestors:
        - count: 1
          entries:
          - certificates:
              cert: |-
                -----BEGIN CERTIFICATE-----
                <snip>
                -----END CERTIFICATE-----
```

> 💡 **译注**：为什么要同时支持 Cosign 和 Notary v2？因为签名格式决定了验证器能读什么：镜像在仓库里存的是 `sha256` 摘要加上一份签名工件，Cosign 与 Notary v2 对这份工件的存放位置和信任根（keyless / 证书 / 公钥）定义不同。已经用 Notary 签名的组织如果换用 Kyverno，不必重签整个镜像仓库，只要在策略里把 `type` 写成 `NotaryV2`——这就是「多支持一种格式」在落地时的真实价值。

### 通过 Service 调用扩展 Kyverno

在以前的 Kyverno 版本中，我们支持调用 Kubernetes API server，这对于根据请求中可能没有的信息来对资源做决策很有用。这让大量新场景成为可能，但我们持续听到用户说：有时候需要咨询 Kubernetes 之外的额外系统，而把这些数据复制成 Kubernetes API 资源并不总是可行。从 Kyverno 1.10 开始，你将能够调用**任意** Kubernetes Service（只要它返回 JSON），甚至可以发送 POST 请求。在你需要调用另一个应用、把请求的相关数据传过去以决定采取什么动作的场景里，这会非常有用。

### mutation 与 generation 重构

Kyverno 从很早开始就有丰富的 mutation 支持。除了对进入 API server 的请求做 mutation，它还有一种其他准入控制器没有的独特能力：可以 mutation 与请求中**不同**的资源。另一项标志性能力是 generation 特性，允许它基于策略创建全新的 Kubernetes 资源。这两个方向都做了大量重要工作，让它们更健壮、也更通用。例如，针对存量资源的 mutation 现在支持 context 变量以及 preconditions，让你能精确锁定要作用的存量资源；而经典的 generation 现在会把触发本次生成的那个资源纳入生成资源的生命周期。举例来说，如果你愿意，当一个 Namespace 上的标签（该标签是某资源生成时匹配条件的一部分）被移除，Kyverno 就能自动删除由它生成的那个资源，无需任何人工介入。

### 结语

合并了近 400 个 pull request，Kyverno 1.10 是我们规模最大的版本之一，几乎每个方向都有所改进。装上试一试，并告诉我们它在你那里表现如何。

---

## 总结

- 这个版本的主线是**结构而非功能**：把单一大二进制拆成按功能划分的控制器，换来按需部署、独立扩缩容和细粒度 RBAC 三个能力。
- Notary v2 支持目前是「初步」的，配置里用 `type: NotaryV2` 切换；已有 Cosign 策略不受影响，两种签名可以并存。
- 对任意 Kubernetes Service 的调用把策略输入从「请求本身 + API server 状态」扩展到「集群内任意 JSON 服务」，这也意味着准入链路的延迟和可用性从此与外部服务绑定，`webhookTimeoutSeconds` 与 `failurePolicy` 必须显式设计。
- mutation 的 preconditions / context 变量与 generation 的生命周期联动，解决的是同一类问题：策略作用范围要能表达「只在满足条件时」，而不是一刀切。
- 预发布（pre-release）意味着接口仍可能微调，`kyverno.io/v2beta1` 这类 API 版本在上正式版前值得再核对一次。

