# Grafana 8.3.4 与 7.5.13 发布，包含一项重要安全修复

> 原文标题：Grafana 8.3.4 and 7.5.13 released with important security fix
> 原文链接：https://grafana.com/blog/grafana-8-3-4-and-7-5-13-released-with-important-security-fix/
> 发布日期：2022-01-19

---

## 核心要点

- Grafana 8.3.4 与 7.5.13 于 2022 年 1 月 19 日发布，修复影响所有 7.5.x 与 8.x 安装的 CVE-2022-21673。
- 只有同时满足两个条件才会中招：管理员为数据源启用了 OAuth 转发（Forward OAuth Identity Token），且部署中使用 API key 访问。
- 命中时，带着 API token 发往数据源的请求会被替换成「最近一位登录用户」的 OAuth Access Token，等于用别人的身份取数。
- 该问题 CVSS 评级为 low，因此修复随常规补丁版本一并发布，而不是走紧急安全版本。
- 官方建议升级；无法升级时可以限制 API token 的可用范围作为缓解，漏洞由 Mikko Auvinen 于 1 月 7 日通过安全邮箱报告。

## 导读

这是一则简短但需要认真读的安全公告：漏洞本身不复杂，但触发条件很具体——你的 Grafana 得给数据源开了 OAuth token 转发，同时还在用 API key 做自动化。文章给出了漏洞的完整因果链、受影响的版本范围、修复版本与临时缓解手段。对运维和平台团队来说，这是一条可以直接拿去做资产排查的清单：先确认数据源有没有开 OAuth 转发，再确认 API key 的使用面，然后决定升级还是收敛 token。

---

今天我们发布 Grafana 8.3.4 与 7.5.13。除其他修复外，这两个补丁版本还包含一项针对所有 7.5.x 和 8.x 版本 Grafana 安装的重要安全修复。只有当管理员为数据源启用了 OAuth 转发、并且使用了 API key 时，这些版本才会受影响。

v8.3.4 同时包含安全修复与**其他补丁改动**。由于该问题的 CVSS 评级仅为 low，我们决定把修复作为常规补丁版本的一部分发布：

- [下载 Grafana 8.3.4](https://grafana.com/grafana/download/8.3.4?pg=grafana-8-3-4-and-7-5-13-released-with-important-security-fix&plcmt=in-text)

v7.5 系列的最新稳定版本：

- [下载 Grafana 7.5.13](https://grafana.com/grafana/download/7.5.13?pg=grafana-8-3-4-and-7-5-13-released-with-important-security-fix&plcmt=in-text)

## 转发 OAuth 身份令牌（CVE-2022-21673）

### 概述

Grafana 7.2 新增了一项特性：允许选择启用的数据源在请求数据时，转发当前登录用户的 OAuth Access Token。如果某个数据源开启了该特性，而此时有人用 API token 向该数据源发起请求，系统就会用**最近一位登录用户**的 OAuth Access Token，而不是请求中提供的 API token。

这不是预期行为。我们于 1 月 7 日通过安全邮箱收到了 Mikko Auvinen 关于此问题的报告。

下图对比这个请求本应如何被鉴权，以及实际发生了什么：

![预期路径按请求携带的 API token 鉴权；实际路径因为启用了 OAuth 转发、又没有用户会话可依附，回退到了「最近一次登录用户」的身份。](/images/posts/grafana/836-grafana-8-3-4-and-7-5-13-released-with-important-security-fix/01-oauth-forward.svg)

> 💡 **译注**：为什么 CVSS 只是 low，官方却仍单独写一篇公告？因为这类问题的危害不在「能不能被远程打穿」，而在**权限模型的静默降级**。OAuth 转发本来是为了「数据源按登录用户的身份取数」，让每个人只看到自己有权看的数据；一旦请求来自没有用户会话的 API key，代码里「当前用户」这个隐含前提就失效了，于是拿了一个残留的全局状态（最近登录者）去顶替。结果是机器人的请求以某个人类的身份出去了——审计日志里看起来完全合法，这才是最麻烦的地方。所以修复之外，还要回头看 API token 实际被谁、以多大权限在用。

### 解决方案与缓解措施

如果你使用的是 Grafana 7.2 或更高版本、或是 Grafana 8.x，并且使用了 Forward OAuth Identity Token，我们建议升级到上述最新版本。如果无法升级，可以通过限制 API token 的可用性来缓解此问题。

### 致谢

感谢 [Mikko Auvinen](https://github.com/mxalis) 以负责任的方式向我们披露此问题。

## 报告安全问题

如果你认为自己发现了安全漏洞，请前往我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-8-3-4-and-7-5-13-released-with-important-security-fix&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-8-3-4-and-7-5-13-released-with-important-security-fix&plcmt=in-text)，任何包含安全修复的补丁版本，我们都会在该分类下发布摘要、修复与缓解细节。

你也可以订阅[安全类别的 RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-8-3-4-and-7-5-13-released-with-important-security-fix&plcmt=in-text)。

---

## 总结

- **受影响判定只有两个开关**：数据源是否启用 Forward OAuth Identity Token、以及是否在用 API key。两个都不满足，就不在攻击面内；只满足一个也不构成该漏洞。
- **修复版本是 8.3.4 与 7.5.13**：前者是 8.x 的常规补丁（含其他改动），后者是 7.5 系列的最新稳定版，两条线都覆盖到了。
- **缓解手段是收敛 token 而不是关功能**：无法升级时，官方给的办法是限制 API token 的可用性；直接关掉 OAuth 转发会连带废掉「按用户身份取数」的能力，属于用功能换安全。
- **容易踩的坑是把它当成「只有低危就不用管」**：一旦你的数据源同时开了 OAuth 转发又跑着 API key 自动化，这就是一条稳定的越权读取路径，且日志上看不出来。
- **一句话概括**：升级到 8.3.4 / 7.5.13；升不了就先盘点并限制 API token。
