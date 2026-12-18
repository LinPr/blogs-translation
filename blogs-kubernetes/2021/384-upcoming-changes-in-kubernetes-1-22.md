# Kubernetes 1.22 中的 API 与特性移除：你需要知道的事

> 原文标题：Kubernetes API and Feature Removals In 1.22: Here’s What You Need To Know
> 原文链接：https://kubernetes.io/blog/2021/07/14/upcoming-changes-in-kubernetes-1-22/
> 发布日期：2021-07-14
> 原文作者：Krishna Kilari (Amazon Web Services)、Tim Bannister (The Scale Factory)

---

## 核心要点

- Kubernetes **v1.22** 将停止服务一批已在当前受支持版本中可用的 **beta API**，原因是它们都已被更新、更稳定的 GA API 取代。
- 涉及 8 组 API：`admissionregistration.k8s.io/v1beta1`、`apiextensions.k8s.io/v1beta1`、`apiregistration.k8s.io/v1beta1`、`authentication.k8s.io/v1beta1`、`authorization.k8s.io/v1beta1`、`certificates.k8s.io/v1beta1`、`coordination.k8s.io/v1beta1`，以及 `extensions/v1beta1` 与 `networking.k8s.io/v1beta1` 的 Ingress。
- Ingress 迁移到 `networking.k8s.io/v1` 时，需把 `kubernetes.io/ingress.class` 注解换成 `.spec.ingressClassName` 字段，并把路径类型从 `ImplementationSpecific` 改为 `Prefix` 或 `Exact`。
- 可以通过 `kubectl convert -f <manifest> --output-version <group>/<version>` 机械转换清单，但默认值等细节仍需人工复核。
- 若你管理 kube-apiserver，可用 `--runtime-config=...=false` 在升级前**预演**这次移除，随时可回退（副作用是 EndpointSlice 的 v1beta1 也会一起关掉）。
- 治理上，beta API 进入 beta 即开始「三次发布倒计时」；由于 2021 年改为每年三次发布，倒计时从约 9 个月变为约 12 个月。v1.25 计划移除 `batch/v1beta1` CronJob、`networking.k8s.io/v1beta1` EndpointSlice、`policy/v1beta1` PodDisruptionBudget 与 PodSecurityPolicy。

## 导读

这是一份面向升级的清单式公告。它的核心逻辑很简单：v1.22 会关掉一批 beta API 的服务端，而这些 API 在当前版本里还能用，所以「现在能跑」不代表「升级后还能跑」。文章逐条给出每个受影响资源的迁移目标 API 与注意事项，并提供了预演手段和给插件作者的忠告。最后半篇解释 Kubernetes 的弃用政策为什么能给出稳定承诺，以及 v1.25 还会继续移除什么。读完应当能列出自己集群里需要改动的清单。

---

