# Grafana 5.3.3 与 4.6.5 发布，含重要安全修复

> 原文标题：Grafana 5.3.3 and 4.6.5 released with important security fix
> 原文链接：https://grafana.com/blog/grafana-5-3-3-and-4-6-5-released-with-important-security-fix/
> 发布日期：2018-11-14

---

## 核心要点

- CVE-2018-19039：拥有 Editor 或 Admin 权限的任意用户，都能让 Grafana 读出进程有权限读取的**任意文件**，影响 4.1.0 至 5.3.2 的全部版本。
- 同一天还发了 **5.3.4**，包含原本压在 5.3.3 之后的一批修复与改进——也就是说 5.3.3 只装安全补丁，5.3.4 才是完整更新。
- 不能立即升级时的官方缓解手段是：把所有用户降为 Viewer，并删除所有包含 text 面板的 dashboard。
- Grafana Cloud 全部实例已升到 5.3.3；Grafana Enterprise 客户在公开披露前就拿到了修复后的二进制。
- 时间线共 8 天：11 月 5 日收到报送、6 日确认并拿到 CVE 编号、当天开始向 Cloud 推送、13 日 13:00 CET 公开发布；发布时机刻意避开周末并落在欧美工作时段。

## 导读

这是一份安全公告，讲的是 2018 年 11 月 Grafana 修的第二个文件读取漏洞——不到三个月前，他们刚发布过 5.2.3 处理「记住我」cookie 伪造的问题，并且在那次的复盘里承认私有发布配了公开 tag。这一期的性质和上次不同：漏洞不需要伪造任何凭证，只要在 Grafana 里有 Editor 权限，就能借 text 面板把 Grafana 进程能读的文件读出来。文章给出了完整的受影响版本范围、临时缓解手段和逐小时的时间线，是观察一家开源公司如何处理「权限模型与文件系统边界重合」这类问题的样本。读完你能判断自己的实例是否暴露、不能马上升级时该做什么，也能看清 5.3.3 和 5.3.4 两个版本为什么要在同一天发。

---

今天我们发布 Grafana 5.3.3 与 4.6.5。这两个补丁版本包含一项重要的安全修复，适用于 4.1.0 到 5.3.2 之间的所有 Grafana 安装。

我们同时在今天发布了 5.3.4，其中包含一些我们压了一阵子、打算等 5.3.3 之后才发的修复与改进。

5.3.3 只包含安全修复：

