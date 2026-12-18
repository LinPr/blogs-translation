# Grafana Enterprise 8.4.6 发布，修复一处高危安全问题

> 原文标题：Grafana Enterprise 8.4.6 released with high severity security fix
> 原文链接：https://grafana.com/blog/grafana-enterprise-8-4-6-released-with-high-severity-security-fix/
> 发布日期：2022-04-13

---

## 核心要点

- Grafana Enterprise 8.4.6 仅包含一处安全修复，影响 v8.1.0-beta1 至 v8.4.5，Grafana OSS 不受影响。
- 漏洞为权限提升（CVE-2022-24812），CVSS 评分 8.0（High），触发条件是启用 fine-grained access control beta 且存在至少两个不同角色的 API Key。
- 根因是 API Key 发起请求时会继承「上一个请求」的权限，导致权限越界。
- 无法升级的实例应通过 feature flag 关闭 fine-grained access control；Grafana Cloud 与所有拿到 Grafana Pro 授权的云厂商已提前打补丁。
- 从内部审计发现到公开披露共 9 天，期间按行业惯例完成了私有修复与云厂商的提前通知。

## 导读

这是一份标准的安全公告，信息密度集中在三段：影响范围（哪些版本、哪些配置）、技术根因（为什么 API Key 会串权限）、行动建议（升级或关开关）。时间线部分值得单独一读——它展示了 Grafana Labs 处理漏洞的完整节奏：4 月 3 日内部审计发现，当天完成复现与决策，4 月 5 日私有发布，4 月 12 日公开。对运维者来说，这篇文章唯一的行动项是确认自己的实例是否开了 fine-grained access control，以及什么时候能升到 8.4.6。

---

今天我们发布 Grafana Enterprise 8.4.6。这个补丁版本包含一处高危安全修复，影响 Grafana Enterprise v8.1.0-beta1 到 v8.4.5 的版本。

8.4.6 这个版本只包含安全修复：

- [下载 Grafana Enterprise 8.4.6](https://grafana.com/grafana/download/8.4.6?pg=grafana-enterprise-8-4-6-released-with-high-severity-security-fix&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-8-4-6/?pg=grafana-enterprise-8-4-6-released-with-high-severity-security-fix&plcmt=in-text)

## 权限提升（[CVE-2022-24812](https://github.com/grafana/grafana/security/advisories/GHSA-82gq-xfg3-5j7v)）

### 摘要

4 月 3 日，在一次内部安全审计中，我们发现了一个安全漏洞，它影响那些启用了 fine-grained access control beta 功能、且至少有两个不同角色 API Key 的 Grafana Enterprise 实例。

该漏洞使得使用 Grafana API Key 发起请求的客户端能够获得「上一个请求」的权限，视上一个请求的权限而定，这可能导致权限提升。我们为此问题申请到 CVE-2022-24812。对于 Grafana Enterprise 8.1.0-beta1 到 8.4.5，该漏洞的 CVSS 评分为 8.0 High（CVSS:3.1/AV:N/AC:H/PR:H/UI:N/S:C/C:H/I:H/A:H）。

[Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 不受此漏洞影响。

### 受高危影响的版本

Grafana Enterprise 8.1.0-beta1 至 8.4.5。

### 解决方案与缓解措施

所有处于 v8.1.0-beta1 到 v8.4.5 之间、且启用了 fine-grained access control beta 的 Grafana Enterprise 安装，都应尽快升级。如果无法升级，应通过 feature flag 关闭 fine-grained access control。

所有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 实例都已打上修复补丁。

与往常一样，我们与所有获得 Grafana Pro 授权的云厂商进行了密切协调。他们在禁令期（embargo）内提前收到了通知，并确认在本公告发布时其产品是安全的。按字母顺序，这适用于 Amazon Managed Grafana 和 Azure Managed Grafana。

> 💡 **译注**：这里的「previous requests」不是指同一个 API Key 的历史请求，而是指同一实例上紧接着发生的上一个请求——因为 API Key 的权限上下文被错误地复用/残留了。所以触发条件要求「至少两个不同角色的 API Key」：如果所有 Key 权限相同，串权限也看不出来。这也解释了为什么必须同时满足「开启 fine-grained access control beta」——只有该功能会给 API Key 附加细粒度权限，权限复用才有意义。Grafana OSS 不受影响，是因为该 beta 功能只在 Enterprise 中提供。

### 时间线与事后复盘

以下是从我们最初获知该问题开始的详细时间线。所有时间均为 UTC。

- 2022-04-03 13:02 一个与 fine-grained access control 相关的潜在问题在内部上报
- 2022-04-03 12:07 问题升级，漏洞确认可复现
- 2022-04-03 14:30 决定发布私有补丁
- 2022-04-04 09:06 申请 CVE
- 2022-04-04 12:40 计划 2022-04-05 私有发布、2022-04-12 公开发布
- 2022-04-04 12:40 GitHub 分配 CVE-2022-24812
- 2022-04-05 12:00 私有发布
- 2022-04-12 12:00 公开发布

## 报告安全问题

如果你认为自己发现了一个安全漏洞，请前往我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-enterprise-8-4-6-released-with-high-severity-security-fix&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在 Grafana 社区站点维护了一个名为[安全公告](https://community.grafana.com/c/support/security-announcements?pg=grafana-enterprise-8-4-6-released-with-high-severity-security-fix&plcmt=in-text)的板块，凡是包含安全修复的补丁，我们都会在此发布摘要、修复与缓解细节。我们的博客上也有一个[安全分类](https://grafana.com/tags/security/?pg=grafana-enterprise-8-4-6-released-with-high-severity-security-fix&plcmt=in-text)。

如果你有 [grafana.com](https://grafana.com/?pg=grafana-enterprise-8-4-6-released-with-high-severity-security-fix&plcmt=in-text) 账号并登录社区站点，也可以订阅该板块的邮件更新，或通过 [RSS feed](https://community.grafana.com/c/support/security-announcements.rss?pg=grafana-enterprise-8-4-6-released-with-high-severity-security-fix&plcmt=in-text) 跟踪更新。

---

## 总结

- **先确认自己是否在影响面上**：只有 Grafana Enterprise 8.1.0-beta1–8.4.5、且开启 fine-grained access control beta、且存在两个以上不同角色 API Key 的实例才受影响；Grafana OSS 与 Grafana Cloud 都不在其中。
- **升级优先于缓解**：官方建议直接升到 8.4.6；确实无法升级时，才用 feature flag 关掉 fine-grained access control——关功能会损失细粒度授权能力，属于降级方案。
- **8.4.6 只含安全修复**，没有功能变更，因此升级风险很低，不必等下一个功能版本。
- **时间线有一处值得注意的细节**：原文把 13:02 上报排在 12:07「升级并确认可复现」之前，两条记录的时序与行文顺序并不一致，这是原始公告的写法，此处照译未作调整。
- **云厂商侧无需你操心**：Amazon Managed Grafana 与 Azure Managed Grafana 已在禁令期内收到通知并完成修复。
