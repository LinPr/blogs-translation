# 用 OpenID Connect（OIDC）保护公网 AWS Application Load Balancer（ALB）

> 原文标题：Securing public AWS Application Load Balancer (ALB) with OpenID Connect (OIDC)
> 原文链接：https://www.cncf.io/blog/2025/01/14/securing-public-aws-application-load-balancer-alb-with-openid-connect-oidc/
> 发布日期：2025-01-14
> 原文作者：Badal Kumar、Siddhant Khisty

---

## 核心要点

- ALB 工作在 **Layer 7**，能按 URL 路径、HTTP header、query 参数做路由决策，因此可以在入口处直接承担认证职责，而不是把未认证流量透传给后端。
- ALB 与 OIDC 的组合本质是：把 ALB 变成**守门人**，未认证请求先被 302 重定向到 IdP（如 Auth0、AWS Cognito、Okta），拿到 ID Token 并通过校验后才放行。
- 落地只需 5 步：Auth0 建 Regular Web Application 取 Client ID/Secret → 建 Kubernetes Secret → 配 4 个 ALB annotation（`auth-type: oidc` 等）→ 在 Auth0 里配 Login/Callback URI → 手工建用户。
- 关键配置项就 5 个：`auth-idp-oidc`（含 Issuer、AuthorizationEndpoint、TokenEndpoint、UserInfoEndpoint、secretName）、`auth-on-unauthenticated-request`、`auth-scope`、`auth-session-timeout`、`auth-type`。
- Callback 路径固定为 **`/oauth2/idpresponse`**，登录 URI 为 `https://<host>/`；两者填错是最常见的失败原因。
- 收益是 SSO + MFA + 细粒度访问控制一次性拿到，代价是认证集中到 IdP，IdP 自身的可用性与用户管理流程成为新的运维面。

## 导读

一个很常见的场景：团队为了扛流量把应用搬上 AWS，配了 ALB 做负载均衡，然后注意力全在「尽快上线」上——结果 ALB 公网可达、没有任何认证，流量还跑在明文 HTTP 上。这篇文章从一个具体的反面案例切入，先解释 ALB 为什么能在第 7 层承担认证，再解释 OIDC 相比裸 OAuth 2.0 多出来的那一层「身份」到底解决了什么，最后给出一份用 Auth0 逐步配置的实操清单，包括容易漏掉的 Kubernetes Secret、annotation 与回调地址。读完你能自己把一个公网 ALB 从「谁都能进」改成「只有通过 IdP 认证的人能进」。

---

**TL;DR：** 学习如何用 OpenID Connect（OIDC）保护你的 AWS Application Load Balancer（ALB），以增强认证、阻止未授权访问，并通过单点登录（SSO）与多因素认证（MFA）实现安全的用户管理，构建安全且可扩展的 Web 应用架构。

想象你是一家成长中技术公司的首席开发者，手上有一个用来管理客户账户的 Web 应用。为了应对不断增长的流量，你决定把应用搬到 AWS，并配一个 Application Load Balancer（ALB）把进来的流量分发到多台服务器上。但在「尽快把应用部署上线」的注意力之下，你忽略了 ALB 的安全，让它公网可达、没有任何认证控制。流量最终走的是明文 HTTP 而不是 HTTPS，敏感数据因此暴露在被拦截的风险中。

结果是：任何人都不需要登录就能访问这个应用，包括恶意行为者。由于没有加密，攻击者可以轻易拦截并窃取用户名、密码、支付信息等敏感数据。此外，缺少认证意味着未授权用户可以进入客户账户，可能修改或删除关键数据。雪上加霜的是，开放的 ALB 还可能成为 DDoS 攻击的目标，压垮服务器、中断真实客户的服务。

要避免这类威胁，当 Application Load Balancer 被用于承载业务关键应用时，就必须把它正确加固。本文会介绍 AWS Application Load Balancer（ALB），以及如何用 OpenID Connect（OIDC）有效地保护它。

