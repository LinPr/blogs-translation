# Kubernetes 1.29：安全视角

> 原文标题：Kubernetes 1.29: the security perspective
> 原文链接：https://www.cncf.io/blog/2023/12/14/kubernetes-1-29-the-security-perspective/
> 发布日期：2023-12-14
> 原文作者：Ben Hirschberg

---

## 核心要点

- Kubernetes 1.29 是 2023 年最后一个版本，共包含 **49** 项增强（enhancement），其中既有大量 beta 与 stable，也有大量缺陷修复。
- 安全相关增强沿「从身份到数据」四层分布：结构化认证/授权配置（KEP-3331、KEP-3221，均为 alpha）、绑定到 Pod 的 ServiceAccount token（KEP-4193，alpha）、用户命名空间（KEP-127，alpha），以及稳定版的 KMS v2（KEP-3299）。
- `Ensure Secret Pulled Images`（KEP-2535，alpha）修补的是一个真实漏洞：第二个 Pod 指向同一镜像时，可以蹭用第一个 Pod 的拉取凭据，无需自己认证。
- Sidecar Containers（KEP-753）在 1.29 中默认启用，并支持按启动顺序的逆序终止——这直接决定日志、监控、安全 agent 能否可靠存活到主容器结束之后。
- 通用增强（资源指标端点 KEP-727、SPDY→WebSockets KEP-4006）虽非安全专属，但通过提升可靠性与可观测性间接改善了安全态势。

## 导读

这是一篇由安全厂商（ARMO）撰写的版本解读，只挑 Kubernetes 1.29 里与安全相关的部分讲。作者把它分成两组：一组是「不是为安全而做、但会影响安全」的通用增强，另一组是直接针对认证、授权、凭据与工作负载隔离的安全增强。每条都给了 KEP 编号、成熟度阶段和一段「为什么这对安全重要」的说明。如果你只想知道 1.29 该关注哪几个开关、以及它们分别挡的是哪类攻击，这篇是清单式答案。

---

