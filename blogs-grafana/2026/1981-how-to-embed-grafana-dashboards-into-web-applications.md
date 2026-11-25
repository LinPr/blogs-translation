# 如何把 Grafana dashboard 嵌入 Web 应用

> 原文标题：How to embed Grafana dashboards into web applications
> 原文链接：https://grafana.com/blog/how-to-embed-grafana-dashboards-into-web-applications/
> 发布日期：2026-05-15

---


## 核心要点

- 1. 已认证的嵌入式 dashboard 2. 基于共享的方式（链接、snapshot 与外部共享 dashboard）
- grafana.o11y.party
- portal.o11y.party
- 在这种情况下，两个服务共享 o11y.party 这个 site
- 限制哪些应用可以嵌入 dashboard：显式定义允许的嵌入域名或 origin

## 导读

1. 已认证的嵌入式 dashboard 2. 基于共享的方式（链接、snapshot 与外部共享 dashboard）；grafana.o11y.party；portal.o11y.party。全文分 2 个小节展开。

---

**外部共享 dashboard 的优点包括：**

- 你可以共享一个完全可交互的 dashboard，时间范围任意，而不只是一个预先确定的时间范围。

**缺点包括：**

- 任何拿到链接的人都能完全访问这些数据，包括调整 dashboard 中过去的时间范围。
- 重新加载 dashboard 会触发对数据源的额外查询，可能造成负载。

**可用性**

你可以通过在 Grafana OSS 与 Grafana Enterprise 中启用上文提到的 feature toggle 来开启外部共享 dashboard。要在 Grafana Cloud 中启用该特性，请联系你的支持团队。

