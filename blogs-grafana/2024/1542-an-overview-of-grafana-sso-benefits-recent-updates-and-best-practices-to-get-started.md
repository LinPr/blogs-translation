# Grafana SSO 概览：优势、最新更新与上手最佳实践

> 原文标题：An overview of Grafana SSO: Benefits, recent updates, and best practices to get started
> 原文链接：https://grafana.com/blog/an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started/
> 发布日期：2024-08-01

---


## 核心要点

- 这就是 Grafana 支持 Generic OAuth 配置的原因——它可以用来与任何支持 OAuth 2.0 的身份提供方建立 SSO
- 在 Grafana 10 版本中，我们引入了全新的 UI 来轻松配置 SAML 认证
- 得益于社区的反馈，我们决定简化整个 SSO 配置流程，并从 Grafana 11 开始推出以下更新
- 1. 通过 UI/API 或 Terraform 配置的设置
- 2. 来自环境变量的设置

## 导读

Grafana 最初是一个开放、可组合的数据可视化平台。如今，Grafana 已经演进成一个一体化的可观测性平台，从基础设施与应用性能监控，到负载测试与事故响应，应有尽有。（全文分 7 个小节展开。）

---

随着组织对 Grafana 的使用不断扩展，高效且安全的认证与授权变得至关重要。幸运的是，Grafana 提供多种用户认证方式，包括

