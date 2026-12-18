# Grafana v6.3 发布

> 原文标题：Grafana v6.3 Released
> 原文链接：https://grafana.com/blog/grafana-v6-3-released/
> 发布日期：2019-08-07

---

## 核心要点

- Explore 是这一版的绝对重点：Loki 支持**实时日志流**（live streaming）与 **Context Queries**（查看某行日志前后的上下文），并新增 Elasticsearch、InfluxDB 的日志查询支持（beta，日志专用的简化查询界面）。
- 链接体系被拆成两类：`Panel links` 只能放在 panel 左上角、不能引用数据；新增的 `Data links` 由可视化本身使用，能引用 `${__series_name}`、`${__value_time}`、`${__url_time_range}`、`${__all_variables}` 等变量，做「点击某个数据点跳到别处」的钻取。v6.3 里只有 Graph panel 支持。
- 时间选择器（Time Picker）重新设计，快速范围（quick ranges）更容易点到。
- Graph 新增 `fill gradient`（填充渐变）显示选项，单序列图表效果最好，浅色主题下也好看。
- Enterprise 侧新增 **LDAP Active Sync** 与 **SAML Authentication**，并把 Team Sync 扩展到 GitHub OAuth 与 Auth Proxy。
- LDAP Active Sync 的价值不在「新功能」，而在**同步时机**：从「只在登录时同步」变成后台持续同步，用户被移出 LDAP 组后不必等会话过期（原文说可能长达数天），会被直接移出 team、甚至登出并禁用。

## 导读

这是 Grafana 6.3 的发布说明，回答「这一版加了什么、哪些会影响我的日常排障流程」。它不是一次架构级升级，重心在 Explore：日志从此可以在 Grafana 里实时追、可以围绕一行日志看上下文，且日志源不再只有 Loki。第二块是链接体系的重构——把「panel 角落的静态链接」和「基于数据点的动态钻取」明确分开，这决定了你写 dashboard 时能用哪些变量。第三块只对 Enterprise 用户有意义：外部认证系统经过较大重构，LDAP 从「登录时同步」升级为后台主动同步。读完你能判断升级后哪些既有用法需要调整，以及 Data links 的变量各自什么时候才有值。

---

## v6.3 稳定版发布！

又到了 Grafana 出新版本的时候。Grafana 6.3 包含 Explore 的改进、全新的 Time Picker、带渐变的新 Graph 显示选项，以及 Enterprise 版新增并改进的认证选项。

## Grafana v6.3 里有什么新东西

