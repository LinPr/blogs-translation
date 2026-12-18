# Grafana Enterprise 8.5.3 与 7.5.16 发布，修复一个中危安全问题

> 原文标题：Grafana Enterprise 8.5.3 and 7.5.16 released with moderate severity security fix
> 原文链接：https://grafana.com/blog/grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix/
> 发布日期：2022-05-20

---

## 核心要点

- Grafana Enterprise 8.5.3 与 7.5.16 是纯安全补丁版本，只包含一个修复，不涉及功能变更。
- 漏洞编号 CVE-2022-29170，CVSS 3.1 评分 6.6（中危），影响范围为 Grafana Enterprise 7.4.0-beta1 至 8.5.2。
- 漏洞本质是 SSRF 防护绕过：已配置 `host_allow_list` / `host_deny_list` 的实例，可被一个位于白名单主机上、返回 HTTP 重定向的恶意数据源带去访问被禁止的主机。
- Grafana OSS 与 Grafana Cloud 不受影响；Amazon Managed Grafana 与 Azure Managed Grafana 已提前获知并在公告时确认安全。
- 从内部发现漏洞到公开披露共 17 天：5 月 2 日确认可复现，5 月 5 日私有发布，5 月 19 日公开。

## 导读

这是一份简短的安全公告，说明 Grafana Enterprise 两个补丁版本修了什么、谁会受影响、以及该不该升级。文章给出了复现漏洞的两个前提条件、CVSS 向量与评分，并把「请求安全」这项企业功能的边界讲清楚了：白名单管得住你主动发起的请求，却管不住被重定向带去的第二次请求。文中还附了从内部审计发现到公开披露的完整时间线，可以用来评估自己团队的响应窗口。结论很直接——只要你的实例落在受影响区间且启用了请求安全白名单，就应尽快升级。

---

今天我们发布 Grafana Enterprise 8.5.3 与 7.5.16。这两个补丁版本包含一个中危安全修复，影响 Grafana Enterprise v7.4.0-beta1 到 v8.5.2 之间的版本。

v8.5.3 版本仅包含安全修复：

- [下载 Grafana Enterprise 8.5.3](https://grafana.com/grafana/download/8.5.3?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text)

v7.5.16 版本仅包含安全修复：

- [下载 Grafana Enterprise 7.5.16](https://grafana.com/grafana/download/7.5.16?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text)

## **SSRF——通过 HTTP 重定向绕过数据源网络限制**（[CVE-2022-29170](https://github.com/grafana/grafana/security/advisories/GHSA-9rrr-6fq2-4f99)）

### 概述

5 月 2 日，在一次内部安全审计中，我们发现了一个安全漏洞，它影响使用了[请求安全](https://grafana.com/docs/grafana/latest/enterprise/request-security/?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text#request-security)功能的 Grafana Enterprise 实例。

#### 前置条件

要在 Grafana Enterprise 上复现该漏洞，需同时满足以下条件：

- [请求安全允许列表](https://grafana.com/docs/grafana/latest/enterprise/request-security/?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text#allow-list)功能配置了至少一个 `host_allow_list` 或 `host_deny_list`。
- 存在向 Grafana 添加一个会返回 HTTP 重定向的自定义数据源的可能性。

[请求安全允许列表](https://grafana.com/docs/grafana/latest/enterprise/request-security/?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text#allow-list)允许用户以这样的方式配置 Grafana：使实例完全不调用外部主机，或只调用指定的主机。该漏洞允许用户绕过这些安全配置——只要运行在允许主机上的恶意数据源返回一个指向被禁止主机的 HTTP 重定向即可。

我们已为该问题申请到 CVE-2022-29170。对于 Grafana Enterprise 7.4.0-beta1 到 8.5.2 版本，该漏洞的 CVSS 评分为 6.6 中危（CVSS:3.1/AV:N/AC:H/PR:H/UI:N/S:C/C:H/I:N/A:L）。

[Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 以及 [Grafana Cloud](https://grafana.com/cloud?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text) 不受该漏洞影响。

> 💡 **译注**：为什么一次重定向就能绕过白名单？因为请求安全的校验发生在「请求发起时」——它检查目标 URL 的主机是否在允许列表内，通过后才建立连接。但客户端跟随重定向时，会拿着 `Location` 头里的新地址再发一次请求；如果这一步不重新做同样的校验，白名单位的检查就被跳过了。SSRF 防护里这类「二次请求」是最常见的漏口，同类的还有 DNS 重绑定与连接池复用。也正因为绕过发生在授权边界之外（从受信主机跳到了不受信主机），CVSS 向量里 `S:C`（Scope: Changed）成立、机密性影响为 `C:H`——攻击者能借 Grafana 的身份去读本该禁止访问的内网服务。

### 受影响版本（中危）

Grafana Enterprise 7.4.0-beta1 至 8.5.2

### 解决方案与缓解措施

所有处于 v7.4.0-beta1 至 v8.5.2 之间、且满足上述条件的 Grafana Enterprise 安装，都应尽快升级。

一如既往，我们与所有获授权提供 Grafana Pro 的云厂商进行了密切协调。他们已在禁运期内提前收到通知，并确认其产品在本公告发布时是安全的。按字母顺序，这适用于 Amazon Managed Grafana 与 Azure Managed Grafana。

### 时间线与事后复盘

以下是从我们最初得知该问题起的详细时间线。所有时间均为 UTC。

![CVE-2022-29170 的协同披露节奏：发现与确认集中在 5 月 2 日，私有版本 3 天后交付托管厂商，再隔 14 天才对公众披露。](/images/posts/grafana/929-grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix/01-disclosure-timeline.svg)

- 2022-05-02 内部上报了一个与 Grafana Enterprise 请求安全功能相关的潜在问题
- 2022-05-02 12:33 问题升级，漏洞被确认可复现
- 2022-05-02 15:00 决定发布一个私有补丁
- 2022-05-02 15:21 申请 CVE
- 2022-05-03 15:58 计划于 2022-05-05 私有发布、2022-05-19 公开发布
- 2022-05-05 12:00 私有发布
- 2022-05-19 12:00 公开发布

## 上报安全问题

如果你认为自己发现了一个安全漏洞，请前往我们的[上报安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text)，任何包含安全修复的补丁，其摘要、修复与缓解细节都会发布在那里。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-enterprise-8-5-3-and-7-5-16-released-with-moderate-severity-security-fix&plcmt=in-text)。

---

## 总结

- **先判范围再判动作**：只影响 Grafana Enterprise，且必须启用过请求安全的 `host_allow_list` / `host_deny_list`；OSS 与 Grafana Cloud 用户无需处理。
- **升级是唯一彻底的修法**：8.5.3 与 7.5.16 只包含这一个修复，不存在需要权衡的功能变更，升级成本主要在停机窗口而不在兼容性。
- **白名单不是万能边界**：只要链路里存在「客户端自动跟随」的环节（重定向、代理、DNS），校验点就必须覆盖每一跳，否则第一跳的检查形同虚设。
- **CVSS 6.6 的分量来自机密性**：攻击面需要较高权限（`PR:H`）与较强前置条件（`AC:H`），但一旦成立可读取内网服务（`C:H`、`S:C`），所以仍属需要排期修复的级别。
- **披露节奏值得参考**：发现到私有发布 3 天、到公开披露 17 天，并给托管厂商留出禁运期通知——这是可预期的协同披露流程。
