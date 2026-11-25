# Kubernetes 安全：2025 年的稳定特性与 2026 年展望

> 原文标题：Kubernetes Security: 2025 Stable Features and 2026 preview
> 原文链接：https://www.cncf.io/blog/2025/12/15/kubernetes-security-2025-stable-features-and-2026-preview/
> 发布日期：2025-12-15
> 原文作者：Matteo Bisi（ReeVo Cloud & Cyber Security，DevSecOps 团队负责人）

---

## 核心要点

- 2025 年 Kubernetes 安全特性集中在 v1.32–v1.35，6 项关键特性晋升 stable，覆盖认证、授权、工作负载隔离与生产加固四条主线。
- v1.33 一口气转正三项：Bound ServiceAccount token（唯一 token ID + 节点绑定）、Sidecar 容器原语、递归只读（RRO）挂载。
- v1.34 让授权器可以基于字段/标签选择器做判断，把 `list`/`watch`/`deletecollection` 收窄到「只看绑定在某节点上的 Pod」这种粒度。
- 匿名请求可以被限制到 `/healthz`、`/readyz`、`/livez` 白名单；有序命名空间删除则堵住了 CVE-2024-7598 那类「NetworkPolicy 已删、Pod 还在跑」的空窗。
- 2026 年的稳定候选主要是 kubelet 服务证书校验（KEP-4872，1.35 alpha）、受限模拟（KEP-5284，1.35 alpha）、Pod 证书做 mTLS（KEP-4317，1.35 beta）。
- Pod 级 user namespace 在 v1.35 变为默认开启的 beta，「容器内是 root、宿主机上无特权」从可选加固变成更接近默认的能力。

## 导读

这是一篇按版本号梳理 Kubernetes 安全进展的年终复盘：先列出 2025 年从 alpha/beta 走进 stable 的六项特性，再依据 v1.35 中 alpha/beta 的状态推演 2026 年最可能转正什么。作者的视角是 DevSecOps——关心这些改动如何影响 day-2 运维和生产加固，而不是 API 的逐字段细节。读完后你可以得到两份清单：一份是「升级就能依赖」的稳定能力，一份是「值得先在预发环境验证」的候选特性。

---

该做个年终复盘了：回顾 2025 年 Kubernetes 安全方面的关键亮点，并梳理 2026 年初有可能晋升 stable 的特性。

从 DevSecOps 的视角看，2025 年带来了多项实质性的安全改进，它们直接影响了 day-2 运维与生产环境加固工作。

Kubernetes v1.35 计划于 12 月 17 日发布，现在正是回顾过去一年进展、并为接下来的变化做准备的理想时机。

### 2025 年 Kubernetes 安全：稳定毕业的特性

2025 年 Kubernetes 安全取得了重要进展，多项关键特性在 1.32 到 1.35 之间晋升 stable。这些改进增强了认证、授权、工作负载隔离，以及生产云原生环境的整体加固能力。以下是 2025 年影响最大的几项 stable 晋级：