随着 Kubernetes API 的演进，API 会周期性地被重新组织或升级。当 API 演进时，它们所取代的旧 API 会被弃用，并最终被移除。关于 Kubernetes 移除 API 的政策，详见 [Kubernetes API removals](#kubernetes-api-的移除)。

我们希望确保你了解即将到来的一些移除。这些都是你可以在当前受支持的 Kubernetes 版本中使用的 beta API，并且它们已被弃用。所有这些移除的原因都一样：它们已被更新、稳定的（"GA"）API 取代。

计划于 2021 年 8 月发布的 Kubernetes 1.22 将移除一批已弃用的 API。
*更新*：[Kubernetes 1.22: Reaching New Peaks](https://kubernetes.io/blog/2021/08/04/kubernetes-1-22-release-announcement/) 中有关于 v1.22 发布的详细信息。

## Kubernetes v1.22 的 API 移除

**v1.22** 发布将停止服务下面列出的 API 版本。它们都是 beta API，此前已因有更新、更稳定的 API 版本而被弃用。

- `ValidatingWebhookConfiguration` 与 `MutatingWebhookConfiguration` API 的 beta 版本（即 **admissionregistration.k8s.io/v1beta1** API 版本）
- beta 版 `CustomResourceDefinition` API（**apiextensions.k8s.io/v1beta1**）
- beta 版 `APIService` API（**apiregistration.k8s.io/v1beta1**）
- beta 版 `TokenReview` API（**authentication.k8s.io/v1beta1**）
- `SubjectAccessReview`、`LocalSubjectAccessReview`、`SelfSubjectAccessReview` 的 beta API 版本（来自 **authorization.k8s.io/v1beta1** 的 API 版本）
- beta 版 `CertificateSigningRequest` API（**certificates.k8s.io/v1beta1**）
- beta 版 `Lease` API（**coordination.k8s.io/v1beta1**）
- 所有 beta 版 `Ingress` API（**extensions/v1beta1** 与 **networking.k8s.io/v1beta1** API 版本）

Kubernetes 文档中涵盖了这些 [v1.22 的 API 移除](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-22)，并解释了每个 API 在 beta 与 stable 之间如何变化。

下图给出这次移除的左右对照：左边是 v1.22 起不再服务的 beta 组，右边是对应的 stable 落点。

![v1.22 的 API 移除：每一处 beta 移除都有已 GA 的 stable API 作为迁移目标，因此这是版本切换而非功能丢失。](/images/posts/kubernetes/384-upcoming-changes-in-kubernetes-1-22/01-api-removals.svg)

## 该做什么

下面我们逐一走一遍受这些移除影响的资源，并说明你需要采取的步骤。

`Ingress`
:   迁移到 **networking.k8s.io/v1** 的 [Ingress](https://kubernetes.io/docs/reference/kubernetes-api/service-resources/ingress-v1/) API，[自 v1.19 起可用](https://kubernetes.io/blog/2020/08/26/kubernetes-release-1.19-accentuate-the-paw-sitive/#ingress-graduates-to-general-availability)。
    相关的 [IngressClass](https://kubernetes.io/docs/reference/kubernetes-api/service-resources/ingress-class-v1/) API 被设计为补充 [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) 概念，允许你在一个集群内配置多种 Ingress。
    如果你目前使用已弃用的 [`kubernetes.io/ingress.class`](https://kubernetes.io/docs/reference/labels-annotations-taints/#kubernetes-io-ingress-class-deprecated) 注解，请计划改用 `.spec.ingressClassName` 字段。
    在任何运行 Kubernetes v1.19 或更高版本的集群上，你都可以用 v1 API 获取或更新已有的 Ingress 对象，即使它们是用更早的 API 版本创建的。

    当你把 Ingress 转换为 v1 API 时，应当逐条检查该 Ingress 中的规则。较早的 Ingress 使用遗留的 `ImplementationSpecific` 路径类型。请把[路径匹配](https://kubernetes.io/docs/concepts/services-networking/ingress/#path-types)从 `ImplementationSpecific` 改为 `Prefix` 或 `Exact`。改用这些替代路径类型的一个好处是：在不同 Ingress class 之间迁移会变得更容易。

    **ⓘ** 除了升级*你自己*作为客户端对 Ingress API 的使用之外，还要确保你使用的每一个 ingress controller 都与 v1 Ingress API 兼容。关于 Ingress 与 ingress controller 的更多背景，请阅读 [Ingress 前置条件](https://kubernetes.io/docs/concepts/services-networking/ingress/#prerequisites)。

`ValidatingWebhookConfiguration` 与 `MutatingWebhookConfiguration`
:   迁移到 **admissionregistration.k8s.io/v1** 版本的 [ValidatingWebhookConfiguration](https://kubernetes.io/docs/reference/kubernetes-api/extend-resources/validating-webhook-configuration-v1/) 与 [MutatingWebhookConfiguration](https://kubernetes.io/docs/reference/kubernetes-api/extend-resources/mutating-webhook-configuration-v1/)，自 v1.16 起可用。
    你可以用 v1 API 获取或更新已有对象，即使它们是用更早的 API 版本创建的。

`CustomResourceDefinition`
:   迁移到 [CustomResourceDefinition](https://kubernetes.io/docs/reference/kubernetes-api/extend-resources/custom-resource-definition-v1/) 的 **apiextensions.k8s.io/v1** API，自 v1.16 起可用。
    你可以用 v1 API 获取或更新已有对象，即使它们是用更早的 API 版本创建的。如果你在集群中定义了任何自定义资源，升级后它们仍会被服务。

    如果你使用的是外部的 CustomResourceDefinition，可以用 [`kubectl convert`](#kubectl-convert) 把现有清单转换为使用更新的 API。由于 beta 与 stable 的 CustomResourceDefinition 之间存在一些功能性差异，我们的建议是逐个测试，确认升级后行为符合你的预期。

`APIService`
:   迁移到 **apiregistration.k8s.io/v1** 的 [APIService](https://kubernetes.io/docs/reference/kubernetes-api/cluster-resources/api-service-v1/) API，自 v1.10 起可用。
    你可以用 v1 API 获取或更新已有对象，即使它们是用更早的 API 版本创建的。如果你已经通过 APIService 对象做 API 聚合，升级后这一聚合仍会继续工作。

`TokenReview`
:   迁移到 **authentication.k8s.io/v1** 的 [TokenReview](https://kubernetes.io/docs/reference/kubernetes-api/authentication-resources/token-review-v1/) API，自 v1.10 起可用。

    除了通过 HTTP 服务这个 API 之外，Kubernetes API server 还会用相同的格式向 webhook [发送](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#webhook-token-authentication) TokenReview。v1.22 发布默认仍然使用 v1beta1 API 向 webhook 发送 TokenReview。关于切换到 stable API 的一些具体提示，请参见[展望未来](#展望未来)。

`SubjectAccessReview`、`SelfSubjectAccessReview` 与 `LocalSubjectAccessReview`
:   迁移到这些[授权 API](https://kubernetes.io/docs/reference/kubernetes-api/authorization-resources/) 的 **authorization.k8s.io/v1** 版本，自 v1.6 起可用。

`CertificateSigningRequest`
:   迁移到 **certificates.k8s.io/v1** 的 [CertificateSigningRequest](https://kubernetes.io/docs/reference/kubernetes-api/authentication-resources/certificate-signing-request-v1/) API，自 v1.19 起可用。
    你可以用 v1 API 获取或更新已有对象，即使它们是用更早的 API 版本创建的。升级时，已签发的证书保持其有效性。

`Lease`
:   迁移到 **coordination.k8s.io/v1** 的 [Lease](https://kubernetes.io/docs/reference/kubernetes-api/cluster-resources/lease-v1/) API，自 v1.14 起可用。
    你可以用 v1 API 获取或更新已有对象，即使它们是用更早的 API 版本创建的。

> 💡 **译注**：为什么这次移除集中在 `v1beta1` 而不是直接把 beta 关掉就完事？因为「停止服务」发生在 API server 的**发现与编解码层**：一旦某个 group/version 从 kube-apiserver 的 `--runtime-config` 中消失，任何仍然向该路径发请求的客户端（kubectl 脚本、Helm chart、控制器、CRD 的 webhook）都会直接收到 404 而不是「自动降级」。所以必须强调的是「客户端要先改」，而集群里**已存在对象**通常不受影响——它们会被以 storage version 读回，再以新 API 版本呈现。

### `kubectl convert`

`kubectl` 有一个插件提供 `kubectl convert` 子命令。它是官方插件，可以随 Kubernetes 一起下载。更多细节见 [Download Kubernetes](https://kubernetes.io/releases/download/)。

你可以用 `kubectl convert` 更新清单文件以使用不同的 API 版本。例如，如果你在版本控制中有一份使用 beta Ingress API 的清单，可以把该定义检出，然后运行
`kubectl convert -f <manifest> --output-version <group>/<version>`。
你可以用 `kubectl convert` 命令自动转换现有清单。

例如，要把一份较旧的 Ingress 定义转换为 `networking.k8s.io/v1`，可以运行：

```
kubectl convert -f ./legacy-ingress.yaml --output-version networking.k8s.io/v1
```

这种自动转换所采用的技术，与 Kubernetes 控制面更新那些原本用更早 API 版本创建的对象时所用的技术类似。因为它是机械式转换，你可能还需要手动修改清单以调整默认值等。

### 预演升级

如果你管理集群的 API server 组件，可以在升级到 Kubernetes v1.22 之前先试一遍这些 API 移除。

做法是在 kube-apiserver 的命令行参数中加入：

`--runtime-config=admissionregistration.k8s.io/v1beta1=false,apiextensions.k8s.io/v1beta1=false,apiregistration.k8s.io/v1beta1=false,authentication.k8s.io/v1beta1=false,authorization.k8s.io/v1beta1=false,certificates.k8s.io/v1beta1=false,coordination.k8s.io/v1beta1=false,extensions/v1beta1/ingresses=false,networking.k8s.io/v1beta1=false`

（副作用是这也会关掉 EndpointSlice 的 v1beta1——测试时请留意。）

一旦你把集群中所有 kube-apiserver 都切换为该设置，那些 beta API 就被移除了。你可以测试 API 客户端（`kubectl`、部署工具、自定义控制器等）是否仍按预期工作，并且如果需要，可以直接回退，而不必规划一次更具破坏性的降级。

### 给软件作者的建议

也许你读这篇文章，是因为你是某个附加组件或其他集成到 Kubernetes 的组件的开发者？

如果你开发 Ingress controller、webhook 认证器、API 聚合，或任何依赖这些已弃用 API 的工具，你早该开始切换你的软件了。

你可以用[预演升级](#预演升级)中的提示，运行一个只使用新 API 的自有 Kubernetes 集群，确认你的代码工作正常。在你的文档中，要确保读者了解他们为升级到 Kubernetes v1.22 应该采取的任何步骤。

在可能的情况下，帮你的用户尽早采用新的 API——也许是在测试环境中——这样他们可以就任何问题给你反馈。

Kubernetes v1.25 还会有[更多弃用](#展望未来)，请计划一并覆盖。

## Kubernetes API 的移除

这里补充一些背景：Kubernetes 为什么要移除某些 API，以及对 Kubernetes 中 *stable* API 的承诺。

Kubernetes 对其特性（包括 Kubernetes API）遵循一套既定的[弃用政策](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。该政策允许替换 Kubernetes 中稳定的（"GA"）API。重要的是，这一政策意味着：只有当同一个 API 的更新稳定版本可用时，一个 stable API 才会被弃用。

这一稳定性保证很重要：如果你在使用某个稳定的 Kubernetes API，就永远不会出现一个新版本强迫你切换到 alpha 或 beta 特性的情况。

更早的阶段则不同。alpha 特性仍在测试中，可能并不完整。几乎总是如此：alpha 特性默认被禁用。Kubernetes 的发布可以、也确实会移除那些未获成功的 alpha 特性。

alpha 之后是 beta。这些特性通常默认启用；如果测试顺利，特性可以晋级为 stable。如果不顺利，可能就需要重新设计。

去年，Kubernetes 正式[采纳](https://kubernetes.io/blog/2020/08/21/moving-forward-from-beta/#avoiding-permanent-beta)了一项针对已进入 beta 阶段 API 的政策：

> 对 Kubernetes REST API 而言，当一个新特性的 API 到达 beta，倒计时就开始了。这个 beta 质量的 API 现在有三次发布的机会……
> 去做到：
>
> - 晋级为 GA，并弃用 beta，或
> - 推出新的 beta 版本（并弃用之前的 beta）。

*在那篇文章发表时，三次 Kubernetes 发布大约相当于九个日历月。就在同一个月晚些时候，Kubernetes 采纳了每年三次发布的新发布节奏，因此现在的倒计时期大约是十二个日历月。*

无论某次 API 移除是因为 beta 特性晋级为 stable，还是因为该 API 未能证明成功，Kubernetes 都会继续遵循其弃用政策来移除 API，并确保迁移方案有文档记录。

### 展望未来

有一个设置与你使用 webhook 认证检查相关。未来的 Kubernetes 发布将默认使用 `authentication.k8s.io/v1` API 向 webhook 发送 TokenReview 对象。目前，默认是向 webhook 发送 `authentication.k8s.io/v1beta1` 的 TokenReview，Kubernetes v1.22 仍保持这一默认值。
不过，如果你愿意，现在就可以切到 stable API：在 kube-apiserver 的命令行选项中加入 `--authentication-token-webhook-version=v1`，并检查用于认证的 webhook 是否仍按预期工作。

一旦你确认它工作正常，就可以在整个控制面上保留 `--authentication-token-webhook-version=v1` 选项。

计划于明年发布的 **v1.25** 将停止服务若干个目前已经稳定、且已稳定多时的 Kubernetes API 的 beta 版本。同一个 v1.25 发布还将**移除** PodSecurityPolicy——它已被弃用，且不会晋级为 stable。更多信息请参见 [PodSecurityPolicy 弃用：过去、现在与未来](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)。

计划在 Kubernetes 1.25 中移除的官方[移除清单](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-25)是：

- beta 版 `CronJob` API（**batch/v1beta1**）
- beta 版 `EndpointSlice` API（**networking.k8s.io/v1beta1**）
- beta 版 `PodDisruptionBudget` API（**policy/v1beta1**）
- beta 版 `PodSecurityPolicy` API（**policy/v1beta1**）

## 想了解更多？

弃用会在 Kubernetes 发布说明中公告。你可以在以下版本的发布说明中看到待弃用项的公告：
[1.19](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.19.md#deprecations)、
[1.20](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.20.md#deprecation)、
[1.21](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.21.md#deprecation)。

关于弃用与移除流程的信息，请查看 Kubernetes 官方的[弃用政策](https://kubernetes.io/docs/reference/using-api/deprecation-policy/#deprecating-parts-of-the-api)文档。

---

## 总结

- **这次是「服务端关闸」而非「能力删除」**：v1.22 关掉 8 组 beta API 的 group/version，每个都有 GA 落点；功能仍在，只是旧路径 404。
- **改动主要在客户端形态**：Ingress 要把注解换成 `.spec.ingressClassName`、路径类型换成 `Prefix`/`Exact`；webhook、CRD、APIService、CSR、Lease 主要是改清单的 `apiVersion`。
- **先预演再升级**：用 `--runtime-config=...=false` 在 kube-apiserver 上模拟移除，可回退、可验证；注意会连带关掉 EndpointSlice v1beta1。
- **清单转换是机械的，语义不是**：`kubectl convert` 能改 `apiVersion`，但默认值、路径类型这类语义差异要人工复核，CRD 尤其要逐个测试。
- **两个遗留坑**：webhook 侧的 TokenReview 在 1.22 仍需显式加 `--authentication-token-webhook-version=v1` 才会走 stable；ingress controller 自身的 v1 兼容性独立于你的客户端升级。
- **下一站是 1.25**：CronJob、EndpointSlice、PDB 的 beta 版本要停服，PSP 则被彻底移除——后者是唯一「没有 GA 落点」的例外。
