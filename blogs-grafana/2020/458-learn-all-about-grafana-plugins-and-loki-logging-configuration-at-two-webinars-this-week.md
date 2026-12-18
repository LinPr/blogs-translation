# 本周两场 webinar：把 Grafana 插件与 Loki 日志配置讲透

> 原文标题：Learn all about Grafana plugins and Loki logging configuration at two webinars this week
> 原文链接：https://grafana.com/blog/learn-all-about-grafana-plugins-and-loki-logging-configuration-at-two-webinars-this-week/
> 发布日期：2020-07-21

---

## 核心要点

- 两场 webinar 都安排在 2020 年 7 月 21–22 日同一时段：PT 9:30 AM / ET 12:30 PM / CET 18:30，可现场参加，也可事后取回放链接。
- 第一场「Logging with Loki: Essential configuration settings」由 Loki 项目维护者主讲，内容接续此前的 Loki 入门场，覆盖 Promtail 与 Docker driver、Loki server 核心配置、以及几种主流存储后端。
- 官方明确建议先看入门场再听这场，因为它不做概念铺垫，直接进入配置环节。
- 第二场「All about Grafana plugins」由 Grafana Labs 解决方案工程师主讲，讲如何用数据源插件把 Elasticsearch、Splunk、Oracle、ServiceNow 等既有平台的数据接进 Grafana。
- 企业版插件的独有能力（做可执行仪表盘）与用转换功能加工既有数据，是第二场的两个重点。

## 导读

这篇是一则活动通知，回答的是「这两场 webinar 各讲什么、我该听哪场」。结论很清楚：想动手搭 Loki 日志链路的人听第一场，且必须先补入门场；想把已有监控系统（Splunk、ServiceNow、Oracle 等）的数据整合进 Grafana 的人听第二场。读完你会知道两场的准确时间、各自的内容边界，以及官方为什么强调第一场需要前置知识——它从 Promtail 的配置项直接讲起，没有概念回顾。

---

本周我们有两场由 Grafana Labs 技术专家主讲的 webinar，希望你能参加。你可以注册现场出席，也可以注册后另择时间收到回放链接。

## [用 Loki 做日志：关键配置项](https://grafana.com/go/logging-with-loki-essential-configuration-settings/?pg=blog&plcmt=body-txt&cta=upcoming-webinars)

2020 年 7 月 21 日 @ 9:30 AM PT / 12:30 PM ET / 18:30 CET

这场 webinar 由 Loki 项目维护者主讲，内容接续他们在 [Loki 入门 webinar](https://grafana.com/go/webinar-intro-to-loki-like-prometheus-but-for-logs/?pg=blog&plcmt=body-txt&cta=upcoming-webinars) 结束时留下的部分。强烈建议提前观看入门场，因为本次会直接深入讲解如何设置与配置：

- Promtail 与 Docker driver，Loki 最流行的两个 agent；
- Loki server，包括最常见、最重要的配置项；
- Loki 针对几种最流行存储后端的存储配置。

[在此注册 Loki 配置 webinar](https://grafana.com/go/logging-with-loki-essential-configuration-settings/?pg=blog&plcmt=body-txt&cta=upcoming-webinars)。

> 💡 **译注**：这里把 Promtail 和 Docker driver 并列成「agent」，是理解 Loki 采集侧的关键：Promtail 是独立进程，按 `scrape_configs` 去发现并 tail 文件；Docker driver 是装在 Docker daemon 上的插件，由容器运行时直接回调，不需要在宿主机上跑一个 tail 进程。前者适合 Kubernetes 与裸机（能用与 Prometheus 一致的 service discovery 打标签），后者适合纯 Docker 环境——选错的直接后果是标签体系与指标对不上，日志和指标就没法关联。

## [Grafana 插件全解：把异构数据源可视化的同一个地方](https://grafana.com/go/grafana-plugins-overview-and-demo-webinar/?pg=blog&plcmt=body-txt&cta=upcoming-webinars)

2020 年 7 月 22 日 @ 9:30 AM PT / 12:30 PM ET / 18:30 CET

向 Grafana Labs 的解决方案工程师学习：我们的数据源插件如何让你在 Grafana 里继续利用对 Elasticsearch、Splunk、Oracle、ServiceNow 等流行数据与监控平台的既有投入。这场 webinar 还会聚焦我们顶级企业版插件的独特能力——它们让你能为团队做出可执行的仪表盘——以及如何利用 Grafana 的功能来转换既有数据，从指标和日志里榨出最大价值。

[在此注册 Grafana 插件 webinar](https://grafana.com/go/grafana-plugins-overview-and-demo-webinar/?pg=blog&plcmt=body-txt&cta=upcoming-webinars)。

---

## 总结

- **两场的时间完全重叠**（同一时段、相邻两天），现场只能选一场，另一场要靠回放，报名时就要决定优先级。
- **第一场有硬性前置**：Loki 入门场是理解后续配置项的前提，跳过它听配置会失去上下文。
- **采集方式的选择会锁定标签体系**：Promtail 与 Docker driver 影响的是标签怎么打，进而影响日志与指标能否关联，不只是「装哪个」的问题。
- **第二场的价值在存量系统整合**：插件解决的是「数据留在原平台、视图统一到 Grafana」，不是数据迁移；企业版插件的差异也要按需评估。
- 一句话：这是两场动手向的配置/集成课，不是产品发布，听完的产出是能跑起来的采集配置和一套数据源接入方案。

