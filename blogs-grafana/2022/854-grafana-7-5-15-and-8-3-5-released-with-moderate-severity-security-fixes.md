# Grafana 7.5.15 与 8.3.5 发布，修复中危安全问题

> 原文标题：Grafana 7.5.15 and 8.3.5 released with moderate severity security fixes
> 原文链接：https://grafana.com/blog/grafana-7-5-15-and-8-3-5-released-with-moderate-severity-security-fixes/
> 发布日期：2022-02-09

---

## 核心要点

- 本次同时发布 Grafana **8.3.5** 与 **7.5.15**，两个版本都只包含安全修复，不含其他改动。
- 共修复三个 MEDIUM 级漏洞：XSS（CVE-2022-21702，CVSS 6.8）、CSRF（CVE-2022-21703，CVSS 6.8）、Teams API 的 IDOR（CVE-2022-21713，CVSS 4.3）。
- XSS 影响 v2.0.0-beta1 至 v8.3.4；CSRF 影响所有 >= 3.0-beta1 版本；IDOR 影响所有 >= 5.0.0-beta1 版本。
- 原定 2022-02-01 的公开发布被**主动中止**：过程中发现 7.x 的私有版本不完整，于是重做并顺延到 2022-02-08。
- 跑在反向代理后的实例必须透传原始 `Host` 与 `Origin` 头，否则 CSRF 修复无法生效——Apache 用 `ProxyPreserveHost on`，NGINX 用 `proxy_set_header Host $http_host;`。

## 导读

这是一篇标准的安全公告，回答的是「要不要升级、升级到哪个版本、不升级会怎样」。文中三个漏洞分别对应三个不同的攻击面：数据源/插件代理可被拿来当跳板做 XSS，跨站请求伪造可让匿名攻击者把自己提权成高权限用户，Teams API 则存在越权读取。除了漏洞描述，公告还公开了从 1 月 16 日首次报告到 2 月 8 日公开发布的完整时间线，其中「因 7.x 私有版本不完整而中止公开发布」这一段尤其能说明维护多个大版本的真实成本。

---

今天我们发布 Grafana 8.3.5 和 7.5.15。这个补丁版本包含针对影响 Grafana 的漏洞的 MEDIUM 级安全修复。

v8.3.5 版本，仅包含一项安全修复：