## 什么是 AWS Application Load Balancer？

AWS Application Load Balancer（ALB）是一项托管服务，用于把进来的 Web 流量分发到多个服务上。与其他在网络层工作的负载均衡器不同，ALB 工作在应用层（Layer 7），这意味着它可以依据 HTTP 请求的内容做路由决策，比如 URL 路径、HTTP header 或 query 参数。这使它能够支持更复杂的流量管理，例如按 URL（如 `/api` 或 `/images`）把请求路由到不同的后端服务。

Application Load Balancer 常用于需要横向扩展的云应用，通过只把流量导向健康实例来保证高可用性。它在微服务架构里尤其有用——应用的不同部分可能部署在不同服务器上，但需要通过单一入口访问。ALB 还能处理 SSL/TLS 终止，也就是先解密 HTTPS 流量，再以 HTTP 转发给后端服务器，从而简化安全管理。

在真实场景中，当你在 Kubernetes 上部署应用时，可以让 ALB 充当所有服务的唯一外部入口。Kubernetes 通过 Ingress Controller 与 ALB 集成，你可以在其中定义路由规则。例如，你可以配置 ALB 按路径路由：访问 `/frontend` 的请求进入前端服务，访问 `/api` 的请求进入后端 API 服务。这让管理流入集群的流量更容易，既保证每个微服务收到正确的请求，又能随流量需求自动伸缩。

## 什么是 OpenID Connect？

OpenID Connect（OIDC）是构建在 OAuth 2.0 之上的身份层，而 OAuth 2.0 是一个被广泛使用的授权协议。OAuth 2.0 允许用户在不共享凭据的前提下，授权第三方应用访问自己的资源；OIDC 在此之上增加了一层，让应用能够验证用户的**身份**。OIDC 支持单点登录（SSO），常被用来在不同应用之间认证用户，提供无缝且安全的登录处理方式。它的工作方式是使用 ID Token——用户成功登录后，由身份提供方（如 Google、Auth0 或 Okta）签发。

> 💡 **译注**：区分 OAuth 2.0 与 OIDC 的关键在「授权 vs 认证」。OAuth 2.0 签发的是 access token，回答「这个应用能做什么」；它本身并不规定「你是谁」，所以早期很多「用 OAuth 当登录」的实现在身份冒充上有漏洞。OIDC 补上的 ID Token 是一个 JWT，带 `iss`/`aud`/`sub`/`exp` 等声明，让 ALB 这类网关可以在无状态的前提下校验「这个请求背后是谁、令牌是不是发给我这个应用、有没有过期」——这正是 ALB 能在入口直接拦住未认证流量的技术基础。

就加固系统而言，OIDC 的价值在于它能保证只有经过认证和授权的用户才能访问你的应用。它把认证集中化，使跨多个服务管理用户身份变得更容易。实施 OIDC 后，用户不需要为每个服务分别记住一套凭据，而是登录一次，由身份提供方负责验证凭据并签发令牌。这些令牌包含用户名、角色、权限等用户信息，随后被传递到后端系统，确保只有合法用户能访问受保护资源。

在生产系统中，实施 OIDC 对维持安全至关重要，尤其是在应用不断扩展、复杂度上升时。如果缺少像 OIDC 这样的集中式认证系统，跨多个服务管理用户访问与凭据会变成噩梦，并埋下安全漏洞。OIDC 让你能够落实强安全实践，比如多因素认证（MFA），确保用户确实是其所声称的人。它还支持细粒度访问控制——只有具备相应角色或权限的用户才能访问敏感数据或执行关键操作，从而降低未授权访问的风险。

## ALB 认证如何与 OIDC 协同工作？

AWS Application Load Balancer（ALB）与 OpenID Connect（OIDC）配合，可以在用户访问后端服务之前完成认证，从而提升 Web 应用的安全性。当你把 ALB 配置为使用 OIDC 时，ALB 就充当守门人，在应用入口处处理用户认证。ALB 不再把所有进来的流量直接路由到后端服务器，而是先把用户重定向到身份提供方（如 AWS Cognito、Google 或 Okta）以检查其是否已认证。一旦用户登录成功，IdP 会签发 ID Token，ALB 用它来验证用户身份并授予应用访问权限。

