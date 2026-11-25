# Grafana 6.7.4 与 7.0.2 发布，修复重要安全问题

> 原文标题：Grafana 6.7.4 and 7.0.2 released with important security fix
> 原文链接：https://grafana.com/blog/grafana-6-7-4-and-7-0-2-released-with-important-security-fix/
> 发布日期：2020-06-04

---

## 核心要点

- 修复的是 CVE-2020-13379：影响 Grafana 3.0.1 到 7.0.1 全部版本，属于无需认证即可利用的 SSRF（服务端请求伪造）。
- 漏洞点在 avatar 功能：任何未认证用户都能让 Grafana 向任意 URL 发起 HTTP 请求，并把响应内容回显给自己。
- 该漏洞可用于探测 Grafana 所在网络，此外传入非法 URL 对象还能通过段错误（SegFault）把 Grafana 打挂，形成拒绝服务。
- 修复版本为 7.0.2 与 6.7.4；Grafana Cloud 已提前完成修补，Grafana Enterprise 客户在 5 月 27 日按禁运约定拿到更新后的二进制。
- 无法升级时的临时缓解办法：在网络层阻断 `/avatar/*` 路径，或直接限制谁能访问 Grafana 实例。
- 厂商主动更正过一次定性：最初描述为 RCE，后改为「无认证要求的 SSRF」，因为这个利用并不能让攻击者执行任意代码。

## 导读

这篇是 Grafana 面向所有自建用户的安全公告，回答的是「我是否受影响、该升到哪个版本、来不及升级怎么办」。结论很直接：3.0.1 到 7.0.1 之间的任何版本都受影响，升到 7.0.2 或 6.7.4 即可，升不了就在 WAF / 负载均衡 / 反向代理上掐掉 `/avatar/*`。除了补丁本身，文章还完整披露了从收到报告到合并补丁的时间线，以及一次公开更正——厂商最初把问题写成 RCE，六小时后主动改口为 SSRF。读完你能判断自己的实例暴露面，也能看懂一个漏洞从上报到修复要走哪些环节。

---

今天我们发布 Grafana 6.7.4 与 7.0.2。这两个补丁版本包含一个重要的安全修复，所针对的问题影响从 3.0.1 到 7.0.1 的所有 Grafana 版本。

> 通知：2020-06-04 06:21 UTC，我们删掉了时间线中把该问题描述为 RCE 漏洞的那部分内容。SSRF 与 RCE 虽然可能非常相似，但这个利用并不能让攻击者执行任何代码，它只能创建请求。

```diff
- 归类为 HIGH 风险漏洞，因为它是一个影响所有 Grafana 实例的远程代码执行（RCE）漏洞[...]

+ 归类为 HIGH 风险漏洞，因为它是一个无需认证要求、影响所有 Grafana 实例的 SSRF[...]
```

> 通知：2020-06-09 10:00 UTC，我们补充说明：同一个利用还可以通过让 Grafana 段错误（SegFault）来对其发起 DOS 攻击。

```diff
+ 此外，传入非法的 URL 对象可用于通过 SegFault 对 Grafana 发起 DOS 攻击。
```

7.x 系列的最新稳定版：

