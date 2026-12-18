# Grafana 8.3.1、8.2.7、8.1.8 与 8.0.7 发布，修复高危安全问题

> 原文标题：Grafana 8.3.1, 8.2.7, 8.1.8, and 8.0.7 released with high severity security fix
> 原文链接：https://grafana.com/blog/grafana-8-3-1-8-2-7-8-1-8-and-8-0-7-released-with-high-severity-security-fix/
> 发布日期：2021-12-08

---

## 核心要点

- CVE-2021-43798 是 Grafana 的目录遍历漏洞，CVSS 3.1 评分 7.5（High），影响 v8.0.0-beta1 到 v8.3.0。
- 漏洞入口是 `/public/plugins/<plugin-id>`：每个实例都预装了 Prometheus、MySQL、Loki 等插件，因此所有实例都可被利用。
- 修复版本为 8.3.1、8.2.7、8.1.8、8.0.7，四个版本均只包含这一项安全修复。
- Grafana Cloud 从未受影响，这是纵深防御（defense-in-depth）架构带来的结果；Amazon Managed Grafana 与 Azure Managed Grafana 也在公告发布时确认安全。
- 无法升级时，可在 Grafana 前部署会规范化请求 PATH 的反向代理（例如 Envoy 的 `normalize_path`）临时缓解。

## 导读

2021-12-03 收到漏洞报告，12-07 就完成非公开与公开发布，Grafana 把这次补丁发布的全过程摊开在公告里。这篇公告回答三个问题：漏洞是什么、哪些版本中招、不能马上升级时怎么办。读完你能判断自己的实例是否需要立刻打补丁，也能理解为什么一条没做路径校验的静态资源路由会把主机上的任意文件暴露出去。它同时也是同一批次公告中面向 Grafana 软件本身的那一篇，与 Grafana Agent 的 CVE-2021-41090 不是一回事。

---

**说明：**我们在 24 小时内发布了 CVE-2021-41090 与 CVE-2021-43798 的修复，但在三篇博客中的某一篇里把两者写混了。澄清一下：CVE-2021-41090 对应 Grafana **Agent**，CVE-2021-43798 对应 Grafana **软件本身**。只有 CVE-2021-43798 是 0day 漏洞。

今天我们发布 Grafana 8.3.1、8.2.7、8.1.8 和 8.0.7。这个补丁版本包含一个高危安全修复，影响 v8.0.0-beta1 至 v8.3.0 之间的 Grafana 版本。

v8.3.1 发布，仅包含安全修复：