下图是一次请求在未认证状态下走完的完整握手：

{{< figure src="/images/posts/cncf/1090-securing-public-aws-application-load-balancer-alb-with-openid-connect-oidc/01-oidc-handshake.svg"
    caption="ALB 作为守门人：未认证请求被 302 重定向到 IdP，登录后由 IdP 回调 /oauth2/idpresponse 递交 ID Token，ALB 校验通过才把请求转发给后端微服务。" >}}

把 OIDC 与 ALB 集成之所以重要，有几个原因。它保证你的应用受集中式认证机制保护，用户必须通过受信任的身份提供方完成认证，身份被验证之后才能获得应用访问权。这显著降低了未授权访问的风险，因为用户不经过 OIDC 认证就无法访问后端服务。OIDC 还带来单点登录（SSO）这类能力，用户在多个应用之间只需登录一次，既改善体验又维持安全访问。

## 在 AWS Application Load Balancer 上配置 OIDC

我们来看一下如何为 ALB 配置 OpenID Connect（OIDC）。本次演示中，我们使用 Auth0 来保护公网 Application Load Balancer。

**第 1 步：** 登录 [Auth0 By Okta](https://auth0.com/?ref=devtron.ai) 并创建一个 Application

登录 Auth0 Dashboard 后，进入 applications 标签页，创建一个新应用。你要创建的是 Regular Web Application。对这个应用，你需要生成 Client ID 与 Client Secret。

[Fig.1] 在 Okta 中创建应用

**第 2 步：创建 Kubernetes Secret**

要正确配置 ALB，我们需要用上一步创建的 Client ID 与 Client Secret 创建一个 Kubernetes secret。这个 secret 中的凭据将用于与 Auth0 应用进行认证。

使用下面的 YAML 创建 Kubernetes secret，并把上一步生成的 Client ID 与 Client Secret 值填进去。

```yaml
apiVersion: v1
kind: Secret
metadata:
  namespace: testcase
  name: my-k8s-secret
data:
 clientID: <base64_encoded_clientId>
 clientSecret: <base64_encoded_clientSecret>
```

**第 3 步：在 ALB 中配置 OIDC 集成。**

要在 Application Load Balancer 中配置 OIDC 集成，我们需要从 Auth0 获取几项信息。请在 Auth0 Dashboard 中导航到 `Applications > Settings > Advanced Settings > Endpoints`，取回以下配置：

- Issuer
- AuthorizedEndpoint
- TokenEndpoint
- UserInfoEndpoint

[Fig.2] 应用令牌

**第 4 步：取回以下 OIDC 配置项**

1. Issuer
2. AuthorizationEndpoint
3. TokenEndpoint
4. UserInfoEndpoint

用这些取回的值，加上你先前创建的 secret，就可以配置 Application Load Balancer 了。在 ALB 的配置中，请添加下面的 ALB annotation 并填入你取回的值。

```yaml
alb.ingress.kubernetes.io/auth-idp-oidc: '{ "Issuer": "https://xxxxxx.us.auth0.com/","AuthorizationEndpoint": "https://xxxxxx.us.auth0.com/authorize","TokenEndpoint": "https://xxxxxx.us.auth0.com/oauth/token","UserInfoEndpoint": "https://xxxxxx.us.auth0.com/userinfo","secretName":"my-k8s-secret"}'
alb.ingress.kubernetes.io/auth-on-unauthenticated-request: authenticate
alb.ingress.kubernetes.io/auth-scope: email openid
alb.ingress.kubernetes.io/auth-session-timeout: "3600"
alb.ingress.kubernetes.io/auth-type: oidc
```

在 Auth0 dashboard 中，导航到应用的 URIs 区域，为 SSO 服务设置 Application 与 CallBack URL：

- Login URI: `https://<host>/`
- Callback URI: `https://<host>/oauth2/idpresponse`

你可以从 Auth0 Dashboard 配置通过 Google 这类社交提供方的 SSO。在 Auth0 中导航到 `Authentication > Social` 标签页。

你会看到 Google 服务已经默认集成。你也可以在这个页面添加更多提供方。如果你希望使用自定义域名或提供方，则需要配置相应的 Client ID 与 Client Secret。

[Fig.3] 使用 Google 做 SSO

**第 5 步：手工配置用户管理**

SSO 服务搭好之后，你需要手工添加用户。可以在 Auth0 Dashboard 的 `User Management > Users` 标签页添加用户。

点击 Create user，然后输入用户名（邮箱地址）与密码即可。

[Fig.4] 用户管理

如果配置过程中遇到问题，可以到 Auth0 Dashboard 的 `Monitoring > Logs` 页面查看。这些日志能帮助你了解错误信息并调试配置。

[Fig.5] Auth0 日志

## 结论

本文探讨了如何用 OpenID Connect（OIDC）保护 AWS Application Load Balancer（ALB），以简化用户身份验证并提升 Web 应用的安全性。通过把 ALB 配置为与 OIDC 协同工作，你可以确保只有已认证用户才能访问后端服务，为生产系统补上关键的一层安全防护。ALB 与 OIDC 的集成既带来顺畅的用户管理，也带来单点登录（SSO）与多因素认证（MFA）这类强认证机制。

我们还走了一遍在 ALB 上配置 OIDC 的关键步骤，包括设置身份提供方（IdP）、在 ALB 上配置认证动作，以及启用令牌校验以实现安全访问控制。完成这些配置后，你就能保护 Web 应用免受未授权访问、确保通信安全，并整体提升用户体验。

随着系统增长、复杂度提升——尤其是在云原生架构或微服务环境中——像 OIDC 这样健壮的认证机制会越来越重要。通过在 ALB 上实施 OIDC，你不仅提升了安全性，也简化了用户认证并更好地满足行业标准与合规要求。这种方式让你的应用得到保护、可扩展，并能在安全可靠的环境中投入生产。

借助 AWS ALB 的 OIDC 集成，你可以专注于构建出色的功能、为用户交付价值，同时对安全与访问管理放心。

---

## 总结

- **ALB 在入口做认证的前提是它懂第 7 层**。正因为它能读 URL 路径、header 与 query 参数，才可能既做路径路由（`/frontend` vs `/api`），又在同一层完成 OIDC 跳转与令牌校验，不必额外部署一个认证代理。
- **OIDC 补的是 OAuth 2.0 缺的「身份」那一层**。没有 ID Token 的 JWT 校验（`iss`/`aud`/`exp`），网关无法无状态地判断请求背后是谁，也就谈不上在入口拦截。
- **配置只有 5 个 annotation，但错一个就不通**。`auth-type: oidc` 是总开关，`auth-on-unauthenticated-request: authenticate` 决定未认证时的行为（是放行、还是强制认证），`auth-session-timeout` 决定会话时长，而 `auth-idp-oidc` 里四个端点必须与 IdP 的 discovery 信息一致。
- **最容易踩的坑是回调地址**。Login URI 必须是 `https://<host>/`，Callback URI 必须是 `https://<host>/oauth2/idpresponse`；ALB 的认证流程依赖这个固定路径接收 IdP 的回调，写成自定义路径会直接 404。
- **Secret 要先于 Ingress 存在**。annotation 里 `secretName` 指向的 Kubernetes Secret 必须已经在目标 namespace 中创建好，且 `clientID`/`clientSecret` 是 base64 编码后的值。
- **认证集中化带来新的单点**。SSO 与 MFA 的收益来自把认证收归 IdP，代价是 IdP 的可用性、用户生命周期管理（本例中甚至需要手工建用户）都成了你必须一并运维的部分。
