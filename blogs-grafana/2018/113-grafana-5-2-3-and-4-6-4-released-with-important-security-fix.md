# Grafana 5.2.3 与 4.6.4 发布，含重要安全修复

> 原文标题：Grafana 5.2.3 and 4.6.4 released with important security fix
> 原文链接：https://grafana.com/blog/grafana-5-2-3-and-4-6-4-released-with-important-security-fix/
> 发布日期：2018-08-30

---

## 核心要点

- CVE-2018-558213：攻击者只要知道用户名，就能伪造出有效的「记住我」（remember me）cookie，进而以该用户身份登录——影响 2.0 至 5.2.2 的全部版本。
- 只影响**没有本地 Grafana 密码**的用户，也就是用 LDAP 或 OAuth 认证的账号；本地账号不受影响。Grafana Cloud 已全部升到 5.2.3。
- 修复时间为 9 天：8 月 20 日收到报送、21 日确认并完成补丁、29 日公开发布，同时为 4.6.x 回填了修复。
- 官方承认发布流程有错：先做了私有发布，但修复提交和 v5.2.3 tag 已经进了公开仓库，等于提前泄露了漏洞位置。
- 后续动作：新建 Security Announcements 分类、建立安全报告入口，并明确以后安全修复的 commit message 按 Apache 的 VULNERABILITY HANDLING 规范处理。

## 导读

这是一份安全公告，讲的是 2018 年 8 月 Grafana 处理的第一起重大安全事件：登录时下发的「记住我」cookie 在 LDAP / OAuth 用户身上可以被伪造，从而绕过认证。文章除了给出受影响版本和升级指引，还罕见地公开了从收到报送、确认、修补丁、拿 CVE 编号到选择发布时机的完整时间线，以及一次流程失误的复盘。读完你能判断自己的实例是否在受影响范围内、不能立即升级时有哪些临时缓解手段，也能看到一家开源公司在「修得快」和「泄得早」之间的取舍。

---

今天我们发布 Grafana 5.2.3 与 Grafana 4.6.4。这两个补丁版本包含一项**非常重要的安全修复**，适用于所有配置了 LDAP 或 OAuth 认证的 Grafana 安装。

5.x 的最新稳定版：

