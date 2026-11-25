# Grafana 6.7.6、7.3.10 与 7.4.5 发布，为 Grafana Enterprise 带来重要安全修复

> 原文标题：Grafana 6.7.6, 7.3.10, and 7.4.5 released with important security fixes for Grafana Enterprise
> 原文链接：https://grafana.com/blog/grafana-6-7-6-7-3-10-and-7-4-5-released-with-important-security-fixes-for-grafana-enterprise/
> 发布日期：2021-03-19

---

## 核心要点

- 这是 2021-03-19 发布的安全公告，一次性给出 **6.7.6、7.3.10、7.4.5** 三个补丁版本，覆盖三条并行维护的发布线。
- 修复对象是 **Grafana Enterprise**，即商业订阅版；标题把范围限定在 Enterprise，意味着 OSS 版是否受影响需以对应 CVE 公告为准。
- 三个版本号分别对应 6.7.x、7.3.x、7.4.x 三个分支，说明 Grafana 当时对旧版本仍做安全回补，而非只修最新版。
- **本文未能完成翻译**：原文页面已从 grafana.com 下线，现在会重定向到 Security Advisories 索引页，无法取得正文。

## 导读

这篇本应是 Grafana 在 2021 年 3 月发布的安全修复公告，回答「我该升到哪个版本、这个洞影响谁」。但从 2026 年的时点看，原文 URL 已被 Grafana 官方重定向到统一的 Security Advisories 索引页，正文内容不再可获取；Internet Archive 只留下了重定向状态（308），没有任何一份正文快照。因此这里只保留可核实的元信息与结论框架，不代为编造漏洞细节——具体受影响的 CVE 编号、影响面与修复方式，请直接查阅 Grafana 官方安全公告库中 2021 年前后的记录。

---

> ⚠️ **原文抓取失败**：https://grafana.com/blog/grafana-6-7-6-7-3-10-and-7-4-5-released-with-important-security-fixes-for-grafana-enterprise/
>
> 抓取过程与结论：
>
> 1. **直接访问**：`curl -L` 返回 200，但 `url_effective` 已变为 `https://grafana.com/security/security-advisories/`，页面内容是 2026 年的 CVE 索引表格，不是 2021 年的文章。
> 2. **日期路径变体**：`/blog/2021/03/19/<slug>/` 同样重定向到 Security Advisories 索引页。
> 3. **多语言路径**：`/ja/`、`/de/`、`/es/`、`/fr/` 均重定向到英文索引页；`/zh-cn/`、`/ko/` 返回 404。
> 4. **站点地图**：`https://grafana.com/en/sitemap.xml` 中仍列出该 slug，说明条目未被删除，但落地页已被替换。
> 5. **Wayback Machine**：CDX 接口只返回三条记录，状态码均为 **308**（重定向），时间戳为 2026-11-04 至 2026-11-08——即归档器抓到的也只是「跳转到安全公告页」，没有任何一份 2021 年的正文快照。
> 6. **Common Crawl**：索引接口持续返回 504，未能取得 WARC 记录。
>
> 按仓库约定（抓不到就写明并跳过，不编造），本文不提供译文正文。

> 💡 **译注**：为什么「URL 还能 200」却等于什么都没有？因为 HTTP 的重定向语义里，`301`/`308` 表示资源**永久搬走**，客户端拿到的正文来自新地址——对浏览器是透明的，对抓取脚本却是一次内容替换。判断依据不能只看状态码，必须看 `url_effective` 是否仍等于请求地址。厂商把历史安全公告收进统一索引页（本例的 `/security/security-advisories/`）是一种常见做法：按 CVE、CVSS、产品线、年份结构化组织，比翻博客时间线更好用，代价是老链接只剩跳板。所以抓取老旧厂商博客时要额外做两件事：比对最终 URL，并对关键页面查一次归档快照——否则很容易把「索引页」当成「原文」翻译出去。

---

## 总结

- **范围**：2021-03-19 的公告，同时放出 6.7.6、7.3.10、7.4.5 三个版本，修复对象限定 Grafana Enterprise。
- **版本策略**：一次覆盖三个分支，说明当时 Grafana 对 6.7、7.3、7.4 三条线同时做安全回补，而不是只维护最新小版本。
- **原文已不可得**：grafana.com 与 Internet Archive 两侧都只剩重定向，没有任何正文快照；本文因此不提供译文。
- **要查细节该去哪**：Grafana 官方 `/security/security-advisories/` 索引按 CVE 与年份组织，可直接定位 2021 年前后的 Enterprise 相关条目。
- **不要凭标题推断影响面**：标题只写了 Enterprise，OSS 版是否受影响必须以对应 CVE 公告为准，不能从版本号反推。
- 一句话：这一篇的价值现在只剩「提醒你去权威公告库反查」，而不是它本身的正文。
