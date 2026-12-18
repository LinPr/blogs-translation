# Grafana 9.3 新特性：OAuth token 校验增强

> 原文标题：Grafana 9.3 feature: Grafana OAuth token improvements
> 原文链接：https://grafana.com/blog/grafana-9-3-feature-grafana-oauth-token-improvements/
> 发布日期：2022-12-09

---

## 核心要点

- Grafana 9.3 新增 OAuth token 校验：每个请求都会确认当前用户的 access token 尚未过期，从而真正保证「用户仍被身份提供商授权」，而不只是「在 Grafana 有有效 session」。
- 旧行为的问题在于 session token 的有效期由 `[auth]login_maximum_lifetime_duration` 决定，通常比 IdP 的 access token 更长——用户已被 IdP 撤销授权，却还能继续用 Grafana。
- 9.3 的做法：access token 过期时用 refresh token 向 IdP 换新；换新失败（用户已不被授权）就直接登出。
- 该能力在 Grafana OSS / Cloud / Enterprise 都可用，但**默认关闭**，通过 `accessTokenExpirationCheck` feature toggle 开启；本地部署在 `[feature_toggles]` 段加 `accessTokenExpirationCheck = true`，Grafana Cloud 需联系支持。
- 开启前必须先确认 IdP 已配置 refresh token，否则用户会在 access token 过期后被强制登出——这是一次配置顺序上的硬要求。

## 导读

这是一篇安全向的产品说明，讲的是一个长期被忽略的缺口：**「登录状态」和「授权状态」不是一回事**。Grafana 以前只校验前者，所以当员工在 IdP 侧被停用或撤销应用授权时，只要 Grafana 的 session 还没到期，他照样能进。9.3 把 access token 有效性检查加进了每个请求的路径，并在失效时尝试用 refresh token 续期——续期失败即说明授权已撤销，直接登出。文章也明确警告了默认关闭的原因和启用顺序，照着做就不会把用户锁在门外。

---

