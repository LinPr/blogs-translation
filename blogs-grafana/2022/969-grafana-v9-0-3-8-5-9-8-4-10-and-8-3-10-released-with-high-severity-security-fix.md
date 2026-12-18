# Grafana 发布 v9.0.3、v8.5.9、v8.4.10 与 v8.3.10，修复高危安全问题

> 原文标题：Grafana v9.0.3, v8.5.9, v8.4.10, and v8.3.10 released with high severity security fix
> 原文链接：https://grafana.com/blog/grafana-v9-0-3-8-5-9-8-4-10-and-8-3-10-released-with-high-severity-security-fix/
> 发布日期：2022-07-15

---

## 核心要点

- 本次同时发布 v9.0.3、v8.5.9、v8.4.10、v8.3.10 四个补丁版本，修复两个「高危」漏洞：存储型 XSS（CVE-2022-31097）与 OAuth 账号接管（CVE-2022-31107）。
- CVE-2022-31097 影响 Grafana v8.0–v9.0.1，前提是启用了 Grafana Alerting（在 9.0 中默认开启），CVSS 评级 7.3；缓解方式是关闭该功能。
- CVE-2022-31107 影响 Grafana 5.3–9.0.1，前提是启用了 OAuth 登录，CVSS 评级 7.1；缓解方式是禁用 OAuth 登录。
- 攻击路径极短：在 OAuth provider 侧建一个用户名与目标账号相同、邮箱不同的攻击者用户，用 OAuth 登录即可拿到目标账号。
- 只有 v9.0.3 除安全修复外还含普通修复；v8.5.9 / v8.4.10 / v8.3.10 只含安全修复。
- Grafana Cloud 托管的实例已于 6 月 23 日 / 6 月 28 日完成修补，公有云厂商在禁运期内提前获知，Amazon Managed Grafana 同样适用。

## 导读

这是一份安全公告，不是功能发布。两个漏洞的严重程度都在 CVSS 7 以上，且触发条件都落在默认开启或常用的功能上——Grafana Alerting 和 OAuth 登录，所以「升级」是唯一彻底的解法，「关闭功能」只是临时缓解。公告同时给出一份精确到分钟的时间线，从研究者提交报告到公开披露，以及云托管实例的修补时间点，可以据此判断自己处在哪个暴露窗口。读完你至少应该确认两件事：当前版本号，以及 OAuth 或 Alerting 是否对外可达。

---

今天我们发布 Grafana 9.0.3、8.5.9、8.4.10 和 8.3.10。本次补丁版本包含两个高危漏洞的安全修复：CVE-2022-31097 影响 Grafana v8.0 至 v9.0.1，CVE-2022-31107 影响 Grafana v5.3 至 v9.0.1。

v9.0.3 是最新补丁，同时包含安全修复：

