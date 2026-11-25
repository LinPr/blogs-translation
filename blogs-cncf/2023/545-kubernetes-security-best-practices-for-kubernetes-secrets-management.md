# Kubernetes 安全：Kubernetes Secrets 管理的最佳实践

> 原文标题：Kubernetes security: best practices for Kubernetes secrets management
> 原文链接：https://www.cncf.io/blog/2023/09/28/kubernetes-security-best-practices-for-kubernetes-secrets-management/
> 发布日期：2023-09-28
> 原文作者：John Walsh（CyberArk）

---

## 核心要点

- Red Hat《The State of Kubernetes Security in 2022》显示，93% 的受访者在过去 12 个月内至少经历过一次 Kubernetes 安全事件，53% 发现过配置错误；一次配置错误就足以让攻击者拿到立足点。
- 原生 Kubernetes Secret 只做 base64 编码而非加密，且仅在该集群内可见——跨集群、跨 serverless（如 AWS Lambda）的凭据分发它管不了。
- 「Secret Zero」问题无法靠引入一个保管主密钥的系统消除：vault token 本身又成了新的 secret zero，Uber 事件说明了它被攻破的代价。
- 四条落地实践：先画清楚哪个容器需要哪个 secret（不做无谓共享）、上集中式密钥管理、定期审计关键系统访问、RBAC + 基于证书的多因素认证，再加上定期轮转。
- 更彻底的方向是「无密钥」：Secretless Broker 让应用只连 localhost，由 sidecar 代表它认证并取密建连，应用自身再也拿不到凭据。

## 导读

这是一篇关于 Kubernetes 密钥管理的实践总结。它先摆出现状：容器化普及了，但凭据的安全分发仍是容器环境里最难的一环，而原生 Secret 只解决了「不太裸露地存」，没解决「安全地给、安全地换、安全地跨边界」。文章随后拆解 Secret Zero、日志与代码仓库泄漏、安全孤岛三类典型问题，给出四条管理实践，最后用 CyberArk Conjur 的 Kubernetes 集成作为落地示例——一个 Conjur 服务端插件加一个 Secretless Broker sidecar，组成 TLS 握手式的两端。带有明显的厂商视角，但问题清单和检查项本身是通用的。

---

