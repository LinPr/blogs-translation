# 2023 年值得关注的 Kubernetes 安全工具

> 原文标题：Top Kubernetes security tools in 2023
> 原文链接：https://www.cncf.io/blog/2023/07/26/top-kubernetes-security-tools-in-2023/
> 发布日期：2023-07-26
> 原文作者：Ben Hirschberg

---

## 核心要点

- Kubernetes 安全按 4C 分四层：Cloud、Cluster、Container、Code；下层被攻破，上层做得再严也白费。
- Red Hat 的报告显示，2022 年有 93% 的人在自己的 Kubernetes 环境中遇到过安全问题。
- 集群层的清单最长：API 流量走 TLS、所有客户端必须认证、认证后再授权、控制 kubelet 访问、限制 namespace 资源量与并发用户、最小权限运行、禁用多余内核模块、用 NetworkPolicy 收口、禁止容器访问云 API 元数据。
- 容器层四件事：镜像漏洞扫描、镜像签名与强制校验、禁止特权用户、选择隔离更强的 runtime。
- 工具按域分工：Kubescape（配置与合规）、Cilium（网络）、Falco（运行时）、Checkov（IaC）、Kong（API 网关）、Kube-audit（审计）——没有单一工具能覆盖 4C。

## 导读

Kubernetes 的安全问题很少是「被攻破」这么戏剧化，更多是配置写错了一行、镜像里带了个旧依赖、某个 Pod 跑在特权模式。这篇文章先把安全拆成 4C 四层，逐层列出该做的事，然后按域介绍六个工具。它不是在评「哪个工具最好」，而是在告诉你：不同层需要不同的检测手段，组合起来才叫覆盖。如果你正在给集群做一次安全盘点，这份清单可以直接当检查表用。

---

