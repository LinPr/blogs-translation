# Grafana 8.2.4 发布，修复安全问题

> 原文标题：Grafana 8.2.4 released with security fixes
> 原文链接：https://grafana.com/blog/grafana-8-2-4-released-with-security-fixes/
> 发布日期：2021-11-16

---

## 核心要点

- Grafana 8.2.4 为安全补丁版本，修复影响 8.0.0 至 8.2.3 的越权漏洞 CVE-2021-41244，严重级别高。
- 触发条件只有两个同时成立：开启了细粒度访问控制（fine-grained access control）beta 功能，且实例内存在不止一个组织（organization）。
- 漏洞后果是 Organization Admin 可以越权列出、新增、删除、修改自己并非管理员的其它组织里的用户角色。
- 修复方式是升级到 8.2.4；无法升级时应通过 feature flag 关闭细粒度访问控制。Grafana Cloud 实例不受影响。

## 导读

这是一份安全公告：Grafana 在内部审计中发现自己引入的越权问题，涉及 8.0 到 8.2.3 的多组织实例。文章说清了触发前提、漏洞能力范围和两种处置方式，篇幅很短但判断「我是否受影响」所需的信息都在。读完你可以立刻确认自己的实例要不要连夜升级，以及降级方案是什么。

---

今天我们发布 Grafana 8.2.4。这个补丁版本包含安全修复，影响 Grafana 8.0.0 到 8.2.3。

该漏洞只影响同时满足以下条件的 Grafana 实例：启用了 fine-grained access control beta，且实例中存在不止一个组织。如果你不属于这种情况，可以跳过本次更新。

v8.2.4 这个版本只包含一项安全修复：

- 下载 [Grafana 8.2.4](https://grafana.com/grafana/download/8.2.4?pg=grafana-8-2-4-released-with-security-fixes&plcmt=in-text)
- 查看[发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-8-2-4/?pg=grafana-8-2-4-released-with-security-fixes&plcmt=in-text)

## 越权访问（[CVE-2021-41244](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2021-41244)）

### 概要

11 月 2 日的一次内部安全审计中，我们发现：当 fine-grained access control beta 功能已启用，且 Grafana 实例中存在不止一个组织时，Grafana 8.0 引入的一套机制允许持有 Organization Admin 角色的用户，去列出、新增、删除和更新其它组织中的用户角色——而在那些组织里他们并不是管理员。

### 受影响版本（高严重级别）

Grafana 8.0 至 8.2.3

### 解决方案与缓解措施

所有介于 v8.0 到 v8.2.3 之间、启用了 fine-grained access control beta 且拥有多个组织的安装，都应尽快升级。如果无法升级，应[通过 feature flag](https://grafana.com/docs/grafana/latest/enterprise/access-control/?pg=grafana-8-2-4-released-with-security-fixes&plcmt=in-text#enable-fine-grained-access-control/?pg=blog)关闭 fine-grained access control。

[Grafana Cloud](https://grafana.com/cloud?pg=grafana-8-2-4-released-with-security-fixes&plcmt=in-text) 实例不受该漏洞影响。

> 💡 **译注**：这里的「organization」是 Grafana 的多租户隔离单位，而不是公司概念——一个 Grafana 实例里可以并存多个 organization，各自有独立的用户、仪表盘和数据源；同一个用户可以在多个 organization 里拥有不同角色。漏洞之所以严重，是因为 Organization Admin 本应只是单个 organization 内的最高权限，却被允许跨 organization 改角色，等于打穿了租户边界。也正因为依赖「多组织 + 细粒度权限」这两个前提，单组织或用老式角色模型的实例才不受影响。

## 报告安全问题

如果你认为自己发现了安全漏洞，请访问我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-8-2-4-released-with-security-fixes&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-8-2-4-released-with-security-fixes&plcmt=in-text)，任何包含安全修复的补丁都会在那里发布摘要、修复与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-8-2-4-released-with-security-fixes&plcmt=in-text)。

---

## 总结

- **先做条件判断，再决定动作**：只有当实例同时满足「启用 fine-grained access control beta」和「多于一个 organization」时才受影响，单组织实例无需紧急升级。
- **处置优先级是升级优于关闭功能**：8.2.4 是唯一完整修复；关掉 feature flag 只是临时收敛攻击面，会连带失去细粒度权限能力。
- **托管形态可以放心**：Grafana Cloud 实例未受此漏洞影响，不必按自建实例的节奏处理。
- **别把版本号记错**：影响区间是 8.0.0–8.2.3，8.0 之前的版本没有引入这套机制，因此不在范围内。
- 长期做法是订阅博客的安全分类或 RSS，补丁类公告通常都以这种方式发布。
