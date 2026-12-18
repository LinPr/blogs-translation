# Grafana 2021：年度回顾

> 原文标题：Grafana 2021: Year in review
> 原文链接：https://grafana.com/blog/grafana-2021-year-in-review/
> 发布日期：2021-12-29

---

## 核心要点

- 2021 年 Grafana OSS 收到 7,000 个 PR、374 位贡献者；新增 22 个插件、更新 293 个插件，插件总下载量 4,200 万次。
- 一年内从小版本迭代到 Grafana 8.3：7.4（2 月）、7.5（3 月）、8.0（6 月）、8.1（8 月）、8.2（10 月），平均约两个月一个次版本。
- 8.0 是分水岭：统一告警、实时流式、新可视化、细粒度访问控制同时落地。
- 8.1 补 Geomap 与 Annotations 面板，8.2 加动态插件目录与测试告警联系点，8.3 引入 Recorded queries 与 panel suggestions。
- 数据源插件是这一年的主线之一：CloudWatch、Sentry、Redshift、Athena、Salesforce、Honeycomb、Lightstep、RabbitMQ、NGINX 等密集接入，延续「大帐篷」路线。

## 导读

这是 Grafana 核心产品线的 2021 年度索引：用 5 组数字概括全年，然后按「版本与功能 → 数据源插件与集成 → 网络研讨会 → 社区故事」四类把当年的文章串起来。它不深入任何单个功能，价值在于呈现版本节奏与生态扩张的方向——想知道 Grafana 8.x 各版本分别解决了什么问题、当年接入了哪些数据源，看这一篇即可建立地图。

---

数字不会说谎——数据表明，在我们又一次经历难以预测的变化的这一年里，Grafana 取得了空前的成绩：

- 374 位 Grafana 贡献者
- 7,000 个 Grafana OSS 的 PR
- 新发布 22 个插件
- 更新 293 个插件
- 插件下载量 4,200 万次

