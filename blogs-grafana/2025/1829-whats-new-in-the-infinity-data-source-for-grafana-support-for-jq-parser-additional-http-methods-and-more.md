# Infinity data source 有什么新变化：支持 JQ parser、更多 HTTP 方法等

> 原文标题：What's new in the Infinity data source for Grafana: support for JQ parser, additional HTTP methods, and more
> 原文链接：https://grafana.com/blog/whats-new-in-the-infinity-data-source-for-grafana-support-for-jq-parser-additional-http-methods-and-more/
> 发布日期：2025-09-04

---


## 核心要点

- 自定义 token 值的格式（例如用 Token ${__oauth2.access_token} 替代 Bearer ${__oauth2.access_token}）
- Infinity 现在支持对 OAuth2.0 client credentials / JWT 认证做自定义
- 它们让你对 token 如何随请求传递有更多控制，并允许你集成那些不遵循标准 OAuth2 约定的 API
- 1. 在 query editor 中，把 Parser 选项设为 JQ
- 2. 在 Root Selector 中写你的 JQ 表达式（例如 .[]、.data[]，或任何合法的 JQ filter）

## 导读

*注意：2025 年 8 月，在旧版本的 Infinity data source 中发现了一个服务端请求伪造（SSRF，Server-Side Request Forgery）漏洞（**[CVE-2025-8341](https://grafana.com/security/security-advisories/cve-2025-8341/?pg=blog&plcmt=body-txt)**）。该漏洞已在 3.4.1 版本中修复。对 Grafana Cloud 用户，我们已自动把旧版本 data source 更新到修复版本。对所有自建部署用户，我们强烈建议升级到 data source 的[最新版本](https://github.com/grafana/grafana-infinity-datasource/releases/)。*（全文分 5 个小节展开。）

---

## 强大的 JSON 变换：支持 JQ 后端 parser

社区呼声最高的功能之一终于来了：支持 JQ 解析！🎉

在此之前，Infinity data source 唯一可用的后端 parser 是 [JSONata](https://jsonata.org/)。它虽然强大，但语法对很多用户来说不熟悉。[JQ](https://jqlang.org/) 则相反——它广为人知、文档完善，很多开发者本就熟悉。这让它成为做高级 JSON 变换时更容易上手的选择。

使用方法：

1. 在 query editor 中，把 **Parser** 选项设为 JQ。
2. 在 **Root Selector** 中写你的 **JQ 表达式**（例如 `.[]`、`.data[]`，或任何合法的 JQ filter）。
3. 运行查询，对你拿到的 JSON 响应做变换并可视化。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F3c9e1b7d54%2Finfinity-jq-parser.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

JQ 后端 parser 也支持计算字段（computed fields）、过滤与汇总。示例与语法帮助请见 [JQ parser 文档](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/query/jq-backend/?pg=blog&plcmt=body-txt)。想试着用一下，可以看 [Grafana Play](https://play.grafana.org/explore?schemaVersion=1&panes=%7B%226qu%22%3A%7B%22datasource%22%3A%22infinity%22%2C%22queries%22%3A%5B%7B%22refId%22%3A%22A%22%2C%22datasource%22%3A%7B%22type%22%3A%22yesoreyeram-infinity-datasource%22%2C%22uid%22%3A%22infinity%22%7D%2C%22type%22%3A%22json%22%2C%22source%22%3A%22url%22%2C%22format%22%3A%22table%22%2C%22url%22%3A%22https%3A%2F%2Frestcountries.com%2Fv3.1%2Fall%3Ffields%3Dname%2Cpopulation%2Cregion%2Csubregion%2Clanguages%2Carea%2Cstatus%2Ccar%2Clatlng%2Cborders%22%2C%22url_options%22%3A%7B%22method%22%3A%22GET%22%2C%22data%22%3A%22%22%7D%2C%22root_selector%22%3A%22.%5B%5D+%7C++%7B+name+%3A+.name+.common+%7D%22%2C%22columns%22%3A%5B%5D%2C%22filters%22%3A%5B%5D%2C%22global_query_id%22%3A%22%22%2C%22parser%22%3A%22jq-backend%22%7D%5D%2C%22range%22%3A%7B%22from%22%3A%22now-1h%22%2C%22to%22%3A%22now%22%7D%7D%7D&orgId=1)。

*注意：随着 JQ parser 的加入，原有的后端 parser 被重命名为 JSONata，以更准确地反映其底层语法与能力。*

## 处理不同 API 时更高的灵活性

最新版本的 Infinity data source 带来了若干新特性，在与 API 打交道时提供更强的灵活性与控制力。

### 自定义 OAuth2 token

Infinity 现在支持对 [OAuth2.0](https://oauth.net/2/) client credentials / [JWT](https://www.jwt.io/introduction) 认证做自定义。这在对接那些期望非标准 token header 或格式的 API 时尤其有用。

你现在可以：

- 使用自定义 header 名，比如用 `X-API-Key` 替代默认的 `Authorization`
- 自定义 token 值的格式（例如用 `Token ${__oauth2.access_token}` 替代 `Bearer ${__oauth2.access_token}`）
- 使用多个 token 属性，例如 access token、refresh token 与 token type

这些设置在 data source 配置中的 `authHeader` 与 `tokenTemplate` 下。它们让你对 token 如何随请求传递有更多控制，并允许你集成那些不遵循标准 OAuth2 约定的 API。详细的配置说明与示例请见 [OAuth2 自定义 token 文档](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/setup/oauth2-token-customization/?pg=blog&plcmt=body-txt)。

### 通过 header 或 query parameter 把元数据传给 API

Infinity data source plugin 现在允许把 Grafana 的元数据（例如 user ID 与 data source UID）以 header 或 query parameter 的形式传给下游 API。这个特性让管理员对「元数据如何传给外部 API」有更多控制，从而确保一致性与安全性。

在这次更新中，管理员可以在 data source 层级配置这些设置，从而防止用户在单条查询里覆盖元数据值。这也增加了灵活性，因为不同 API 可能需要不同格式的元数据（header 或 query parameter）。同样需要注意：元数据在后端被安全地处理，不会被自动转发到 header 中。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F7a1e4c3d92%2Finfinity-metadata.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

更多信息与示例请见我们的[文档](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/references/url/?pg=blog&plcmt=body-txt/#forwarding-grafana-meta-data-as-headers--query-params)。

### 为单个 data source 实例配置代理用户名与密码

Infinity data source 的 API 请求始终是从 Grafana server 发往下游 server 的。在某些情况下，这些请求需要通过代理服务器路由。为支持这一点并满足认证需求，我们新增了一个选项，可以直接在 data source 配置中设置代理。当你为单个 data source 实例使用自定义代理时，现在还可以提供用于代理认证的用户名与密码。你会在 data source 设置的 [Network](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/setup/configuration/network/?pg=blog&plcmt=body-txt) 区块找到这个选项。

### 支持 PATCH、PUT 与 DELETE HTTP 方法

Infinity 现在通过 `allowDangerousHTTPMethods` 配置支持额外的 HTTP 方法——PATCH、PUT 与 DELETE。以前只支持 GET 与 POST，这对只读查询已经够用。但有些用例需要修改数据，比如更新、创建或删除记录。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F1f5b8a2e67%2Finfinity-http-methods.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

这些新方法在对接需要这些动作的 API 时提供了更大灵活性。由于它们可能执行有破坏性的操作，因此默认关闭。要启用，只需在 data source 配置中打开 `allowDangerousHTTPMethods` 设置。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F9a3d7e6c18%2Finfinity-http-methods-toggle.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

启用后，这些方法会出现在 query editor UI 中。它们支持与 POST 类似的请求体。

## 用 gzip 压缩提升 dashboard 性能

Infinity data source 现在自动支持对出站请求使用 [gzip](https://en.wikipedia.org/wiki/Gzip) 压缩。这减小了负载体积、提升了数据传输效率，对处理大数据集或实时 dashboard 的用户尤其有益。

在这次更新中，`Accept-Encoding: gzip` header 会被默认包含。这改善了 dashboard 性能、减轻了网络压力，让处理大量数据变得更容易。

## 与 Grafana 后端特性的兼容性改进

Infinity 现在在 dashboard 或 Explore 中创建新查询时，默认使用后端 parser。以前默认是前端 parser，这限制了对后端特性的访问，比如[告警](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)、[SQL expressions](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/sql-expressions/?pg=blog&plcmt=body-txt) 与[共享 dashboard](https://grafana.com/docs/grafana/latest/dashboards/share-dashboards-panels/shared-dashboards/?pg=blog&plcmt=body-txt)。

通过这次更新，新查询会自动设置为使用后端 parser，从而从一开始就改善与 Grafana 后端特性的兼容性。使用前端 parser 的既有查询会继续照常工作，用户也可以按需手动切换 parser。

## 今天就试试这些新特性

Infinity data source 的这些新更新，显著增强了它的灵活性、性能以及与 Grafana 后端特性的兼容性。

要开始使用这些新特性，请确保[更新 Infinity data source](https://grafana.com/docs/grafana/latest/administration/plugin-management/?pg=blog&plcmt=body-txt/#update-a-plugin)。你也可以在我们的[技术文档](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/?pg=blog&plcmt=body-txt)、[plugin 目录](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=blog&plcmt=body-txt)与[发布说明](https://github.com/grafana/grafana-infinity-datasource/releases/?pg=blog&plcmt=body-txt)中了解更多。

---

下图示意 Infinity 的查询从发出到落成表格要经过的两条路径：

```
  Query editor
  ┌──────────────────────────────────────────────────────────────┐
  │ Parser: [ JQ ▼ ]   Root Selector: .[] | { name: .name.common }│
  │ URL:    https://api.example.com/v1/items                      │
  │ Method: [ GET ▼ ]  ← 开启 allowDangerousHTTPMethods 后          │
  │                      多出 PATCH / PUT / DELETE                 │
  └───────────────────────────┬──────────────────────────────────┘
                              │
              ┌───────────────┴────────────────┐
              ▼                                ▼
   ┌────────────────────┐          ┌────────────────────────┐
   │ 前端 parser         │          │ 后端 parser ✅ 新默认     │
   │ （浏览器里解析）      │          │ （Grafana server 解析）  │
   ├────────────────────┤          ├────────────────────────┤
   │ ✗ 告警              │          │ ✓ 告警                  │
   │ ✗ SQL expressions   │          │ ✓ SQL expressions       │
   │ ✗ shared dashboard  │          │ ✓ shared dashboard      │
   │ ✗ JQ（新）           │          │ ✓ JQ / JSONata          │
   └────────────────────┘          └───────────┬────────────┘
                                               │
                                               ▼
                                ┌──────────────────────────────┐
                                │ Grafana server → 下游 API      │
                                │  · Accept-Encoding: gzip（默认）│
                                │  · 可选：经 proxy（带账号密码）  │
                                │  · 可选：注入 Grafana 元数据     │
                                │    （header / query param）    │
                                └──────────────┬───────────────┘
                                               ▼
                                        JSON 响应 → 变换 → 表格
```

只有一个维度真正决定能力上限：**parser 跑在前端还是后端**。它决定了告警、SQL expressions、共享 dashboard 能不能用。

> 💡 **译注**：**开篇的 CVE 提醒不是例行公事，它直接关系到「Infinity 到底是什么」这个安全模型问题，必须先讲清**。Infinity 是一个 **通用 HTTP data source**——你给它一个 URL，它就去请求并解析。**问题在于：这个请求是从 Grafana server 发出的，不是从浏览器发出的**。这意味着**任何能创建/编辑查询的人，都可以让 Grafana server 去向它内网里的任意地址发起请求**——包括 `http://169.254.169.254/latest/meta-data/`（云厂商元数据服务，能拿到临时凭证）、`http://localhost:9090`（内网服务）、`http://10.0.0.5:6379`（内网 Redis）。**这就是 SSRF（服务端请求伪造）**。**为什么这类漏洞在通用 data source 上特别严重**：它把一个「看数据的工具」变成了「内网探测与凭证窃取工具」，而且攻击面是**所有有权建 dashboard 的用户**，这个权限门槛通常很低。**实践建议**：如果你在自建部署上跑 Infinity，务必确认已升到 3.4.1+；更重要的是**在网络层做限制**——限制 Grafana server 的出站访问范围，别指望应用层过滤能覆盖全部变形（DNS rebinding、重定向、IPv6 等）。

> 💡 **译注**：**JQ 替代/补充 JSONata 这件事，表面上只是"多一个 parser"，实质上是降低了一个真实的能力门槛，值得说明**。JSONata 的设计目标是**查询与变换 JSON**，语法偏函数式（`$map`、`$filter`、`$` 上下文），设计优雅但**学习曲线陡**。而 JQ 是**事实上的行业标准**——你在 shell 里、CI 里、运维脚本里写的就是 JQ，`curl ... | jq '.[] | {name: .name.common}'` 这种写法很多开发者天天在用。**这个差别的实际影响很大**：以前想在 dashboard 里对 JSON 做个变换，你得**重新学一门语法**；现在你可以**把已经在用的 JQ 表达式直接粘进 Root Selector**。**更深的含义是**：这个改动让 Infinity 的定位从"给高级用户用的工具"变成了"任何会写 curl 的人都能用的工具"。**这也解释了下文那个"原有后端 parser 被重命名为 JSONata"**——一旦有了两个后端 parser，笼统叫 "backend parser" 就没意义了，必须按语法命名。文中的示例表达式 `.[] | { name: .name.common }` 正好说明 JQ 的典型用法：先展开数组，再重塑对象结构。

> 💡 **译注**：**`allowDangerousHTTPMethods` 这个名字起得非常好——它把风险直接写进了配置项名字里。这个设计值得单独说**。为什么 PATCH/PUT/DELETE 被叫"危险"？因为**Infinity 的请求是由 Grafana server 发出的，带着 data source 配置的凭证**。如果这个 data source 配的是某个内部 API 的管理员 token，那么一个 DELETE 查询就能真的删数据。**关键在于：执行删除的人可能只是"想看个图表"**——他打开一个别人做好的 dashboard，刷新一下，就触发了删除。**这就是为什么默认关闭是必须的，而不是谨慎过度**。**这个模式和数据库客户端的"安全模式"是同一类设计**：`mysql` 命令行默认不允许 `UPDATE`/`DELETE` 不带 `WHERE`，`psql` 有事务保护……**通用原则是：当一个工具的主要用途是"读"，那么"写"能力必须显式开启，并且开启动作本身要是一个有意识的决定**。**实践建议**：如果你确实需要写操作，**别复用现有的只读 data source**，而是**新建一个配置了最小权限凭证的专用 data source**——这样即使查询写错了，损失范围也被凭证权限限住。

> 💡 **译注**：**「默认改成后端 parser」这个看似技术性的小改动，实际影响最大，值得单独解释**。前面说过，前端 parser 在浏览器里解析数据，后端 parser 在 Grafana server 上解析。**这个位置差异直接决定了好几项核心功能能不能用**：**告警**——告警是在服务端评估的，它无法调用浏览器的 JS，所以前端 parser 的查询**根本无法用于告警**；**SQL expressions**——它是服务端的查询变换管道；**shared dashboard（公开分享）**——分享出去的 dashboard 没有登录用户的浏览器环境来跑前端解析。**所以以前用 Infinity 做 dashboard 的人会遇到一个很隐蔽的坑**：图表显示得好好的，但**一加告警就失败**，而且错误信息往往不直接指向"parser 位置"这个根因。**这次把默认值改过来，本质上是在修正一个默认值选错的 UX 问题**——因为**大多数人最终都需要告警**，而默认选择不该把用户引向一条走不通的路。**注意文中那句"既有查询会继续照常工作"**：这是必要的兼容性保证，但也意味着**老 dashboard 里的告警问题不会自动消失**，需要手动把 parser 切过来。

> 💡 **译注**：**gzip 默认开启这件事，它的价值不在"新功能"，而在"默认值终于对了"，值得算一笔账**。JSON 文本的压缩比通常在 **5:1 到 10:1** 之间（大量重复的 key 名让压缩特别有效）。假设一个 API 返回 5MB 的 JSON，gzip 后可能只有 600KB。**这意味着**：传输时间降到约 1/8，**Grafana server 的网络出口流量降到 1/8**，下游 API 的带宽压力也降到 1/8。**对实时刷新的 dashboard，这个差别是决定性的**——因为刷新是周期性的，每 30 秒拉 5MB vs 拉 600KB，累积起来的差异巨大，而且**解析大 JSON 的 CPU 开销在浏览器侧也有感知**。**为什么之前没默认开**：可能是历史原因，也可能是担心某些 API 不支持 gzip 会返回错误。**这也是一个通用的工程教训**：`Accept-Encoding: gzip` 这种"几乎所有服务端都支持"的标准优化，**默认开启**远比"提供一个开关让用户自己发现"更有价值——因为绝大多数用户永远不会去翻配置项。**顺便说一句**：文中只提到了请求侧的 `Accept-Encoding`，这意味着**压缩发生在传输层，Grafana 侧仍然要解压**，所以省的是带宽和时间，不是 CPU。

---

## 总结

**关键结论**

- 自定义 token 值的格式（例如用 Token ${__oauth2.access_token} 替代 Bearer ${__oauth2.access_token}）
- Infinity 现在支持对 OAuth2.0 client credentials / JWT 认证做自定义
- 它们让你对 token 如何随请求传递有更多控制，并允许你集成那些不遵循标准 OAuth2 约定的 API

**行文脉络**

- 强大的 JSON 变换：支持 JQ 后端 parser
- 处理不同 API 时更高的灵活性
- 用 gzip 压缩提升 dashboard 性能
- 与 Grafana 后端特性的兼容性改进
- 今天就试试这些新特性

*（本段由正文结构与核心要点自动整理。）*