- [下载 Grafana 9.0.3](https://grafana.com/grafana/download/9.0.3?pg=grafana-v9-0-3-8-5-9-8-4-10-and-8-3-10-released-with-high-severity-security-fix&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/next/release-notes/release-notes-9-0-3/?pg=blog&plcmt=body-txt)

v8.5.9 只包含安全修复：

- [下载 Grafana 8.5.9](https://grafana.com/grafana/download/8.5.9?pg=grafana-v9-0-3-8-5-9-8-4-10-and-8-3-10-released-with-high-severity-security-fix&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/next/release-notes/release-notes-8-5-9/?pg=blog&plcmt=body-txt)

v8.4.10 只包含安全修复：

- [下载 Grafana 8.4.10](https://grafana.com/grafana/download/8.4.10?pg=grafana-v9-0-3-8-5-9-8-4-10-and-8-3-10-released-with-high-severity-security-fix&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/next/release-notes/release-notes-8-4-10/?pg=blog&plcmt=body-txt)

v8.3.10 只包含安全修复：

- [下载 Grafana 8.3.10](https://grafana.com/grafana/download/8.3.10?pg=grafana-v9-0-3-8-5-9-8-4-10-and-8-3-10-released-with-high-severity-security-fix&plcmt=in-text)

相应的补丁已应用在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上。一如既往，我们与所有获许可提供 Grafana Pro 的云厂商密切协作。他们在禁运期内提前收到通知，并确认在本公告发布时其产品是安全的。Amazon Managed Grafana 同样适用。

## 致谢

我们要感谢 Maxim Misharin（存储型 XSS）与 HTTPVoid 团队（OAuth 账号接管）以负责任的方式披露这些漏洞。

## 存储型 XSS（[CVE-2022-31097](https://github.com/grafana/grafana/security/advisories/GHSA-vw7q-p2qg-4m5f)）

### CVE-2022-31097 概述

外部安全研究者 Maxim Misharin 联系 Grafana Labs，披露了 Grafana Alerting（在 Grafana 8.0 引入时称为 Unified Alerting）中的一个存储型 XSS 漏洞。我们认定该漏洞的评级为 CVSS 7.3（CVSS:7.3/AV:N/AC:L/PR:L/UI:R/S:U/C:H/I:H/A:N）。

### 受影响的版本

要受此漏洞影响，必须启用 Grafana Alerting。（注意：在 Grafana 9.0 中 Grafana Alerting 是默认激活的。）

### 解决方案与缓解措施

所有 Grafana v8.0 至 v9.0.1 之间的安装都应尽快升级。临时缓解手段是关闭 Grafana Alerting。

### 时间线

以下是我们自最初得知该问题起的详细时间线，时间均为 UTC。

- 2022-06-19 10:32 - 提交漏洞研究报告
- 2022-06-20 14:35 - 问题完成分诊，确认为有效，并启动内部事件响应
- 2022-06-20 18:40 - 修复 PR 提交并评审通过
- 2022-06-23 07:12 - 所有 Grafana Cloud 托管的 Grafana 实例完成修补
- 2022-07-05 07:14 - 在禁运期内通知客户
- 2022-07-14 02:00 - 公开发布

## OAuth 账号接管（[CVE-2022-31107](https://github.com/grafana/grafana/security/advisories/GHSA-mx47-6497-3fv2)）

### CVE-2022-31107 概述

HTTPVoid 团队联系 Grafana Labs，披露了一个 OAuth 账号接管漏洞。我们认定该漏洞的评级为 CVSS 7.1（CVSS:7.1:AV:N/AC:H/PR:L/UI:N/S:U/C:H/I:H/A:L）。

### 受影响的版本

Grafana 5.3 - Grafana 9.0.1

### 复现步骤

确认已启用 OAuth 登录。

1. 在 OAuth provider 里创建一个攻击者用户，其邮箱与目标账号不同，但用户名相同（或直接把目标账号的邮箱当作用户名）。
2. 用这个攻击者用户通过 OAuth 登录。
3. 此时你就接管了 Grafana 中的目标账号。

> 💡 **译注**：这段复现之所以只有三步，是因为 Grafana 早期在 OAuth 回调里用「用户名 / login 字段」而不是 provider 返回的稳定唯一标识（`sub`）去匹配已有账号。于是在 provider 侧「抢注同名用户」就等于在 Grafana 侧「认领他人账号」——不需要密码，也不需要受害者做任何操作（`UI:N`）。这也是为什么缓解措施只能是关掉 OAuth 登录，而不是加个参数之类的配置项。

### 解决方案与缓解措施

所有 Grafana v5.3 至 v9.0.1 之间的安装都应尽快升级。临时缓解手段是禁用 OAuth 登录。

### 时间线与事后复盘

以下是我们自最初得知该问题起的详细时间线，时间均为 UTC。

- 2022-06-27 19:00 - 提交漏洞研究报告
- 2022-06-27 20:53 - 问题完成分诊，确认为有效，并启动内部事件响应
- 2022-06-28 08:42 - 修复 PR 提交并评审通过
- 2022-06-28 20:58 - 所有 Grafana Cloud 托管的 Grafana 实例完成修补
- 2022-07-05 07:14 - 在禁运期内通知客户
- 2022-07-14 02:00 - 公开发布

## 上报安全问题

如果你认为自己发现了安全漏洞，请前往我们的[上报安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-v9-0-3-8-5-9-8-4-10-and-8-3-10-released-with-high-severity-security-fix&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-v9-0-3-8-5-9-8-4-10-and-8-3-10-released-with-high-severity-security-fix&plcmt=in-text)，任何包含安全修复的补丁，都会在这里发布摘要、修复方式与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-v9-0-3-8-5-9-8-4-10-and-8-3-10-released-with-high-severity-security-fix&plcmt=in-text)。

---

## 总结

- **升级目标明确**：用 v9.0.3（含普通修复），或按所在大版本选 v8.5.9 / v8.4.10 / v8.3.10；本次只对这四个分支发了补丁，跑更老分支的实例需要先升到其中之一。
- **两个漏洞是独立的两条路**：XSS 走 Grafana Alerting 的告警内容渲染，OAuth 接管走登录账号匹配，互不依赖，需要分别确认是否暴露。
- **缓解 ≠ 修复**：关闭 Alerting、禁用 OAuth 都能挡住攻击，但同时会让对应功能不可用；对生产环境来说，这只能是升级前的窗口期措施。
- **托管侧已先行**：Grafana Cloud 与 Amazon Managed Grafana 用户无需操作，公告里的修补时间可以作为审计依据。
- 一句话：默认开启的功能一旦出漏洞，影响面就是「默认受影响」，补丁要跟版本分支一起发。