> ***注意****：Grafana 还支持你在共享菜单里会看到的* ***Export*** *选项，用于* *[下载 dashboard 的 JSON 版本](https://grafana.com/docs/grafana/latest/visualizations/dashboards/manage-dashboards/?pg=blog&plcmt=body-txt#export-and-import-dashboards)**。虽然你不能用这个特性直接在一个应用内嵌入 Grafana dashboard，但它对把数据分享给另一个 Grafana 实例很有帮助。*

## Grafana 设置与安全考量

从安全与配置的角度，上面的嵌入选项可以归入两大类：

1. 已认证的嵌入式 dashboard
2. 基于共享的方式（链接、snapshot 与外部共享 dashboard）

这两类在浏览器行为、认证与 Grafana 配置上表现不同，因此分开讨论会更有帮助。

### 已认证嵌入式 dashboard 的安全考量

嵌入已认证的 dashboard 会带来额外考量，因为嵌入的内容必须验证查看该 dashboard 的用户的身份与权限。

在这种场景下，dashboard 或 panel 被直接嵌入另一个应用内部，同时 Grafana 继续实施认证与授权控制。

这类嵌入通常需要嵌入应用与 Grafana 之间的协作，以确保用户身份可以被安全验证，并确保只有被授权的用户能访问该 dashboard。

由于这种配置需要认真的安全评审，它在 Grafana Cloud 环境中默认不启用。

对实施已认证嵌入的合格 Grafana Cloud 客户，Grafana Labs 会在启用的过程中与客户一起配置所需的安全控制。这通常包括：

- **限制哪些应用可以嵌入 dashboard**：显式定义允许的嵌入域名或 origin。
- **使用安全 token 或类似认证机制验证用户身份**：让 Grafana 能验证请求嵌入内容的用户。
- **确保 Grafana 角色与权限被正确映射**：让被嵌入的用户只看到自己被授权访问的 dashboard 与数据。
- **限制用于嵌入会话的凭证的生命周期与范围**：降低 token 被误用的风险。
- **评审整体架构与安全配置**：确保嵌入式 dashboard 遵循 Grafana Cloud 安全最佳实践。

这些控制有助于确保嵌入式 dashboard 只能从被批准的应用加载，并确保 Grafana 继续对底层数据实施访问控制策略。

与任何嵌入场景一样，组织应认真评估其架构的安全影响，并确保认证、访问控制与浏览器安全防护都被正确配置。下面的指引说明了在嵌入已认证 dashboard 时应采纳的主要考量、推荐模式与实践性控制。

**为什么需要额外控制**

当 dashboard 被嵌入且保持已认证状态时，会出现若干新的考量：

- **URL 查询中的 token 使用**：通过 URL 传递的 token 会出现在浏览器历史、日志、分析与截图中。如果 [JWT](https://en.wikipedia.org/wiki/JSON_Web_Token) 出现在 URL 里，它可能被 Web 服务器、CDN 或分析工具记录下来，然后被攻击者在其过期前重复使用。因此 URL token 被视为更高风险，除非已施加缓解措施，否则应当避免。
- **点击劫持与 framing 控制**：浏览器会实施 framing 规则以防 UI 伪装攻击。嵌入需要 Grafana 给出显式、安全的许可，这样外部站点就不能在未经允许的情况下用 iframe 包住某租户的 Grafana UI。
- **过度权限**：嵌入会话必须限制在查看者真正需要的范围内（通常是只读），这样嵌入就不能被用来改动租户配置或数据。
- **中间人（MITM）与传输风险**：token 与 cookie 在传输中必须受保护（所有环节都开 TLS）以避免被拦截。proxy→Grafana 这一段必须校验 Grafana 的证书，以防上游 MITM。

**推荐的认证与部署模式**

对 Grafana Cloud，推荐反向代理 / header 方式作为最安全的选择。短生命周期的 JWT URL 查询参数仅在无法使用代理时作为兜底可用。

- **反向代理（推荐）**：在嵌入应用的环境中运行一个 TLS 终结的反向代理（例如 nginx）。代理用你的身份提供商（IdP）或应用来认证用户，然后通过 HTTP header 把一个短生命周期的、由 Grafana 签名的 viewer 凭证传给 Grafana。因为 token 走 header 而不是查询字符串，它不会出现在浏览器历史或许多服务器日志中。
- **JWT viewer token（在强力缓解下可接受的兜底）**：如果你必须用 token 而不是代理，就要用 Grafana 可以通过 [JWKS](https://auth0.com/docs/secure/tokens/json-web-tokens/json-web-key-sets) endpoint 校验签名的已签名 JWT（Grafana 需要一个 JWKS endpoint 的访问权来验证 token 签名），并把这些 token 设为短生命周期（几分钟）。请注意 URL 中的 token 会被服务器与浏览器记录。如果 token 出现在 URL 中，务必要监控并限制其使用。

**具体配置与加固指引**

实施已认证嵌入时遵循这些实用规则：

- **只允许来自显式 HTTPS origin 的嵌入**：Grafana Cloud 使用租户范围的 Content Security Policy（`frame-ancestors`）来列出允许嵌入 dashboard 的确切 origin。这种方式使用 HTTPS origin（例如 `https://portal.example.com`）。因为 `frame-ancestors` 是 HTTP 响应的一部分，这个列表应当最小且显式。
- **默认使用只读 viewer 角色**：嵌入会话应映射到只读权限（Viewer）。如果你的用例需要其它角色，要小心地在 IdP claim 与 Grafana 角色之间做映射，并且只在安全评审之后。
- **短 token 生命周期与缓存**：使用非常短的 token 生命周期（分钟级）。Grafana Cloud 支持 `cache_ttl`，从而既尊重 token 过期又避免过多的 IdP 调用；把你的代理或签发 token 的服务设计成能在短缓存窗口下工作（推荐 1–5 分钟）。
- **处处 TLS**：在 browser→proxy 这一段终结 TLS，并要求 proxy→Grafana Cloud 这一段校验 Grafana 的 TLS 证书（对 nginx 而言是 `proxy_ssl_verify on`）。这能防止 token 被拦截与上游 MITM 风险。
- **Cookie 处理**：如果需要跨站 cookie，要谨慎：放宽 `SameSite` 会削弱跨站请求伪造（CSRF）防护。尽可能默认使用基于 header 的 token 或同站部署。
- **限流与滥用防护**：在 auth endpoint 上（紧的限制）与 proxy 到 Grafana Cloud 的路径上（更宽松）都加上限流，以拖慢暴力破解或重放尝试。
- **日志与 token 脱敏**：确保你的日志不持久化 bearer token。如果 token 用在 URL 或 header 中，请配置日志脱敏，并避免记录可能包含 token 的完整请求行。
- **密钥管理**：需要一个 JWKS endpoint 供 Grafana Cloud 验证签名。同时还建议建立密钥轮换流程，让 Grafana Cloud 能无停机地拿到新的公钥。

### 链接、snapshot 与外部共享 dashboard 的安全考量

前三个选项——链接、snapshot 与外部共享 dashboard——都依赖 Grafana 内置的共享能力。在这些情况下，dashboard 要么直接在 Grafana 中打开（通过链接），要么作为不需要认证的公开资源共享出去。

因为这些方式不需要把已认证的 Grafana 会话嵌入另一个应用，它们规避了跨源请求涉及的许多浏览器安全挑战。

例如：

- 链接只是在 Grafana 自身中打开 dashboard，因此用户直接与 Grafana 应用交互。
- snapshot 创建一个静态、可共享的 dashboard 版本，它不再查询底层数据源。
- JSON 导出的 dashboard 是用于导入到另一个 Grafana 实例的，而不是直接嵌入。

这些选项在对外共享 dashboard 时效果很好，因为它们避免了把已认证会话嵌入另一个应用的复杂性。

浏览器会围绕这些请求实施严格规则，以防点击劫持或跨站请求伪造等攻击。正因如此，Grafana 提供了控制 dashboard 何时可以被嵌入以及 cookie 如何处理的配置项。

要让它工作，有一项设置是必需的：你必须把 `allow_embedding` 设为 `true`，否则 Grafana 会拒绝嵌入请求以缓解点击劫持风险。用户在改动该设置之前应了解这些风险，以及默认值为什么是 `false`。

对自管理的 Grafana 部署，管理员可以在初始化文件中这样启用 iframe 嵌入：

`allow_embedding = true`

这会关闭 Grafana 针对点击劫持攻击的默认保护，并允许 dashboard 在 iframe 内渲染。这也包括那些通过公开 URL 暴露的 public dashboard——它们可以选择用 iframe 嵌入。

然而，当使用 iframe 嵌公开可访问的 dashboard 时，仍然要考虑浏览器安全行为。当一个页面加载 iframe 时，浏览器会对承载嵌入内容的站点发起一次次级请求。这被称为跨源请求，因为浏览器正在向另一个站点请求内容。

由于相关的安全风险，默认值是 `false`，管理员在启用前应理解其含义。

以这种方式嵌入 dashboard 时，考虑 cookie 在站点之间如何共享也很重要。Grafana 提供 `cookie_samesite` 配置项来控制这一行为。默认值是 `lax`，当嵌入应用与 Grafana 实例共享同一个 site 时可用。

例如：

`grafana.o11y.party`

`portal.o11y.party`

在这种情况下，两个服务共享 `o11y.party` 这个 site。

虽然技术上可以关闭 `cookie_samesite` 保护以支持跨站嵌入，但这种方式会削弱针对跨站请求伪造与信息泄露的防护。因此，一般不建议这么做。

### 关于安全的最后说明

随着安全形势演进，这些方式会随时间变化。

自管理的 Grafana 环境提供更多定制选项，因为组织可以选择自己的风险容忍度；而像 Grafana Cloud 这样的托管平台必须遵循更严格的安全实践。因此，在托管环境中有些嵌入能力受到限制或需要额外防护。

要查阅 Grafana Cloud 安全与合规细节，请访问 **[trust.grafana.com](http://trust.grafana.com?pg=how-to-embed-grafana-dashboards-into-web-applications&plcmt=in-text)**。

## **小结**

本文覆盖的每种方式——链接、snapshot、外部共享 dashboard，以及带认证地嵌入私有 dashboard——都在数据新鲜度、交互性与安全性上涉及不同的取舍。

对以简单为先的临时共享，链接、snapshot 与外部共享 dashboard 可能是最省事的路径。你可以在我们的 [dashboard 共享文档](https://grafana.com/docs/grafana/latest/dashboards/share-dashboards-panels/?pg=blog&plcmt=body-txt)中读到更多。

当安全是优先项，或你的用例涉及内部门户或面向客户的应用时，带认证地嵌入私有 dashboard 是推荐方式。它保留 Grafana 的访问控制，并确保用户只看到自己被授权查看的数据。

要了解更多并询问哪种方式最适合你，请在我们的 [Grafana 社区站点](https://community.grafana.com/?pg=blog&plcmt=body-txt)联系我们。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手 metrics、logs、traces 与 dashboard 最简便的方式。我们有慷慨的永久免费套餐以及适配各种用例的方案。**[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

下图示意四种嵌入/共享方式的信任边界差异：

```
  ① Link / Snapshot / Externally shared
     ┌─────────────┐        公开/半公开 URL       ┌──────────────┐
     │ 你的 Web 应用│ ────────────────────────────▶│ Grafana 自身 │
     └─────────────┘   （不嵌 session，直接打开）  └──────────────┘
     · 无跨源 iframe 问题，但 snapshot 是静态的
     · 外部共享 = 拿到链接即可看（含历史时间范围）

  ② 已认证嵌入（推荐：反向代理 + header）
     ┌──────────┐  ①用户请求   ┌──────────────┐  ②短时 viewer 凭证 ┌─────────────┐
     │ 浏览器   │─────────────▶│ TLS 反代     │───────────────────▶│ Grafana     │
     │          │◀─────────────│ (nginx 等)   │  (HTTP header)     │ Cloud 租户  │
     └──────────┘  dashboard   └──────┬───────┘                    └─────────────┘
                                       │ ③向 IdP 认证用户         ▲
                                       ▼                          │
                                  ┌─────────┐   校验 token / JWKS ─┘
                                  │ 你的 IdP│
                                  └─────────┘

  ⚠ 兜底方案：JWT 放 URL 查询参数 → 会进浏览器历史/日志/CDN
     仅当无法用代理时使用，且 token 必须分钟级、必须做日志脱敏
```

> 💡 **译注**：这篇的技术实质是**"跨源嵌入必然遇到的问题：身份怎么传"**。Grafana 的 cookie 机制建立在同站假设上（`cookie_samesite=lax`），一旦你的门户和 Grafana 不同站，cookie 就不发——所以要么放宽 `SameSite`（削弱 CSRF 防护），要么换一种凭证传递方式。**反向代理方案之所以被推荐**，是因为它把"用户身份"和"Grafana 凭证"分开了：代理用你自己的 IdP 认证用户，然后拿一个**短生命周期、Viewer 角色**的 Grafana 签名凭证放进 HTTP header。这里有三重收益：token 不进 URL（所以不进浏览器历史、日志、CDN、截图）、权限被硬压到只读、凭证几分钟就过期所以泄露窗口极小。兜底的 JWT-in-URL 之所以是"更高风险"，正是因为它会出现在你能想到和想不到的所有日志里——文中那句"请务必监控并限制其使用"很实在。另外几条加固项都值得抄：`frame-ancestors` 只列明确的 HTTPS origin（对抗点击劫持与"任何站点都能框你的 dashboard"）、`proxy_ssl_verify on`（防上游 MITM，很多人只做了前端 TLS 却让后端明文）、日志脱敏（这是最常被忘的一条，token 就躺在 access log 里）、1–5 分钟 `cache_ttl` 平衡过期与 IdP 压力。最后注意 OSS 与 Cloud 的差别：`allow_embedding` 和 `cookie_samesite` 在自管理环境可以自己改（自己承担风险），Cloud 则因为托管责任必须限制或走评审——这不是产品阉割，而是责任边界不同。

---

## 总结

**关键结论**

- 1. 已认证的嵌入式 dashboard 2. 基于共享的方式（链接、snapshot 与外部共享 dashboard）
- grafana.o11y.party
- portal.o11y.party

**行文脉络**

- Grafana 设置与安全考量
- **小结**

*（本段由正文结构与核心要点自动整理。）*