- [下载 Grafana 8.3.5](https://grafana.com/grafana/download/8.3.5?pg=grafana-7-5-15-and-8-3-5-released-with-moderate-severity-security-fixes&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-8-3-5/?pg=grafana-7-5-15-and-8-3-5-released-with-moderate-severity-security-fixes&plcmt=in-text)

v7.5.15 版本，仅包含一项安全修复：

- [下载 Grafana 7.5.15](https://grafana.com/grafana/download/7.5.15?pg=grafana-7-5-15-and-8-3-5-released-with-moderate-severity-security-fixes&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-7-5-15/?pg=grafana-7-5-15-and-8-3-5-released-with-moderate-severity-security-fixes&plcmt=in-text)

相应的补丁已经应用到 [Grafana Cloud](https://grafana.com/cloud?pg=blog&plcmt=body-txt)；一如既往，我们与所有获授权提供 Grafana Pro 的云厂商做了紧密协调。他们已在禁运期（embargo）内收到提前通知，并确认其产品在本公告发布之时是安全的。这一点同样适用于 Amazon Managed Grafana。

## 漏洞概览

- Grafana 中的 XSS 漏洞（CVE-2022-21702）— CVSSv3.1 6.8（MEDIUM）
- Grafana 中的 CSRF 漏洞（CVE-2022-21703）— CVSSv3.1 6.8（MEDIUM）
- Grafana 中的 IDOR 漏洞（CVE-2022-21713）— CVSSv3.1 4.3（MEDIUM）

## 致谢

感谢 Jasu Vindig、[@jub0bs](https://twitter.com/jub0bs)、[@abrahack](https://twitter.com/theabrahack) 和 Kürşad ALSAN 负责任地披露了这些漏洞。

如果你认为自己发现了一个安全漏洞，请参阅下文的[报告安全问题](#reporting-security-issues)。

## XSS（[CVE-2022-21702](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2022-21702)）

### 概述

1 月 16 日，外部安全研究员 Jasu Viding 联系 Grafana，披露了 Grafana 处理数据源方式中的一个 XSS 漏洞。如果连接到 Grafana 的某个现有数据源被攻破，它可能被用来不正当地访问连接到同一 Grafana org 的其他数据源。我们认为该漏洞的评级为 CVSS 6.8（CVSS:3.1/AV:N/AC:L/PR:L/UI:R/S:C/C:H/I:N/A:N）。

### 受影响的中危版本

要受到影响，以下条件在每个场景中必须全部成立：

**针对数据源代理（data source proxy）**

- 运行的 Grafana 实例版本在 v2.0.0-beta1 至 v8.3.4 之间。
- 存在一个基于 HTTP 的数据源，其 Access Mode 配置为 Server，并设置了 URL。
- 攻击者控制着为上述数据源 URL 提供服务的 HTTP 服务器。
- 一条特制链接指向 `http://host/api/datasources/proxy/“data source id”`，并以某种方式诱使上述 Grafana 实例的用户点击/访问该链接。
- 该用户已通过上述 Grafana 实例的认证，然后点击/访问了攻击者发送/提供的这条特制链接。

**针对插件代理（plugin proxy）**

- 运行的 Grafana 实例版本在 v2.0.0-beta1 至 v8.3.4 之间。
- 存在一个已配置并启用的、基于 HTTP 的 app 插件，且设置了 URL。
- 攻击者控制着为上述 app 的 URL 提供服务的 HTTP 服务器。
- 一条特制链接指向 `http://host/api/plugin-proxy/“plugin id”`，并以某种方式诱使上述 Grafana 实例的用户点击/访问该链接。
- 该用户已通过上述 Grafana 实例的认证，然后点击/访问了攻击者发送/提供的这条特制链接。

**针对后端插件资源（backend plugin resource）**

- 运行的 Grafana 实例版本在 v7.0.0-beta1 至 v8.3.4 之间。
- 攻击者可能需要构造一个自定义插件才能做到这一点；但如果攻击者能攻破/控制某个后端插件所连接的后端服务，就有可能通过 `/api/plugins/“plugin id”/resources\*` 或 `/api/datasources/“id”/resources\*` 路由来提供 HTML 内容。
- 一条特制链接指向 `/api/plugins/“plugin id”/resources\*` 或 `/api/datasources/“id”/resources\*`，并以某种方式诱使上述 Grafana 实例的用户点击/访问该链接。
- 该用户已通过上述 Grafana 实例的认证，然后点击/访问了攻击者发送/提供的这条特制链接。

### 解决方案与缓解措施

所有介于 v2.0.0-beta1 至 v8.3.4 之间的安装都应尽快升级。

### 时间线与复盘

以下是自我们最初得知该问题起的详细时间线。所有时间均为 UTC。

- 2022-01-16 16:19 Jasu Viding 提交问题
- 2022-01-17 14:40 确认 CVSS 评分最高为 6.8，影响等级 MEDIUM
- 2022-01-17 15:15 确认漏洞可复现
- 2022-01-17 16:01 开始为 Grafana Cloud 做缓解
- 2022-01-18 15:12 收到相似报告
- 2022-01-19 09:57 申请 CVE
- 2022-01-19 13:21 打开包含修复的 PR
- 2022-01-19 19:53 GitHub 发布 CVE-2022-21702
- 2022-01-20 12:43 收到第二份相似报告
- 2022-01-21 14:30 计划 2022-01-25 私有发布，2022-02-01 公开发布
- 2022-01-25 12:00 带补丁的私有发布
- 2022-02-01 12:00 在公开发布流程中，我们发现 7.x 的私有发布不完整。中止公开发布，并向使用 7.x 的客户发送第二次私有发布
- 2022-02-08 13:00 公开发布

## CSRF（[CVE-2022-21703](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2022-21703)）

### 概述

1 月 18 日，安全研究员 [@jub0bs](https://twitter.com/jub0bs) 和 [@abrahack](https://twitter.com/theabrahack) 联系 Grafana，[披露了一个 CSRF 漏洞](https://jub0bs.com/posts/2022-02-08-cve-2022-21703-writeup/)：它允许匿名攻击者通过针对已认证的高权限 Grafana 用户（例如 Editor 或 Admin）发起跨源攻击，来提升自己的权限。攻击者可以利用这个漏洞进行提权——办法是诱使一个已认证用户把攻击者邀请为具有高权限的新用户。我们认为该漏洞的评级为 CVSS 6.8（CVSS:3.1/AV:N/AC:L/PR:L/UI:R/S:C/C:H/I:N/A:N）。

### 受影响的中危版本

所有 Grafana >= 3.0-beta1 版本都受该漏洞影响。

### 解决方案与缓解措施

所有 Grafana v3.0-beta1 之后的安装都应尽快升级。请注意，如果你把 Grafana 跑在任何反向代理之后，必须确保把客户端请求中原始的 `Host` 与 `Origin` 头透传给 Grafana。

以 Apache Server 为例，你需要在代理[配置](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html)中加入 `ProxyPreserveHost on`。以 NGINX 为例，你需要在[配置](http://nginx.org/en/docs/http/ngx_http_proxy_module.html)中加入 `proxy_set_header Host $http_host;`。

> 💡 **译注**：这条缓解措施之所以是「必须」而不是「建议」，是因为 Grafana 的 CSRF 防护依赖同源判断，而同源判断读的是它自己收到的 `Origin` / `Host` 头。反向代理如果把 Host 重写成后端地址（很多默认配置如此），这个判断就会失效，升级了也等于没修。这就是为什么公告在讲完「尽快升级」之后，专门花一段讲 Apache 和 NGINX 的配置。

### 时间线与复盘

以下是自我们最初得知该问题起的详细时间线。所有时间均为 UTC。

- 2022-01-18 03:00 外部研究员提交问题
- 2022-01-18 17:25 确认漏洞可复现
- 2022-01-19 07:40 确认 CVSS 评分最高为 6.8，影响等级 MEDIUM
- 2022-01-19 07:40 开始为 Grafana Cloud 做缓解
- 2022-01-19 17:00 申请 CVE
- 2022-01-19 19:50 GitHub 发布 CVE-2022-21703
- 2022-01-21 10:50 打开包含修复的 PR
- 2022-01-21 14:13 计划 2022-01-25 私有发布，2022-02-01 公开发布
- 2022-01-25 12:00 私有发布
- 2022-02-01 12:00 在公开发布流程中，我们发现 7.x 的私有发布不完整。中止公开发布，并向使用 7.x 的客户发送第二次私有发布
- 2022-02-08 13:00 公开发布

## Teams API 的 IDOR（[CVE-2022-21713](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2022-21713)）

### 概述

1 月 18 日，外部安全研究员、来自 [NSPECT.IO](https://www.nspect.io) 的 Kürşad ALSAN（Twitter 上为 [@nspectio](https://twitter.com/nspectio)）联系 Grafana，披露了 Grafana Teams API 上的一个 IDOR（Insecure Direct Object Reference，不安全的直接对象引用）漏洞。该漏洞只影响以下 API 端点：

- **/teams/:teamId** — 已认证的攻击者可以通过查询特定 team ID 来查看本不该看到的数据。
- **/teams/:search** — 已认证的攻击者可以搜索团队，并看到可用团队的总数，包括该用户无权访问的那些团队。
- **/teams/:teamId/members** — 当 `editors_can_admin` flag 启用时，已认证的攻击者可以通过查询特定 team ID 来看到本不该看到的数据。

我们认为该漏洞的评级为 CVSS 4.3（CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N）。

### 受影响版本

所有 Grafana >= 5.0.0-beta1 版本都受该漏洞影响。

### 解决方案与缓解措施

所有 Grafana v5.0.0-beta1 之后的安装都应尽快升级。

### 时间线与复盘

以下是自我们最初得知该问题起的详细时间线。所有时间均为 UTC。

- 2022-01-18 05:00 外部研究员提交问题
- 2022-01-21 17:45 问题升级，并确认漏洞可复现
- 2022-01-24 13:37 申请 CVE
- 2022-01-24 14:40 计划 2022-01-25 私有发布，2022-02-01 公开发布
- 2022-01-24 17:00 打开包含修复的 PR
- 2022-01-24 19:00 GitHub 已发布 CVE-2022-21713
- 2022-01-25 12:00 私有发布
- 2022-02-01 12:00 在公开发布流程中，我们发现 7.x 的私有发布不完整。中止公开发布，并向使用 7.x 的客户发送第二次私有发布
- 2022-02-08 13:00 公开发布

## 报告安全问题

如果你认为自己发现了一个安全漏洞，请前往我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-7-5-15-and-8-3-5-released-with-moderate-severity-security-fixes&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-7-5-15-and-8-3-5-released-with-moderate-severity-security-fixes&plcmt=in-text)；任何包含安全修复的补丁，我们都会在那里发布摘要、修复与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-7-5-15-and-8-3-5-released-with-moderate-severity-security-fixes&plcmt=in-text)。

## 总结

- **行动项很明确**：v2.x/v3.x 之后的所有实例（XSS 从 v2.0.0-beta1 起受影响）都应升级到 8.3.5 或 7.5.15；只修版本不动反向代理配置，对 CSRF 无效。
- **三条不同攻击路径**：XSS 走数据源/插件代理，需要用户点击；CSRF 走跨源请求，可让匿名者变成高权限用户；IDOR 只需一个已认证的低权限账号遍历 team ID。
- **评分不等于影响面**：CSRF 与 XSS 同为 6.8，但 CSRF 从 3.0-beta1 起全版本受影响、且无需受害者安装任何东西，实际处置优先级更高。
- **流程上的看点**：原定 2 月 1 日的公开发布因 7.x 私有版本不完整而中止，改发第二次私有版本后顺延一周——多分支维护是安全响应里最容易被低估的成本。
- **一句话**：只包含安全修复的补丁版本没有兼容性风险，没有理由拖延。
