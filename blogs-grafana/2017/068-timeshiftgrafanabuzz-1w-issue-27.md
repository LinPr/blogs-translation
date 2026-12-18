# timeShift(GrafanaBuzz, 1w) 第 27 期：年终致谢、Zabbix App 更新与 GrafanaCon EU 完整讲者名单

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 27
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-27/
> 发布日期：2017-12-23

---

## 核心要点

- 这是 2017 年最后一期 timeShift，正文没有新版本发布，主线是一封给社区的致谢信：**代码之外的贡献**（提需求、报 bug、写文档、试新功能、参与 hackathon 与 meetup）同样在推动项目。
- **GrafanaCon EU 的讲者名单在本期补齐**，共 20 余场议题，覆盖 Bloomberg、Tinder、CERN、Automattic、Fastly、eBay、Red Hat、Shell、Amgen、Booking.com、Google 等公司，会期仍是 2018 年 3 月 1–2 日。
- 最受关注的插件之一 **Zabbix App 获得更新**：重做 triggers 面板、支持多数据源、大量 UX 改进。
- 社区侧五篇文章里的两篇值得单独记：一篇是通过 Docker Compose **预配置 Grafana**（把配置从默认 SQLite 换成 PostgreSQL 并纳入项目版本管理），另一篇是 TruckersMP 的故障复盘——**用 Grafana 盯 CDN 性能与流量**，在数千名玩家同时拉取冬季 mod 时看完了整个过程。
- 其余三篇：Spark on Kubernetes 的 Prometheus 监控（系列第三篇）、Northern Trust 用 Prometheus + Grafana 做 PCF 平台监控的演讲、以及 15 分钟用 Graphite + Grafana 搭 Locust 压测监控。

## 导读

这一期是年终盘点式的收尾：没有版本发布，真正的信息集中在三块。第一块是 GrafanaCon EU 的完整讲者与议题名单，它其实是一份 2018 年初「Grafana 被谁用来干什么」的样本——从 Bloomberg 的 telemetry、Tinder 的数十亿次滑动、CERN 的科研设施，到用 Grafana 跑一座电厂、看自家用电量，覆盖面远超「监控服务器」这个刻板印象。第二块是 Zabbix App 的更新细节，三条改动里「多数据源支持」最有实际意义。第三块是五篇社区文章，其中 Docker Compose 预配置与 TruckersMP 的故障复盘各代表一种真实用法：前者解决「配置怎么跟着项目走」，后者展示 Grafana 在事故现场能提供什么。读完你能知道明年（2018）这场大会值不值得去，以及 Zabbix App 该不该升级。

---

## 写在 2017 年的最后

收尾 2017 的时候，我想借今年最后一期 timeShift，谢谢你们——Grafana 社区——谢谢你们所有的意见、反馈和参与，是这些让 Grafana 每发一版都更好。代码贡献当然极其重要，但它并不是参与开源软件社区的唯一方式。提功能需求、报 bug、写文档、测试新特性、参加 hackathon 和 meetup——这些都在让开源项目变得更好。Grafana Labs 的所有人都真心觉得自己幸运，能身处这样一个有活力的社区，也期待 2018 会更好。谢谢大家！

## 最新稳定版

上周我们发布了 **Grafana 4.6.3**，包含若干 bug 修复：

- **Gzip**：修复启用 gzip 后 Gravatar 头像失效的问题 #5952
- **Alert list**：在 dashboard 上添加手动 annotation 之后，告警面板现在仍能显示告警状态变化 #99513
- **Alerting**：修复使用 `OR` 运算符时，所有条件都为 false 却被判定为 firing 的 bug #93183
- **Cloudwatch**：CloudWatch 不再显示指标的默认别名 #101514，感谢 @mtanda

