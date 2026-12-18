# Kubernetes 1.30：结构化认证配置进入 Beta

> 原文标题：Kubernetes 1.30: Structured Authentication Configuration Moves to Beta
> 原文链接：https://kubernetes.io/blog/2024/04/25/structured-authentication-moves-to-beta/
> 发布日期：2024-04-25
> 原文作者：Anish Ramasekar (Microsoft)

---

## 核心要点

- Kubernetes 1.30 把**结构化认证配置（Structured Authentication Configuration）**推进到 Beta，并默认启用；`apiVersion` 为 `apiserver.config.k8s.io/v1beta1`，`kind: AuthenticationConfiguration`。
- 最大变化是可以在**同一个 API server 里并列配置多个 JWT authenticator**，不再需要 Dex 之类的中间层来聚合多个身份提供方（IdP）。
- 配置文件支持**热加载**：增删改 authenticator 不必重启 kube-apiserver，这是旧的 `--oidc-*` 参数做不到的。
- 用 **CEL** 做 claim 校验与映射，可以写 `claims.hd == "example.com"`、`!user.username.startsWith('system:')` 这类规则，也能一次配置多个 audience。
- 特性**向后兼容**：`--oidc-*` 命令行参数继续可用；但 `--authentication-config` 与任何 `--oidc-*` 同时出现会被判定为错误配置，API server 直接退出。
- `--oidc-signing-algs` 在配置文件里**没有对应字段**，1.30 的 authenticator 支持 `oidc.go` 中列出的全部非对称算法。

## 导读

这篇文章回答的是「Kubernetes 的认证配置为什么必须从命令行参数搬到文件」：旧的 `--oidc-*` 只能配一个 OIDC authenticator、改配置要重启 API server，而多 IdP 场景往往要在中间加一层 Dex。1.30 的 Beta 版本给出的是声明式的 `AuthenticationConfiguration` 文件，支持多个 JWT authenticator、CEL 表达式校验与字段映射、自定义 discovery 地址，并且能热加载。文章给出完整的双 authenticator 配置示例、从命令行参数迁移的对照写法，以及 v1.31 的后续计划。

---

随着 Kubernetes 1.30 的发布，我们（SIG Auth）把结构化认证配置推进到了 Beta。

今天的文章讲的是*认证*：弄清是谁在执行某个操作，并确认他确实是其所声称的那个人。明天请回来看 Kubernetes v1.30 在*鉴权*（决定某人能访问什么、不能访问什么）方面有什么新东西。

## 动机

Kubernetes 长期以来一直需要一个更灵活、更可扩展的认证系统。现有系统虽然强大，但在某些场景下存在一些限制，让它难以使用。例如，无法同时使用同一类型的多个 authenticator（比如多个 JWT authenticator），也无法在不重启 API server 的情况下修改配置。结构化认证配置特性是解决这些限制的第一步，它提供了一种更灵活、更可扩展的方式来配置 Kubernetes 中的认证。

## 什么是结构化认证配置？

Kubernetes v1.30 在「基于文件配置认证」的实验性支持之上继续推进，该支持以 Alpha 形式在 Kubernetes v1.30 中加入。在这个 Beta 阶段，Kubernetes 只支持配置 JWT authenticator，它是现有 OIDC authenticator 的下一代形态。JWT authenticator 是一个使用符合 JWT 规范的 token 来认证 Kubernetes 用户的 authenticator。它会尝试解析原始 ID token，并验证该 token 是由所配置的 issuer 签名的。

Kubernetes 项目之所以增加「从文件读取配置」，是因为它比命令行参数更灵活（命令行参数继续可用，也仍然受支持）。支持配置文件也让后续版本里交付更多改进变得更简单。

> 💡 **译注**：原文这里写着「以 Alpha 形式在 Kubernetes v1.30 中加入」，这是笔误——结构化认证配置的 Alpha 是在 v1.29 引入的（KEP-3331），1.30 才升到 Beta。保留原文表述是为了忠实，但按版本规划理解时以 v1.29 Alpha → v1.30 Beta 为准。

### 结构化认证配置的好处

以下是「用配置文件来配置集群认证」为什么是件好事：