作为提升 Grafana 安全性努力的一部分，我们在最新的 [Grafana 9.3 版本](https://grafana.com/blog/2022/11/29/grafana-9.3-release/?pg=blog&plcmt=body-txt)里推出了一个期待已久的功能，增强了 Grafana 对 OAuth 2.0 的兼容性。新的 Grafana OAuth token 改进在 Grafana OSS、Grafana Cloud 和 Grafana Enterprise 中都可用，它确保用户不仅登录进了 Grafana，而且确实被 OAuth 身份提供商授权。

有了这个新能力，Grafana 会在每个请求上校验当前用户的 access token 没有过期。这意味着用户确实有权限访问这个 Grafana 实例。如果 access token 已经过期，Grafana 会用拿到的 refresh token（如果存在）向身份提供商换一个新的 access token。这样用户就能不被打断地继续在 Grafana 里工作，而不需要重新登录。

下面我们仔细看看这个新能力，以及它如何改善 Grafana 的安全性和用户体验。

## Grafana 9.3 里的 OAuth 如何工作

Grafana 支持多种 OAuth 提供商（比如 Azure AD、Okta、Google 等等），你可以用它们让用户从身份提供商登录 Grafana。登录成功后，Grafana 会创建一个 session token，用来给后续请求做授权。session token 的过期时间根据 Grafana 配置（`[auth]login_maximum_lifetime_duration`）设定，而它通常比拿到的 access token 的过期时间更长。这就导致用户其实已经不被身份提供商授权了，但仍然能访问 Grafana。

多数 OAuth 身份提供商（Grafana 支持的所有身份提供商的具体配置可以在[认证配置文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=grafana-9-3-feature-grafana-oauth-token-improvements&plcmt=in-text#configure-authentication/?pg=blog&plcmt=body-txt)里找到）在授权响应里会同时给出一个短命的 access token 和一个长命的 refresh token。因为 refresh token 寿命长，Grafana 就能在当前 access token 过期时拿到新的 access token。与此同时，Grafana 会确认用户仍然被授权访问 Grafana、在身份提供商这一侧仍然能通过认证。如果用户已经不再被授权访问 Grafana，那么取新 access token 的请求就会失败，用户会被登出 Grafana。

下图是一次请求进入 Grafana 后经过的校验步骤，其中后两步是 9.3 新增的：

![开启 accessTokenExpirationCheck 后，Grafana 除了校验 session token，还要确认 access token 未过期，并在过期时用 refresh token 向 IdP 换新；换新失败即视为授权已撤销，直接登出。](/images/posts/grafana/1072-grafana-9-3-feature-grafana-oauth-token-improvements/01-token-check.svg)

> ## OAuth token 速览
>
> #### 什么是 access token？
>
> [OAuth access token](https://www.oauth.com/oauth2-servers/access-tokens/) 是一种凭据产物，OAuth 客户端用它代表用户向资源服务器发起请求。有了 access token，特定应用就被授权去为用户执行某些任务或访问特定数据。
>
> #### 什么是 refresh token？
>
> [OAuth refresh token](https://oauth.net/2/refresh-tokens/) 是一种凭据产物，让 OAuth 客户端无需再次要求用户登录就能拿到新的 access token。access token 的寿命可能很短，一旦过期，客户端应用就可以用 refresh token 换一个新的 access token。想了解更多，可以看这篇关于[安全使用 refresh token](https://auth0.com/blog/refresh-tokens-what-are-they-and-when-to-use-them/) 的博客。
>
> #### 什么是 session token？
>
> session token 是一个加密的唯一字符串，用来标识某个已登录用户的当前会话，在 Grafana 里用于请求的认证与授权。

> 💡 **译注**：为什么这三者必须分清？access token 是「你代表谁、能做什么」的短期凭证，refresh token 是「你有权续办这张凭证」的长期凭据，session token 则是 Grafana 自己发的入场券。旧行为等价于只查入场券、不查身份证件是否已被吊销；新行为把入场券和 IdP 侧的授权状态绑在一起。代价是每次 access token 过期都要打一次 IdP，所以它默认关闭也就不奇怪了。

## 在 Grafana 9.3 里启用 access token 与 refresh token 支持

目前，对于已经存在的 Grafana 部署，这个功能默认是关闭的，以避免在外部身份提供商没有配置 refresh token 时意外把用户登出。

在 Grafana OSS 和 Grafana Enterprise 里，可以通过 `accessTokenExpirationCheck` feature toggle 启用该功能。对于自建的 Grafana 实例，你应当在 Grafana 配置文件的 `[feature_toggles]` 段里加上 `accessTokenExpirationCheck = true`（参见[配置 Grafana](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=blog&plcmt=body-txt)）。

Grafana Cloud 用户应当[联系客户支持](https://grafana.com/docs/grafana-cloud/account-management/support/?pg=blog&plcmt=body-txt)来配置并启用这个功能。

如何配置以获取 refresh token 的完整文档在[认证配置页面](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=grafana-9-3-feature-grafana-oauth-token-improvements&plcmt=in-text#configure-authentication/?pg=blog&plcmt=body-txt)上，里面有面向不同 OAuth 身份提供商的说明。

*请注意：如果在没有为特定 OAuth 身份提供商配置 refresh token 的情况下启用该功能，用户的 access token 过期后就会被登出，并且需要重新登录。*

## 进一步了解 Grafana 9.3

Grafana 9.3 的完整新特性列表（其中包括[新的导航更新](https://grafana.com/blog/2022/12/07/grafana-9-3-feature-new-navigation-updates/?pg=blog&plcmt=body-txt)和本地化）请看 [changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 以及我们的 [Grafana 9.3 新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v9-3/?pg=blog&plcmt=body-txt)。你也可以来我们的 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-9-3-feature-grafana-oauth-token-improvements&plcmt=in-text)，讨论任何新特性、工作流，或者怎样把这些改动融入你的 dashboard、查询和可视化。

今天就[下载 Grafana 9.3](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v93&pg=grafana-9-3-feature-grafana-oauth-token-improvements&plcmt=in-text)，或者参考[升级 Grafana 文档](https://grafana.com/docs/grafana/latest/setup-grafana/upgrade-grafana/?pg=blog&plcmt=body-txt)把你的 Grafana 安装升级到最新版本。

刚接触 Grafana？在 [Grafana Cloud](https://grafana.com/get/?pg=blog&plcmt=body-txt) 上试试 Grafana 9.3——它提供慷慨的永久免费额度和适配各种场景的方案。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！你也可以点播我们的「[Grafana 入门](https://grafana.com/go/webinar/getting-started-with-grafana/?pg=blog&plcmt=body-txt)」网络研讨会了解更多。

---

## 总结

- **补的是授权状态，不是认证方式**：Grafana 原本就能认证你，缺的是确认 IdP 还认不认你。启用后，「在 IdP 侧停用账号 → Grafana 会话立即失效」这条链路才真正闭环。
- **启用顺序不能颠倒**：先给 IdP 配好 refresh token（各提供商配置见认证配置文档），再打开 `accessTokenExpirationCheck`。反过来做，用户会在 access token 过期那一刻被集体踢出。
- **默认关闭是兼容性保护，不是功能不成熟**：老部署的 IdP 很可能压根没开 refresh token，贸然默认打开会造成大面积登录中断，所以选择显式 opt-in。
- **Cloud 用户没有自助开关**：Grafana Cloud 需要联系支持团队配置；OSS / Enterprise 自建则改配置文件里的 `[feature_toggles]`。
- **一句话**：这项改动的本质是把「登录一次管很久」换成「持续向 IdP 复核」，用一点点 IdP 调用换来撤销授权的即时生效。
