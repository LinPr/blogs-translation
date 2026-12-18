# 用 Grafana 和 NGINX Instance Manager 衡量 NGINX 实例的健康状况

> 原文标题：Using Grafana to measure the health of your NGINX instances with NGINX Instance Manager
> 原文链接：https://grafana.com/blog/using-grafana-to-measure-the-health-of-your-nginx-instances-with-nginx-instance-manager/
> 发布日期：2021-06-17

---

## 核心要点

- NGINX Instance Manager（NIM）把 NGINX Open Source 与 NGINX Plus 实例的 CPU、内存、HTTP 状态码等指标采集、校验后写入 Prometheus 兼容存储，并对外暴露一个可查询的 metrics 端点。
- Grafana 侧只需添加一个 Prometheus 数据源，Name 必须填 `nginx-manager`——因为官方 dashboard 里写死了这个数据源名，改名会导致面板全部报错。
- 导入 dashboard 只需要在 Grafana.com 的 import 框里填 ID `14530`，映图、时序图会随数据源一起带出来，不必自己搭面板。
- URL 要填到 `/metrics/` 路径且用 HTTPS（通常是 443 端口），形如 `https://<host>:443/metrics/`，然后点 **Save & Test** 验证连通性。
- NIM 管理多台实例时，dashboard 左上角有 hostname 下拉菜单可切换；作者建议在此基础上自己加阈值告警，例如 CPU 持续超过 80% 时发 Slack。
- 图形界面只是起步方式，数据源和 dashboard 都可以通过 Grafana 的 REST API 自动化部署。

## 导读

这篇是 F5 的 NGINX 业务线产品经理写的实操文，回答的是「已经有一堆 NGINX 实例，怎么用最少的手工活把它们的状态看住」。路径很明确：NIM 负责采集与规整指标，Grafana 只负责查询和展示，中间那层 Prometheus 协议是解耦点。读完你能照着做完整个配置——数据源名字为什么不能随便起、URL 里为什么必须带 `/metrics/`、dashboard ID 是哪个，以及这套东西往后怎么自动化。

---