Kubernetes 1.29 将是 Kubernetes 团队在 2023 年发布的[最后一个版本](https://www.kubernetes.dev/resources/release/)。这个新版本包含 49 项增强，其中有大量 beta 与 stable 项目，此外还有大量缺陷修复。

作为 [Kubernetes 安全](https://www.armosec.io/blog/kubernetes-security-best-practices/)从业者，我们通读了这次发布，找出其中与安全最相关的特性与改进。这篇博客面向对安全格外敏感的读者，目标是拆解这些改动会如何影响并提升 Kubernetes 集群的安全态势。

要理解这些增强的意义，不仅要知道它们是什么，还要知道它们意味着什么。每一项都提供了一块不同的拼图，共同构成一幅更安全、更高效、更可靠的 Kubernetes 图景。

继续往下读，我们会逐一拆解这些特性，说明它们为什么重要，并揭示如何利用它们进一步加固你的 Kubernetes 环境。

## 通用增强

Kubernetes 1.29 带来了一批通用增强。它们并非专为安全而做，但通过提升可靠性、资源管理与运维效率，对集群的安全态势有显著贡献。

### 资源指标端点（[Stable](https://github.com/kubernetes/enhancements/issues/727)）

把节点上一等资源（first-class resources）的资源指标暴露出来，可以实现更高效的资源管理。安全性也因此提升：运维人员能够发现并阻止资源饥饿（resource starvation），而后者可以成为某些类型攻击的入口。通过确保集群高效运行、资源被合理分配，运维人员可以避免关键工作负载资源不足、进而变得脆弱的场景。

关于这项增强的更多细节见 [KEP-727](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/727-resource-metrics-endpoint)。

### Pod 生命周期中的 Sleep 动作（[Alpha](https://github.com/kubernetes/enhancements/issues/3960)）

引入 sleep 动作来延迟 Pod 的终止，对调试至关重要，也有利于服务的优雅关闭。该特性让管理员可以在 Pod 被终止之前调查并抓取其状态，这对定位和处置安全问题很有用。

使用这个新特性，你可以在 Pod 规格里加入如下配置来延迟 Pod 的终止：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-debug-pod
spec:
  containers:
  - name: my-container
    image: my-image
    lifecycle:
      preStop:
        sleep:
          duration: "60s"  # Delay termination by 60 seconds
```

关于这项增强的更多细节见 [KEP-3960](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/3960-pod-lifecycle-sleep-action)。

### Sidecar 容器（[Beta](https://github.com/kubernetes/enhancements/issues/753)）

Sidecar 是为主要容器补充功能的辅助容器。更好地处理 sidecar 容器的生命周期事件，意味着以 sidecar 形式运行的日志、监控与安全 agent 可以被更可靠地管理；这反过来确保这些关键服务在主应用的整个生命周期内持续可用，从而提升这些安全服务的可靠性。

Sidecar 容器在 Pod 规格中作为 init 容器的一部分定义，并带有 `Always` 这一特殊的重启策略：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-pod
spec:
  initContainers:
  - name: proxy
    image: envoy:latest
    # Unlike other init containers, this init container will be always running:
    restartPolicy: Always
  …
```

在这个版本中，sidecar 容器已默认启用。此外，你现在可以按与启动顺序相反的顺序终止 sidecar。

关于这项增强的更多细节见 [KEP-753](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/753-sidecar-containers/README.md)。

### 从 SPDY 迁移到 WebSockets（[Alpha](https://github.com/kubernetes/enhancements/issues/4006)）

这项改动旨在弃用 SPDY，改用 WebSockets 承载 Kubernetes API server 的通信。WebSockets 提供了更现代、更具可扩展性的协议，可以改善 Kubernetes 通信的整体可靠性与可维护性。通过确保 Kubernetes 使用的通信协议健壮且获得良好支持，这也能提升安全性。

这些通用增强共同促成了一个更安全、更高效的 Kubernetes 环境。通过改善 Kubernetes 底层的可靠性、性能与运维控制能力，上述特性为承载敏感与关键工作负载打下了更安全的基础平台。

关于这项增强的更多细节见 [KEP-4006](https://github.com/kubernetes/enhancements/tree/master/keps/sig-api-machinery/4006-transition-spdy-to-websockets)。

## 安全增强

有了 Kubernetes 1.29 这批扎实的通用增强作底，我们现在可以专注于那些明确为提高 Kubernetes 生态安全性而设计的特性。这些增强覆盖云原生安全中最关键的几个方面，例如认证、授权与安全的工作负载管理。

{{< figure src="/images/posts/cncf/638-kubernetes-1-29-the-security-perspective/01-security-layers.svg"
    caption="Kubernetes 1.29 的安全增强按「身份→凭据→镜像与运行时→数据」四层分布，越靠前的层覆盖面越广、改动也越激进（多为 alpha）。" >}}

### 结构化授权配置（[Alpha](https://github.com/kubernetes/enhancements/issues/3221)）

Kubernetes 中的授权传统上通过 RBAC（[基于角色的访问控制](https://www.armosec.io/blog/a-guide-for-using-kubernetes-rbac/)）管理，而随着角色与策略数量增长，它会变得难以驾驭。这项改动提出一种更结构化的配置模型，提升了可管理性与可追溯性。有了更清晰的授权配置，安全审计也会简化，使得访问策略更容易被强制执行与验证。

通过下面的配置，可以保护 `kube-system` 命名空间中的 CRD 不被删除：

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: AuthorizationConfiguration
authorizers:
  - type: Webhook
    name: crd-protector
    webhook:
      …
      failurePolicy: Deny
      …
      matchConditions:
        - expression: has(request.resourceAttributes)
        - expression: request.resourceAttributes.namespace == 'kube-system'
        - expression: request.resourceAttributes.verb in ['update', 'delete', 'deletecollection']
  - type: Node
  - type: RBAC
```

关于这项增强的更多细节见 [KEP-3221](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/3221-structured-authorization-configuration)。

### 绑定式 ServiceAccount Token 改进（[Alpha](https://github.com/kubernetes/enhancements/issues/4193)）

ServiceAccount token 是 Kubernetes 安全中很重要的一环，用于在集群内对工作负载做认证。Kubernetes 1.29 通过把 token 绑定到具体的 Pod 实例来提升其安全性，防止 token 被导出后遭滥用。这把 token 的使用与 Pod 的生命周期绑定在一起，缩短了攻击者利用被窃 token 的时间窗口。

关于这项增强的更多细节见 [KEP-4193](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/4193-bound-service-account-token-improvements)。

### 减少基于 Secret 的 ServiceAccount Token（[Beta](https://github.com/kubernetes/enhancements/issues/2799)）

在「绑定式 ServiceAccount Token 改进」这项增强、以及收窄 ServiceAccount token 作用范围之外，这项改进旨在减少对长期有效的、基于 Secret 的 ServiceAccount token 的依赖。通过限制这类 token 的使用，潜在攻击面被显著缩小。

这一举措与业界的大趋势一致：使用短期的、按需签发的凭据，把「token 泄露导致未授权访问」的概率压到最低。

关于这项增强的更多细节见 [KEP-2799](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/2799-reduction-of-secret-based-service-account-token)。

### 确保镜像按 Secret 拉取（[Alpha](https://github.com/kubernetes/enhancements/issues/2535)）

[容器镜像](https://www.armosec.io/glossary/container-image/)常常包含敏感组件，因此镜像拉取操作的安全性至关重要。这个新的 alpha 特性确保镜像总是使用「正在使用该镜像的那个 Pod」的 Kubernetes Secret 来拉取。当 kubelet 为一个 Pod 拉取了镜像、而另一个 Pod 指向同一镜像时，这一点很重要。到目前为止，第二个 Pod 的镜像请求并不需要认证，因为它仍在沿用第一个 Pod 的凭据。这可能导致未授权访问。通过加固镜像拉取流程，这项增强可以阻止攻击者截获或篡改容器镜像，这对维持工作负载的完整性至关重要。

{{< figure src="/images/posts/cncf/638-kubernetes-1-29-the-security-perspective/02-image-pull-identity.svg"
    caption="KEP-2535 修的正是「拉取凭据被隐式复用」：1.29 之前，第二个 Pod 可以凭第一个 Pod 的 Secret 白拿已在节点上的镜像。" >}}

> 💡 **译注**：为什么这个看起来「小众」的 alpha 特性值得单独拎出来？因为它暴露的是凭据归属问题，而不是镜像缓存问题。在 1.29 之前，节点上镜像的「已认证」状态是一种与 Pod 脱钩的全局属性：谁先拉下来，谁就替后来者付了账。在多租户集群里，这意味着一个持有私有仓库凭据的高权限 Pod，会无意中把这份访问权「传递」给任意能调度到同一节点的低权限 Pod。修补思路是把认证状态从节点级降到 Pod 级——代价是可能多一次拉取或一次凭据校验，换来的是权限不再被隐式继承。

关于这项增强的更多细节见 [KEP-2535](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2535-ensure-secret-pulled-images)。

### 支持用户命名空间（[Alpha](https://github.com/kubernetes/enhancements/issues/127)）

Linux 中的[命名空间](https://www.armosec.io/glossary/kubernetes-namespace/)充当一种虚拟化形式，在内核的各个层面之间提供隔离。这项 alpha 增强支持用户命名空间，通过对容器化进程提供更细粒度的控制来提升 Kubernetes 的安全性。这意味着更好的隔离与工作负载分离，进而降低[提权攻击](https://www.armosec.io/blog/kubernetes-attack-chains-and-how-to-break-them/#:~:text=A%20privilege%20escalation%20attack%20is,RBAC)%20policies%20or%20exposed%20pods.)的风险。你可以通过设置 `hostUsers` 字段为某个 Pod 启用用户命名空间：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-pod
spec:
  hostUsers: false
  containers:
  - name: shell
    command: ["sleep", "infinity"]
    image: debian
```

关于这项增强的更多细节见 [KEP-127](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/127-user-namespaces/README.md)。

### 结构化认证配置（[Alpha](https://github.com/kubernetes/enhancements/issues/3331)）

与授权方向的对应改动类似，Kubernetes 1.29 为认证机制提供了另一个 alpha 级的结构化配置特性。这项增强为用户提供了一种更易维护、更安全的认证管理方式，让管理员能更高效地实现复杂的认证方案，同时减少出错空间。

有了这项新增强，现在可以配置多个 OIDC provider、client 与校验规则：

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: AuthenticationConfiguration
jwt:
  - issuer:
      …
    claimValidationRules:
      - expression: 'claims.exp - claims.nbf <= 86400'
        message: total token lifetime must not exceed 24 hours
    claimMappings:
      username:
        expression: 'claims.username + ":external-user"'
      groups:
        expression: 'claims.roles.split(",")'
    …
    userValidationRules:
      - expression: "!user.username.startsWith('system:')"
        message: username cannot used reserved system: prefix
      - expression: "user.groups.all(group, !group.startsWith('system:'))"
        message: groups cannot used reserved system: prefix
```

关于这项增强的更多细节见 [KEP-3331](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/3331-structured-authentication-configuration)。

### KMS v2 改进（[Stable](https://github.com/kubernetes/enhancements/issues/3299)）

Kubernetes 的密钥管理服务（KMS）对 Secret 的安全管理与加密至关重要。在 Kubernetes 的这个新版本中，它已成为稳定特性，重点是改进 KMS 插件框架，而这对安全的 Secret 管理至关重要。这些改进确保 Kubernetes Secret 仍然是一种健壮、安全的敏感信息存储方式。

关于这项增强的更多细节见 [KEP-3299](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/3299-kms-v2-improvements)。

## 结论

Kubernetes 1.29 这个版本体现了社区对持续改进的承诺，其中多项更新提升了稳定性与效率。从安全角度看，我们已经说明了这个版本如何为 Kubernetes 的加固做出贡献，应对该领域不断涌现的威胁。

我们的梳理也凸显了 Kubernetes 的进化本质——每个版本都在可靠性、性能上向前一步，以满足其全球用户群体多样化的需求。要全面了解 v1.29 的新特性及其影响，请访问 [Kubernetes 项目官方博客](https://kubernetes.io/blog/)与 [GitHub 仓库](https://github.com/orgs/kubernetes/projects/161)。

---

## 总结

- **1.29 的安全改动集中在「边界声明化」。** 结构化认证与授权配置把原本散落在 API server 命令行参数里的 OIDC 与 authorizer 配置搬进配置文件，可版本化、可审计、可按 namespace/verb 做条件匹配；代价是这两项目前都是 alpha，默认不启用。
- **凭据生命周期被系统性压缩。** 绑定到 Pod 实例的 token（KEP-4193）加上减少长期 Secret 型 token（KEP-2799），共同把「偷到一个 token 就能长期用」这条路堵窄。
- **镜像拉取的权限归属被纠正。** KEP-2535 把「已认证」从节点级属性降为 Pod 级属性，牺牲一点拉取效率换掉一个多租户下的横向传递风险。
- **运行时隔离补上了 uid 这一层。** 用户命名空间（KEP-127）让容器内的 root 与节点上的 root 不再是同一个身份，这是容器逃逸缓解手段里最根本的一层，尽管 `hostUsers: false` 在 1.29 仍是 alpha。
- **别只看安全专属项。** KEP-727 的资源指标端点与 KEP-4006 的 WebSockets 迁移看似与安全无关，但前者能发现资源耗尽型攻击，后者让 API server 通信协议有更好的支持周期——基础设施的可靠性本身就是安全的一部分。
- **判断是否可用的一条经验：** stable（KMS v2、资源指标端点）可以放心依赖；beta（sidecar、减少 Secret token）可以开始规划；alpha（结构化认证/授权、用户命名空间、镜像拉取认证、绑定 token）只适合在测试集群里先验证行为差异。
