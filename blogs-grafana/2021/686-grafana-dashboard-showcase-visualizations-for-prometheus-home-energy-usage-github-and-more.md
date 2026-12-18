# Grafana dashboard 巡展：Prometheus、家庭用电、GitHub 等场景的可视化

> 原文标题：Grafana dashboard showcase: Visualizations for Prometheus, home energy usage, GitHub, and more!
> 原文链接：https://grafana.com/blog/grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more/
> 发布日期：2021-06-23

---

## 核心要点

- 一次收录 12 块由社区贡献的 dashboard，全部可以通过在 Grafana 里粘贴 dashboard ID 直接导入。
- 覆盖面极杂：从 NGINX service mesh、VMware vSphere、Kubernetes NGINX ingress 这类基础设施，到 Valheim 游戏服务器、Jitsi Meet 视频会议、WeatherFlow 气象站，再到 GitHub 仓库活动和家庭用电。
- 数据源同样多样：InfluxDB + Telegraf、Prometheus、Grafana 的 GitHub 数据源插件、Splunk Infrastructure Monitoring 企业插件、Loki + Promtail 都有出现。
- 家庭用电这块用 HomeAssistant 把 Emporia Vue 2 电能监测器的数据以 Prometheus 格式原生暴露，再用 Grafana 出图，是一条完整的「硬件 → 指标 → 面板」自学路径。
- 想改自己面板的样式，可以报名 6 月 29 日的免费 webinar《Getting started with Grafana dashboard design》。

## 导读

这篇是 GrafanaCONline 收官时的一次 dashboard 巡展，回答的是「别人都在用 Grafana 监控什么，有没有现成能抄的」。12 块面板里既有可以直接搬去生产的运维视图，也有纯兴趣驱动的个人项目，共同的获取方式是复制 dashboard ID 导入。读完你能快速判断哪几块值得装进自己的实例、它们各自依赖什么数据源和 exporter，也能看到一条完整的家庭能耗监测链路作为上手练习。

---

Grafana 社区是整个 Web 开发领域最有活力的社区之一。为庆祝 GrafanaCONline 落幕、Grafana 8 与 Tempo 1.0 发布，以及许许多多其他进展，我们很高兴呈上这次 dashboard 巡展。

（如果你错过了 GrafanaCONline 上任何一场精彩演讲，[视频回放现已上线](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text)！）

下面这 12 块 dashboard，每一块都由社区构建、服务社区。它们都发布在我们的网站上，你只要复制粘贴 dashboard ID，就能轻松导入任意 Grafana 实例。

现在，来看看这些 dashboard 吧！

## 用于 NGINX service mesh 的 Grafana Loki dashboard

