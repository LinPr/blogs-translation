# Kyverno 1.10 发布

> 原文标题：Kyverno 1.10 released
> 原文链接：https://www.cncf.io/blog/2023/05/31/kyverno-1-10-released/
> 发布日期：2023-05-31

---

## 核心要点

- Kyverno 1.10 从立项到发布约 **4 个月**，经过 4 个预发布版本、合并近 **500 个 PR**，是项目历史上规模最大的版本之一。
- 架构上把原本装在单个容器里的能力拆成四个独立 Deployment：Admission、Reports、Background、Cleanup Controller，其中**只有 Admission Controller 是必装的**。
- 新增外部服务调用（`apiCall` 支持 POST 到集群内服务并校验证书）、CNCF Notary 镜像签名校验（`verifyImages` 新增 `type: Notary|Cosign`）。
- generate 规则大改：触发器与生成资源可共享同一 sync 生命周期、支持 DELETE 触发与子资源触发、规则创建时前置权限检查。
- 破坏性变更：Helm chart 从 **v2 升到 v3 且不支持直接升级**，官方建议 backup → uninstall → reinstall → restore。

## 导读

这是一篇版本发布公告，但含金量在架构变化而不在功能清单。Kyverno 1.10 做了一件对策略引擎来说相当关键的事：把「一个 Pod 干所有事」的单体部署拆成四个可独立开关、独立扩缩容的控制器，同时把策略能力从「只能查 Kubernetes API」扩展到「可以调用集群内任意服务」。文章逐项交代了新特性、增强项，以及那些会让人升级失败的破坏性变更——对正在用 Kyverno 的集群管理员来说，最后一节比前面几节更该先读。

Kyverno 团队很高兴宣布 Kyverno 1.10 发布。从版本号看这是个 minor release，但在其他所有意义上它都是 major release。这个版本打磨了约四个月，经过 4 个预发布版本、合并近 500 个 PR，是项目历史上规模最大的发布之一，带来了大量呼声很高的新特性和数量惊人的修复与改进。它同时也引入了一些破坏性变更，所以请务必通读全文。我们已经等不及让你看看里面有什么了，开始吧！

## Kyverno 1.10 的关键新特性

Kyverno 1.10 包含若干重要的新特性，包括把 Kyverno 拆成更小的部件、外部服务调用、Notary 支持，以及对 generate 规则的大幅重构。

### 通过服务拆分提升可扩展性

在之前的 Kyverno 版本里，除了 cleanup controller（1.9 引入）之外的所有东西都打包在同一个容器里。这在早期是合理的，但随着 Kyverno 的能力和复杂度增长，单 Deployment 模型已经不够用了。用户也希望只安装自己需要的部分，而不是把其余东西一起带上。从 Kyverno 1.10 开始，Kyverno 的主要能力被拆分成独立的 Deployment，让你可以按需开关。拆分后的样子如下：

{{< figure src="/images/posts/cncf/414-kyverno-1-10-released/01-controllers.svg"
    caption="Kyverno 1.10 的四个控制器：Admission Controller 处理 webhook 请求与策略校验，Reports Controller 负责 Policy Reports，Background Controller 处理 generate 与存量资源的 mutate，Cleanup Controller 执行清理策略。" >}}

Kyverno 的四个主要组件及其核心职责如下：

- **Admission Controller**：Kyverno 的心脏。它接收并处理来自 Kubernetes API server 的 webhook 请求，负责 validate、mutate、verifyImages 三类规则以及 Policy Exceptions，同时也承担对策略本身的大部分校验。它是 Kyverno **唯一必需**、必须安装的组件。
- **Reports Controller**：负责处理 Kyverno 的 Policy Reports，包括执行背景扫描（background reporting scan）。
- **Background Controller**：别和背景扫描搞混。它处理所有 generate 规则，以及那些会作用于存量资源的 mutate 规则（这些都在后台发生）。
- **Cleanup Controller**：按 cleanup 策略处理所有清理任务。

> 💡 **译注**：为什么这次拆分值得单独一节？因为 Kyverno 是跑在准入路径上的组件——Admission Controller 一旦不可用，集群里所有匹配 webhook 的创建/更新请求都会被卡住或放行失败。把背景扫描、generate、cleanup 这些「可以慢一点」的职责拆出去之后，扩缩容和故障域就分开了：给 Admission Controller 更多副本只为扛 webhook 峰值，Reports Controller 则按扫描量单独调，不必互相绑架。这也是 Helm chart 必须重写（v2 → v3）的根因。

