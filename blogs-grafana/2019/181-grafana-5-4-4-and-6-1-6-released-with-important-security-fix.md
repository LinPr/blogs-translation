# Grafana 5.4.4 与 6.1.6 发布，包含重要安全修复

> 原文标题：Grafana 5.4.4 and 6.1.6 released with important security fix
> 原文链接：https://grafana.com/blog/grafana-5-4-4-and-6-1-6-released-with-important-security-fix/
> 发布日期：2019-04-30

---

## 核心要点

- 本次发布 5.4.4、6.1.5、6.1.6 三个补丁版本，修复的是 CVE-2018-19039 的文件读取（file exfiltration）漏洞。
- 根因不是新漏洞，而是合并失误：4 月 22 日发现该 CVE 的补丁没有从私有镜像合并回 Grafana 主代码库，因此 5.3.3 之后的所有版本都仍然带着这个洞。
- 5.4.0–5.4.3 为高危，6.0.0–6.1.4 为中危；后者风险较低是因为中间引入的其他安全改进，只有在管理员关掉了默认安全设置时才可利用。
- 利用前提是攻击者已经以 Editor 或 Admin 身份登录，之后才能读取 Grafana 进程有权限读的任意文件；Grafana Cloud 不受影响。
- 无法升级的临时缓解：把所有用户降为 Viewer，并删掉所有包含 text panel 的 dashboard。

## 导读

这是一份安全公告，回答的是「哪些版本受影响、多严重、怎么处置」。值得单独注意的是它的根因：漏洞本身早在 2018 年就修过，问题出在补丁没有合并回主分支，于是修复在后续版本里悄悄失效了。这种「修复丢失」比漏洞本身更难防，文章末尾的完整时间线是这类事件的处置范本。如果你跑的是 5.4.0–6.1.4 之间的任何版本，读完应当立刻确认自己的处置动作。

---

今天我们发布 Grafana 5.4.4 和 6.1.5。这两个补丁版本包含一项重要安全修复，适用于 5.4.0 到 6.1.6 之间的所有 Grafana 安装。由于其他安全改进，6.0.0 到 6.1.4 之间的 Grafana 安装受此漏洞影响较小；只有在管理员禁用了默认安全设置的情况下，这些版本才会受影响。

我们还发布了 6.1.6，其中包含一些与安全无关的额外修复和改进。

6.1.5 仅包含安全修复：

