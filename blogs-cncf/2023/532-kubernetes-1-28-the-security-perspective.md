# Kubernetes 1.28：从安全视角看这次发布

> 原文标题：Kubernetes 1.28: the security perspective
> 原文链接：https://www.cncf.io/blog/2023/09/19/kubernetes-1-28-the-security-perspective/
> 发布日期：2023-09-19

---

## 核心要点

- Kubernetes 1.28 把两项基于 CEL 的能力推进到 beta：准入策略（KEP-3488）与 webhook 匹配条件（KEP-3716），策略从此可以直接在 API server 内部求值，简单场景下不再需要外部准入控制器。
- 基于 Secret 的 ServiceAccount token（KEP-2799）开始收缩：减少长期有效的静态凭据，直接缩小集群的攻击面与管理负担。
- 镜像签名校验从准入控制器下移到 CRI 运行时（`IfNotPresent` 相关的 KEP-2535 与 sigstore/CRI-O 支持）：校验点跟着「真正拉镜像的节点」走，堵住了准入节点与运行节点不一致时的绕过路径。
- KMS v2（KEP-3299）在 1.28 仍是 beta，但已带来新的 API 版本、更顺滑的密钥轮转与更好的可观测性。
- 自助查询自身属性的 Auth API（KEP-3325）继续推进，让用户和运维能自行确认权限与角色是否符合预期。

## 导读

这是一篇从安全角度梳理 Kubernetes 1.28 变更的文章，作者是 ARMO 的 CTO Ben Hirschberg。它不谈调度器和网络，只挑出六个与「攻击面」直接相关的增强：CEL 准入、ServiceAccount token 瘦身、镜像拉取完整性、镜像签名校验位置、KMS v2 与 Auth API。

读完之后你能判断出 1.28 的安全主线：**把校验动作往数据真正流过的地方推**——策略从外部 webhook 推进 API server，签名校验从准入控制器推进 CRI 运行时。理解了这条主线，也就理解了为什么这些改动看似零散，实则指向同一个方向。

---

