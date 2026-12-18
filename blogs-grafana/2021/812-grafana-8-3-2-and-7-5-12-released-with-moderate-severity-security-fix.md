# Grafana 8.3.2 与 7.5.12 发布，修复中危安全问题

> 原文标题：Grafana 8.3.2 and 7.5.12 released with moderate severity security fix
> 原文链接：https://grafana.com/blog/grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix/
> 发布日期：2021-12-11

---

## 核心要点

- 8.3.2 与 7.5.12 只含安全修复，修补两个目录穿越漏洞：CVE-2021-43813（任意 `.md` 文件，影响 5.0.0–8.3.1）与 CVE-2021-43815（任意 `.csv` 文件，影响 8.0.0-beta3–8.3.1）。
- 两者 CVSS 评分均为 4.3（中危，`CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N`），且都要求攻击者已通过认证，只能读取 `.md` 或 `.csv` 扩展名的文件。
- `.csv` 那条还额外要求启用了 TestData DB 数据源——这是用于 UI 测试的组件，默认关闭；Grafana Cloud 因纵深防御从未受影响。
- 无法升级时的缓解手段：前置反向代理并规范化请求 PATH（需能处理 URL 编码路径），或直接封禁 `/api/plugins/.*/markdown/.*`，代价仅是丢失插件内联帮助文本。
- 排查是否被利用：在请求日志里搜索匹配 `..%2f` 的请求；TestData DB 数据源则应全部删除。
- 官方选择在周五立即公开披露，理由是担心 CVE-2021-43798 带来的关注度会让更多研究者找到 43813。

## 导读

这是 CVE-2021-43798 那次高危修复的后续补丁公告，回答的是「8.3.1 之后为什么又发了两个版本、我需不需要动手」。结论是：两个新漏洞都是中危、都需要已认证用户、都只能读到特定扩展名的文件，但仍然建议尽快升级到 8.3.2 或 7.5.12。公告里最有价值的部分不是 CVE 描述，而是它公开的逐分钟处置时间线和一套面向「暂时不能升级」的缓解清单——这两样在读任何一份安全公告时都可以当作模板来用。

---

今天我们发布 Grafana 8.3.2 与 7.5.12。这个补丁版本包含一个中危的目录穿越安全修复，涉及：

- 任意 `.md` 文件：CVE-2021-43813，影响 Grafana 5.0.0 至 8.3.1；
- 任意 `.csv` 文件：CVE-2021-43815，影响 Grafana 8.0.0-beta3 至 8.3.1。