- [下载 Grafana 5.3.3](https://grafana.com/grafana/download/5.3.3?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text)
- [Release notes](https://community.grafana.com/t/release-notes-v5-3-x/10244?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text)

4.x 的最新稳定版：

- [下载 Grafana 4.6.5](https://grafana.com/grafana/download/4.6.5?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text)
- [Release notes](https://community.grafana.com/t/release-notes-v4-6-x/3179?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text)

5.x 的最新稳定版：

- [下载 Grafana 5.3.4](https://grafana.com/grafana/download/5.3.4?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text)
- [Release notes](https://community.grafana.com/t/release-notes-v5-3-x/10244?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text)

### 文件窃取漏洞（CVE-2018-19039）

11 月 5 日，有人联系我们，说存在一个潜在的安全问题：它可以让 Grafana 中任何拥有 Editor 或 Admin 权限的用户，读取 Grafana 进程能从文件系统里读到的任意文件。请注意，要利用这个漏洞，你需要以合法用户身份登录系统，并具备 Editor 或 Admin 权限。

下图示意这条越权读取路径的走向：

![问题不在于 Grafana 能读文件，而在于 Editor 权限的用户能通过 text 面板把「Grafana 进程能读什么」变成「我能读到什么」——应用权限与主机文件系统权限在这里重合了。](/images/posts/grafana/130-grafana-5-3-3-and-4-6-5-released-with-important-security-fix/01-flow.svg)

#### 受影响版本

Grafana 4.1.0 到 5.3.2 的版本都受此漏洞影响。

#### 解决方案与缓解措施

所有处于 4.1.0 到 5.3.2 之间、且存在「不应访问 Grafana 所在文件系统」的用户的安装，都必须尽快升级。如果你无法升级，应把所有用户设为 viewer，并删除所有包含 text 面板的 dashboard。

所有 [Grafana Cloud](https://grafana.com/cloud?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text) 实例都已更新到 5.3.3。Grafana Enterprise 客户已在此次披露之前拿到了修复后的二进制。

**CVE 编号**：CVE-2018-19039

### 时间线与事后复盘

下面是从我们最初得知该问题开始的详细时间线。

2018 年 11 月 5 日 16:30 CET 收到 Sebastian Solnica 提供的漏洞细节。11 月 6 日 13:00 CET 确认问题。开始在私有镜像里为最新稳定版开发修复，并把修复回填到私有镜像中的 4.6.5。11 月 6 日 16:00 CET 拿到 CVE-2018-19039，开始基于私有镜像准备 5.3.3 与 4.6.5 的发布。11 月 6 日 17:33 CET 开始向 Grafana Cloud 客户推送 5.3.3。决定在 11 月 13 日（周二）13:00 CET 公开发布。选这个日期是为了给人留出准备时间、且不撞上周末；选这个时间点是为了落在欧盟与美国的主要工作时段内，同时给亚洲留出还算合理的反应窗口。11 月 7 日 22:05 CET 主动向 Grafana Enterprise 客户提供细节与下载链接，并完成 5.3.3 向 Grafana Cloud 的推送。11 月 13 日 13:00 CET 发布版本并刊登本文。

> 💡 **译注**：这类漏洞的根因通常不在「文件读取」这个动作本身，而在于**两种权限体系被接在了一起**：Grafana 里的 Editor 是一个应用层角色，而 Grafana 进程在主机上是一个普通系统用户，两者本不该有交集。text 面板需要把文件内容渲染进 dashboard，于是「应用层角色」间接获得了「系统用户的文件读权限」。判断自己的实例风险有多大，只看两件事：一是有没有不该看主机文件的用户在 Grafana 里拥有 Editor 权限（比如把编辑权下放给业务方），二是 text 面板是不是真的需要从磁盘读文件。官方给的缓解手段正是针对这两点——降权到 viewer，以及删掉 text 面板——而不是指望从入口拦住攻击者，因为攻击者本来就是合法登录的。

### 报送安全问题

如果你认为自己发现了一个安全漏洞，请前往我们的[报送安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text)，了解如何发送安全报告。

### 安全公告

我们在社区站点上维护了一个名为 [Security Announcements](https://community.grafana.com/c/security-announcements?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text) 的分类，之后任何包含安全修复的补丁都会在此发布摘要、修复方案与缓解细节。如果你有 [grafana.com](https://grafana.com/?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text) 账号，可以在社区站点登录并订阅该分类的邮件更新，也可以通过 [RSS feed](https://community.grafana.com/c/security-announcements.rss?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text) 跟踪更新。

### 结论

如果你运行的 Grafana 版本在 4.1.0 到 5.3.2 之间，且存在不应访问 Grafana 所在文件系统的用户，请尽快升级到 Grafana [5.3.3](https://grafana.com/grafana/download/5.3.3?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text) 或 [4.6.5](https://grafana.com/grafana/download/4.6.5?pg=grafana-5-3-3-and-4-6-5-released-with-important-security-fix&plcmt=in-text)。

我们要感谢 NCC Group 的 Daniele Costa 报送此问题。

## 总结

- 判断是否受影响只需两个条件：版本在 4.1.0–5.3.2 之间，且存在不该读主机文件的 Editor/Admin 用户（业务方自助编辑、多租户共用实例都属于这种情况）。
- 漏洞的利用门槛是「合法登录 + Editor 权限」，所以它不构成未认证的远程入侵；但一旦你的实例把编辑权下放过，它就从「权限管理问题」升级成「主机文件泄露」。
- 无法升级时的缓解很具体：所有用户降为 viewer，并删除所有含 text 面板的 dashboard。只做前一半不够，因为 text 面板仍在。
- 5.3.3 与 5.3.4 同日发布的安排是对的：安全修复不该被功能改动拖住发布节奏，两件事分开后，只想拿安全补丁的人可以直接用 5.3.3。
- 从时间线看，真正耗时的是协调而不是写补丁：确认一天、拿到 CVE 编号当天完成，剩下的七天都在做私有镜像、客户预告和发布窗口选择——和三个月前 5.2.3 那次相比，这次修复提交始终留在私有镜像里，是明显改进。