- [下载 Grafana 6.1.5](https://grafana.com/grafana/download/6.1.5?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)
- [发布说明](https://community.grafana.com/t/release-notes-v6-1-x/15772?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)

5.x 系列最新的稳定版本：

- [下载 Grafana 5.4.4](https://grafana.com/grafana/download/5.4.4?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)
- [发布说明](https://community.grafana.com/t/release-notes-v5-4-x/12215?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)

6.x 系列最新的稳定版本：

- [下载 Grafana 6.1.6](https://grafana.com/grafana/download/6.1.6?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)
- [发布说明](https://community.grafana.com/t/release-notes-v6-1-x/15772?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)

### 文件外泄漏洞（CVE-2018-19039）

4 月 22 日，我们注意到 CVE-2018-19039 的补丁没有从我们的私有镜像（所有高危安全修复和构建都在那里完成）合并到 Grafana 主代码库。这意味着 5.3.3 之后的版本都不包含该补丁，仍然容易受到 CVE-2018-19039 的影响。据我们所知，目前还没有其他人发现这一点。

这个安全问题可能允许 Grafana 中任何拥有 Editor 或 Admin 权限的用户读取 Grafana 进程能从文件系统中读取的任意文件。注意，要利用这个漏洞，你需要作为拥有 Editor 或 Admin 权限的合法用户登录系统。

> 💡 **译注**：Text panel 之所以是关键，是因为它支持在面板里渲染 HTML，攻击者可以借助它把读取到的文件内容「搬」到自己能看到的地方。漏洞的危险之处不在于越权登录——攻击者本来就得是 Editor/Admin——而在于把「只能看监控」的权限升级成了「能读服务器文件系统」。这也是为什么缓解措施是「降级为 Viewer + 删掉 text panel」这两步一起做：少了任一步，攻击面都还在。

#### 受影响的版本（高危）

Grafana 5.4.0 到 5.4.3

#### 受影响的版本（中危）

Grafana 6.0.0 到 6.1.4

#### 解决方案与缓解措施

所有处于 5.4.0 到 6.1.4 之间、且存在不应访问 Grafana 所在文件系统的用户的安装，都必须尽快升级。如果你无法升级，应把所有用户设为 Viewer，并删除所有包含 text panel 的 dashboard。

[Grafana Cloud](https://grafana.com/cloud?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text) 实例不受此漏洞影响。Grafana Enterprise 客户已在此次披露之前获得了更新后的二进制文件。

### 时间线与事后复盘

以下是从我们最初得知该问题开始的详细时间线。

**2019 年 4 月 22 日**

- 15:42 CET：我们发现此前的修复没有合并到 master 主分支。
- 15:50 CET：我们确认 5.4.0 到 6.1.4 受影响。
- 15:55 CET：我们确认 Hosted Grafana 不受此漏洞影响。

**2019 年 4 月 23 日**

- 09:30 CET：我们指派 Leonard Gram（[@xlson](http://github.com/xlson)）负责补丁发布，Carl Bergquist（[@bergquist](http://github.com/bergquist)）在需要时协助。
- 10:40 CET：发布计划确定。
- 11:40 CET：我们修复了该问题，并从私有镜像构建了新版本。
- 17:40 CET：我们主动向 Grafana Enterprise 客户和合作伙伴提供了详情及已修复版本的链接。

**2019 年 4 月 29 日**

- 13:00 CET：我们发布了 5.4.4 和 6.1。
- 13:00 CET：我们发布了这篇博客文章。

### 报告安全问题

如果你认为自己发现了安全漏洞，请前往我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)，了解如何提交安全报告。

### 安全公告

我们在社区站点维护了一个名为[安全公告](https://community.grafana.com/c/security-announcements?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)的分类，任何包含安全修复的补丁都会在这里发布摘要、修复和缓解细节。如果你有 [grafana.com](https://grafana.com/?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text) 账号并登录社区站点，也可以订阅该分类的邮件更新，或通过 [RSS feed](https://community.grafana.com/c/security-announcements.rss?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text) 跟踪更新。

### 结论

如果你运行的 Grafana 实例版本在 5.4.0 到 6.1.4 之间，且存在不应访问 Grafana 所在文件系统的用户，请尽快升级到 Grafana [5.4.4](https://grafana.com/grafana/download/5.4.4?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text) 或 [6.1.5](https://grafana.com/grafana/download/6.1.5?pg=grafana-5-4-4-and-6-1-6-released-with-important-security-fix&plcmt=in-text)。

## 总结

- 「已修复」不等于「修复已经在你的版本里」：CVE-2018-19039 在 2018 年就修了，但补丁没合并回主分支，导致 5.3.3 之后的每个版本都带着洞 —— 私有镜像与主干的合并需要有校验，否则修复会静默丢失。
- 高危区间是 5.4.0–5.4.3，中危区间是 6.0.0–6.1.4；后者的分级依据是中间引入的其他安全改进，且只在管理员关掉默认安全配置时才可利用。
- 前置条件是已有 Editor/Admin 登录态，所以这不是未授权入口；真正的风险是「看监控的人能读服务器上的任意文件」，属于权限放大而非越权访问。
- 不能升级时的两步缓解缺一不可：用户全部降为 Viewer，并删除所有含 text panel 的 dashboard。
- Grafana Cloud 不受影响，Enterprise 客户在披露之前就拿到了构建好的二进制。

---