[立即下载 Grafana 4.6.3](https://grafana.com/grafana/download)

## 来自博客圈

[**在 Kubernetes 上用 Prometheus 监控 Apache Spark**](https://banzaicloud.com/blog/spark-monitoring/)：这是「Spark on Kubernetes」系列的第三篇。[第一篇](https://banzaicloud.com/blog/spark-k8s/)是 Spark on K8s 入门，[第二篇](https://banzaicloud.com/blog/scaling-spark-k8s/)讲 Spark 在 K8s 上的扩缩容。本篇里 Balint 讲了为什么选 Prometheus、Spark 代码库里必须做哪些改动，并给出整体架构概览。

[**用 Prometheus 和 Grafana 监控 PCF 平台**](https://www.youtube.com/watch?v=_WQ9DSanFdw)：财富管理公司 Northern Trust 一度看不清自己平台的性能状况。这段演讲带你走一遍一个企业级监控用例：他们考虑过哪些方案、为什么最终选了 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-27&plcmt=in-text) 和 Grafana，以及哪些指标是他们认为真正有意义的。

[**15 分钟用 Grafana 搭好 Locust 监控**](https://www.blazemeter.com/blog/locust-monitoring-with-grafana-in-just-fifteen-minutes)：开源压测工具 Locust 自带一个 GUI 监控界面，但除非你愿意钻源码，否则它不可定制，也没有指标存储能力。花 15 分钟，用 Graphite、Grafana 和一点点 Python，就能给你的 Locust 性能脚本搭出一套像样的监控。

[**用 Docker Compose 预配置 Grafana**](http://www.jeckel.fr/2017/12/pre-configurer-grafana-avec-docker-compose/)：Grafana 默认把配置存在 SQLite 数据库里。这篇教程带你换成别的数据库（这里用的是 PostgreSQL）、把配置保存下来，并让它自动包含进你的项目。

[**Wintermod——最初的 48 小时（一份致歉）**](https://truckersmp.com/blog/70)：TruckersMP 定期为热门卡车模拟游戏 Euro Truck Simulator 2 制作 mod。这篇故障复盘逐段回顾了最新 wintermod 发布时的经过：事情没有按计划走。数千名玩家涌向他们的服务器下载新 mod，而 Grafana 就摆在最前面，用来看 CDN 的性能和流量。Kat 分享了他在生产环境高压排障时学到的东西和几条重要教训。

> 💡 **译注**：把 Grafana 放在 CDN 后面这件事值得说清：Grafana 只是一层查询与渲染，真正的指标来自 Prometheus/Graphite 之类的时序库。所以复盘里「用 Grafana 看 CDN 性能」实际指的是把 CDN 的边缘指标（命中率、回源量、带宽、5xx 率）采进时序库，再用面板把发布时刻的异常凸出来。这也是排障时的关键——**面板能救你的前提是事先埋了对应指标**，事发后再补采集往往已经错过峰值。

## Grafana 插件

Grafana 最受欢迎的插件之一 **Zabbix App Plugin** 本周更新了。让插件保持最新很容易：自建 Grafana 用 `grafana-cli` 工具更新，Hosted Grafana 上一键更新。

**更新插件 — Zabbix App**

- 重做 triggers 面板
- 支持多数据源
- 大量 UX 改进

[立即更新](https://grafana.com/plugins/alexanderzobnin-zabbix-app)

> 💡 **译注**：Zabbix App 的「支持多数据源」不是小改动。Zabbix 在真实环境里经常按机房、按业务分多个实例，插件早先只能绑一个数据源，等于一个 Grafana 面板只能看一个 Zabbix；支持多源之后才能在同一个面板里把多个 Zabbix 的 trigger 合起来看，也才能配上 Grafana 的模板变量做按实例切换。

## GrafanaCon EU

讲者名单已经补齐，GrafanaCon EU 只剩几个月了！关注 [grafanacon.org](https://grafanacon.org) 看最新议程，以及我们还藏着没亮的几张牌。

已确认的议题（按原文顺序）：

| 议题 | 讲者 | 身份 | 公司 |
|------|------|------|------|
| Monitoring at Bloomberg | Stig Sorensen | Head of Telemetry | Bloomberg |
| Monitoring at Bloomberg | Sean Hanson | Software Developer | Bloomberg |
| Monitoring Tinder's Billions of Swipes with Grafana | Utkarsh Bhatnagar | Sr. Software Engineer | Tinder |
| Grafana at CERN | Borja Garrido | Project Associate | CERN |
| Monitoring the Huge Scale at Automattic | Abhishek Gahlot | Software Engineer | Automattic |
| Real-time Engagement During the 2016 US Presidential Election | Anna MacLachlan | Content Marketing Manager | Fastly |
| Real-time Engagement During the 2016 US Presidential Election | Gerlando Piro | Front End Developer | Fastly |
| Running a Power Plant with Grafana | Ryan McKinley | Developer | Natel Energy |
| Grafana v5 and the Future | Torkel Odegaard | Creator / Project Lead | Grafana |
| Prometheus for Monitoring Metrics | Brian Brazil | Founder | Robust Perception |
| What We Learned Integrating Grafana with Prometheus | Peter Zaitsev | Co-founder / CEO | Percona |
| The Biz of Grafana | Raj Dutt | Co-founder / CEO | Grafana Labs |
| What's New In Graphite | Dan Cech | Director, Platform Services | Grafana Labs |
| The Design of IFQL, the New Influx Functional Query Language | Paul Dix | Co-founder / CTO | InfluxData |
| Writing Grafana Dashboards with Jsonnet | Julien Pivotto | Open Source Consultant | Inuits |
| Monitoring AI Platform at eBay | Deepak Vasthimal | MTS-2 Software Engineer | eBay |
| Performance Metrics and User Experience: A "Tinder" Experience | Susanne Greiner | Data Scientist | Würth Phoenix S.r.l. |
| Analyzing Performance of OpenStack with Grafana Dashboards | Alex Krzos | Senior Software Engineer | Red Hat Inc. |
| Graphs Tell Stories | Blerim Sheqa | Senior Developer | Netways |
| Storage Monitoring at Shell Upstream | Arie Jan Kraai | Storage Engineer | Shell Technical Landscape Service |
| The RED Method: How To Instrument Your Services | Tom Wilkie | Founder | Kausal |
| Grafana Usage in the Quality Assurance Process | Andrejs Kalnacs | Lead Software Developer in Test | Evolution Gaming |
| Using Prometheus and Grafana for Monitoring my Power Usage | Erwin de Keijzer | Linux Engineer | Snow BV |
| Weather, Power & Market Forecasts with Grafana | Max von Roden | Data Scientist | Energy Weather |
| Weather, Power & Market Forecasts with Grafana | Steffen Knott | Head of IT | Energy Weather |
| Inherited Technical Debt - A Tale of Overcoming Enterprise Inertia | Jordan J. Hamel | Head of Monitoring Platforms | Amgen |
| Grafanalib: Dashboards as Code | Jonathan Lange | VP of Engineering | Weaveworks |
| The Journey of Shifting the MQTT Broker HiveMQ to Kubernetes | Arnold Bechtoldt | Senior Systems Engineer | Inovex |

感谢我们的赞助商。

**GrafanaCon 门票仍在售**

趁着还有票，锁定你的 GrafanaCon EU 席位！2018 年 3 月 1–2 日，阿姆斯特丹，两天议程围绕 Grafana 及其周边的监控生态展开：Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等等。

[立即购票](https://grafanacon.org)

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

「我每天用来跟踪系统不同部分的 dashboard，基于 #elasticsearch 的数据，用 #grafana 搭的。」

> —— Bryan (@docsisprobe) 2017 年 12 月 21 日

不错！我们最爱看这种功能密集、信息量大的 dashboard！

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

[查看我们的开放职位](https://grafana.com/about/careers/)

## 我们做得怎么样？

今年就到这里！告诉我们你怎么看 timeShift。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_27&pg=timeshiftgrafanabuzz-1w-issue-27&plcmt=in-text)发帖。明年见！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_27&pg=timeshiftgrafanabuzz-1w-issue-27&plcmt=in-text)。

---

## 总结

- **这一期的实质产出是大会名单，不是产品**：28 场议题里「Monitoring at Bloomberg」「Grafana at CERN」「Running a Power Plant with Grafana」这类落地分享占了多数，说明 2017 年底 Grafana 的重心已经从「画图」转向「在复杂组织里被规模化使用」。
- **Zabbix App 三条改动里优先级最高的是多数据源**：它把「一个面板只能连一个 Zabbix」的限制解除了，配合模板变量才能真正做多实例聚合视图；triggers 面板重做与 UX 改进属于体验层。
- **Docker Compose 预配置揭示了一个通用坑**：Grafana 默认把 dashboard、用户、数据源都存在容器内的 SQLite 里，容器一重建就全没了；换成外部 PostgreSQL 并把 provisioning 纳入版本管理，才是可重复部署的做法。
- **故障复盘的价值在于「指标要先埋」**：TruckersMP 能在事故中看清 CDN 与流量，是因为指标早就在采；临场再想加监控，峰值已经过去了。
- **社区文章的选题分布本身是信号**：Spark、PCF、Locust 分别对应数据处理、企业 PaaS、压测三类新场景，Grafana 正在从「服务器监控前端」变成「任何时序数据的统一视图」。
- 一个易忽略的边界：4.6.3 的告警 `OR` 误判（#93183）在本期被重复提及，如果还没升级到 4.6.3，那么任何用 `OR` 组合条件的告警规则都不可信。