- Explore 新特性
  - [Loki 实时日志流](#loki-实时日志流)
  - [Loki 上下文查询](#loki-上下文查询)
  - [支持 Elasticsearch 日志](#支持-elasticsearch-日志)
  - [支持 InfluxDB 日志](#支持-influxdb-日志)
- [Data Links](#data-links)
- [全新的 Time Picker](#全新的-time-picker)
- [Graph 区域渐变](#graph-区域渐变)——一个新的图表显示选项！
- Grafana Enterprise
  - [LDAP Active Sync](#ldap-active-sync)——LDAP 主动同步
  - [SAML 认证](#saml-认证)——SAML Authentication

**立即下载 Grafana 6.3**

## Explore 改进

这个版本给 Explore 加了一大堆增强，既有通用体验上的，也有针对具体数据源的新特性。

### Loki 实时日志流

对于使用 Loki 数据源的日志查询，现在可以把日志实时流式推送到 Explore 界面。

### Loki 上下文查询

在用一堆查询过滤器艰难定位到某一行日志之后，往往还想看看这一行前后的日志。`show context` 特性允许你查看目标行之前和之后的若干行。

### 支持 Elasticsearch 日志

这个版本支持在 Explore 模式下搜索并可视化存放在 Elasticsearch 里的日志，用的是专为日志搜索设计的简化查询界面。

更多入门细节请读[在 Grafana 中使用 Elasticsearch](https://grafana.com/docs/features/datasources/elasticsearch/?pg=grafana-v6-3-released&plcmt=in-text#querying-logs-beta)。

### 支持 InfluxDB 日志

这个版本支持在 Explore 模式下搜索并可视化存放在 InfluxDB 里的日志，同样使用专为日志搜索设计的简化查询界面。

更多入门细节请读[在 Grafana 中使用 InfluxDB](https://grafana.com/docs/features/datasources/influxdb/?pg=grafana-v6-3-released&plcmt=in-text#querying-logs-beta)。

## Data Links

我们简化了定义 panel 钻取链接的 UI，并把它们重命名为 `Panel links`。同时我们新增了一类链接，叫 `Data links`。之所以现在有两种，是为了明确区分它们各自的用途、以及各自能使用哪些变量。

`Panel links` 只显示在 panel 的左上角，并且不能引用 series 名或任何数据字段。

而 `Data links` 由真正的可视化内容使用，可以引用数据字段。

示例：

```
http://my-grafana.com/d/bPCI6VSZz/other-dashboard?var-server=${__series_name}
```

你可以使用这些变量：

| 名称 | 说明 |
| --- | --- |
| `${__series_name}` | 时间序列（或表）的名称 |
| `${__value_time}` | 你点击的那个点的时间（毫秒级 epoch） |
| `${__url_time_range}` | 会插值成完整的时间范围（即 `from=21312323412&to=21312312312`） |
| `${__all_variables}` | 把所有当前变量（及其当前值）加到 URL 上 |

然后你就可以在 Graph 里点击一个点了。

目前只有 Graph panel 支持 `Data links`，但我们希望把它推广到更多可视化类型。

![Data links 的变量不是写死的：它们在你点击某个数据点的瞬间才被求值，把 series 名和时间点填进模板，拼出最终跳转 URL。](/images/posts/grafana/236-grafana-v6-3-released/02-flow.svg)

> 💡 **译注**：为什么这两类链接必须分开？因为它们的求值时机完全不同。`Panel links` 是 dashboard 级别的静态配置，渲染 panel header 时就能确定，那时还没有「你点了哪个点」这个信息，所以它拿不到 series 名和值。`Data links` 是数据点级别的：只有鼠标点在某条序列的某个时间点上，`${__series_name}` 与 `${__value_time}` 才有值可填。这也解释了原文那句「目前只有 Graph panel 支持」——要提供「点」这个概念，可视化必须先有可点击的数据点粒度，表格、Gauge 之类在当时还没有这个交互。

## 全新的 Time Picker

时间选择器重新设计，外观更简洁，快速范围也更容易访问。

## Graph 区域渐变

想让图表更好看一点？那 `fill gradient`（填充渐变）选项可能适合你！它对只有单条序列的图表效果特别好。

在浅色主题下也相当好看。

## Grafana Enterprise

这个版本对外部认证系统做了大量重构与改进，既让下面这些特性成为可能，也为后续的增强打下基础。

### LDAP Active Sync

这是一个新的 Enterprise 特性，支持在后台同步用户信息、org role 和 team 成员关系。在此之前，同步只在登录时发生。

举个例子：假设一个用户被从某个 LDAP 组里移除了。在旧版本 Grafana 中，管理员必须等这个用户登出、或者等会话过期，Grafana 里的权限才会更新——这个过程可能要花好几天。

有了主动同步，如果用户不再属于那个赋予他 Grafana 访问权限的 LDAP 组，他会自动被从 Grafana 里对应的 team 移除，甚至被登出并禁用。

[了解更多](https://grafana.com/docs/auth/enhanced_ldap/?pg=grafana-v6-3-released&plcmt=in-text#active-ldap-synchronization)

![LDAP Active Sync 改的不是「读什么」，而是「什么时候读」：权限回收的延迟从「等用户下次登录」变成「等下一个同步周期」。](/images/posts/grafana/236-grafana-v6-3-released/01-compare.svg)

### SAML 认证

Grafana Enterprise 现在内置支持 SAML。

[见文档](https://grafana.com/docs/auth/saml/?pg=grafana-v6-3-released&plcmt=in-text)

### GitHub OAuth 的 Team Sync

用 GitHub 配置 OAuth 时，现在可以把 GitHub 的 team 与 Grafana 里的 Team 同步起来。

[见文档](https://grafana.com/docs/auth/github/?pg=grafana-v6-3-released&plcmt=in-text#team-sync-enterprise-only)

### Auth Proxy 的 Team Sync

我们增加了对 Auth Proxy header 的增强支持，可以携带 Teams 信息，从而让 Team Sync 也能用于 Auth Proxy。

[见文档](https://grafana.com/docs/auth/auth-proxy/?pg=grafana-v6-3-released&plcmt=in-text#team-sync-enterprise-only)

> 💡 **译注**：`Team Sync` 是把外部身份源里的「组」映射成 Grafana 里的「Team」，从而用组来批量管权限，而不是一个个加人。三种接入方式（LDAP、GitHub OAuth、Auth Proxy）的差别在「组信息从哪来」：LDAP 直接查目录；GitHub OAuth 读 token 里的 org/team 信息；Auth Proxy 则依赖反向代理在请求头里塞进来的组名——所以这一版必须先让 Auth Proxy 的 header 支持 Teams，Team Sync 才谈得上可用。

## Changelog

完整的新特性、变更与 bug 修复列表，请看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 下载

前往[下载页面](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v63&pg=grafana-v6-3-released&plcmt=in-text)获取下载链接与说明。

## 升级

请阅读[升级 Grafana](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-3-released&plcmt=in-text) 的相关说明。

## 致谢

非常感谢所有通过提交 PR、bug 报告和反馈来贡献的 Grafana 用户！

## 总结

- 这一版最实用的是 Explore 的日志能力三连：Loki 实时流、Context Queries、以及 Elasticsearch/InfluxDB 的日志查询 beta。排障时「先看指标再跳到日志」的路径更顺了。
- `Panel links` 与 `Data links` 的分离是一次语义修正，升级后旧链接会被归到 `Panel links`，需要引用数据字段的钻取必须重建为 `Data links`，且只有 Graph panel 可用。
- `Data links` 的变量只在「点击数据点」这个上下文里才有值——把 `${__series_name}` 写在别处不会生效，这是最容易踩的坑。
- LDAP Active Sync 是 Enterprise 专属，收益是权限回收延迟从「天」降到「一个同步周期」；代价是 Grafana 会主动访问 LDAP，目录侧的查询负载与账号权限要一并评估。
- Graph 渐变纯属外观，别指望它改善可读性；单序列图上效果好，多序列叠加时反而更糊。