> *更新说明：这篇博文的内容针对的是较老版本的 NGINX Instance Manager。更新的版本（[NGINX Instance Manager 2.0](https://www.nginx.com/products/nginx-management-suite/instance-manager/) 及之后）在连接 Grafana 上有了不同做法。想在 Grafana Cloud 中监控 NGINX 实例的健康状况，请看[我们的这篇博文](https://grafana.com/blog/2021/06/16/using-grafana-to-measure-the-health-of-your-nginx-instances-with-nginx-instance-manager/?pg=using-grafana-to-measure-the-health-of-your-nginx-instances-with-nginx-instance-manager&plcmt=in-text)。*

> 原文作者：Daniel Edgar（F5 NGINX 业务单元高级技术产品经理，专注应用安全产品交付，有 20 多年应用开发经验）

Grafana 是一个极其强大的应用与基础设施可观测性、健康度平台。它能从一大堆来源中快速提炼出运维洞察，这一点很有说服力。Grafana 还有一个好处：它能原生查询 Prometheus 端点，把基于时间的指标展示在 dashboard 上。

我们做了 [NGINX Instance Manager](https://www.nginx.com/products/nginx-instance-manager/) 这个工具，借助 Grafana 来衡量你的 NGINX 实例健康状况。我们刚发布了新版本，很乐意跟你分享怎么把它用到极致。

## 什么是 NGINX Instance Manager？

NGINX Instance Manager 是一个管理 NGINX 数据面实例的工具。它为 NGINX Open Source 和 NGINX Plus 实例提供 API、配置管理以及指标。它能与你现有的工具和流程配合工作。NGINX Instance Manager 会快速发现你基础设施中所有的 NGINX Open Source 与 NGINX Plus 实例，并把那些运行的软件版本可能受 CVE 影响的实例标出来，方便你升级到已修复的版本。

此外，NGINX Instance Manager 还会从它管理的 NGINX 实例上采集 CPU、内存、HTTP 状态码出现次数等指标。这些指标经过校验后被规整进一个兼容 Prometheus 的数据存储。既然 NGINX Instance Manager 已经替我们把重活干了，我们需要做的只是查询这些指标、把它们显示在 Grafana dashboard 上。幸运的是，NGINX 免费提供了这个 dashboard，你不必自己从零搭。那么怎么配置呢？

下图是这条链路：

![NGINX Instance Manager 采集实例指标、校验后落入 Prometheus 兼容存储，Grafana 通过一个名为 nginx-manager 的 Prometheus 数据源查询它。](/images/posts/grafana/683-using-grafana-to-measure-the-health-of-your-nginx-instances-with-nginx-instance-manager/01-data-path.svg)

## 开始上手

首先，你需要收集几个配置项，这样 Grafana 才知道去哪里采集 Prometheus 数据。你需要 NGINX Instance Manager 服务器的 **hostname**，以及它的 **HTTPS 端口**（通常是 443）。

1. 在 Grafana 里，点侧边菜单的 **Configuration -> Data Sources**，然后点 **Add data source** 按钮。

2. 选择 **Prometheus** 类型。

3. 填写 **Name** 和 **URL** 两个字段。由于后面要导入的 dashboard 期望数据源名称是 `nginx-manager`，所以 **Name** 字段必须填这个值。**URL** 处填写完整地址（包含你具体的 hostname 和端口）。例如在原文的截图里，作者用的是 `https://lightning.f5demolab.com:443/metrics/`。然后点 **Save & Test** 按钮。

4. 如果连接测试成功，你会在底部看到一条确认提示。

5. 在 Grafana 侧边菜单里点 **Create -> Import**。

6. 在 **Import via [Grafana.com](https://grafana.com/?pg=using-grafana-to-measure-the-health-of-your-nginx-instances-with-nginx-instance-manager&plcmt=in-text)** 字段里填入 ID `14530`，然后点 **Load**。

7. 在 **Prometheus** 下拉菜单里选择 `nginx-manager`，然后点 **Import** 按钮。dashboard 会被导入并显示出来。

> 💡 **译注**：第 3 步里「Name 必须叫 `nginx-manager`」是这类「别人写好的 dashboard」最容易踩的坑。Grafana 导出 dashboard JSON 时，面板里的每个查询都会把数据源**按名字**写进 `datasource` 字段（较新的版本可以按 UID 引用，但 2021 年的社区 dashboard 基本都是按名字）。导入时如果本地数据源叫「Prometheus」或者别的名字，Grafana 找不到这个引用，所有面板就一起显示 `Datasource not found`。所以要么按 dashboard 的期望命名，要么在导入后逐个面板改数据源——前者显然更省事。

## 使用 dashboard

dashboard 加载完成后，你会看到一些仪表盘和图表，分别呈现你所管理的 NGINX 实例的相关指标。这时候建议你先随便翻一翻 dashboard 里的内容。

如果 NGINX Instance Manager 管理了不止一个实例，你可以用 dashboard 左上角的 hostname 下拉菜单在实例之间切换。

## 下一步

虽然这里没有涉及，但你可能会想基于 dashboard 里展示的指标阈值来设置告警。例如我可以在 Grafana 里配一条告警：当 CPU 使用率在给定时间段内超过 80% 时，给我的团队发一条 Slack 消息。关于如何设置告警，[看这里的文档](https://grafana.com/docs/grafana/latest/alerting/?pg=using-grafana-to-measure-the-health-of-your-nginx-instances-with-nginx-instance-manager&plcmt=in-text)。

虽然本文的重点是通过 Grafana 的图形界面来配置数据源和 dashboard，但你完全可以用 REST API 把它们的部署自动化到你的 Grafana 服务器上。[关于 Grafana HTTP API 的更多信息看这里](https://grafana.com/docs/grafana/latest/http_api/?pg=using-grafana-to-measure-the-health-of-your-nginx-instances-with-nginx-instance-manager&plcmt=in-text)。

## 结语

得益于 Prometheus 和 Grafana 这类工具，从 NGINX 实例中提炼运维洞察并不难。NGINX Instance Manager 提供的 Grafana dashboard 只是一个起点。我建议你按公司具体的运维需求去定制这个 dashboard。接下来你会拿它做什么？

---

## 总结

- **分工是这篇的核心**：采集与规整交给 NIM，查询与展示交给 Grafana，中间的 Prometheus 协议让两边可以各自演进——这也是它能做成「填个 URL 就出图」的原因。
- **数据源名是隐式契约**：`nginx-manager` 这个名字硬编码在 dashboard JSON 里，改名的代价是所有面板失效。凡是用社区 dashboard，先看它期望的数据源名。
- **注意 URL 的形态**：必须带 `/metrics/` 路径，且走 HTTPS；只填 host 或漏掉路径都是连不上或查不到数据的常见原因。
- **这篇文章已被上游标注过时**：NIM 2.0 及之后连接 Grafana 的方式变了，照着本文操作前先确认自己的 NIM 版本。
- **GUI 只是起点**：真要管多个环境，数据源和 dashboard 都该通过 HTTP API 声明式部署，否则每次重建 Grafana 都要手点一遍。
- 一句话：这套方案的价值不在「能看图」，而在把 NGINX 车队的状态数据变成了 Grafana 里可查询、可告警、可代码化的一等公民。
