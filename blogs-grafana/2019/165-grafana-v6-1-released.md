# Grafana v6.1 发布

> 原文标题：Grafana v6.1 Released
> 原文链接：https://grafana.com/blog/grafana-v6-1-released/
> 发布日期：2019-04-04

---

## 核心要点

- Grafana 6.1 是 6.0 大版本之后的迭代版，三条主线全部围绕「让人少配东西、让团队少等管理员」：Prometheus 的 ad hoc 过滤、编辑者对自己创建对象的归属权、以及 API 里可以列出和吊销用户 token。
- ad hoc 过滤允许在仪表盘上即时新增 key/value 过滤条件（键和值都带自动补全），条件会自动套用到该仪表盘上所有查询，不必改 PromQL，也不必新增模板变量。
- 该特性依赖 Prometheus 从 API 读取 label 名字的能力，这项支持在 Prometheus v2.6.0 才出现，因此 v2.6.0 是本特性的硬性前提。
- `[users] editors_can_admin = true` 让 editor 角色对自己创建的 dashboard / folder / team 拥有 admin 权限，同时新增一种可授予 editor 或 viewer 的 team 权限，使其能把别人加进该 team。
- 该配置项当时被定位为「试用」：社区反馈正面才会转为永久默认，反馈入口是 GitHub issue 15590。
- 另有一项容易被忽略的修正：Prometheus range query 的对齐整体下移了一个 interval，之前为了绕开对齐问题而手动加的 `offset` 可以删掉了。

## 导读

这是一篇典型的版本发布公告，但它透露的信息比「又有新版了」更多：6.0 立的是结构（React 插件、新的权限与文件夹模型），6.1 补的是这套结构落地后暴露出来的摩擦点。三件事对应三种摩擦——查数据要改查询、想加过滤就要新建模板变量；editor 建了仪表盘却管不了；用户无法自助登出设备。读完你能判断这个版本要不要升级（如果你用 Prometheus 且版本低于 2.6，ad hoc 过滤对你无效），也能知道那个 `editors_can_admin` 开关当年是「可能被收回」的实验性选项。

---

## v6.1 稳定版发布了！

距离 GrafanaCon 上 Grafana 6.0 大版本发布的热闹场面已经过去几周，这意味着又一个 Grafana 版本该来了。Grafana 6.1 在权限系统上做了迭代，让团队能更自治。它还带来一项 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-v6-1-released&plcmt=in-text) 相关的特性，让仪表盘可以支持更具探索性的工作流。

## Grafana v6.1 的新内容

- [Prometheus 的 ad hoc 过滤](#prometheus-的-ad-hoc-过滤) — 面向临时数据探索与排障的新查询工作流。
- [权限：编辑器可以拥有自己创建的仪表盘、文件夹和团队](#编辑器可以拥有自己创建的仪表盘文件夹和团队) — 一个新的选项，让团队更自治。
- [在 API 中列出与吊销用户认证 token](#在-api-中列出与吊销用户认证-token) — 构建 Grafana 新安全特性的第一步。

立即下载 Grafana 6.1

### Prometheus 的 ad hoc 过滤

ad hoc 过滤特性让你可以即时创建新的 key/value 过滤条件，键和值两侧都带自动补全。过滤条件随后会自动应用到该仪表盘上的所有查询。这样一来，你在仪表盘里探索数据时既不用改查询，也不用新增模板变量。

其他使用基于标签的查询语言的时间序列数据库早就有了这个能力。Prometheus 不久前才在 API 里加入了读取 label 名字的支持，多亏 [Mitsuhiro Tanda](https://github.com/mtanda) 在 Grafana 里把它实现出来，Prometheus 数据源终于支持 ad hoc 过滤了。

读取 label 名字的支持是在 Prometheus v2.6.0 发布的，所以这是该特性在 Grafana 里生效的前提条件。

### 编辑器可以拥有自己创建的仪表盘、文件夹和团队

当仪表盘文件夹和权限系统在 Grafana 5.0 发布时，拥有 editor 角色的用户不被允许管理仪表盘、文件夹或团队。在 6.1 版本中，我们加了一个配置选项，可以改变默认权限，使得编辑器对自己创建的任何仪表盘、文件夹或团队都是管理员。

该特性还新增了一种团队权限，可以授予任何拥有 editor 或 viewer 角色的用户，使其能把其他用户加入该团队。

我们认为这更符合 Grafana 的理念，因为它能让团队更自治。如果社区反馈正面，这个选项将被永久保留，所以请到 [GitHub 上的 issue](https://github.com/grafana/grafana/issues/15590) 告诉我们你的想法。

要开启该特性，请在你的 Grafana ini 文件的 `users` 段里加上下面这个[配置项](https://grafana.com/docs/installation/configuration/?pg=grafana-v6-1-released&plcmt=in-text#editors-can-admin)，然后重启 Grafana 服务器：

```
[users]
editors_can_admin = true
```

> 💡 **译注**：为什么这个开关必须做成「配置项」而不是直接改默认行为？因为 Grafana 的组织模型里，dashboard / folder / team 的权限是树状继承的，把 editor 升格为其创建对象的 admin，等于让权限的源头从「管理员分配」变成「谁创建谁拥有」，这会冲击已有部署里「统一由管理员分配权限」的治理方式。做成可选开关，既能收集反馈，也给了存量用户一个平滑迁移的窗口——这正是公告里反复强调「看社区反馈再决定是否永久化」的原因。

### 在 API 中列出与吊销用户认证 token

作为「让你列出某用户已登录的设备/会话、并从 Grafana UI 上登出这些设备」这一特性的第一步，我们为 [API 增加了列出与吊销用户认证 token 的支持](https://grafana.com/docs/http_api/admin/?pg=grafana-v6-1-released&plcmt=in-text#auth-tokens-for-user)。

### 小特性与修复

本次发布包含大量小的特性和修复：

- 新增快捷键 `d l`，用于切换仪表盘上所有图表的图例。
- Elasticsearch 的一个小 bug 修复——alias 字段里的模板变量现在正常工作了。
- 为数据源插件新增了一些能力，插件作者会感兴趣：
  - 新增了一个 oauth 透传选项。
  - 现在可以把用户详情加到发往 dataproxy 的请求里。
- Heatmap 和 Explore 的若干修复。
- Prometheus range query 的对齐整体下移了一个 interval。如果你之前为了绕过对齐问题在查询里加了 `offset`，现在可以安全地把它删掉了。

## 变更日志

完整的新特性、改动与 bug 修复列表，请看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 下载

前往[下载页](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v61&pg=grafana-v6-1-released&plcmt=in-text)获取下载链接与说明。

## 致谢

非常感谢所有通过提交 PR、bug 报告和反馈来贡献 Grafana 的用户！

## 总结

- 6.1 是「结构已立、修摩擦」的迭代版：三项主要改动都指向减少配置成本，而不是新增可视化能力。
- ad hoc 过滤的真实门槛不在 Grafana，而在 Prometheus 版本：低于 v2.6.0 拿不到 label 名字列表，自动补全与过滤都无法工作。升级前先确认数据源版本。
- ad hoc 过滤是「会话级、全仪表盘生效」的临时条件，和模板变量（持久、可分享、进 URL）解决的是不同问题；临时排查用前者，长期复用仍应固化成模板变量。
- `editors_can_admin` 当年是实验性开关，升级后不要假设它会一直存在；依赖它的权限模型应在文档里标注清楚。
- Prometheus range query 对齐下移一个 interval 这一条看起来琐碎，但对已经用 `offset` 打补丁的仪表盘是必须清理的技术债——不清理会导致时间窗口整体偏移。