这两个漏洞的影响范围有限，**只允许已认证用户访问扩展名为** **`.md`** **或** **`.csv`** **的文件**。其中 `.csv` 漏洞需要启用并配置一个名为 [TestData DB](https://grafana.com/docs/grafana/latest/datasources/testdata/?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text) 的开发者测试用数据源，而该功能默认不开启。

得益于我们的纵深防御策略，[Grafana Cloud](https://grafana.com/cloud?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text) 在任何时刻都不曾受影响。

这是继我们最近处理 [CVE-2021-43798](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2021-43798) 之后的后续补丁。如果你还没读过那次高危安全修复的说明，建议先看[最初的博客文章](https://grafana.com/blog/2021/12/07/grafana-8-3.1-8.2.7-8.1.8-and-8.0.7-released-with-high-severity-security-fix/?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)，以及我们对[该 0day 的更新说明](https://grafana.com/blog/2021/12/08/an-update-on-0day-cve-2021-43798-grafana-directory-traversal/?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)。

考虑到 CVE-2021-43798 引发的关注，确实存在额外研究者发现 CVE-2021-43813 的风险。出于充分谨慎，加之 CVE-2021-43813 与 CVE-2021-43815 影响面受限、CVSS 评分都只有 4.3（中危，`CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N`），我们决定立即向公众发布，即便当天是周五。

过去几周我们识别出了若干漏洞问题，频率高于往年。信息安全行业通常会在若干个 CVE 之后形成合力，我们也从这种额外审视中受益。这个过程虽然不好受，但最终对 Grafana 和整个社区都是有益的。请知悉这是我们的最高优先级事项。2021 年剩下的时间里我们已经投入了大量资源，包括完整的外部评估；2022 年及以后我们会继续并加大这项投入。

8.3.2 版本仅包含安全修复：

- [下载 Grafana 8.3.2](https://grafana.com/grafana/download/8.3.2?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/next/release-notes/release-notes-8-3-2/?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)

7.5.12 版本仅包含安全修复：

- [下载 Grafana 7.5.12](https://grafana.com/grafana/download/7.5.12?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/next/release-notes/release-notes-7-5-12/?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)

## 目录穿越（[CVE-2021-43813](https://github.com/grafana/grafana/security/advisories/GHSA-c3q8-26ph-9g2q)）

### 摘要

CVSS 评分：4.3 中危，`CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N`，影响 Grafana 5.0.0 至 8.3.1。

2021-12-09，GitHub Security Lab 向我们通报了一个漏洞：已认证用户可以通过目录穿越读取全小写或全大写的 `.md` 文件。在我们自己的后续调查中，又发现了一个相关漏洞：已认证用户可以通过目录穿越读取任意 `.csv` 文件。得益于我们的纵深防御策略，[Grafana Cloud](https://grafana.com/cloud/?pg=blog&plcmt=in-text) 在任何时刻都不曾受影响。

**有漏洞的 URL 路径是：**`.md` 文件对应 `/api/plugins/.*/markdown/.*`

### 受影响版本（中危）

CVE-2021-43813：Grafana 5.0.0 至 8.3.1；CVE-2021-43815：Grafana 8.0.0-beta3 至 8.3.1。

### 解决方案与缓解措施

所有处于 5.0.0 至 8.3.1 之间的安装都应尽快升级。

如果无法升级，可在 Grafana 前面运行一个会规范化请求 PATH 的反向代理，即可缓解该漏洞。该代理还必须能够处理 URL 编码的路径。另一种做法是：针对全小写或全大写的 `.md` 文件，直接封禁 `/api/plugins/.*/markdown/.*`，除插件内联帮助文本之外不会损失任何功能。

要缓解 csv 路径穿越漏洞，应删除所有已配置的 [TestData DB](https://grafana.com/docs/grafana/latest/datasources/testdata/?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text) 数据源（这是一个 UI 测试用数据源，默认关闭）。

### 检测是否被利用

在请求日志中搜索匹配 `..%2f` 的请求。

### 时间线与事后复盘

下面是从最初得知该问题开始的详细时间线，所有时间均为 UTC。

- 2021-12-09 14:32 - GitHub Security Lab 通报 `.md` 漏洞
- 2021-12-09 15:02 - 事件频道开启并公告
- 2021-12-09 15:11 - 申请 CVE / 创建 GitHub Advisory
- 2021-12-09 15:20 - 开始调查可能相关的问题
- 2021-12-09 15:22 - 复现问题，确认影响范围仅限于 \*.md 文件
- 2021-12-09 15:27 - 确认 Hosted Grafana 与上一次 CVE 一样受反向代理保护
- 2021-12-09 16:07 - 怀疑 `/api/ds/query` 也受影响，可能被用来通过路径穿越读取 .csv 文件
- 2021-12-09 16:10 - 在私有镜像仓库中提交修复 markdown 路径穿越的 PR
- 2021-12-09 16:42 - 确认 .csv 文件在某些情况下同样受影响
- 2021-12-09 19:05 - 修复确认
- 2021-12-09 23:00 - 决定 2021-12-10 14:30 UTC 直接向公众发布
- 2021-12-09 23:36 - 向客户发送公告邮件
- 2021-12-10 10:11 - 决定把 `.csv` 漏洞拆分为独立的 CVE
- 2021-12-10 - 公开发布

![从 GitHub Security Lab 通报到 8.3.2 / 7.5.12 公开发布，全程约 24 小时；关键转折是通报后 1.5 小时发现 .csv 旁支、次日决定拆分 CVE。](/images/posts/grafana/812-grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix/01-timeline.svg)

> 💡 **译注**：这里值得注意的不是时间线本身，而是「为什么要在周五发版」。常规发布流程会避开周五，因为出问题没人兜底；但安全修复的发布决策变量不是「运维风险」而是「披露风险」——CVE-2021-43798 已经公开，攻击者和研究者都在盯着同一个代码区域，越早发布补丁，未修补窗口越短。另一个细节是两个漏洞被拆成独立 CVE：`.md` 与 `.csv` 的触发条件不同（后者需要启用 TestData DB），合并成一个编号会让受影响的用户群无法区分自己到底有没有暴露面。

### 致谢

感谢 [GitHub Security Lab 团队](https://securitylab.github.com/)负责任地向我们披露了最初的问题。

## 报告安全问题

如果你认为自己发现了一个安全漏洞，请前往我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)，任何包含安全修复的补丁都会在那里发布摘要、修复与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-8-3-2-and-7-5-12-released-with-moderate-severity-security-fix&plcmt=in-text)。

---

## 总结

- **先升级，再讨论严重性**：CVSS 4.3 只说明单次利用的影响有限，不代表可以放着不管——它要求已认证账号，而多租户 Grafana 里「已认证的低权限用户」往往是最不缺的角色。
- **`.md` 与 `.csv` 是两条不同的暴露路径**：前者无需任何配置即可利用，后者必须启用 TestData DB；如果你的实例从未开过这个测试数据源，实际风险就只剩 `.md` 那条。
- **缓解不等于修复**：反向代理规范化 PATH 的前提是它能正确处理 URL 编码（`..%2f` 就是靠编码绕过），配错了等于没配；封禁 `/api/plugins/.*/markdown/.*` 更简单，代价只是插件帮助文本不显示。
- **善用日志自查**：在访问日志里搜 `..%2f` 是成本最低的入侵排查手段，但要注意正常请求也可能带编码路径，命中后需人工确认是不是针对 `/api/plugins/*/markdown/*` 或 `/api/ds/query`。
- **这是 8.3.1 的补丁而非新特性版本**：两个版本都只含安全修复，升级不需要评估功能变更，属于可以立刻安排的动作。