有了 [Ward Bekker](https://twitter.com/wardbekker) 打造的这块出色的新 dashboard 和配套集成，[Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text) 用户可以监控全球流量以及几十项其他关键指标。[更多细节、完整操作步骤以及一个可演示的沙箱应用，见这篇博客](https://grafana.com/blog/2021/06/07/monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration/?utm_source=grafana_news&utm_medium=rss&pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/12559?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## VMware vSphere dashboard

来自 Veeam Software 的 Jorge de la Cruz 构建了这块高层视图 dashboard，用 InfluxDB 数据源配合 Telegraf 监控 VMware vSphere 计算虚拟化平台。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/8159?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## Valheim 服务器 dashboard

Brian Forbis 做了这块 dashboard 来监控你的 Valheim 服务器，数据来自 mbround18/valheim-docker 和 cAdvisor。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/14123?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## GitHub 默认 dashboard

这块 dashboard 由 [Éamon Ryan](https://twitter.com/cloudycelt) 创建，用了 GitHub 数据源里的一部分能力，展示指定 GitHub 仓库的有趣信息。该数据源插件里也内置了这块 dashboard 的一个版本。

要让这块 dashboard 正常工作，请确认你已经正确配置了 GitHub 数据源。默认情况下它读取 `grafana/grafana` 仓库，但任何仓库都可以。

关于这个插件的更多内容，见 [Grafana 博客](https://grafana.com/blog/2020/09/21/how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests/?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)。GitHub 数据源插件也可以在[这里](https://grafana.com/grafana/plugins/grafana-github-datasource/?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)下载。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/14000?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## Splunk Infrastructure Monitoring / SignalFX dashboard

同样来自 [Éamon Ryan](https://twitter.com/cloudycelt)，这块 dashboard 用的是 Grafana Enterprise 的 Splunk Infrastructure Monitoring 插件。它是全新改进版，应该能在任何 Splunk Infrastructure Monitoring / SignalFX 账号的示例数据上直接跑起来。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/14089?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## Jitsi Meet Exporter dashboard

来看看 [systemli](https://twitter.com/systemli) 为 Jitsi Meet Exporter 做的这块出色 dashboard。它展示当前会议、参会人数、码率和视频流的信息。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/12098?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## MinIO 总览 dashboard

[MinIO](https://twitter.com/Minio) 的高性能对象存储套件是软件定义的，让客户能为机器学习、分析和应用数据负载构建云原生数据基础设施。用这块 dashboard，你可以轻松监控这一切以及更多。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/13502?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## 家庭用电 dashboard

想打造终极智能家居？那一定要看看 [Austin Freels](mailto:austin.freels@grafana.com) 的家庭用电 dashboard。Austin 用 HomeAssistant 连接一台电能监测器（Emporia Vue 2），指标再由 HomeAssistant 以 Prometheus 格式原生暴露出来，最终得到的就是这块漂亮的面板。[详情见 Austin 的博客](https://grafana.com/blog/2021/04/15/learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus/?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/13950?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

> 💡 **译注**：这条链路的关键在 HomeAssistant 而不是 Grafana——它同时扮演了「设备接入层」和「指标暴露层」。Emporia Vue 2 这类电能监测器只提供厂商自己的云 API 或私有协议，HomeAssistant 把它们统一成实体（entity），再由内置的 Prometheus 集成在 `/api/prometheus` 上吐出指标文本，Grafana 才能像抓普通 exporter 一样抓它。这也解释了为什么很多智能家居玩家最后都绕到 Grafana：一旦数据变成 Prometheus 格式，聚合、长期存储、告警就全是现成的，不必依赖厂商 App 里那几个固定视图。

## Loki - Syslog AIO（all-in-one）dashboard

这个 Loki Syslog 一体化示例的目标，是让你快速搭起一个 Syslog 接收端并把日志可视化。它用 Grafana Loki 和 Promtail 作为转发过来的 syslog-ng 日志的接收器。

别忘了读 [Dave Schmid](https://twitter.com/lux4rd0) 关于这个项目的那篇好文：[《How I fell in love with logs thanks to Grafana Loki》](https://grafana.com/blog/2021/03/23/how-i-fell-in-love-with-logs-thanks-to-grafana-loki/?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/13766?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## WeatherFlow 总览 dashboard

[Dave Schmid](https://twitter.com/lux4rd0) 再次出手，带来他的 WeatherFlow 总览 dashboard。这组 Grafana dashboard 配合 Schmid 的 WeatherFlow Collector，能帮你可视化超本地的数据，包括当前天气、预报、降雨与闪电事件，以及历史指标。

更多细节见 [Dave 的博客](https://labs.lux4rd0.com/weatherflow-collector/)。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/14383?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## PromEx dashboard

[PromEx](https://github.com/akoutmos/prom_ex) 能在极短时间内为你常用的每一个 Elixir 库提供 Prometheus 指标和 Grafana dashboard。（[在这篇博客里了解更多](https://grafana.com/blog/2021/04/28/get-instant-grafana-dashboards-for-prometheus-metrics-with-the-elixir-promex-library/?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)，作者 [Alex Koutmos](https://twitter.com/akoutmos)，[Whoosh.io](http://Whoosh.io) 创始工程师。）用 Ecto 插件可以了解查询耗时、定位数据库里的热点；用 BEAM 插件可以看你在 Erlang 虚拟机上压了多少负载，并调试内存泄漏和性能瓶颈。[更多截图见这里。](https://github.com/akoutmos/prom_ex/tree/master/guides/images)

[获取这块 dashboard](https://github.com/akoutmos/prom_ex)

## Kubernetes NGINX ingress Prometheus 次世代 dashboard

最后但绝对同样重要：这块基于 Grafana 官方 dashboard 的面板，是 Farley 用于「在 Kubernetes 上用 Prometheus 监控 NGINX ingress」的第 20 代版本。

[获取这块 dashboard](https://grafana.com/grafana/dashboards/14314?pg=grafana-dashboard-showcase-visualizations-for-prometheus-home-energy-usage-github-and-more&plcmt=in-text)

## 学习 dashboard 设计

想给自己的 dashboard 来次改头换面？报名参加 6 月 29 日的免费网络研讨会[《Getting started with Grafana dashboard design》](https://grafana.com/go/webinar/guide-to-dashboard-design/?pg=blog&plcmt=in-text)吧！

---

## 总结

- **dashboard ID 是这个生态的分发方式**：不用导出 JSON、不用管 Grafana 版本，粘贴一个数字就完成安装，这也是社区面板能快速流通的原因。
- **面板好不好用，先看数据源配没配对**：GitHub 面板默认读 `grafana/grafana`，Splunk 面板依赖企业插件，Valheim 面板依赖 cAdvisor——装之前先确认上游指标存在，否则只会得到一堆 No data。
- **运维面板和兴趣面板的技术栈是同一套**：vSphere、Kubernetes ingress 和家庭用电三条链路，本质都是「exporter 暴露指标 → Prometheus/InfluxDB 存储 → Grafana 出图」。
- **AIO 示例适合当入门模板**：Loki Syslog AIO 把接收端、抓取和面板打包在一起，比自己从零拼一套 Loki pipeline 快得多。
- 一句话：这份清单最实际的用法不是照抄，而是找到与你环境最接近的那一块，改数据源和标签就开始用。