6 月，我们发布了 [Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)，其中包含[统一告警](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=grafana-2021-year-in-review&plcmt=in-text)、新的可视化、[实时流式](https://grafana.com/blog/2021/06/28/new-in-grafana-8.0-streaming-real-time-events-and-data-to-dashboards/?pg=grafana-2021-year-in-review&plcmt=in-text)等等。此后我们又陆续推出了大量新功能与新的[数据源插件](https://grafana.com/grafana/plugins/?pg=grafana-2021-year-in-review&plcmt=in-text)，进一步印证了 Grafana 对[「大帐篷」理念](https://grafana.com/blog/2021/11/08/the-18-most-popular-data-source-plugins-for-grafana-in-2021/?pg=grafana-2021-year-in-review&plcmt=in-text)的坚持。

下面回顾这一年为 Grafana 新增的功能、插件与集成。我们迫不及待想与 Grafana 社区继续协作，看看新年会带来什么！

## Grafana 的版本与功能

Grafana 8.3 发布：Recorded queries、panel suggestions、新面板、安全性增强等

[Grafana 8.2 新特性：在告警触发前测试联系点](https://grafana.com/blog/2021/10/12/new-in-grafana-8.2-test-contact-points-for-alerts-before-they-fire/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 8.2 发布：动态插件目录、新的细粒度访问控制权限等](https://grafana.com/blog/2021/10/07/grafana-8.2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 8.1 新特性：Time series 可视化的渐变模式与动态面板配置](https://grafana.com/blog/2021/09/10/new-in-grafana-8.1-gradient-mode-for-time-series-visualizations-and-dynamic-panel-configuration/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 8.1 新特性：Geomap 面板](https://grafana.com/blog/2021/08/17/whats-new-in-grafana-8.1-geomap-panel/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用 MQTT 和 Grafana Live 把实时传感器数据流式送入 Grafana](https://grafana.com/blog/2021/08/12/streaming-real-time-sensor-data-to-grafana-using-mqtt-and-grafana-live/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 8.1 发布：新的 Geomap 与 Annotations 面板、插件管理更新等](https://grafana.com/blog/2021/08/05/grafana-8.1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 8.0 新特性：把实时事件与数据流式送入看板](https://grafana.com/blog/2021/06/28/new-in-grafana-8.0-streaming-real-time-events-and-data-to-dashboards/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 的全新统一告警系统：你需要知道的一切](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=grafana-2021-year-in-review&plcmt=in-text)

> 💡 **译注**：8.0 的「统一告警」之所以是分水岭，是因为在此之前 Grafana 与 Prometheus 各有一套告警：Grafana 侧的告警规则存在看板 panel 里，Prometheus 侧的规则存在 Prometheus 自己身上，同一份告警逻辑要维护两处、通知渠道也要配两遍。统一告警把规则抽成独立资源（Alert rules + Contact points + Notification policies 三层），交给 Grafana 的 alertmanager 统一路由。代价是升级时需要迁移旧看板告警，这也是 8.x 早期最常被抱怨的迁移成本来源。

[Grafana 8.0：统一 Grafana 与 Prometheus 告警、实时流式、新可视化等](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 7.5 发布：日志的 Loki 告警与标签浏览器、新一代饼图等！](https://grafana.com/blog/2021/03/25/grafana-7.5-released-loki-alerting-and-label-browser-for-logs-next-generation-pie-chart-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 7.4 新特性：把用量数据导出到 Loki，帮助治理看板泛滥并加快排障](https://grafana.com/blog/2021/03/02/new-in-grafana-7.4-export-usage-data-to-loki-to-help-manage-dashboard-sprawl-and-troubleshoot-faster/?pg=grafana-2021-year-in-review&plcmt=in-text)

[你应该了解的 Grafana 中的 transformations](https://grafana.com/blog/2021/02/24/you-should-know-about-transformations-in-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[新的 time series 面板如何为 Grafana 7.4 带来大幅性能提升与新的可视化能力](https://grafana.com/blog/2021/02/10/how-the-new-time-series-panel-brings-major-performance-improvements-and-new-visualization-features-to-grafana-7.4/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 7.4 发布：支持 30 fps 实时流式的新一代 graph 面板](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Prometheus exemplar 支持、trace 到 logs 的跳转等](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[全新的 Grafana Cloud：唯一可组合的可观测性栈，覆盖指标、](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=grafana-2021-year-in-review&plcmt=in-text)

[日志与 traces，现在提供适配各种场景的免费与付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=grafana-2021-year-in-review&plcmt=in-text)

## Grafana 数据源插件与集成

[用新的 Amazon Redshift 数据源插件在 Grafana 中监控所有 Redshift 集群](https://grafana.com/blog/2021/12/20/monitor-all-your-redshift-clusters-in-grafana-with-the-new-amazon-redshift-data-source-plugin/?pg=grafana-2021-year-in-review&plcmt=in-text)

[为 Grafana 推出 Sentry 数据源插件](https://grafana.com/blog/2021/12/16/introducing-the-sentry-data-source-plugin-for-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用 Grafana 与 Amazon CloudWatch Metrics Insights 快速定位运维问题](https://grafana.com/blog/2021/12/15/identify-operational-issues-quickly-by-using-grafana-and-amazon-cloudwatch-metrics-insights/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用新的 Amazon Athena 插件查询与分析 Amazon S3 数据](https://grafana.com/blog/2021/12/13/query-and-analyze-amazon-s3-data-with-the-new-amazon-athena-plugin-for-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[推出 AWS CloudWatch 集成：Grafana Cloud 首个全托管集成](https://grafana.com/blog/2021/11/17/2021/11/17/grafana-aws-cloudwatch-integration/?pg=grafana-2021-year-in-review&plcmt=in-text)

[2021 年 Grafana 最受欢迎的 18 个数据源插件](https://grafana.com/blog/2021/11/08/the-18-most-popular-data-source-plugins-for-grafana-in-2021/?pg=grafana-2021-year-in-review&plcmt=in-text)

[推出新的集成，让用 Grafana 监控 Vault 更容易](https://grafana.com/blog/2021/11/02/introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用 Grafana 的 Salesforce 插件轻松可视化 SFDC 数据并与其他数据源关联](https://grafana.com/blog/2021/09/28/with-the-salesforce-plugin-for-grafana-easily-visualize-your-sfdc-data-and-correlate-it-with-other-data-sources/?pg=grafana-2021-year-in-review&plcmt=in-text)

[如何用 AWS IoT SiteWise Edge 与 Grafana 在本地采集和监控工业数据](https://grafana.com/blog/2021/09/09/how-to-use-aws-iot-sitewise-edge-and-grafana-to-collect-and-monitor-industrial-data-on-premises/?pg=grafana-2021-year-in-review&plcmt=in-text)

[为 Grafana 推出 Lightstep Metrics 插件](https://grafana.com/blog/2021/09/07/introducing-the-lightstep-metrics-plugin-for-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[为 Grafana 推出 Honeycomb 插件](https://grafana.com/blog/2021/08/30/introducing-the-honeycomb-plugin-for-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[我们如何与 Elastic 团队合作，让 Grafana 的 Elasticsearch 数据源更强大](https://grafana.com/blog/2021/07/29/how-were-working-with-the-elastic-team-to-make-the-elasticsearch-data-source-for-grafana-even-more-powerful/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 的 Google Cloud Monitoring 数据源插件新特性：示例看板、深度链接等](https://grafana.com/blog/2021/06/30/new-in-the-google-cloud-monitoring-data-source-plugin-for-grafana-sample-dashboards-deep-linking-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用新的 Grafana Cloud 集成监控 NGINX 的关键指标与访客画像](https://grafana.com/blog/2021/06/07/monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用新的 Grafana 插件在 Grafana Cloud 中把 Humio 日志与其他数据源放在一起可视化](https://grafana.com/blog/2021/06/03/visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用新的 Grafana Cloud 集成监控并告警 RabbitMQ 集群的关键指标](https://grafana.com/blog/2021/06/01/monitor-and-alert-on-essential-rabbitmq-cluster-metrics-with-the-new-grafana-cloud-integration/?pg=grafana-2021-year-in-review&plcmt=in-text)

[新插件几乎接入 Redis 的全部能力，用于在 Grafana 中监控与可视化](https://grafana.com/blog/2021/05/24/new-plugins-connect-almost-all-of-redis-for-monitoring-and-visualization-in-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[更新后的 Grafana Strava 插件有什么新东西](https://grafana.com/blog/2021/05/20/whats-new-in-the-updated-strava-plugin-for-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用新的 Grafana Cloud 集成轻松监控并告警 Kubernetes 集群](https://grafana.com/blog/2021/05/19/easily-monitor-and-alert-on-your-kubernetes-clusters-with-the-new-grafana-cloud-integration/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用 Elixir PromEx 库为 Prometheus 指标获得开箱即用的 Grafana 看板](https://grafana.com/blog/2021/04/28/get-instant-grafana-dashboards-for-prometheus-metrics-with-the-elixir-promex-library/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用新的 Grafana 插件轻松监控腾讯云服务](https://grafana.com/blog/2021/04/14/easily-monitor-your-tencent-cloud-services-with-the-new-grafana-plugin/?pg=grafana-2021-year-in-review&plcmt=in-text)

[想用 Grafana 可视化软件开发洞察？用我们新的 Jira Enterprise 插件就可以！](https://grafana.com/blog/2021/03/30/want-to-visualize-software-development-insights-with-grafana-with-our-new-jira-enterprise-plugin-you-can/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用新的 Grafana 插件借助 GitLab 活动数据排障](https://grafana.com/blog/2021/02/25/troubleshoot-problems-using-gitlab-activity-data-with-the-new-plugin-for-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[新的 Splunk Infrastructure Monitoring 插件把曾名为 SignalFx 的 SaaS 带到你的 Grafana 看板](https://grafana.com/blog/2021/02/22/the-new-splunk-infrastructure-monitoring-plugin-brings-the-saas-formerly-known-as-signalfx-to-your-grafana-dashboards/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 的 Splunk 插件现在支持 data links，可直接从日志跳到 traces](https://grafana.com/blog/2021/02/08/the-splunk-plugin-for-grafana-now-supports-data-links-for-jumping-directly-from-logs-to-traces/?pg=grafana-2021-year-in-review&plcmt=in-text)

## 网络研讨会与演讲

[如何用 Grafana 连接并监控你的树莓派](https://grafana.com/go/webinar/how-to-connect-and-monitor-your-raspberry-pi-with-grafana/?pg=blog&plcmt=in-text)

[用 Grafana 做简单的 DIY IoT 项目](https://grafana.com/go/grafanaconline/2021/diy-iot/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 指标入门：Prometheus、Graphite 以及更多](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-prometheus-graphite-and-beyond-emea/?pg=grafana-2021-year-in-review&plcmt=in-text)

[把端到端可观测性工作流统一到 Grafana 这第一块玻璃之下](https://grafana.com/go/observabilitycon/2021/grafana-observability/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 栈入门：用 Grafana 关联指标、日志与 traces](https://grafana.com/go/webinar/apac-correlate-your-metrics-logs-and-traces-with-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 插件演示：GitLab、JIRA、ServiceNow 等](https://grafana.com/go/webinar/grafana-plugins-demo-github-gitlab-jira-servicenow-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 统一告警入门](https://grafana.com/go/webinar/intro-to-unified-alerting-in-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 看板设计入门](https://grafana.com/go/webinar/guide-to-dashboard-design/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 8.0 入门](https://grafana.com/go/webinar/getting-started-with-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Grafana 8.0 深度解析](https://grafana.com/go/grafanaconline/2021/grafana-8/?pg=grafana-2021-year-in-review&plcmt=in-text)

## 社区故事

[Network to Code 用 Grafana 可视化 IoT 安全指标](https://grafana.com/blog/2021/11/23/visualizing-iot-security-metrics-with-grafana-at-network-to-code/?pg=grafana-2021-year-in-review&plcmt=in-text)

[「开源就该这么做」：Canonical 为何为新栈选择 Grafana、Loki 与 Grafana Agent](https://grafana.com/blog/2021/10/28/open-source-done-right-why-canonical-adopted-grafana-loki-and-grafana-agent-for-their-new-stack/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Sitech 如何在 Grafana Cloud 上构建现代工业 IoT 监控方案](https://grafana.com/blog/2021/09/22/how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud/?pg=grafana-2021-year-in-review&plcmt=in-text)

[CSS Electronics 用 Grafana 与 InfluxDB 可视化 CAN IoT 数据，监控车辆与机械](https://grafana.com/blog/2021/09/21/with-grafana-and-influxdb-css-electronics-visualizes-can-iot-data-to-monitor-vehicles-and-machinery/?pg=grafana-2021-year-in-review&plcmt=in-text)

[BasisAI 如何用 Grafana 监控机器学习负载中的模型漂移](https://grafana.com/blog/2021/08/02/how-basisai-uses-grafana-to-monitor-model-drift-in-machine-learning-workloads/?pg=grafana-2021-year-in-review&plcmt=in-text)

[如何用 Grafana 和 Prometheus 恶搞你的朋友（或敌人）](https://grafana.com/blog/2021/07/30/how-to-use-grafana-and-prometheus-to-rickroll-your-friends-or-enemies/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Pernod Ricard 如何用 Grafana 与 Loki 扩展并监控其全球电商业务](https://grafana.com/blog/2021/07/20/how-pernod-ricard-uses-grafana-and-loki-to-scale-and-monitor-its-global-e-commerce-business/?pg=grafana-2021-year-in-review&plcmt=in-text)

[天文学家如何在 SOFIA 空中天文台用 Grafana 看板读懂星空（以及它们的数据）](https://grafana.com/blog/2021/07/13/how-astronomers-use-grafana-dashboards-to-read-the-stars-and-their-data-on-the-sofia-airborne-observatory/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Salesforce 如何用 Grafana 与 Prometheus 大规模管理服务健康度](https://grafana.com/blog/2021/07/08/how-salesforce-manages-service-health-at-scale-with-grafana-and-prometheus/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用 Grafana 监控国际空间站上的紫外线传感器](https://grafana.com/blog/2021/07/07/monitoring-uv-sensors-on-the-international-space-station-with-grafana/?pg=grafana-2021-year-in-review&plcmt=in-text)

[学者们用 Grafana 打造追踪 COVID-19 在罗马尼亚影响的高水平看板](https://grafana.com/blog/2021/07/01/using-grafana-academics-created-a-next-level-dashboard-tracking-the-impact-of-covid-19-in-romania/?pg=grafana-2021-year-in-review&plcmt=in-text)

[Siemens 如何用 IoT 传感器数据与 Grafana 优化列车维护、运力等](https://grafana.com/blog/2021/06/25/how-siemens-uses-iot-sensor-data-and-grafana-to-optimize-train-maintenance-capacity-and-more/?pg=grafana-2021-year-in-review&plcmt=in-text)

[数字政府安全云服务商 PayIt 如何用 Grafana 与 Prometheus 实现云原生规模的可观测性](https://grafana.com/blog/2021/04/26/how-payit-a-secure-cloud-service-provider-for-digital-government-uses-grafana-and-prometheus-for-observability-at-cloud-native-scale/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用 Grafana（及插件）为能源基础设施技术公司 Smart State Technology 注入动力](https://grafana.com/blog/2021/01/06/how-using-grafana-and-plugins-gave-a-jolt-to-smart-state-technology-a-company-advancing-technology-for-energy-infrastructures/?pg=grafana-2021-year-in-review&plcmt=in-text)

[用 Grafana 做 IoT 监控：Eurac 如何观测阿尔卑斯山的气候变化](https://grafana.com/blog/2021/01/04/iot-monitoring-with-grafana-how-eurac-observes-climate-change-in-the-alps/?pg=grafana-2021-year-in-review&plcmt=in-text)

## 总结

- **版本节奏本身就是能力**：一年 6 个次版本（7.4 → 8.3），意味着上游能持续交付而不必等大版本。选型时看的不应是「8.x 有什么」，而是这个迭代速度能否跟上你的排障需求。
- **8.0 的四个功能指向同一件事**：统一告警（Prometheus 与 Grafana 告警不再两套）、实时流式、新可视化、细粒度访问控制——把 Grafana 从「看图工具」推向「可运营的平台」。
- **数据源插件的密度决定了 Grafana 的边界**：22 个新插件覆盖云厂商、APM、SaaS、消息队列、数据库，这是「大帐篷」策略的具体形态；代价是插件质量与维护活跃度需要逐一见 README 核验。
- **数字要看定义**：7,000 PR、374 贡献者、4,200 万次下载都是「全量累计口径」，用来判断生态健康度可以，用来判断某一版本稳定性不行。