| 特性 | 稳定于 | 说明 | 文档 |
| --- | --- | --- | --- |
| Bound ServiceAccount token 改进 | v1.33 | 为 ServiceAccount token 增加唯一 token ID 与节点绑定，改善校验与可审计性，并限制 token 重放或节点冒用。 | <https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/> |
| Sidecar 容器 | v1.33 | 原生 sidecar 容器成为稳定的 Pod 生命周期原语，让安全 agent、代理和可观测性 sidecar 与业务负载一起运行变得更安全、更可靠。 | <https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/> |
| 递归只读（RRO）挂载 | v1.33 | 晋升 stable，允许卷以完全只读的方式挂载（包括 subpath），从而封掉攻击者此前可以在「号称只读」的挂载点上利用的写入路径。 | <https://kubernetes.io/blog/2023/10/11/recursive-read-only-mounts-beta/> |
| 使用选择器的细粒度授权 | v1.34 | 授权器（内置与 webhook）现在可以依据字段/标签选择器做决策，因此策略能够把 `list`/`watch`/`deletecollection` 请求限制为例如「仅限绑定到某个特定节点的 Pod」。 | <https://github.com/kubernetes/enhancements/issues/4601> 与 <https://kubernetes.io/docs/reference/access-authn-authz/authorization/> |
| 将匿名请求限制到特定端点 | v1.34 | 匿名访问可以被限制到一份显式的端点白名单，例如 `/healthz`、`/readyz`、`/livez`，从而缩小 RBAC 误配把资源意外暴露给未认证用户时的影响面。 | <https://kubernetes.io/docs/reference/access-authn-authz/authentication/#anonymous-requests> |
| 有序的命名空间删除 | v1.34 | 命名空间删除现在遵循固定顺序，Pod 会先于 NetworkPolicy 这类依赖资源被移除，缓解了工作负载可能在预期网络控制已不存在的情况下继续运行的窗口（例如 CVE-2024-7598）。 | <https://kubernetes.io/blog/2025/08/27/kubernetes-v1-34-release/> |

> 💡 **译注**：这几项里最容易被低估的是「有序命名空间删除」。命名空间删除默认是并发的，旧行为下 NetworkPolicy 可能先于 Pod 消失，而 Pod 还在继续跑——此时它既不隔离也不受限，只是短暂失去了网络管控。CVE-2024-7598 正属于这一类窗口。改成「先 Pod、后依赖资源」的顺序之后，删除过程虽然慢一点，但任何时刻都不存在「负载在跑、策略没了」的状态，这才是它的安全价值。

先把六项 stable 按「认证 / 授权 / 隔离」三条线摊开看，比按版本号罗列更容易判断该依赖什么、还缺什么：

{{< figure src="/images/posts/cncf/1372-kubernetes-security-2025-stable-features-and-2026-preview/01-three-layers.svg"
    caption="2025 年的 stable 特性按认证、授权、隔离分组；虚线框是 v1.35 中对应的 alpha / beta 后继特性，也就是 2026 年最可能转正的部分。" >}}

### 未来已来：2026 年可以期待什么

看 Kubernetes 1.35 中的 alpha 与 beta 特性，就能比较清楚地判断 2026 年哪些会晋升 stable。以下这些改进会进一步巩固 Kubernetes 作为安全平台的地位：