由于 Kyverno 现在被拆分成独立的控制器，每个控制器都可以独立扩缩容——尽管它们各自对扩缩容的处理能力并不相同。我们建议阅读[高可用页面](https://kyverno.io/docs/high-availability/)，了解这些控制器的内部细节，以及每个控制器的扩缩容与可用性是如何处理的。

### 通过外部服务调用获得可扩展性

Kyverno 已经能够在做策略决策时从外部来源收集数据，例如从 Kubernetes API、OCI 镜像仓库和 ConfigMap。但呼声最高的需求之一是：出于同样的原因，让它能调用 Kubernetes API server 之外的服务。很高兴地告诉大家，从 Kyverno 1.10 开始，这个功能有了！它很新，目前还有一定限制（这样我们能先了解大家打算怎么用它），但它允许对集群内的另一个服务发起 GET 和 POST 请求，并可以指定 CA 证书包来建立对 HTTPS 服务端的信任。示例如下：

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: check-namespaces      
spec:
  validationFailureAction: Enforce
  rules:
  - name: call-extension
    match:
      any:
      - resources:
          kinds:
          - ConfigMap
    context:
    - name: result
      apiCall:
        method: POST
        data:
        - key: somekey
          value: "{{ somevariable }}"
        service:
          url: http://sample.myservice/someendpoint
          caBundle: |-
            -----BEGIN CERTIFICATE-----
            <snip>
            -----END CERTIFICATE-----                        
    validate:
      message: "This shall not pass due to item {{ fookey}}"
      deny:
        conditions:
          all:
          - key: "{{ result.allowed }}"
            operator: Equals
            value: false
```

顺便说一句，除了向外部服务发起 POST 调用，我们还增强了已有的 `apiCall` context 变量，使其能向 Kubernetes API 发起 POST，从而可以[做这样的事](https://kyverno.io/policies/other/check-subjectaccessreview/check-subjectaccessreview/)：提交一个 [SubjectAccessReview](https://kubernetes.io/docs/reference/kubernetes-api/authorization-resources/subject-access-review-v1/)，让权限评估变得容易得多。

### 借助 CNCF Notary 实现软件供应链安全

[Notary 项目](https://notaryproject.dev/)和 Sigstore 一样，致力于通过 OCI 镜像签名解决软件供应链安全问题。Notary 目前处于第二版，它与 Sigstore 的差异在于使用 OCI artifact 存储镜像签名。Kyverno 支持校验 Sigstore 的 Cosign 项目的签名与 attestation 已经有一段时间了，但我们希望也支持 Notary，这样无论你用什么技术给镜像签名，Kyverno 都能配合。

从 Kyverno 1.10 开始，我们给 verifyImages 规则新增了一个 `type` 字段，让你可以指定签名方是 `Notary` 还是 `Cosign`。示例如下：

```yaml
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
      - type: Notary
        imageReferences:
        - "mytest.azurecr.io/user/net-monitor:v1"
        attestors:
        - count: 1
          entries:
          - certificates:
              cert: |-
                -----BEGIN CERTIFICATE-----
                <snip>
                -----END CERTIFICATE-----
```

虽然这个新增能力只支持简单的 Notary 校验，但如果你在使用扩展能力时需要调用外部服务，可以用前面介绍的外部服务调用特性。

### generate 规则重构

尽管 generate 规则早就是 Kyverno 的基石，我们还是对它做了一次大改造，以增加新功能、修复问题、改善用户体验，并整体上给它做一次大整容。具体来说，generate 规则中一个经常被要求的新特性是：让触发资源与被生成资源共享同一个 synchronize 生命周期。用户告诉我们，他们希望能在 sync 开启的情况下删除或修改触发器，并让这个动作影响到由该触发器生成的资源。这在 Kyverno 1.10 里已经实现，对 generate 规则被高频使用的多租户场景会很有帮助。

不过我们没有就此打住。我们还新增了在 DELETE 请求上触发、在子资源上触发，以及在创建 generate 规则时前置执行权限检查等能力——后者能帮你在忘记加权限时避免后续的失败。这些特性和更多内容都可以在 Kyverno 1.10 的 generate 规则中找到。我们也必须做出一些艰难的决定，导致了几处破坏性变更，所以如果你是 generate 规则的用户，请仔细阅读 release notes。虽然下面会谈到升级，但我们强烈建议把这些规则从集群里移除再重新引入（至少在一个测试集群里做一遍），好让 Kyverno 校验 1.10 生效的新限制。

## 其他新增与增强

Kyverno 1.10 里还有大量其他新增与增强，我们无法一一覆盖，下面是最值得注意的几项。

现在可以直接在 `match` 和 `exclude` 块中指定 operations，从而不再需要 precondition。这个增强可以简化规则：比如把原来写在 precondition 里、用于匹配 `CREATE` 的条件上移到 `match` 块。如果你想基于 `DELETE` 操作生成资源，也必须用这种方式指定 operations。

```yaml
match:
  any:
  - resources:
      kinds: 
      - Service
      operations:
      - CREATE
```

Policy Exceptions 在 1.10 中得到增强，新增了对背景扫描的支持（当你消费 Policy Report、希望某个 fail 结果消失时很有用），以及 `ruleNames[]` 字段支持通配符。后者在一条策略里有多个同前缀规则时会很方便。

Kyverno 1.10 对 Policy Reports 做了若干重要增强，显著提升了性能、缩短了报表聚合时间、降低了资源消耗。另一个可能让部分用户欢呼的增强是：在生成报表时，背景扫描现在会**默认**（当然可配置）考虑 Kyverno 的资源过滤器。所以如果你在[资源过滤器](https://kyverno.io/docs/installation/customization/#resource-filters)里排除了某个 Namespace，那么来自背景扫描的报表默认也不会再为它出现。

Context 变量现在改为惰性求值（JIT），这意味着 precondition 不通过时不会再有规则失败。变量常用于条件中，因此它们会沿用这些条件已有的熔断机制。这还应该能减少那些并不总是需要变量的规则中的 API 调用。

说到条件，现在新增了一个 `message` 字段，可以在 Kyverno 中所有使用条件的地方使用，它允许你把该字段的内容追加到 Kyverno 返回的消息响应里。这在 verifyImages 规则中尤其方便——可以把 attestation 校验失败的原因精确收敛到具体某一个条件。如果有多个条件，它们会互相追加。确实很方便。

Kyverno 1.10 新增了三个 JMESPath 过滤器：`image_normalize()`、`trim_prefix()` 和 `to_boolean()`，另外对已有过滤器也做了一些增强。其中值得点出的两项是：`sum()` 过滤器现在可以对内存这类 quantity 求和，这在累加 Pod 中所有内存 request、以判断它是否应该被允许时很有价值；`x509_decode()` 过滤器现在支持解码 Certificate Signing Request，如果你使用该 API，就可以施加额外的安全检查。

最后，本次发布大幅刷新并改进了文档与策略库。不仅如此，策略库中的所有 Kyverno 策略现在都能在 [Artifact Hub](https://artifacthub.io/packages/search?kind=15&sort=relevance&page=1) 上找到，这让 Kyverno 策略成为目前第四大 artifact 类型。

## 可能破坏兼容性的变更

如你所见，Kyverno 1.10 为你准备了一些确实出色的特性与增强，但要做到这些、再加上我们没在这里覆盖的数百个修复，意味着我们必须做出一些重要决定。我们希望提前让你知道这些破坏性变更，以免出现意外。

首先，由于拆分工作，Kyverno 的 Helm chart 基本上必须重写。这体现为主版本号从 2 增加到 3。因此从 chart v2 没有直接升级路径，尝试这么做会被默认阻止。我们在这里写了 Helm 升级与迁移指南（[链接](https://github.com/kyverno/kyverno/blob/release-1.10/charts/kyverno/README.md#migrating-from-v2-to-v3)），强烈建议仔细读一遍。虽然我们每次发布也会提供 YAML manifest，但那里同样不支持直接升级。简而言之，处理这个版本时我们建议采用 backup → uninstall → reinstall → restore 的方式，具体细节见那篇文档。

对于匹配了某些类型子资源（如 `PodExecOptions`）的规则，你需要改用它们的规范格式，例如 `Pod/exec`。这个改动很简单，而且如果你用另一种写法创建，Kyverno 会提示你。

最后，由于本次发布中我们整理了 generate 规则的大量 issue，我们必须再加一些护栏来确保正确的用户体验。有些字段现在不再支持定义变量，另一些字段在规则创建后可能不可变，还有几个字段现在变为必填而以前不是。对于最后这一点，我们尽量把它限制在「策略是新出现的」情况，而不是集群里已经存在的策略。

关于这些破坏性变更以及其他变更，请仔细阅读（是的，抱歉，很长的）release notes：[这里](https://github.com/kyverno/kyverno/releases)。

## 结语

如你所见，Kyverno 1.10 是个相当有分量的版本。在大约四个月、接近 500 个 PR 之后，Kyverno 社区带来了数量巨大的改动。如果你是参与其中的众多贡献者之一，衷心感谢你的所有工作！希望上面这些内容让你有冲动亲自试试 1.10。欢迎来 [Kubernetes Slack](https://kyverno.io/community/#slack-channel) 的 Kyverno 频道和我们交流，参加我们的[社区会议](https://kyverno.io/community/#community-meetings)，或者直接在 [Twitter](https://twitter.com/kyverno) 上找我们。

如果你已经是 Kyverno 的使用者，欢迎通过更新[这里的](https://github.com/kyverno/kyverno/blob/main/ADOPTERS.md) Adopters 表单，注册成为官方 adopter。

## 总结

- **这是一个架构版本，不只是功能版本**。四个控制器拆分让准入路径与后台任务解耦，Admission Controller 成为唯一必装组件，其余可按需开关、独立扩缩容。
- **策略引擎的输入边界被打开了**。`apiCall` 现在能 POST 到集群内服务（带 `caBundle` 校验 HTTPS），也能向 Kubernetes API 提交 SubjectAccessReview，让策略能基于集群外的实时数据做判断。
- **签名校验不再绑定 Cosign**。`verifyImages` 的 `type` 字段在 `Notary` 与 `Cosign` 之间二选一，适应不同的签名工具链。
- **升级路径是断的**。Helm chart v2 → v3 不支持原地升级，YAML manifest 同样不支持直接升级；官方建议 backup → uninstall → reinstall → restore，并先在测试集群里把 generate 规则移除重建以验证新限制。
- generate 规则的用户要特别留意新护栏：部分字段不再接受变量、部分字段创建后不可变、部分字段变为必填。