- [轻量目录访问协议（LDAP）认证](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/ldap/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text)
- [基础认证（Basic authentication）](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/grafana/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text#basic-authentication)
- [JSON Web Token（JWT）认证](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/jwt/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text)
- [单点登录（SSO）](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text)

本篇博文将为你提供 Grafana SSO 的概览，包括它与其他认证方式的比较、它的优势，以及让它在你环境中更易配置的最新更新。

## 认证方式对比

在深入 SSO 的细节之前，先来比较一下 Grafana 支持的认证方式。*说明：关于 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 各自支持哪些方式，请参考*[我们的技术文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text)*。*

| 维度 | LDAP | 基础认证 | JWT 认证 | 单点登录（SSO） |
|------|------|----------|----------|-----------------|
| **描述** | 允许用户用其 LDAP 凭证登录 | 使用本地存储的用户名与密码 | 使用 JSON Web Token 做无状态认证，允许 Grafana 接受 HTTP header 中提供的 JWT token | 通过 Grafana 中的 OAuth 与 SAML 使用集中式身份管理提供方。内置支持多个已知身份提供方（IdP），并支持配置 Generic OAuth |
| **安全级别** | 高（集中化且外部管理） | 低（取决于密码强度与用户输入） | 中等（某些配置下可能导致 token 暴露——例如出现在日志中——从而留下被劫持的空间） | 高（由 IdP 集中管理，并允许在 IdP 侧实施多因素认证） |
| **用户管理** | 集中式（在 LDAP 目录中管理） | 本地（在 Grafana 内管理） | 分布式（token 由第三方可信提供方签发） | 集中式（由 IdP 管理） |
| **配置难易度** | 中等（需要 LDAP 服务器与相关配置） | 简单（内置，配置极少） | 中等（需要生成、校验 token 并确保其安全性） | 中等至较高（取决于所用 IdP 与协议） |
| **可扩展性** | 高（适合大型组织） | 低（最适合小规模部署或测试） | 高（无状态 token 易于扩展） | 高（适合拥有多个服务的大型组织） |

此外，你还可以配置 Grafana 使用[匿名认证（Anonymous authentication）](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text#anonymous-authentication)，它允许用户无需任何登录即可访问 Grafana。

最终，你选择哪种认证类型取决于你组织的独特需求。上述大多数认证方式还允许你把外部提供方的用户权限同步到 Grafana，从而轻松控制访问。虽然这超出了本篇博文的范围，但你可以在[我们的技术文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text)中读到更多内容。

## 为什么要在 Grafana 中使用 SSO？

虽然 SSO 未必适用于所有类型的组织与用户，但与其他认证形式相比，它有几项优势，包括：

- **更强的安全性、更好的合规性**：集中式认证降低了凭证失陷的风险。它让策略执行与审计追踪更易实现，而且扩展性非常好。
- **更好的用户体验**：用户无需单独登录即可访问 Grafana 资源（也就是没有「密码疲劳」），管理员也能在集中位置（例如他们的 IdP）管理用户访问与权限。

## Grafana SSO 配置有什么新变化？

过去，在 Grafana 中配置 SSO 需要修改静态配置文件，并重启 Grafana 实例才能让变更生效。这个过程既繁琐又有破坏性。

在 Grafana 10 版本中，我们[引入了全新的 UI 来轻松配置 SAML 认证](https://grafana.com/blog/2023/07/27/new-in-grafana-10-a-ui-to-easily-configure-saml-authentication/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text)。得益于社区的反馈，我们决定简化整个 SSO 配置流程，并从 [Grafana 11](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text) 开始推出以下更新：

- **UI 配置**：直接通过 Grafana 用户界面配置 SSO。
- **API 支持**：使用 Grafana 的 API 自动化 SSO 的配置与管理。[参见文档](https://grafana.com/docs/grafana/latest/developers/http_api/sso-settings/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text)了解更多。
- **Terraform 集成**：通过 Terraform 支持，以代码方式管理 SSO 配置。[参见文档](https://registry.terraform.io/providers/grafana/grafana/latest/docs/resources/sso_settings)了解更多。

### 配置文件 vs. UI/API

通过 Grafana 配置文件配置 SSO 仍受支持，且在特定场景下仍适用，比如基础设施自动化程度有限时。话虽如此，相比配置文件，使用 UI 或 API 有以下优势：

- **在 Grafana Cloud 中可用**：在你的 Grafana Cloud 实例内就能设置 SSO，无需提交支持工单。
- **实时配置校验**：使用 UI 或 API 时，所有设置都会被实时校验，即时反馈配置是否有效。
- **无需重启 Grafana**：使用 UI 或 API 后，变更完成不必重启 Grafana。
- **RBAC 授权**：你可以借助基于角色的访问控制（RBAC）灵活授权特定用户访问 UI 或 API。

不建议混用配置方式（例如在某些字段写在配置文件里、另一些通过 API 设置）。如果由于某些原因必须同时使用两种方式，Grafana 在加载配置时会遵循特定的优先级顺序：

1. 通过 UI/API 或 Terraform 配置的设置。
2. 来自环境变量的设置。
3. 来自 Grafana 配置文件的设置。

## 探索 Authentication 用户界面

要访问 Grafana 或 Grafana Cloud 中的该 UI，请在你的 Grafana 实例导航菜单中进入 **Administration > Authentication**。

请注意，要访问此页面，用户必须拥有 *settings:read* 与 *settings:write* 权限。通过使用带相应 provider 的 `settings:auth.{provider}:*` 作用域，你可以通过指定用户可以设置哪些具体 provider 来控制访问。

（截图：认证设置页面。）

## 配置 SSO 的最佳实践

配置 SSO 既需要了解身份提供方，也需要了解 Grafana。可选的身份提供方有数百个，为它们全部提供内置支持并不现实。这就是 Grafana 支持 Generic OAuth 配置的原因——它可以用来与任何支持 OAuth 2.0 的身份提供方建立 SSO。

以下是在 Grafana 中配置 SSO 时可遵循的几条通用准则：

- **理解你的身份提供方**：每个 IdP 都有特定要求与「怪癖」，因此推进之前请先彻底阅读它们的文档。
- **正确配置重定向 URI（Uniform Resource Identifier）**：确保 IdP 中配置的重定向 URI 与 Grafana 中指定的完全一致。URI 不正确会导致认证失败。
- **如果你的提供方已被 Grafana 支持，就避免使用 Generic OAuth**。如果你用的是 Azure Active Directory、Okta、Google、GitHub 或 GitLab，请使用它们各自的专用配置，而不要用 Generic OAuth。这样做可以简化配置、减少出错。此外，专用配置的粒度细得多，因为某些功能在 Generic OAuth 下不可用。
- **使用 OAuth 时，配置** ***allowed_domains、allowed_groups*** **或** ***allowed_organizations***：这会缩小用户账号的攻击面，并在认证被绕过时形成纵深防御（DiD）。
- **为 OAuth 集成启用** ***use_pkce=true***：[Proof Key for Code Exchange（PKCE）](https://auth0.com/docs/get-started/authentication-and-authorization-flow/authorization-code-flow-with-pkce)是 OAuth 的重要补充，未来版本的协议中它可能成为强制项。从一开始就启用它，可以避免 IdP 升级时发生中断（自 Grafana 10.1 起它已默认启用）。
- **配置 SAML 时使用请求签名（request signing）**：请求签名是 SAML 中关键的安全特性，能提升认证流程的整体安全性。它确保 SAML 请求是真实的、未被篡改的，且来自可信的服务提供方，从而保护系统免受多种威胁，并确保符合安全标准。
- **设置自动登录（auto login）**：OAuth 与 SAML 均可用，这将改善用户体验。

## SSO 配置的故障排查

配置 SSO 需要在多个地方做设置，有时第一次并不能成功。做好准备并拥有恰当的调试工具能让这个过程更顺畅。

### 熟悉身份协议

大多数认证协议都涉及浏览器重定向以及多个组件之间的 HTTP 请求/响应，因此如果你熟悉特定场景下预期的交互顺序，排错会更容易。具体来说，了解以下内容会很有帮助：

- 每个协议端点期望的参数
- 每个端点返回的响应与错误码
- 身份提供方的 API

### 准备好合适的工具

能捕获并查看 **HTTP 追踪**的工具在排查 SSO 配置问题时特别有用。大多数浏览器都提供开发者工具，其「Network」标签页内置了捕获 HTTP 追踪的能力。此外，能把 HTTP 追踪导出为 HTTP Archive 格式（.har 文件）也很方便，它会捕获所有内容，包括任何密钥的明文值。

其它用于 SSO 调试与排错的工具示例包括：

- [Postman](https://www.postman.com/) 或 [Insomnia](https://insomnia.rest/) 用来测试 API 调用
- [Fiddler](https://docs.telerik.com/fiddler/configure-fiddler/tasks/configurefiddler) 或 [Charlesproxy](https://www.charlesproxy.com/) 用来捕获并查看后端 API 调用的网络追踪
- <https://jwt.io/> 用来查看并创建 JWT
- SAML-tracer，可用于 [Firefox](https://addons.mozilla.org/en-US/firefox/addon/saml-tracer/) 与 [Chrome](https://chromewebstore.google.com/detail/saml-tracer/mpdajninpobndbfcldcmbpnnbhibjmch?hl=en&pli=1)，用来检查 SAML 请求

### 掌握这些调试基本功

当事情没有按预期发展时，尤其是涉及认证时，最好从最简单的地方开始检查。例如：

- 检查身份提供方是否可访问、是否正遭遇故障
- 确认提供的凭证对该环境是正确的
- 检查登录账号与凭证是否被禁用或已过期
- 确认 Grafana 使用的是身份提供方的正确 URL
- 核实 client ID 与在身份提供方中注册的一致
- 检查重定向/回调 URL
- 阅读所有错误信息，看它们是否提供了有价值的线索

## 下一步

我们希望近期在 UI、API 与 Terraform 方面的更新能提升你的 Grafana 体验，并简化 SSO 配置流程。展望未来，我们计划为 LDAP 配置推出新的 UI 与 API，让认证配置变得更简单。

同时，如果你想进一步了解如何在 Grafana 中组织用户与团队以获得最佳安全性，请参考[这篇博文](https://grafana.com/blog/2022/03/14/how-to-best-organize-your-teams-and-resources-in-grafana/?pg=an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意 SSO 认证流程中浏览器、Grafana 与 IdP 三方的交互顺序：

```
  用户浏览器              Grafana                    IdP（OAuth/SAML）
      │                     │                            │
      │ ① 访问 Grafana      │                            │
      ├────────────────────▶│                            │
      │                     │ ② 未登录 → 重定向到 IdP    │
      │◀────────────────────┤   (redirect URI)           │
      │                     │                            │
      │ ③ 跳转至 IdP 登录页                              │
      ├─────────────────────────────────────────────────▶│
      │                     │                            │ ④ 用户认证
      │                     │                            │   + 可选 MFA
      │ ⑤ 带 authorization code / SAML assertion 回调    │
      │◀─────────────────────────────────────────────────┤
      │                     │                            │
      │ ⑥ 提交 code 到 Grafana                           │
      ├────────────────────▶│                            │
      │                     │ ⑦ 后端换取 token / 验签     │
      │                     ├───────────────────────────▶│
      │                     │◀───────────────────────────┤
      │                     │ ⑧ 建立会话，映射角色/组织   │
      │◀────────────────────┤                            │
      │ ⑨ 访问 Grafana 资源 │                            │
      └────────────────────▶│                            │

  配置来源优先级（Grafana 加载顺序，高 → 低）：
  ┌───────────────────────────────┐
  │ 1. UI / API / Terraform       │  ← 推荐
  ├───────────────────────────────┤
  │ 2. 环境变量                   │
  ├───────────────────────────────┤
  │ 3. grafana.ini 配置文件       │
  └───────────────────────────────┘
```

> 💡 **译注**：文中「配置来源优先级」这条容易被忽略，但它对生产环境很关键——由于 UI/API 写入的设置优先级**高于**环境变量与配置文件，如果有人在 UI 里改过一次 SSO，之后你用 Helm chart 或 `grafana.ini` 推送的配置就会被静默覆盖，表现为「改了配置重启无效」。排查此类问题时，应先把 UI 里的 SSO 设置清掉，让配置回落到声明式来源。另外，`use_pkce=true` 被特别强调「未来可能成为强制项」，是因为 PKCE 能防止授权码被中途截获后重放——这正是缺少它时最常见的攻击面。

---

## 总结

**关键结论**

- 这就是 Grafana 支持 Generic OAuth 配置的原因——它可以用来与任何支持 OAuth 2.0 的身份提供方建立 SSO
- 在 Grafana 10 版本中，我们引入了全新的 UI 来轻松配置 SAML 认证
- 得益于社区的反馈，我们决定简化整个 SSO 配置流程，并从 Grafana 11 开始推出以下更新

**行文脉络**

- 认证方式对比
- 为什么要在 Grafana 中使用 SSO？
- Grafana SSO 配置有什么新变化？
- 探索 Authentication 用户界面
- 配置 SSO 的最佳实践
- SSO 配置的故障排查
- 下一步

*（本段由正文结构与核心要点自动整理。）*