1. **多个 JWT authenticator**：你可以同时配置多个 JWT authenticator。这样就能直接使用多个身份提供方（例如 Okta、Keycloak、GitLab），而不需要 Dex 这样在多个 IdP 之间做多路复用的中间层。
2. **动态配置**：你可以在不重启 API server 的情况下修改配置。这样就能在不中断 API server 的前提下增删改 authenticator。
3. **任意符合 JWT 规范的 token**：你可以用任何符合 JWT 规范的 token 来做认证。这样就能使用任何支持 JWT 的身份提供方签发的 token。合法 JWT payload 的最低要求是必须包含 Kubernetes 文档中[结构化认证配置](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#using-authentication-configuration)页面所记录的 claim。
4. **CEL（Common Expression Language）支持**：你可以用 [CEL](https://kubernetes.io/docs/reference/using-api/cel/) 判断 token 的 claim 是否与用户在 Kubernetes 中的属性（例如 username、group）匹配。这样就能用复杂逻辑来判断 token 是否有效。
5. **多个 audience**：你可以为单个 authenticator 配置多个 audience。这样一个 authenticator 可以服务多个 audience，例如 `kubectl` 和 dashboard 使用不同的 OAuth client。
6. **使用不支持 OpenID Connect discovery 的身份提供方**：你可以使用那些不支持 [OpenID Connect discovery](https://openid.net/specs/openid-connect-discovery-1_0.html) 的身份提供方。唯一的要求是把 discovery 文档托管在 issuer 之外的位置（例如集群本地），并在配置文件中指定 `issuer.discoveryURL`。

## 如何使用结构化认证配置

要使用结构化认证配置，你在 API server 上用 `--authentication-config` 命令行参数指定认证配置的路径。配置文件是一个 YAML 文件，用于声明 authenticator 及其配置。下面是一个配置了两个 JWT authenticator 的示例配置文件：

```
apiVersion: apiserver.config.k8s.io/v1beta1
kind: AuthenticationConfiguration
# Someone with a valid token from either of these issuers could authenticate
# against this cluster.
jwt:
- issuer:
    url: https://issuer1.example.com
    audiences:
    - audience1
    - audience2
    audienceMatchPolicy: MatchAny
  claimValidationRules:
    expression: 'claims.hd == "example.com"'
    message: "the hosted domain name must be example.com"
  claimMappings:
    username:
      expression: 'claims.username'
    groups:
      expression: 'claims.groups'
    uid:
      expression: 'claims.uid'
    extra:
    - key: 'example.com/tenant'
      expression: 'claims.tenant'
  userValidationRules:
  - expression: "!user.username.startsWith('system:')"
    message: "username cannot use reserved system: prefix"
# second authenticator that exposes the discovery document at a different location
# than the issuer
- issuer:
    url: https://issuer2.example.com
    discoveryURL: https://discovery.example.com/.well-known/openid-configuration
    audiences:
    - audience3
    - audience4
    audienceMatchPolicy: MatchAny
  claimValidationRules:
    expression: 'claims.hd == "example.com"'
    message: "the hosted domain name must be example.com"
  claimMappings:
    username:
      expression: 'claims.username'
    groups:
      expression: 'claims.groups'
    uid:
      expression: 'claims.uid'
    extra:
    - key: 'example.com/tenant'
      expression: 'claims.tenant'
  userValidationRules:
  - expression: "!user.username.startsWith('system:')"
    message: "username cannot use reserved system: prefix"
```

这条链路在 API server 内是这样走的：客户端带着 token 来，某个 authenticator 认领它，CEL 表达式对 claim 做校验和映射，最终产出一个 Kubernetes 眼中的用户。

![结构化认证配置的处理链路：token 依次经过 issuer 匹配与签名校验、CEL claim 校验，最后按 claimMappings 映射成 username / groups / uid / extra。](/images/posts/kubernetes/579-structured-authentication-moves-to-beta/01-auth-chain.svg)

> 💡 **译注**：`claimValidationRules` 只回答「这个 token 能不能用」，`claimMappings` 才回答「用起来是谁」。两者分开设计的好处是：想临时收紧某个租户的准入，只加一条校验规则即可，不必动映射；而映射改了也不会影响「谁能通过」这一层的语义。示例里的 `userValidationRules` 更进一步，拦在映射之后，用来防止 IdP 侧被篡改后伪造出 `system:` 前缀的用户名——这一点很关键，因为 `system:masters` 这类组名一旦被外部 IdP 注入，等于直接拿到集群管理权限。

## 从命令行参数迁移到配置文件

结构化认证配置特性的设计与现有的、基于命令行参数的 JWT authenticator 配置方式保持向后兼容。这意味着你可以继续用现有的命令行参数来配置 JWT authenticator。不过我们（Kubernetes SIG Auth）建议迁移到新的基于配置文件的方式，因为它更灵活、更可扩展。

#### 注意

如果你在指定 `--authentication-config` 的同时又指定了任何一个 `--oidc-*` 命令行参数，这属于错误配置。这种情况下，API server 会报错并立即退出。

如果你想切换到结构化认证配置，必须移除 `--oidc-*` 命令行参数，改用配置文件。

下面是一个从命令行参数迁移到配置文件的示例：

### 命令行参数

```
--oidc-issuer-url=https://issuer.example.com
--oidc-client-id=example-client-id
--oidc-username-claim=username
--oidc-groups-claim=groups
--oidc-username-prefix=oidc:
--oidc-groups-prefix=oidc:
--oidc-required-claim="hd=example.com"
--oidc-required-claim="admin=true"
--oidc-ca-file=/path/to/ca.pem
```

配置文件里没有与 `--oidc-signing-algs` 等价的字段。对于 Kubernetes v1.30，authenticator 支持 [`oidc.go`](https://github.com/kubernetes/kubernetes/blob/b4935d910dcf256288694391ef675acfbdb8e7a3/staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go#L222-L233) 中列出的所有非对称算法。

### 配置文件

```
apiVersion: apiserver.config.k8s.io/v1beta1
kind: AuthenticationConfiguration
jwt:
- issuer:
    url: https://issuer.example.com
    audiences:
    - example-client-id
    certificateAuthority: <value is the content of file /path/to/ca.pem>
  claimMappings:
    username:
      claim: username
      prefix: "oidc:"
    groups:
      claim: groups
      prefix: "oidc:"
  claimValidationRules:
  - claim: hd
    requiredValue: "example.com"
  - claim: admin
    requiredValue: "true"
```

## 下一步

对于 Kubernetes v1.31，我们预期该特性仍停留在 Beta，以便收集更多反馈。在接下来的几个版本里，我们想研究：

- 通过 CEL 表达式让分布式 claim（distributed claims）可用。
- 为访问 `issuer.url` 和 `issuer.discoveryURL` 提供 egress selector 配置支持。

你可以在 Kubernetes 文档的[结构化认证配置](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#using-authentication-configuration)页面了解更多关于该特性的信息。也可以跟踪 [KEP-3331](https://kep.k8s.io/3331) 来了解后续 Kubernetes 版本中的进展。

## 试一试

在这篇文章中，我介绍了结构化认证配置特性在 Kubernetes v1.30 中带来的好处。要使用该特性，你必须用 `--authentication-config` 命令行参数指定认证配置的路径。从 Kubernetes v1.30 起，该特性处于 Beta 并默认启用。如果你想继续用命令行参数而不是配置文件，它们会照原样继续工作。

我们很希望听到你对这个特性的反馈。请在 Kubernetes Slack 的 [#sig-auth-authenticators-dev](https://kubernetes.slack.com/archives/C04UMAUC4UA) 频道联系我们（需要邀请的话访问 <https://slack.k8s.io/>）。

## 如何参与

如果你有兴趣参与该特性的开发、分享反馈，或参与其他正在进行的 SIG Auth 项目，请在 Kubernetes Slack 的 [#sig-auth](https://kubernetes.slack.com/archives/C0EN96KUY) 频道联系我们。

也欢迎参加每两周一次的 [SIG Auth 会议](https://github.com/kubernetes/community/blob/master/sig-auth/README.md#meetings)，会议在每个隔周的周三举行。

---

## 总结

- **从参数到文件**：`--authentication-config` 指向一个 `AuthenticationConfiguration` 文件，把 authenticator 的声明从启动参数里解耦出来；这也正是热加载能够成立的物理前提。
- **多 IdP 不再需要中间层**：一个 `jwt` 列表里可以并列多个 issuer，Okta、Keycloak、GitLab 各占一项，示例中的第二个还演示了 discovery 文档放在 issuer 之外时的 `discoveryURL` 写法。
- **CEL 把「校验」和「映射」都变成表达式**：`claimValidationRules` 管准入、`claimMappings` 管身份、`userValidationRules` 管映射后的兜底，三者组合能表达命令行参数无法表达的规则。
- **迁移是强互斥的**：`--authentication-config` 和 `--oidc-*` 不能共存，API server 会直接退出；切换时必须把旧参数删干净，而不是加一条新参数就算完。
- **两处需要留意的空白**：`--oidc-signing-algs` 无对应字段（1.30 直接用全部非对称算法），egress selector 支持也还没做——如果你的 API server 出网必须经过代理，v1.30 的 `issuer.url` 访问还得另想办。