Kubernetes 从诞生至今已经走了很远。但随着容器化普及，[Kubernetes 安全](https://www.conjur.org/use-cases/kubernetes-security/)始终是头等大事。Red Hat 的《[The State of Kubernetes Security in 2022](https://www.redhat.com/en/resources/state-kubernetes-security-report)》发现，93% 的受访者在过去十二个月里经历过至少一次 Kubernetes 环境的安全事件。这类事件可能直接导致收入损失，甚至客户流失。

但好消息也有。该报告同时发现，越来越多的 DevSecOps 团队开始在软件开发生命周期里处理安全问题，Kubernetes 也不例外：43% 的受访者认为 DevOps 是对 Kubernetes 安全负主要责任的角色，78% 已经有处于推进中或起步阶段的 DevSecOps 举措。也就是说，现在正是用 DevSecOps 方法论改善 Kubernetes 安全的好时机——把安全左移进开发生命周期，包括管好 Kubernetes 使用的那些密钥。本文会梳理一些背景概念与实践，面向希望以[密钥管理](https://www.conjur.org/solutions/secrets-management/)、认证和授权为重点提升 Kubernetes 安全的 DevSecOps 团队。

许多开发者已经接受了 Kubernetes 这类容器编排器，用它自动化部署、扩缩容、跨主机集群运行应用容器等关键任务。Kubernetes 支撑不可变基础设施：容器可以被销毁、替换、自愈。它以声明式方式描述容器与 Pod 需要的资源，由 Kubernetes 决定把资源放在哪里，从而降低部署摩擦。

然而，在 Kubernetes 这样的容器化环境里，最大的挑战之一是**安全地分发**应用完成实际工作所需的凭据/密钥。Kubernetes 提供了网络安全方面的资源（比如控制哪些容器和 Pod 之间可以互相通信），也内置了一些基础的密钥管理能力，但它并不负责保护 Kubernetes 内部与外部都需要的那些密钥。

好在开发者可以采取几个关键步骤来加固 Kubernetes 环境的安全，包括：

- 弄清楚需要管控哪些认证与授权密钥，以及它们在集群里的理想位置。
- 了解为已部署的 Pod 配置、存储和管理密钥的最安全方式。

## Kubernetes Secret 的类型

密钥（secret）是用于身份认证、并授权访问特权账户、应用与服务的数字凭据。常见例子包括：

- 用户密码或自动生成的密码
- API token、GitHub token 及其它应用密钥/凭据
- 容器化应用里硬编码的凭据
- Secure Shell（SSH）密钥
- 用于安全通信、数据收发（如 TLS 与 SSL）的私有证书
- 用于 PGP 等系统的私有加密密钥
- 系统与系统之间的密码
- 设备的一次性密码

具体来说，跑在 Kubernetes 集群里的一个 Web 应用容器，可能需要 API key 才能调用外部 API，或者需要用户名密码才能访问数据库。

## Kubernetes 集群密钥管理的挑战

Kubernetes 通过 [Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/) 提供了基础的密钥管理能力。在 Kubernetes Secrets 的语境里，Secret 是一个包含少量敏感数据（密码、token、密钥等）的对象。Secret 可以以环境变量或挂载文件的形式注入 Pod 容器。

Kubernetes 里的 Secret 分两类：内置的和自定义的。

- **内置 Secret** 由 Kubernetes 的 service account 自动创建，并随 API 凭据一起挂到容器上。可以按需禁用或覆盖。
- **自定义 Secret** 允许你定义自己的敏感数据，并创建自定义 Secret 来存储它。

虽然 Kubernetes Secrets 比直接在 Pod 或 Docker 镜像构建里写死更安全、更灵活，但它有几个明显缺陷。

Kubernetes Secrets 以 base64 编码字符串存储用户名和密码。虽然能挡住随手浏览，但文本编码不是加密。而且存储的 Secret 只在保存它的那个集群内可见。

这对很多云上部署场景并不合适。组织常常既有跑在 Kubernetes 里的容器化应用，也有用 AWS Lambda 等 serverless 函数和其它云原生工具构建的应用。

「[Secret Zero](https://developer.cyberark.com/blog/avoiding-secret-zero-securely-introducing-secrets-with-conjur/)」问题同样悬而未决。很多密钥管理方案依赖一把主密钥（也就是「secret zero」）来保护所有密钥：主凭据被拆分成角色标识和另一部分机密信息，用来换取访问 vault 的 token。但这只是引入了一个新的 secret zero（secret zero 里再套一层 secret zero），因为现在要保护的是 vault token。而[最近的 Uber 事件](https://www.cyberark.com/resources/blog/unpacking-the-uber-breach)已经证明，一旦 secret zero 被攻破，安全后果是毁灭性的。前面提到的 Red Hat 报告也发现，53% 的受访者在过去 12 个月内检测到过 Kubernetes 配置错误。只要有一处配置错误（参见 [Tesla 事件](https://www.wired.com/story/cryptojacking-tesla-amazon-cloud/)），攻击者就能在关键系统里拿到立足点。

密钥还会[通过日志、调试记录、其他开发者可访问的应用代码，甚至 GitHub、GitLab 这类源码管理工具泄漏出去](https://developer.cyberark.com/blog/how-to-scan-github-repositories-for-secrets-credentials-with-open-source/)。

此外还有「安全孤岛」的风险：包括 Kubernetes 在内的许多厂商自建平台彼此缺乏互操作性，每引入一个新工具，都可能带来不同的安全能力和成熟度。

> 💡 **译注**：Secret Zero 之所以难解，是因为它是「引导问题」（bootstrap problem）而非实现缺陷——任何自动化的密钥分发都必须有一个初始信任锚。业界的绕法是把这个锚从「静态共享密钥」换成「平台自身提供的、短期且可验证的工作负载身份」，例如 Kubernetes 的 service account token、SPIFFE/SPIRE 的 SVID，或者云上的 IAM role。这样即使某一层被攻破，能拿到的也只是短期凭据，而不是可以横向复用的长期主密钥。

## Kubernetes 密钥管理的最佳实践

无论你把密钥存在哪里，都要先精确梳理清楚哪些容器需要访问哪些密钥。绝不要在非必需的地方共享密钥。

采用[集中式密钥管理](https://developer.cyberark.com/blog/secrets-management-overview-for-developers-devops/)方案，能让组织对整体 Kubernetes 安全态势有一个集中视图，使审计、访问控制和密钥管理都更好操作。它帮助你理解并控制各个容器与服务之间如何交互。

为了限制未授权访问并证明合规，要定期审计关键系统的访问。集中式审计轨迹能让关键安全事件变得可见。

实施基于角色的访问控制（RBAC）与多因素认证（如证书）。RBAC 依据一份包含角色维度、时间维度和任务维度的访问管理策略来授权密钥访问。但如果密钥提供方把密钥交给了冒充者，这些保护就不够了。因此，需要用强多因素认证来验证请求密钥的容器——用只有可信容器才具备的多个属性（比如证书）来核验身份。

还有一条经常被忽略的简单规则：定期轮转、更换密钥。

## 落地 Kubernetes 密钥管理

Kubernetes 提供了多种使用密钥的方式：作为文件内容挂载、作为环境变量、或直接写在配置文件里——可以明文（非常糟糕的主意），也可以编码后存放。

无论哪种方式，你和你的团队都必须在值变化时维护并更新它们。而且，任何需要更新密钥的人都必须能访问你保存 Kubernetes 配置的地方（大概是个代码仓库），这又会引入别的安全问题。

为了帮助保护密钥，CyberArk Conjur 提供了一系列企业与开源方案：

[Conjur Open Source](https://developer.cyberark.com/) 通过提供具备强密钥管理能力的接口来消除安全孤岛——在各工具栈、平台和云环境之间一致且安全地认证、控制和审计非人类访问。Conjur 帮助组织保护密钥并落实管理最佳实践，包括强认证、最小权限、RBAC、凭据轮转、管理与审计。

Conjur 的 Kubernetes 集成提供了一种 Kubernetes 原生方案，在密钥分发给容器的过程中保护它们。该集成通过双向 TLS 安全地分发密钥，所用通道建立在与 [SPIFFE](https://spiffe.io/)（Secure Production Identity Framework for Everyone）兼容的 x509 证书之上。

Conjur 的 Kubernetes 集成由两部分组成，类似于 TLS 握手中的服务端与客户端：

- 一个 Conjur 插件，为 Conjur 增加 Kubernetes 认证能力。装上这个插件后，Conjur 就是服务端。
- 一个与应用一起部署的 sidecar 容器，代表应用与 Conjur 完成认证。这个 sidecar 容器就是客户端。

可以用 Kubernetes Authenticator Client 把 Pod 认证到 Conjur。你也可以用 Conjur API 或 [Summon](https://github.com/cyberark/summon) 工具拉取密钥，建立连接。

Secretless Broker 这个 sidecar 简化了 Kubernetes 中容器化应用安全访问数据库、基于 HTTPS 的 Web 应用与服务的方式，让你能无缝连接到目标系统。

当应用需要安全访问某个资源时，它先向 Secretless Broker 发起本地连接请求。Secretless Broker 自动认证该应用、从密钥提供方取回所需凭据，并建立到数据库或其它资源的连接。这样应用本身不再持有凭据，也就避免了意外的泄漏或暴露。

你可以用 Conjur 管理密钥（而不是用 Kubernetes 自带的方式创建和使用密钥），再通过 Conjur API、Summon 或 Secretless Broker 安全地读取它们的值。

{{< figure src="/images/posts/cncf/545-kubernetes-security-best-practices-for-kubernetes-secrets-management/01-secretless-flow.svg"
    caption="Conjur 的 Kubernetes 集成：应用只向 localhost 的 Secretless Broker 发起连接，认证与取密由 sidecar 经 mTLS 完成，凭据因此不落到应用进程里。" >}}

你也可以用 Conjur API 或 Summon 直接从 Conjur、或从 Conjur 管理的文件中取值：

```
DB_USERNAME: !var my-app/db/username

DB_PASSWORD: !var my-app/db/password

REGION: us-east-1

SSL_CERT: !var:file ssl/certs/private
```

然后在 Kubernetes 里照常使用这些变量，比如通过 kubectl：

```
kubectl create configmap secrets-config --from-env-file=<secretsfile>
```

## Kubernetes 安全的下一步

准备好用 K8s 密钥管理提升 Kubernetes 安全了吗？可以试试这个托管式的交互式 Kubernetes 安全教程，或者直接从零搭建 Conjur OSS 环境，把容器内与容器周边的应用密钥保护起来。更多搭建细节可参阅 Conjur 技术[文档](https://docs.conjur.org/Latest/en/Content/Resources/_TopNav/cc_Home.htm)与 [GitHub](https://github.com/cyberark/secrets-provider-for-k8s)。你也可以看看其它密钥管理教程与[博客](https://developer.cyberark.com/blog/)文章。

---

## 总结

- **原生 Secret 是「编码」，不是「加密」**：base64 只能防随手浏览，能读到 etcd 或 API 的人就能读到明文；真正需要的是访问控制、加密与外部密钥系统三者叠加。
- **Secret Zero 是引导问题，换不出解**：把主密钥搬进 vault 只是把攻击面平移了一层，正解是把长期共享密钥换成平台签发的短期工作负载身份。
- **共享范围就是爆炸半径**：先画出「容器 → 密钥」的映射再动手，只在必需处共享；这一张图决定了出事时有多少系统一起沦陷。
- **认证要认容器，不认「能连上」**：RBAC 只回答「这个身份能不能读」，多因素认证才回答「这个请求者是不是真的是那个容器」——后者需要证书这类只有可信容器才持有的属性。
- **无密钥访问是终点形态**：Secretless Broker 把凭据从应用进程里彻底移走，泄漏面从「应用代码 + 日志 + 镜像」收缩到「一个 sidecar」。
- 别忘了最便宜的那条：**定期轮转**。密钥的生命周期长度，往往比它的存储方式更能决定事故代价。
