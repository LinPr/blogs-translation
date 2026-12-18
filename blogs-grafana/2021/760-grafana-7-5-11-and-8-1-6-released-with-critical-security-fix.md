# Grafana 7.5.11 与 8.1.6 发布，修复一处严重安全问题

> 原文标题：Grafana 7.5.11 and 8.1.6 released with critical security fix
> 原文链接：https://grafana.com/blog/grafana-7-5-11-and-8-1-6-released-with-critical-security-fix/
> 发布日期：2021-10-06

---

## 核心要点

- Grafana 7.5.11 与 8.1.6 是一次纯安全补丁发布，修复影响 **2.0.1 至 8.1.5** 全部版本的问题，CVE 编号 CVE-2021-39226，CVSS 评分 **9.8**（Critical）。
- 漏洞本质是 snapshot 鉴权绕过：访问 `/dashboard/snapshot/:key`、`/api/snapshots/:key`、`/api/snapshots-delete/:deleteKey` 这几条**字面路径**时不会校验权限，只会命中数据库里键值最小的那条 snapshot。
- 「能看」加「能删」组合起来，攻击者可以一条条遍历掉全部 snapshot 数据，既完成读取又造成永久性数据丢失。
- Grafana Cloud 自 2021-09-16 起已不受影响，事后审计未发现被利用的痕迹；Grafana Enterprise 客户在 2021-09-28 已拿到 embargo 下的更新二进制。
- 无法升级时，可用反向代理直接封掉上述四条字面路径——它们没有正常功能，封掉不会产生副作用。
- 排查手段有两条：反代/负载均衡访问日志里找这几条路径且返回 200 的请求，或用 `router_logging = true` 检查 `"type":"snapshot"` 与 `"action":"delete"` 的组合。

## 导读

这是一篇标准的安全公告，但它值得细读的地方不在「快升级」，而在于它完整展示了一个漏洞如何从「可读」被升级成「可读可删」、定级如何在 20 小时内从 MEDIUM 跳到 CRITICAL。问题出在 snapshot 特性：路由用了字面量 `:key` 而非参数占位，鉴权中间件因此形同虚设，任何人访问到的都是同一条记录——数据库索引里的第一条。发布方还给出了绕过方案与自查查询，即使你暂时升不了级也能先把口子堵上。读完你不仅能判断自己的实例是否暴露，也能看到一份安全事件响应时间线长什么样。

---

今天我们发布 Grafana 7.5.11 与 8.1.6。这两个补丁版本包含一处重要的安全修复，该问题影响从 2.0.1 起的**所有** Grafana 版本。