- [下载 Grafana 7.0.2](https://grafana.com/grafana/download/7.0.2?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text)
- [发布说明](https://community.grafana.com/t/release-notes-v7-0-x/29381?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text)

6.x 系列的最新稳定版：

- [下载 Grafana 6.7.4](https://grafana.com/grafana/download/6.7.4?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text)
- [发布说明](https://community.grafana.com/t/release-notes-v6-7-x/27119?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text)

## 访问控制不当漏洞（CVE-2020-13379）

2020 年 5 月 14 日，我们收到一封发往 [security@grafana.com](mailto:security@grafana.com) 的安全报告，指出 Grafana 的 avatar 功能存在漏洞。后续确认其影响 Grafana 3.0.1 到 7.0.1 版本。该漏洞被分配编号 [CVE-2020-13379](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2020-13379)。

Grafana 3.0.1 到 7.0.1 的 avatar 功能存在 SSRF 类访问控制不当问题。该漏洞允许任何未认证用户/客户端让 Grafana 向任意 URL 发送 HTTP 请求，并把结果返回给该用户/客户端。这可被用来获取 Grafana 所在网络的信息。此外，传入非法的 URL 对象还可用于通过段错误（SegFault）对 Grafana 发起 DOS 攻击。

如果出于某种原因你无法升级，可以通过 Web 应用防火墙、负载均衡、反向代理等阻断 `/avatar/*` URL 来关闭 avatar 功能，从而缓解影响。也可以通过限制对 Grafana 的访问来缓解。

下图示意该漏洞的利用路径：

{{< figure src="/images/posts/grafana/430-grafana-6-7-4-and-7-0-2-released-with-important-security-fix/01-ssrf-path.svg" caption="CVE-2020-13379 的利用链路：未认证用户把任意 URL 塞进 avatar 接口，Grafana 用自己的网络身份去请求，再把响应体回显给请求方。" >}}

> 💡 **译注**：SSRF 的危险程度完全取决于 Grafana 进程所处的网络位置。avatar 本是「取一张用户头像」的小功能，它发起请求时用的是 Grafana 自己的身份和网络可达性——于是原本从公网进不去的元数据服务、内网管理接口，都能借这台机器的手访问到，并把响应原样带回来。这也是为什么缓解措施是「阻断 `/avatar/*`」而不是「过滤输入 URL」：黑名单式的 URL 校验在重定向、DNS rebinding 面前几乎必失手，直接掐掉入口才可靠。至于后面的段错误，属于同一入口的健壮性缺陷——传入构造过的 URL 对象会让服务崩溃。

### 受影响版本

Grafana 3.0.1 到 7.0.1 的所有发布版本。

### 已修复版本

7.x 与 6.7.x。

### 解决方案与缓解措施

下载并安装与你所用版本对应的补丁。

[Grafana Cloud](https://grafana.com/cloud?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text) 实例已完成修补；[Grafana Enterprise](https://grafana.com/products/enterprise?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text) 客户已于 5 月 27 日在禁运（embargo）约定下拿到更新后的二进制。

### 时间线与事后复盘

以下是从我们最初得知该问题开始的详细时间线。所有时间均为 UTC。

**2020 年 5 月 14 日**

- 14:10：收到 Justin Gardner [@rhynorater](https://twitter.com/rhynorater) 发往 [security@grafana.com](mailto:security@grafana.com) 的漏洞报告。
- 22:15：上报给 Grafana 开发者，由他们解密了该消息。

**2020 年 5 月 15 日**

- 13:21：报告确认有效；该问题可在 Grafana v3.0.1 至 v7.0.1 上复现。归类为 HIGH 风险漏洞，因为它是一个无需认证要求的 SSRF，影响所有 Grafana 实例，尤其是那些暴露在互联网上的实例——只要能访问 Grafana 实例的人就能利用它。
- 14:30：确定发布计划。

**2020 年 5 月 19 日**

- 15:03：Marcus Efraimsson（[@marefr](https://github.com/marefr)）开始在私有镜像中修复该漏洞。
- 15:33：回复报告者，确认收到并说明后续安排。

**2020 年 5 月 20 日**

- 13:55：为该漏洞申请新的 CVE ID。

**2020 年 5 月 22 日**

- 08:03：确认 [CVE-2020-13379](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2020-13379) 已预留。

**2020 年 5 月 27 日**

- 10:34：在私有镜像中用修复构建出 7.0.2。
- 15:40：在私有镜像中用修复构建出 6.7.4。

**2020 年 5 月 28 日**

- 08:00：在禁运约定下，主动向 Grafana Enterprise 客户与合作伙伴提供详情及已修补版本的链接。
- 08:00：开始向 Grafana Cloud 灰度推送修补版本。

**2020 年 6 月 3 日**

- 12:00：在 [grafana.com](https://grafana.com/?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text) 上发布 7.0.2 与 6.7.4
- 12:00：发布本文
- 12:00：补丁将从私有镜像合并进 Grafana master

## 上报安全问题

如果你认为自己发现了安全漏洞，请前往我们的[上报安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text)了解如何提交安全报告。

## 安全公告

我们在社区站点维护了一个名为 [Security Announcements](https://community.grafana.com/c/security-announcements?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text) 的分类，任何包含安全修复的补丁，其摘要、修复与缓解细节都会发布在那里。如果你有 [grafana.com](https://grafana.com/?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text) 账号并登录社区站点，也可以订阅该分类的邮件更新，或通过[安全公告 RSS 源](https://community.grafana.com/c/security-announcements.rss?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text)获取更新。

## 结论

如果你运行的是 3.0.1 到 7.0.1 之间的 Grafana 实例，请尽快升级到 Grafana [6.7.4](https://grafana.com/grafana/download/6.7.4?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text) 或 [7.0.2](https://grafana.com/grafana/download/7.0.2?pg=grafana-6-7-4-and-7-0-2-released-with-important-security-fix&plcmt=in-text)。

---

## 总结

- **影响面是「3.0.1 到 7.0.1 的全部版本」**，跨度七年多，几乎所有还在跑的自建 Grafana 都在范围内；升级路径只有 7.0.2 或 6.7.4 两条。
- **定性别被最初的措辞带偏**：它是无需认证的 SSRF，不是 RCE。区别在于攻击者只能「让 Grafana 替他发一个请求并读回响应」，不能在其上执行代码——但这已足够做内网探测，配合段错误还能变成 DoS。
- **缓解措施要打在入口而不是输入上**：阻断 `/avatar/*` 或收紧实例访问权限，比试图校验 URL 可靠得多；这也说明下线不用的老功能本身就是一种安全收益。
- **`/avatar/*` 之外要一并检查同类功能**：任何接受用户提供的 URL 并由服务端发起的端点（图片代理、webhook、数据源 URL）都有同样的风险模型，公告只覆盖了它发现的那一处。
- **时间线值得一读**：从 5 月 14 收到报告到 6 月 3 公开，用了 20 天；期间先给 Enterprise 客户和 Cloud 打补丁，再公开发布，这是标准的协同披露节奏。
- 一句话：对自建 Grafana 的用户来说，这是一次「不升级就等于把内网探测接口挂在公网上」的必修补丁。