[Kubernetes 安全](https://www.armosec.io/blog/kubernetes-security-best-practices/)是应用生命周期中至关重要的一环，贯穿构建、[部署](https://www.armosec.io/blog/kubernetes-deployment-and-service/)和运行时各个阶段。Kubernetes 的运行时环境是动态且持续变化的：集群被替换、权限被重新分配，安全因此成为 DevOps 不可分割的一部分。

必须确保恶意软件和其他恶意攻击无法进入云环境，因为它们可能导致系统故障、服务器宕机等后果。根据 Red Hat 的一份报告，2022 年有 [93%](https://developers.redhat.com/e-books/2022-state-kubernetes-security-report) 的人在自己的 Kubernetes 环境中遇到过安全问题。

为了确保 Kubernetes 基础设施安全可靠，DevOps 工程师会借助 Kubernetes 安全工具。这类工具会检查环境中的漏洞、错误配置以及其他会扩大攻击面的问题。考虑到组织的环境可能非常庞大，包含大量集群、容器和节点，工程师会借助安全工具来简化安全工作。

## Kubernetes 的安全域

Kubernetes 安全可以分为四层，也就是常说的 4C：

- Cloud（云）
- Cluster（集群）
- Container（容器）
- Code（代码）

这是必须保障安全的四个层级。但每一层到底意味着什么，又该采取哪些安全措施？别担心，下面逐一解释。

{{< figure src="/images/posts/cncf/467-top-kubernetes-security-tools-in-2023/01-four-cs.svg"
    caption="4C 分层：Cloud 是地基，Cluster 与 Container 逐层收窄权限，Code 是大多数攻击真正发生的地方；任何一层失守，上层的控制都失去意义。" >}}

### Cloud

云是其他一切构建和部署的基础。如果这一层的安全不牢固，其他层的安全措施都会失效。无论你用的是 [Amazon Web Services](https://aws.amazon.com/security)、[IBM](https://www.ibm.com/cloud/security)、[Google Cloud Platform](https://cloud.google.com/security) 还是别的公有云，它们各自都提供了安全建议和最佳实践。经验法则是照着做，以确保云环境的安全。但要留意[共享责任模型](https://www.armosec.io/blog/managed-kubernetes-environment-security-gaps/)里哪些是厂商负责、哪些不是。

### Cluster

下一层是集群层，它有两个关注点：集群组件本身的安全，以及运行在这些集群里的应用的安全。保障集群及其内部应用安全的实践包括：

- 访问集群的所有 API 流量都必须用 [传输层安全（TLS）](https://www.armosec.io/glossary/transport-layer-security-tls/)加密。
- 所有 API 客户端——包括 Kubernetes 基础设施内的节点、代理、调度器等——都必须经过认证。可以根据集群规模选择认证方式：静态 Bearer token、OIDC 或 LDAP。
- 认证之后，不同用户还要经过授权步骤，这样才能把用户与他们对应资源的权限匹配起来。没有某个资源权限的用户，就无法访问或操作该资源。
- DevOps 工程师还必须控制对 kubelet 的访问——kubelet 暴露的端点可以控制节点和容器。
- 限制分配给某个 namespace 的资源数量。
- 限制同时访问某个资源的最大用户数。
- 根据容器实际承担的功能，控制它能以何种权限运行。
- 不要让容器加载不必要的内核模块。
- 用网络策略控制网络访问，包括控制应用对集群外部的可见性、管理网络规则、允许或禁止节点之间交换信息等。
- 不要允许访问云 API 的元数据。

除此之外，还有许多其他实践可以保障[集群组件安全](https://www.armosec.io/blog/kubernetes-cluster-security/)。

> 💡 **译注**：这一串清单里最容易被忽略的是最后两条——云 API 元数据（`169.254.169.254`）和 kubelet。前者一旦被容器里的 SSRF 或挖矿木马读到，就等于拿到了节点的云凭证；后者默认监听 10250 端口，如果没做认证授权，攻击者可以直接在节点上执行命令。这两处都是「层级越低、权限越大」的典型，所以 4C 才强调下层优先。

### Container

容器是 Kubernetes 安全的第三层。常见的安全挑战与最佳实践包括：

| 容器关注点 | 建议 |
| --- | --- |
| 容器漏洞扫描与操作系统依赖安全 | 作为镜像构建步骤的一部分，扫描容器镜像与容器，发现已知漏洞。 |
| 镜像签名与强制校验 | 对容器镜像签名，为容器内容的可信度建立一套体系。 |
| 禁止特权用户 | 构建容器时，创建的用户只应拥有完成容器目标所需的最低操作系统权限。 |
| 使用隔离更强的容器运行时 | 选择能提供更强隔离的容器运行时类（runtime class）。 |

### Code

代码是安全的最后一层，也是大多数攻击真正发生的地方。因此必须用最好的安全措施保护代码层。常见实践包括：

- 对代码的访问只能经 TLS 进行。
- 根据代码类型，用第三方工具审计代码、检查安全漏洞。
- 限制代码访问，只暴露通信绝对必需的端口。
- 尝试用常见服务攻击的模拟来测试代码，据此了解代码的强度以及它对高频攻击的韧性。

## 顶级 Kubernetes 安全工具

现在你对 Kubernetes 安全已有整体认识，接下来看看几个顶级的 Kubernetes 安全工具。它们能帮你确保 Kubernetes 环境的安全。

### Kubescape

[Kubescape](https://www.armosec.io/kubescape/) 是一款专门面向 Kubernetes 环境与基础设施的安全工具。

- Kubescape 检测错误配置，并给出修复建议，帮你缩小攻击面、加固 Kubernetes 系统。
- Kubescape 还能扫描镜像漏洞，让你清楚进入环境的东西是什么。
- 它支持多种[框架与标准](https://www.armosec.io/blog/kubernetes-security-frameworks-and-guidance/)，确保你的基础设施符合最新安全标准、遵循最佳实践。
- 该工具为环境中复杂的 DevOps 工作流自动化安全与合规检查，也能帮你[保护 CI/CD 流水线](https://www.armosec.io/blog/ci-cd-security/)。
- 此外，它还提供 [RBAC](https://www.armosec.io/blog/a-guide-for-using-kubernetes-rbac/) 配置的可视化图谱。内置查询与临时查询可以帮助你调查并监控对不同资源的访问。

关于安全的其他方面，我们建议看看下面这些工具。以下是各安全领域中专精的领先工具示例：

**工具：[Cilium](https://cilium.io/)**

领域：网络安全

描述：面向 Kubernetes 环境的云原生安全解决方案。

- 集群内的网络可见性与可观测性
- 威胁防护，检测并缓解攻击
- 细粒度的策略执行

**工具：[Falco](https://falco.org/)**

领域：运行时安全

描述：开源的活动监控与入侵检测系统。

- 监控容器，发现可疑行为和潜在威胁
- 借助强大的规则引擎创建自定义规则与策略
- 发送实时告警，让安全事件得到快速响应

**工具：[Checkov](https://www.checkov.io/)**

领域：IaC 安全

描述：用于发现错误配置、缓解风险的开源扫描器。

- 扫描基础设施即代码（IaC）文件与配置
- 提供大量预置策略与最佳实践
- 与 CI/CD 流水线集成，提前采取安全措施

**工具：[Kong](https://konghq.com/)**

领域：API Server 安全

描述：为提升安全性而设计的 API 网关与服务网格平台。

- 为集群内运行的 API 提供认证、授权与访问控制
- 在服务之间提供加密且经过认证的通信
- 提供详细的日志、监控与分析能力

**工具：[Kube-audit](https://github.com/Shopify/kubeaudit)**

领域：合规与治理

描述：用于审计和记录 Kubernetes 集群内活动的工具。

- 捕获与资源、API、配置和用户活动相关的事件
- 为安全入侵与策略违规提供事后分析线索
- 维护完整的审计轨迹，作为监管或内部合规的证明

## 结论

总而言之，使用 Kubernetes 的组织应确保自己部署了强有力的安全措施。随着这类环境变得越来越复杂、越来越动态，对更有效的安全工具的需求也变得关键。

本文讨论的每个工具都能帮你守住 4C 中的某一部分。考虑把工具组合、最佳实践和定期审计结合起来，才能保持安全。

---

## 总结

1. **4C 是排查顺序，不是并列清单**：从 Cloud 到 Code 权限逐层收窄，但风险是自下而上传导的——云层凭证泄露，集群层的 RBAC 再细也没用。
2. **93% 这个数字说明问题出在「配置」而非「漏洞」**：Kubescape、Checkov 这类以基线扫描为核心的工具之所以重要，是因为它们查的是「你写错了什么」，而不是「有没有 0day」。
3. **六个工具分属不同层，别指望一个搞定**：Kubescape 管配置与合规、Cilium 管网络、Falco 管运行时行为、Checkov 管 IaC、Kong 管 API 入口、Kube-audit 管事后追溯。
4. **镜像签名和最小权限用户是最低成本的两项**：它们不需要新工具就能做，却直接砍掉「镜像被替换」和「容器逃逸后直接拿 root」这两条常见攻击路径。
5. **注意原文的立场**：作者来自 ARMO，Kubescape 是自家产品，介绍顺序和篇幅也体现了这一点；选型时应按 4C 逐层评估，而不是照单全收。