- [下载 Grafana 8.3.1](https://grafana.com/grafana/download/8.3.1/?pg=blog&plcmt=in-text)
- [发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-8-3-1/?pg=grafana-8-3-1-8-2-7-8-1-8-and-8-0-7-released-with-high-severity-security-fix&plcmt=in-text)

v8.2.7 发布，仅包含安全修复：

- [下载 Grafana 8.2.7](https://grafana.com/grafana/download/8.2.7/?pg=blog&plcmt=in-text)
- [发布说明](https://github.com/grafana/grafana/blob/main/docs/sources/release-notes/release-notes-8-2-7.md)

v8.1.8 发布，仅包含安全修复：

- [下载 Grafana 8.1.8](https://grafana.com/grafana/download/8.1.8/?pg=blog&plcmt=in-text)
- [发布说明](https://github.com/grafana/grafana/blob/main/docs/sources/release-notes/release-notes-8-1-8.md)

v8.0.7 发布，仅包含安全修复：

- [下载 Grafana 8.0.7](https://grafana.com/grafana/download/8.0.7/?pg=blog&plcmt=in-text)
- [发布说明](https://github.com/grafana/grafana/blob/main/docs/sources/release-notes/release-notes-8-0-7.md)

## 目录遍历（[CVE-2021-43798](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2021-43798)）

### 概述

2021-12-03，我们收到一份报告，称 Grafana 存在目录遍历漏洞，可被用来访问本地文件。我们已确认 v8.0.0-beta1 至 v8.3.0 受影响。得益于我们的纵深防御方案，[Grafana Cloud](https://grafana.com/cloud/?pg=blog&plcmt=in-text) 在任何时刻都不曾受此漏洞影响。

**存在漏洞的 URL 路径是：** <grafana\_host\_url>*/public/plugins/<"plugin-id">*，其中 *<"plugin-id">* 是任意已安装插件的插件 ID。

每个 Grafana 实例都预装了 Prometheus 插件、MySQL 插件等，因此以下 URL 对所有实例都可利用：

- <grafana\_host\_url>/public/plugins/alertlist/
- <grafana\_host\_url>/public/plugins/annolist/
- <grafana\_host\_url>/public/plugins/barchart/
- <grafana\_host\_url>/public/plugins/bargauge/
- <grafana\_host\_url>/public/plugins/candlestick/
- <grafana\_host\_url>/public/plugins/cloudwatch/
- <grafana\_host\_url>/public/plugins/dashlist/
- <grafana\_host\_url>/public/plugins/elasticsearch/
- <grafana\_host\_url>/public/plugins/gauge/
- <grafana\_host\_url>/public/plugins/geomap/
- <grafana\_host\_url>/public/plugins/gettingstarted/
- <grafana\_host\_url>/public/plugins/grafana-azure-monitor-datasource/
- <grafana\_host\_url>/public/plugins/graph/
- <grafana\_host\_url>/public/plugins/heatmap/
- <grafana\_host\_url>/public/plugins/histogram/
- <grafana\_host\_url>/public/plugins/influxdb/
- <grafana\_host\_url>/public/plugins/jaeger/
- <grafana\_host\_url>/public/plugins/logs/
- <grafana\_host\_url>/public/plugins/loki/
- <grafana\_host\_url>/public/plugins/mssql/
- <grafana\_host\_url>/public/plugins/mysql/
- <grafana\_host\_url>/public/plugins/news/
- <grafana\_host\_url>/public/plugins/nodeGraph/
- <grafana\_host\_url>/public/plugins/opentsdb
- <grafana\_host\_url>/public/plugins/piechart/
- <grafana\_host\_url>/public/plugins/pluginlist/
- <grafana\_host\_url>/public/plugins/postgres/
- <grafana\_host\_url>/public/plugins/prometheus/
- <grafana\_host\_url>/public/plugins/stackdriver/
- <grafana\_host\_url>/public/plugins/stat/
- <grafana\_host\_url>/public/plugins/state-timeline/
- <grafana\_host\_url>/public/plugins/status-history/
- <grafana\_host\_url>/public/plugins/table/
- <grafana\_host\_url>/public/plugins/table-old/
- <grafana\_host\_url>/public/plugins/tempo/
- <grafana\_host\_url>/public/plugins/testdata/
- <grafana\_host\_url>/public/plugins/text/
- <grafana\_host\_url>/public/plugins/timeseries/
- <grafana\_host\_url>/public/plugins/welcome/
- <grafana\_host\_url>/public/plugins/zipkin/

我们已经为该问题申请到 CVE-2021-43798。对 Grafana 8.0.0-beta1 至 8.3.0 而言，该漏洞的 CVSS 评分为 7.5 High（CVSS：[3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N](https://www.first.org/cvss/calculator/3.1#CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)）。

> 💡 **译注**：为什么一条「静态资源」路由会变成读取任意文件的入口？因为插件的前端资源要以插件 ID 拼出磁盘路径再交给文件服务，而拼接结果没有做规范化与前缀校验，`../` 就能从插件目录跳出去。它之所以是无认证可利用（`PR:N`、`UI:N`），是因为 `public/` 前缀在鉴权中间件之前就被放行——静态资源本来不需要登录，漏洞因此落在鉴权之外。这也解释了为什么「在前面加一层会规范化 PATH 的反向代理」能缓解：请求还没到 Grafana，`..` 就已经被折叠掉，拼接出来的路径跑不出插件目录。

### 受影响版本（高危）

Grafana 8.0.0-beta1 至 8.3.0

### 解决方案与缓解措施

所有 v8.0.0-beta1 至 v8.3.0 之间的安装都应尽快升级。

如果无法升级，在 Grafana 前面运行一个会规范化请求 PATH 的反向代理即可缓解该漏洞，例如 Envoy 中的 [normalize\_path](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/filters/network/http_connection_manager/v3/http_connection_manager.proto#envoy-v3-api-field-extensions-filters-network-http-connection-manager-v3-httpconnectionmanager-normalize-path) 设置。

得益于我们纵深防御的方案，[Grafana Cloud](https://grafana.com/cloud/?pg=blog&plcmt=in-text) 实例没有受到该漏洞影响。

一如既往，我们与所有获授权提供 Grafana Pro 的云厂商保持了紧密协同。他们在 embargo 下提前获得了通知，并确认其产品在本公告发布时是安全的。按字母序，这适用于 Amazon Managed Grafana 与 Azure Managed Grafana。

### 时间线与复盘

以下是从最初得知该问题开始的详细时间线，所有时间均为 UTC。

- 2021-12-03：安全研究员发送初始报告
- 2021-12-03：确认 8.0.0-beta1 至 8.3.0 受影响
- 2021-12-03：确认 Grafana Cloud 不受影响
- 2021-12-03：确定安全修复并提交到 Git
- 2021-12-03：确定发布计划：2021-12-07 面向客户非公开发布，2021-12-14 公开发布
- 2021-12-06：收到关于该漏洞的第二份报告
- 2021-12-07：我们获得信息称漏洞已泄露到公众渠道，变成了 0day
- 2021-12-07：决定尽快发布
- 2021-12-07：非公开发布，宽限期从通常的 1 周缩短为 2 小时
- 2021-12-07：公开发布

## 上报安全问题

如果你认为自己发现了一个安全漏洞，请访问我们的[上报安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-8-3-1-8-2-7-8-1-8-and-8-0-7-released-with-high-severity-security-fix&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-8-3-1-8-2-7-8-1-8-and-8-0-7-released-with-high-severity-security-fix&plcmt=in-text)，任何包含安全修复的补丁，我们都会在此发布摘要、修复与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-8-3-1-8-2-7-8-1-8-and-8-0-7-released-with-high-severity-security-fix&plcmt=in-text)。

## 总结

- **立刻升级**：只要你的实例落在 8.0.0-beta1–8.3.0 区间，升级到 8.3.1 / 8.2.7 / 8.1.8 / 8.0.7 是对应分支上最小的动作，没有功能变更风险。
- **暴露面是默认的**：漏洞不依赖你装了什么第三方插件，预装插件就够用；「我们只装了官方插件」不构成豁免理由。
- **缓解不等于修复**：反向代理 `normalize_path` 只是把攻击面挡在 Grafana 之外，一旦代理配置被绕过或改错就重新暴露，只能作为过渡。
- **区分两个 CVE**：CVE-2021-43798 是 Grafana 软件本身的目录遍历，CVE-2021-41090 是 Grafana Agent 的内联密钥泄露，处置方式完全不同，别照错公告操作。
- **托管服务要看证据**：Grafana Cloud、Amazon Managed Grafana、Azure Managed Grafana 当时均确认安全，但自建实例没有任何豁免。