所有 [Grafana Cloud](https://grafana.com/cloud?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text) 实例自 2021-09-16 起就已受到保护，且审计未发现有人使用过该攻击路径。[Grafana Enterprise](https://grafana.com/products/enterprise?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text) 客户已于 2021-09-28 在 embargo 下获得更新后的二进制。

8.1.5 只包含一处针对柱状图面板（bar chart panel）的修复。我们认为用户直接从 8.1.4 升到 8.1.6 可以更快完成部署。

## CVE-2021-39226 Snapshot 鉴权绕过

### 概要

CVSS 评分：9.8 Critical CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H

我们在 2021-09-15 收到一封发往 [security@grafana.com](mailto:security@grafana.com) 的安全报告，指出 Grafana 的 snapshot 特性存在漏洞。该问题随后被确认影响 Grafana 2.0.1 至 8.1.5 版本。已为此漏洞分配 [CVE-2021-39226](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2021-39226)。

### 影响

未认证用户与已认证用户都能通过访问以下字面路径，查看**数据库键值最小**（即数据库索引中编号最小）的那条 snapshot：

- `/dashboard/snapshot/:key`，或
- `/api/snapshots/:key`

如果 snapshot 的 `public_mode` 配置项被设为 true（而非默认值或 false），未认证用户还能通过访问以下字面路径，删除数据库键值最小的那条 snapshot：

- `/api/snapshots-delete/:deleteKey`

不论 `public_mode` 如何设置，已认证用户都能通过访问以下字面路径，删除数据库键值最小的那条 snapshot：

- `/api/snapshots/:key`，或
- `/api/snapshots-delete/:deleteKey`

把删除与查看两个能力组合起来，就足以把全部 snapshot 数据完整遍历一遍，同时造成 snapshot 数据被彻底删除。

下图是这条攻击链的走向：

![字面路径 :key 不做权限校验，每次都命中数据库索引里的第一条记录；先查看、再删除、然后下一条，遍历一遍就把 snapshot 全部清空。](/images/posts/grafana/760-grafana-7-5-11-and-8-1-6-released-with-critical-security-fix/01-attack-path.svg)

> 💡 **译注**：这里的关键是「字面路径」四个字。正常的路由应该是 `/api/snapshots/{key}`，把 `key` 当作真实参数去查库；而这几条路由的 pattern 里写的就是字面量 `:key`，于是中间件认为「路径格式合法」直接放行，处理函数拿到的却是一个不含真实取值的占位符，查库时只能落到索引首位。这也是为什么影响面看起来很小（「只能操作一条」）却仍被评为 9.8：攻击者不需要知道任何 ID，而 `:key` 是固定字符串，遍历时只要换删除键就能一条条往下清，等同于一个无需认证的批量删库接口。

### 攻击审计

我们无法保证以下方法能识别出所有攻击，因此如果你通过下述审计流程发现了可疑迹象，应当考虑做一次完整评估。

#### 通过反向代理 / 负载均衡日志

要判断你的 Grafana 安装是否被利用过这个漏洞，可以在反向代理 / 负载均衡的访问日志里搜索路径为 `/dashboard/snapshot/:key`、`/api/snapshots/:key` 或 `/api/snapshots-delete/:deleteKey`，且响应状态码为 200（OK）的记录。举例来说，如果你用的是 Kubernetes ingress-nginx controller 并把日志发往 Loki，可以用这样的 LogQL 查询：`{job="nginx-ingress-controller"} |= "\"status\": 200" |= "\"uri\": \"/api/snapshots/:key\""`。

#### 通过 Grafana Enterprise 的审计功能

如果你在配置里用 `router_logging = true` 启用了「Log web requests」，可以查找 `"requestUri":"/api/snapshots-delete/"`、`"requestUri":"/api/snapshots/:key"`，或 `"type":"snapshot"` 与 `"action":"delete"` 同时出现的记录。

### 已修复版本

8.1.6 版本：

- [下载 Grafana 8.1.6](https://grafana.com/grafana/download/8.1.6?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-8-1-6/?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text)

7.5.11 版本：

- [下载 Grafana 7.5.11](https://grafana.com/grafana/download/7.5.11?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-7-5-11/?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text)

### 解决方案与缓解措施

下载并安装与你所用 Grafana 版本对应的补丁。

[Grafana Cloud](https://grafana.com/cloud?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text) 实例均已修复，[Grafana Enterprise](https://grafana.com/products/enterprise?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text) 客户也已在 embargo 下拿到更新后的二进制。

### 临时绕过方案

如果出于某些原因你无法升级，可以用反向代理或类似手段封掉对以下字面路径的访问：

- `/api/snapshots/:key`
- `/api/snapshots-delete/:deleteKey`
- `/dashboard/snapshot/:key`
- `/api/snapshots/:key`

这些路径没有正常功能，禁用它们不会带来副作用。

### 时间线与事后复盘

以下是自我们最初得知该问题起的详细时间线。所有时间均为 UTC。

- 2021-09-15 14:49：[Tran Viet Tuan](https://github.com/theblackturtle) 提交初始报告，指出未认证即可查看 snapshot。
- 2021-09-15 15:56：完成初步复现。
- 2021-09-15 17:10：定级为 MEDIUM。
- 2021-09-15 18:58：Grafana Cloud 上部署缓解措施。
- 2021-09-15 19:15：发现 `/api/snapshots/:key` 同样存在漏洞。
- 2021-09-15 19:30：在 Grafana Cloud 上阻断 `/api/snapshots/:key`。
- 2021-09-16 09:31：发现 `/api/snapshots-delete/:deleteKey` 同样存在漏洞，并在 Grafana Cloud 上阻断。从此刻起，Cloud 不再受影响。
- 2021-09-16 09:35：定级为 HIGH。
- 2021-09-16 11:19：意识到删除与查看的组合可被用于枚举，并造成永久性拒绝服务。
- 2021-09-16 11:19：定级为 CRITICAL。
- 2021-09-17 10:53：判定无需周末加班。虽然问题是 CRITICAL，但影响范围非常有限。
- 2021-09-17 14:26：Grafana Cloud 审计结束，无被利用迹象。
- 2021-09-23：Grafana Cloud 实例完成更新。
- 2021-09-28 12:00：Grafana Enterprise 镜像在 embargo 下交付客户。
- 2021-10-05 17:00：公开发布。

## 报告安全问题

如果你认为自己发现了安全漏洞，请前往我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在社区站点维护了一个名为 [Security Announcements](https://community.grafana.com/c/support/security-announcements?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text) 的分类，任何包含安全修复的补丁都会在这里发布摘要、修复方案与缓解细节。如果你有 [grafana.com](https://grafana.com/?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text) 账号并登录社区站点，也可以订阅该分类的邮件更新，或通过 [Security Announcements RSS feed](https://community.grafana.com/c/support/security-announcements.rss?pg=grafana-7-5-11-and-8-1-6-released-with-critical-security-fix&plcmt=in-text) 获取更新。

## 致谢

感谢 [Tran Viet Tuan](https://github.com/theblackturtle) 负责任地向我们披露了最初发现的这个漏洞。

## 总结

- **影响范围要按版本算出实际暴露面。** 2.0.1 至 8.1.5 全中，跨度近十年；只要你的实例允许未登录访问，且 snapshot 特性未被禁用，就属于受影响人群。
- **`public_mode` 只改变未认证用户的破坏力，不改变已认证用户的破坏力。** 把它设为 false 并不能让漏洞消失，只是把匿名删除这一半堵上；真正的修复只有升级。
- **四条字面路径可以直接封掉，且无副作用。** 这是升级窗口来不及时的应急手段，成本极低——在反代层加几条 403 规则即可，但别忘了它只是止血，不是治疗。
- **自查要查日志而不是查数据。** 攻击的痕迹在「路径匹配 + 状态码 200」上，而不在 snapshot 内容里；因为删除会真的删掉，数据没了不代表没发生过。
- **注意 `:key` 与 `{key}` 的区别。** 路由里写成字面量还是参数，决定鉴权中间件后面拿到的是真实标识还是一个占位符——这类细节在代码 review 里极易被当成风格问题放过。
- 一句话：这类漏洞的真正教训不是「打完补丁就完事」，而是「鉴权失败时要 fail closed」——路径里的参数解析不出来时，应该报错而不是放行。

