# 9 月 25 日 go.opentelemetry.io 事件回顾

> 原文标题：Retrospective of September 25th go.opentelemetry.io incident
> 原文链接：https://opentelemetry.io/blog/2025/go-opentelemetry-io-expired-certificate/
> 发布日期：2025

---

## 核心要点

- 2025 年 9 月 25 日 10:08 UTC，go.opentelemetry.io 的 SSL 证书过期，导致所有 Go 模块下载失败
- 团队已制定改进计划：完善操作手册、考虑迁移到 Netlify 平台、清理无用子域名
- 域名所有者指定哪些 CA 可以为该域名颁发证书

## 导读

9 月 25 日 10:35 UTC，我们接到通知，`go.opentelemetry.io` 的 SSL 证书已过期。（全文分 4 个小节展开。）

---

此端点是 OpenTelemetry 组织内大多数 Go 模块的规范 URL。结果，从该端点下载任何模块都变得不可能。

## 发生了什么？

此端点目前运行在 Google App Engine 平台上，其 SSL 证书由 Google 管理。这是 [opentelemetry.io](/) 域下唯一运行在该平台上的端点。

去年 7 月，一名安全研究人员提醒我们，OpenTelemetry 根域名（[opentelemetry.io](/)）缺少 [CAA DNS 记录](https://en.wikipedia.org/wiki/DNS_Certification_Authority_Authorization)。因此，我们添加了一条以 LetsEncrypt 为唯一颁发者的记录，因为[根域名的证书使用该颁发机构](https://docs.netlify.com/manage/domains/secure-domains-with-https/https-ssl/#netlify-managed-certificates)。

由于 Google 的 CA 未在 CAA 记录中列为颁发者，AppEngine 平台无法续期 [go.opentelemetry.io](https://go.opentelemetry.io) 的证书。因此在 9 月 25 日 10:08:10 UTC 证书过期时，每个请求都因过期证书而返回错误。这导致构建系统出问题，以及查看 [go.opentelemetry.io](https://go.opentelemetry.io) 包文档时的问题。

由于这是我们维护的唯一运行在该平台上的应用，只有少数位于美国的人有相关经验，因此在他们醒来之前，我们难以高效运作。12:03 UTC，我们获得了 Google Cloud 控制台的访问权限；12:14 UTC，我们确定问题出在 [CAA 记录](https://cloud.google.com/load-balancing/docs/ssl-certificates/google-managed-certs#caa)上。

12:16 UTC，我们部署了新的 CAA 记录，让 Google 能正确生成证书。我们假设平台在注意到 DNS 变更后会重新生成新的 SSL 证书。这一假设看起来是合理的，但平台刷新 CAA 记录可能需要最多一天时间。

到 13:58 UTC，我们看到 DNS 记录已传播，但没有生成证书。不幸的是，参与事件处理的人对该平台了解有限，我们不知道如何强制重新生成证书。

14:54 UTC，我们禁用并重新启用了 SSL 证书上的托管安全功能，这强制重新生成了证书。几分钟后，我们开始看到请求再次成功。

> 💡 **译注**：这起事故的根因不是证书过期，而是 CAA 记录与实际的 CA 不匹配：CAA 是「只允许这些 CA 给你签发」的 DNS 白名单，一旦写成只允许 LetsEncrypt，而该端点由 Google 托管、用 Google 的 CA 签发，平台侧就无法自动续期。它的隐蔽之处在于——加 CAA 当时是对的（为了满足安全审计），只是没覆盖到唯一一个跑在别的平台上的子域。

## 详细时间线

- 10:08 UTC – [go.opentelemetry.io](https://go.opentelemetry.io) 的 SSL 证书过期
- 10:35 UTC – 来自用户的首次问题通知
- 11:31 UTC – 创建了[跟踪此事件的公开 issue](https://github.com/open-telemetry/opentelemetry-go-vanityurls/issues/81)
- 12:03 UTC – 获得 golang-imports 项目的 Google Cloud Console 访问权限
- 12:14 UTC – 确定 CAA 记录缺少 "pki.goog" 颁发者
- 12:16 UTC – 部署了包含正确颁发者集合的新 CAA 记录
- 13:58 UTC – 确认 CAA 记录已传播，但 SSL 证书未续期
- 14:54 UTC – 禁用并启用 SSL 证书上的托管安全功能
- 15:16 UTC – 确认 [go.opentelemetry.io](https://go.opentelemetry.io) 已签发新的 SSL 证书

## 经验教训

在我们发现此事件时，有多人加入并试图弄清楚发生了什么。对于一个分布在全球各地的开源项目来说，这是值得注意的积极一面。

我们对应用运行平台缺乏了解，导致此事件持续时间比需要的长得多。不过，我们庆幸[一年多前](https://opentelemetry.io/blog/2024/go-opentelemetry-io/)我们更改了此应用运行的 Google 账户，因为否则我们甚至无法自己修复这个问题。

## 行动项

我们已开始[改进访问 AppEngine 控制台的 runbook](https://github.com/open-telemetry/community/pull/3021)，以便能更快获得访问权限。

我们需要确保此应用不再是“snowflake”（孤例），以便能像运维 OpenTelemetry 维护的其他所有公开网站一样运维它。因此，我们[将研究](https://github.com/open-telemetry/opentelemetry-go-vanityurls/issues/83)从 AppEngine 平台迁移到运行 [opentelemetry.io](/) 网站的 Netlify 平台。

我们还在一名用户的帮助下，确定了 [opentelemetry.io](/) 的若干未使用子域正在提供过期证书。虽然这些对我们的用户没有影响，但我们打算[研究移除它们](https://github.com/open-telemetry/community/issues/3022)。

---

## 总结

**关键结论**

- 2025 年 9 月 25 日 10:08 UTC，go.opentelemetry.io 的 SSL 证书过期，导致所有 Go 模块下载失败
- 团队已制定改进计划：完善操作手册、考虑迁移到 Netlify 平台、清理无用子域名
- 域名所有者指定哪些 CA 可以为该域名颁发证书

**行文脉络**

- 发生了什么？
- 详细时间线
- 经验教训
- 行动项

*（本段由正文结构与核心要点自动整理。）*