随着每个版本的发布，[Kubernetes](https://www.armosec.io/glossary/kubernetes/) 都会引入新特性与增强，以改善用户体验、回应不断变化的需求。这次的发布也不例外。本文深入 Kubernetes 1.28 引入的安全增强，剖析它们的意义与影响。

## Kubernetes 1.28 中的增强

Kubernetes 1.28 带来了若干安全方面的改进。下面我们逐一细看。

### 基于 CEL 的准入策略（[#3488](https://github.com/kubernetes/enhancements/issues/3488)）与 webhook 匹配条件（[#3716](https://github.com/kubernetes/enhancements/issues/3716)）进入 beta

[CEL](https://www.armosec.io/glossary/common-expression-language-cel/)，即 Common Expression Language（通用表达式语言），是一门能力很强的表达式语言，可用于求值条件、执行计算与操作数据。

**准入策略（Admission policies）** 是在 Kubernetes 集群中定义并执行策略的高性能方式。[它在 1.26 以 alpha 引入](https://kubernetes.io/blog/2023/03/30/kubescape-validating-admission-policy-library/)，是外部准入控制器的一个有价值的替代方案。它允许用户用 CEL 定义策略，由 [API server](https://www.armosec.io/glossary/kubernetes-api/) 直接执行。在简单的策略场景下，这可以让其他准入控制器服务变得多余。

**准入 webhook（Admission webhooks）** 是拦截并修改发往 Kubernetes API server 请求的强有力工具，是保障集群安全与一致性的关键。但用于匹配特定请求的条件，其复杂度一直受限。

这两项增强都以 Common Expression Language（CEL）为基础，把 CEL 作为准入 webhook 的组成部分。CEL 允许定义策略，也允许定义更精细、表达力更强的匹配条件，从而对「哪些请求会触发 webhook」实现细粒度控制。通过集成 CEL，Kubernetes 在定义准入策略与 webhook 触发条件时，能同时提供更强的安全性与灵活性：

- **复杂匹配：** 不再只依据简单属性匹配。借助 CEL，管理员可以定义条件，例如「如果请求来自命名空间 X，且资源带有标签 Y，则触发 webhook」。
- **更好的安全性：** 允许更具体的匹配条件后，管理员可以确保只有预期的请求被拦截，从而减少潜在攻击向量。
- **灵活性：** CEL 提供了丰富的表达式语言，可定义范围广泛的条件，覆盖多种使用场景。
- **性能：** CEL 在 API server 内部执行，而不是在外部，因此性能更好。

[Kubescape 提供](https://kubernetes.io/blog/2023/03/30/kubescape-validating-admission-policy-library/)了一套[现成的准入策略集合](https://github.com/kubescape/cel-admission-library)，把它知名的控制项用 CEL 重新实现了一遍。

> 💡 **译注**：把 CEL 塞进 API server 的价值不只是「少部署一个 webhook」——每一次 webhook 调用都是一次网络往返，而且 webhook 不可用时还要靠 `failurePolicy` 决定「失败开放还是失败关闭」。策略在进程内求值，既去掉了这次往返，也去掉了「webhook 挂了怎么办」这个必须回答的运维问题。

### 减少基于 Secret 的 ServiceAccount token（[#2799](https://github.com/kubernetes/enhancements/issues/2799)）

ServiceAccount token 是 Kubernetes 认证机制的基础构件。这些 token 以 Secret 形式存储，让 Pod 得以与 API server 通信。但随着 Kubernetes 演进，对这种基于 Secret 的 token 的严重依赖已被认定为潜在的安全与管理隐患。这项增强给用户提供了减少此类 token 用法的手段。

其首要目标是收紧 Kubernetes 集群的安全姿态：尽可能缩小与这些基于 Secret 的 ServiceAccount token 相关的潜在攻击面。此外，降低对这类 token 的依赖，也应降低集群管理员的管理开销。

### 确保镜像按 Secret 拉取（[#2535](https://github.com/kubernetes/enhancements/issues/2535)）

在 Kubernetes 中拉取镜像时，常用 `IfNotPresent` 策略。该策略检查镜像是否已存在于节点上；若存在，就不再重新拉取。然而，如果节点上的镜像已过期或已被篡改，这就会构成安全风险。确保镜像被安全地拉取——尤其是在使用该策略时——对维持集群中应用的完整性与安全性至关重要。

设想这样一个场景：镜像以 `IfNotPresent` 策略被拉到某节点。之后攻击者获得该节点访问权并篡改了镜像。下次有 Pod 被调度使用该镜像时，被篡改的镜像就会被用上。

这项增强的目标是确保镜像被安全拉取，尤其是在使用 `IfNotPresent` 策略时。做法是检查节点上镜像的完整性，并与 registry 中的镜像比对。若不一致，或节点上的镜像已被破坏，则重新从 registry 拉取。这样可确保集群中只使用经过验证的安全镜像。

### 基于 sigstore 的容器镜像签名处理（[CRI 博客](https://kubernetes.io/blog/2023/06/29/container-image-signature-verification/)）

这项增强引入了基于 sigstore 的容器镜像签名处理，提升了 Kubernetes 中容器镜像管理的安全性。

随着容器化应用日益普及，确保容器镜像的完整性与真实性变得至关重要。镜像签名提供了一种手段，用以验证镜像内容未被篡改、且来自可信来源。

这项改进的基础是在 CRI（container runtime interface，容器运行时接口）运行时中校验容器镜像签名。过去，镜像签名由准入控制器校验。当拉取镜像的节点与执行准入的节点是同一个节点时，这没问题；但若这两个节点不同，准入控制器就可能被绕过。

{{< figure src="/images/posts/cncf/532-kubernetes-1-28-the-security-perspective/01-signature-verify.svg"
    caption="同一个策略，校验点放在准入控制器还是 CRI 运行时，决定了它能否被绕过：前者只看 Pod spec，后者跟着真正拉镜像的节点走。" >}}

Kubernetes 的这项新增强使用 CRI-O 运行时来校验镜像签名。CRI-O 是一个轻量级容器运行时，常用于 Kubernetes 集群。拉取镜像时，CRI-O 会检查签名并确认其有效性。若镜像被改动或缺少必需的签名，CRI-O 会阻止拉取并[告知用户](https://github.com/kubernetes/kubernetes/pull/117717)。这样可确保集群中只使用经过验证的安全镜像。

### KMS v2 改进（[#3299](https://github.com/kubernetes/enhancements/issues/3299)）

Key Management Service（KMS）是 Kubernetes 中的关键组件，负责在存储敏感数据（如 Secret）之前完成加密。

KMS v2 的改进引入了新的 API 版本，带来性能提升、更好的密钥轮转机制以及更强的可观测性。这使加解密过程更高效、密钥可在不造成中断的情况下无缝轮转，也让 KMS 的运行动作具备更好的可见性。

KMS v2 provider 的新改进使其更安全、更可靠。如果用于加密 Kubernetes 中 Secret 的密钥被泄露，系统可以无缝轮转到新密钥，从而保证 Secret 依然安全。此外，管理员可以洞察 KMS 的性能表现，从而为扩容或优化服务做出有依据的决策。

这项增强一直被积极讨论和跟踪，在 1.28 发布中仍处于 beta。

### 用于获取自身属性的 Auth API（[#3325](https://github.com/kubernetes/enhancements/issues/3325)）

这项增强提供了一种机制——一个 Auth API——让用户获取自己的属性，确认自己在集群中拥有正确的权限与角色。这改善了 Kubernetes 的用户管理安全性；对管理员与开发者而言尤其实用，可用来核实用户属性、确认访问控制是否配置得当。我们在它处于 [alpha](https://www.armosec.io/blog/kubernetes-1-26-everything-you-should-know/) 与 [beta](https://www.armosec.io/blog/kubernetes-1-27-release/) 阶段时都写过相关文章。

## 结语

随着 Kubernetes 日益成为组织基础设施的关键部分，让运行在其上的应用更安全就变得至关重要。本次发布包含多项增强，帮助用户主动应对潜在安全风险。

这些增强体现了 Kubernetes 社区构建安全可靠的容器编排平台的方式：持续迭代特性，并引入健壮的安全措施。

随着集群规模增长与演进，这些增强无疑将在确保集群于不断变化的威胁态势下保持安全、高效与韧性方面，发挥关键作用。

---

## 总结

- **1.28 的安全主线是「校验点前移/下移」。** 策略从外部 webhook 移进 API server（CEL），签名校验从准入控制器移到 CRI 运行时，两者都在缩短「校验发生的位置」与「事情真正发生的位置」之间的距离。
- **CEL 准入策略适合简单规则，不是所有 webhook 的替代品。** 需要外部系统查询、需要修改请求体（mutating）的场景，仍然得靠 webhook；CEL 的收益主要体现在不带副作用的校验型策略上。
- **`IfNotPresent` 是一个容易被忽略的信任假设。** 一旦节点被攻破，镜像缓存就是持久化的后门，这项增强把「节点上的镜像是否仍可信」纳入检查范围。
- **签名校验要跟着镜像走。** 准入控制器只在 API server 侧看到 Pod spec，看不到真正落地的节点；把校验放进 CRI-O，才覆盖了「节点从 registry 拉取」这条真实路径。
- **KMS v2 在 1.28 尚未 GA。** 生产环境启用前需要确认 provider 的版本对齐，密钥轮转行为在 beta 阶段仍可能调整。

一句话概括：1.28 的安全增强并不华丽，但它们都在做同一件事——把信任判断放到无法被绕过的位置上。