| 特性 | v1.35 阶段 | KEP | 说明 | 文档 |
| --- | --- | --- | --- | --- |
| 强化 kubelet 服务证书校验 | 1.35 新增 alpha | [KEP-4872](https://github.com/kubernetes/enhancements/issues/4872) | 增加 API server 侧的检查，要求 kubelet 服务证书的 CN 匹配 `system:node:<nodename>`，封掉节点冒用型的中间人攻击。 | <https://github.com/kubernetes/enhancements/issues/4872> |
| 受限模拟（Constrained impersonation） | 1.35 新增 alpha | [KEP-5284](https://github.com/kubernetes/enhancements/issues/5284) | 收紧 impersonation 语义：发起模拟的用户不能借被模拟的身份去做他自己本来不被允许的操作，降低高权限调试流程或代理流程的风险。 | <https://github.com/kubernetes/enhancements/issues/5284> |
| HostNetwork Pod 的 user namespace | 1.35 新增 alpha | [KEP-5607](https://github.com/kubernetes/enhancements/issues/5607) | 允许 `hostNetwork: true` 的 Pod 同时保持 `hostUsers: false`，让工作负载能访问宿主机网络栈、却不必因此获得宿主机用户权限——Pod 被攻破时的隔离性更好。 | <https://github.com/kubernetes/enhancements/issues/5607> |
| 通过 Secrets 传递 CSI ServiceAccount token | 1.35 新增 alpha | [KEP-5538](https://github.com/kubernetes/enhancements/issues/5538) | 把 CSI driver 的 ServiceAccount token 从 `volumeContext` 移入专门的 secrets 字段，将敏感凭证与非敏感元数据分离，减少意外泄露。 | <https://github.com/kubernetes/enhancements/issues/5538> |
| 更稳健的镜像拉取授权 | 1.35 新增 beta | [KEP-2535](https://github.com/kubernetes/enhancements/issues/2535) | 引入 `imagePullCredentialsVerificationPolicy`，让 kubelet 即使在镜像已被缓存的情况下也重新校验仓库凭证，封掉 Pod 复用预拉取镜像、绕过鉴权的场景。 | <https://github.com/kubernetes/enhancements/issues/2535> |
| 用于 mTLS 的 Pod 证书 | 1.35 晋升 beta | [KEP-4317](https://github.com/kubernetes/enhancements/issues/4317) | `PodCertificateRequest` API 与 `PodCertificate` 卷来源进入 beta，使为工作负载签发 X.509 证书更容易，可在 Pod 与 API server 或其他服务之间实现一等公民级别的 mTLS。 | <https://github.com/kubernetes/enhancements/issues/4317> |
| Pod 级 user namespace | 1.35 默认开启的 beta | [KEP-127](https://github.com/kubernetes/enhancements/issues/127) | 此前处于 alpha/beta 且需要显式开启的 Pod 级 user namespace，如今成为更成熟的加固选项：Pod 内以 root 运行，宿主机上却是无特权用户，多租户隔离更好。 | <https://github.com/kubernetes/enhancements/issues/127> |
| 镜像卷（OCI ArtifactImageVolume） | 1.35 晋升 beta | [KEP-4639](https://github.com/kubernetes/enhancements/issues/4639) | 把 OCI 镜像当作只读卷使用进入 beta，实现二进制与内容分离。从安全角度看，这会要求围绕「哪些仓库、哪些镜像允许挂载进 Pod」制定更严格的策略。 | <https://github.com/kubernetes/enhancements/issues/4639> |

> 💡 **译注**：KEP-2535 针对的是一个真实存在的绕过路径：镜像被拉取并缓存之后，即使仓库凭证已经失效或被收回，节点仍能直接用本地缓存启动 Pod，等于「鉴权只发生在第一次」。新增的校验策略让 kubelet 在启动 Pod 时再检查一次凭证，代价是多一次仓库交互，收益是收回了这条缓存后门。

### 结论

user namespace 仍在持续演进，已在近期版本中到达 beta 并默认开启——这是提升工作负载隔离能力的重要加固手段。

往前看，密钥管理方面的进展，例如用于 mTLS 的 Pod 证书（v1.35 beta，KEP-4317）与更稳健的镜像拉取授权（beta，KEP-2535），有望在整个 Kubernetes 环境中强化凭证处理与工作负载身份。

跟踪 alpha 到 stable 的生命周期，对 DevSecOps 团队来说仍是值得保持的习惯。在预生产环境中评估新兴特性，有助于做出有依据的采用决策，帮助组织跟上不断演变的安全需求。

---

## 总结

- **2025 年主线是「把已有机制收得更紧」**：token 绑定、匿名端点白名单、选择器级授权、有序命名空间删除，都是在既有 API 上压缩攻击窗口，而不是引入全新体系。
- **升级到 v1.33/v1.34 就能拿到现成收益**：RRO 挂载、sidecar 原语、ServiceAccount token 绑定均已 stable，无需额外 feature gate。
- **v1.35 的三项建议先进预发**：user namespace 默认开启、Pod 证书 beta、镜像拉取凭证重校验，都会改变既有工作负载的行为，需要提前验证兼容性。
- **容易踩的坑**：匿名端点白名单收得过紧会打断依赖 `/metrics`、`/version` 的采集；开启 RRO 后，任何「往只读挂载里写文件」的旧镜像会立刻失败。
- **判断方法**：一个特性从 alpha 到 stable 通常要跨 2–3 个版本，年终复盘时按「stable 可用 / beta 可评估 / alpha 只看方向」三档分类，比逐条追 KEP 更可操作。