- [下载 Grafana 5.2.3](https://grafana.com/grafana/download/5.2.3?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text)
- [Release notes](https://community.grafana.com/t/release-notes-v5-2-x/7894?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text)

4.x 的最新稳定版：

- [下载 Grafana 4.6.4](https://grafana.com/grafana/download/4.6.4?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text)
- [Release notes](https://community.grafana.com/t/release-notes-v4-6-x/3179?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text)

## LDAP 与 OAuth 登录漏洞（CVE-2018-558213）

2018 年 8 月 20 日 18:00 CEST，我们被联系上，告知 Grafana 在登录时设置的「记住我」cookie 可能存在安全问题。该问题针对的是没有本地 Grafana 密码的用户（LDAP 与 OAuth 用户），它使潜在攻击者只需知道用户名，就能生成一个有效的 cookie。我们立即意识到这个漏洞的严重性很高，并迅速为 5.x 和 4.x 开发了补丁。

### 受影响版本

Grafana 2.0 到 5.2.2 的版本都受此漏洞影响。[Grafana Cloud](https://grafana.com/cloud?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text) 上的所有实例都已更新到 5.2.3。

### 解决方案与缓解措施

所有使用 Grafana LDAP 或 OAuth 认证功能的安装都必须尽快升级。如果无法升级，应切换认证机制，或在 Grafana 前面加一层额外防护，例如反向代理。

**CVE 编号**：CVE-2018-558213

我们要感谢 Sebastian Solnica 报送此问题。

> 💡 **译注**：问题出在「记住我」cookie 的签名可被推导。Grafana 用 `[security] secret_key` 对 cookie 内容做签名，服务端校验时只要签名对得上就认为身份有效；而 cookie 里携带的用户标识是可控的。对本地账号来说，伪造 cookie 还得知道密码哈希参与运算，所以挡住了；但 LDAP / OAuth 用户在 Grafana 里根本没有本地密码，参与签名的输入退化成「用户名 + 密钥」这种可预测的组合，于是知道用户名就能离线算出合法 cookie。这也解释了为什么官方给的缓解手段是「换认证机制」或「前面套反向代理」——在没法立刻升级时，只能从入口把未认证请求拦掉。顺带一提，这类漏洞的通用教训是：不要把「用户是否已认证」的判定完全托付给客户端持有的、可离线验证的凭证。

### 时间线与事后复盘

下面是从我们最初得知该问题开始的详细时间线。这是 Grafana Labs 处理的第一起重大安全问题；我们借这次事件当作学习机会，后续会持续改进我们的应急响应。

- 2018 年 8 月 20 日 18:00 CEST
  - Torkel Ödegaard 通过 Twitter 私信收到索取联系方式的请求
  - 一小时后收到 Sebastian Solnica 提供的漏洞细节
- 2018 年 8 月 21 日 08:00 CEST
  - 确认问题并开始开发修复
  - 修复需要 db 迁移系统的一个小的新特性，因此 commit message 没有提到任何安全影响
  - 把修复回填（backport）到 5.2.x 分支
- 2018 年 8 月 22 日 11:00 CEST
  - 研究漏洞披露（vulnerability disclosure）的处理方式
  - 开始准备 5.2.3 发布
- 2018 年 8 月 22 日 20:33 CEST
  - 就如何处理漏洞修复征询外部法律顾问。学到的最佳实践是：申请 CVE、在私下准备修复，并在严格公开禁令（embargo）下提前知会客户、发行版等，直到发布时刻
  - 申请并拿到 CVE 编号 CVE-2018-558213
  - 开始着手建立更好的未来漏洞处理流程
- 2018 年 8 月 23 日
  - 开始向 Grafana Cloud 客户推送 5.2.3
  - 着手为旧的 4.6.x 发布分支回填修复
  - 决定在 8 月 29 日（周三）13:00 CEST 公开发布。选这个日期是为了给人留出准备时间、且不撞上周末；选这个时间点则落在欧盟与美国的主要工作时段内，同时给亚洲留出还算合理的反应窗口
- 2018 年 8 月 23 日 22:05 CEST
  - 主动联系 Grafana Enterprise 客户，提供细节与下载链接
  - 完成 5.2.3 向 Grafana Cloud 的推送
- 2018 年 8 月 29 日 13:00 CEST
  - 发布版本并刊登本文

## 后续考虑

我们不确定在 commit message 里隐去这次改动的安全性质是否恰当。Apache 的 [VULNERABILITY HANDLING](https://www.apache.org/security/committers.html#vulnerability-handling) 指南写的是：「*不应提及该提交与某个安全漏洞相关*。」

我们确实先做了一次私有发布并提前分发，但当时修复（以及 v5.2.3 的 tag）已经出现在公开仓库里了。这里的顺序显然是错的。如果要在公开之前做私有发布，修复本身也应保持私有。

我们也在建立新的安全事件提交与处理流程，详见下一节。

## 报送安全问题

如果你认为自己发现了一个安全漏洞，请前往我们的[报送安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text)，了解如何发送安全报告。

## 安全公告

我们在社区站点上新建了一个名为 [Security Announcements](https://community.grafana.com/c/security-announcements?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text) 的分类，之后任何包含安全修复的补丁都会在此发布摘要、修复方案与缓解细节。如果你有 [grafana.com](https://grafana.com/?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text) 账号，可以在社区站点登录并订阅该分类的邮件更新，也可以通过 [RSS feed](https://community.grafana.com/c/security-announcements.rss?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text) 跟踪更新。

## 结论

如果你运行的 Grafana 安装使用了 LDAP 或 OAuth，请尽快升级到 Grafana [5.2.3](https://grafana.com/grafana/download/5.2.3?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text) 或 [4.6.4](https://grafana.com/grafana/download/4.6.4?pg=grafana-5-2-3-and-4-6-4-released-with-important-security-fix&plcmt=in-text)。

## 总结

- 判断是否受影响只需看两个条件：版本在 2.0–5.2.2 之间，且启用了 LDAP 或 OAuth 认证。纯本地账号部署不受影响，但仍建议一并升级。
- 临时缓解（换认证机制、前置反向代理）只是权宜之计：漏洞本质在应用内部的 cookie 签发与校验，前面加代理只能降低暴露面，不能消除缺陷。
- 从时间线能看出开源项目修安全漏洞的真实约束：补丁本身一天就能写完，剩下的八天都花在披露流程、CVE 申请、法务咨询和发布窗口协调上。
- 这次复盘里最有价值的一条是「私有发布不能配公开的 tag」——修复提交一旦进了公开仓库，私有分发的意义就只剩心理安慰，而攻击者可以对着 diff 反推出漏洞。
- 如果你在维护自己的服务，可以照抄它的两个做法：把安全公告做成可订阅的独立渠道，以及提前和下游发行版/客户打招呼。

