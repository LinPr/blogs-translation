# Grafana Loki 2021：年度回顾

> 原文标题：Grafana Loki 2021: Year in review
> 原文链接：https://grafana.com/blog/grafana-loki-2021-year-in-review/
> 发布日期：2021-12-30

---

## 核心要点

- 全年主线是「更易用」：Loki 2.4 引入简化部署模型（simple, scalable deployment），把运维复杂度降下来，Grafana Enterprise Logs 也同步受益。
- 三个次版本各有明确主题：2.2 多行日志与崩溃恢复能力、2.3 自定义保留期 + 近期数据查询快 15 倍 + Prometheus 风格 recording rules、2.4 简化部署。
- 2.3 的 LogQL pattern parser 让从非结构化日志里抽字段不再依赖正则，是当年最实用的查询侧改进。
- 9 月加入对乱序时间戳日志的处理能力，避免因时间戳乱序被直接丢弃。
- 社区规模：166 位贡献者、823 个 PR；年内还推出了由 Loki 驱动的 Grafana Enterprise Logs。
- 4 月 Loki 与 Grafana、Tempo 一起从 Apache 2.0 改为 AGPLv3。

## 导读

这是 Loki 的 2021 年度索引：先给出一句话结论——「今年交付了迄今最易用的 Loki」，再用 166 位贡献者、823 个 PR 和三个次版本（2.2 / 2.3 / 2.4）支撑这个判断，最后按「版本与功能 → 网络研讨会 → 社区故事」把当年的文章串成一条线。文中不含实现细节，价值在于让你快速看清 Loki 一年里在易用性、查询能力、日志不丢失这三条轴上分别走到了哪一步，以及该从哪几篇入手深入。

---

这一年，我们很高兴交付了迄今最易用的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)。借助 [Loki 2.4](https://grafana.com/blog/2021/11/10/loki-2.4-is-easier-to-run-with-a-new-simplified-deployment-model/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)，Loki 团队引入了简单、可扩展的部署方式；过去 12 个月里我们还加入了大量出色的新功能。更不用说我们推出了 [Grafana Enterprise Logs](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)——[Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text) 的新成员，由 Loki 驱动。

但这一切都离不开活跃的社区：2021 年 Loki 在 GitHub 上有 166 位贡献者和 823 个 PR。

别忘了查阅完整的[发布说明](https://grafana.com/docs/loki/latest/release-notes/v2-4/?pg=blog&plcmt=in-text)与[升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=grafana-loki-2021-year-in-review&plcmt=in-text#240/?pg=blog)，了解 Loki 2.4 的全部最新信息。另外也请看看 2021 年关于 Grafana Loki 的博客文章、网络研讨会、演示与社区故事。

> 💡 **译注**：Loki 的「简化部署」值得单独说清，因为它改变了运维者的选择方式。在 2.4 之前，Loki 只有 monolithic（单进程，适合小规模）与 microservices（按 distributor / ingester / querier 等角色分别部署，适合大规模）两种极端，中间地带要靠自己拼。2.4 引入的 simple, scalable 模式用同一套二进制同时承担读写角色，通过 `-target` 参数决定角色，并配合 `-common` 配置块共享存储、ring 等公共设置——既不像 monolithic 那样受单机上限约束，也不像 microservices 那样一上来就要管理七八个部署。选型时先看它能不能满足你的规模，再考虑是否拆成 microservices。

![Loki 的三种部署形态并列：monolithic 单进程、simple scalable 按 read/write/backend 分组扩展、microservices 每组件独立伸缩。2.4 的意义是补上了中间这一档，而不是替换两端。](/images/posts/grafana/825-grafana-loki-2021-year-in-review/01-deployment-modes.svg)


## Grafana Loki 的版本与功能

这一年围绕 Loki 发布的文章，按时间排列如下：

[如何用 Loki 的 LogQL 转义特殊字符](https://grafana.com/blog/2021/01/05/how-to-escape-special-characters-with-lokis-logql/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[视频教程：用 Grafana Loki 写出有效的排障查询](https://grafana.com/blog/2021/01/07/video-tutorial-effective-troubleshooting-queries-with-grafana-loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[如何在 Loki 中使用 LogQL range aggregation](https://grafana.com/blog/2021/01/11/how-to-use-logql-range-aggregations-in-loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[推出 Grafana Enterprise Logs：Grafana Enterprise Stack 集成可观测性方案的核心部分](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[避免在 Loki 中丢日志必看的几个配置项](https://grafana.com/blog/2021/02/16/the-essential-config-settings-you-should-use-so-you-wont-drop-logs-in-loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[Grafana Loki 2.2 发布：多行日志、崩溃恢复与性能改进](https://grafana.com/blog/2021/03/11/grafana-loki-2.2-released-multi-line-logs-crash-resiliency-and-performance-improvements/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[我如何因为 Grafana Loki 爱上日志](https://grafana.com/blog/2021/03/23/how-i-fell-in-love-with-logs-thanks-to-grafana-loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[Grafana、Loki 与 Tempo 将重新授权为 AGPLv3](https://grafana.com/blog/2021/04/20/grafana-loki-tempo-relicensing-to-agplv3/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[如何在 Loki 中搜索日志而不必担心大小写](https://grafana.com/blog/2021/05/05/how-to-search-logs-in-loki-without-worrying-about-the-case/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[如何关联 Graphite 指标与 Loki 日志](https://grafana.com/blog/2021/05/13/how-to-correlate-graphite-metrics-and-loki-logs/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[如何用 Grafana Loki 对高基数数据告警](https://grafana.com/blog/2021/05/28/how-to-alert-on-high-cardinality-data-with-grafana-loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[用 Grafana、Arduino、Prometheus 和 Loki 做简易 DIY IoT 项目的资源](https://grafana.com/blog/2021/06/15/resources-for-easy-diy-iot-projects-with-grafana-arduino-prometheus-and-loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[GrafanaCONline 第 6 天回顾：Loki 日志最新进展、用 Grafana 监控高性能计算、Grafana Labs 的业务等](https://grafana.com/blog/2021/06/21/grafanaconline-day-6-recap-the-latest-on-loki-for-logs-grafana-for-monitoring-high-performance-computing-the-business-of-grafana-labs-and-more/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[Loki 2.3 发布：自定义保留期、近期数据查询快 15 倍、Prometheus 风格 recording rules](https://grafana.com/blog/2021/08/06/loki-2.3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[Loki 2.3 新特性：LogQL pattern parser 让从非结构化日志提取数据更容易](https://grafana.com/blog/2021/08/09/new-in-loki-2.3-logql-pattern-parser-makes-it-easier-to-extract-data-from-unstructured-logs/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[不依赖 Kubernetes，在 AWS Fargate 上部署 Grafana Loki 与 Grafana Tempo 的指南](https://grafana.com/blog/2021/08/11/a-guide-to-deploying-grafana-loki-and-grafana-tempo-without-kubernetes-on-aws-fargate/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[Istio、Tempo 与 Loki 如何加速微服务调试](https://grafana.com/blog/2021/08/31/how-istio-tempo-and-loki-speed-up-debugging-for-microservices/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[用 Loki 的新特性避免因时间戳乱序而丢日志](https://grafana.com/blog/2021/09/16/avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[Loki 2.4 用新的简化部署模型让运行更容易](https://grafana.com/blog/2021/11/10/loki-2.4-is-easier-to-run-with-a-new-simplified-deployment-model/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[视频：Grafana Loki 与 Grafana Enterprise Logs 全新简单、可扩展的部署方式](https://grafana.com/blog/2021/11/18/video-the-new-simple-scalable-deployment-for-grafana-loki-and-grafana-enterprise-logs/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

## 网络研讨会与演讲

[用 Grafana Loki 处理日志：拿得更多、花得更少](https://grafana.com/go/grafanaconline/2021/loki/?pg=blog&plcmt=in-text)

[为什么 Grafana Loki 比以往更易用、更易运维](https://grafana.com/go/observabilitycon/2021/easy-to-use-loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[掌握 Grafana Loki 在 Kubernetes 环境中大规模分布式日志的技巧](https://grafana.com/go/observabilitycon/2021/loki-logging-at-scale-civo/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[用 Loki 管理日志隐私](https://grafana.com/go/webinar/apac-managing-log-privacy-with-loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

## 社区故事

[Pernod Ricard 如何用 Grafana 与 Loki 扩展并监控其全球电商业务](https://grafana.com/blog/2021/07/20/how-pernod-ricard-uses-grafana-and-loki-to-scale-and-monitor-its-global-e-commerce-business/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[一家可观测性咨询公司如何用 Grafana Cloud 解决客户的监控问题](https://grafana.com/blog/2021/08/20/how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[美国国防部正式授权其 10 万名开发者使用 Grafana、Grafana Enterprise 与 Loki](https://grafana.com/blog/2021/09/29/the-u.s.-department-of-defense-formally-authorizes-grafana-grafana-enterprise-and-loki-for-its-100000-developers/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

[「开源就该这么做」：Canonical 为何为新栈选择 Grafana、Loki 与 Grafana Agent](https://grafana.com/blog/2021/10/28/open-source-done-right-why-canonical-adopted-grafana-loki-and-grafana-agent-for-their-new-stack/?pg=grafana-loki-2021-year-in-review&plcmt=in-text)

*上手 [Grafana Loki](https://grafana.com/oss/loki/?pg=grafana-loki-2021-year-in-review&plcmt=in-text) 最简单的方式是 Grafana Cloud，它提供适配各种场景的[免费与付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=blog&plcmt=in-text)。如果你还没在用 Grafana Cloud，[今天就来免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)吧！*

## 总结

- **2.4 的「简化部署」是这一年最值得关注的变更**：它把 Loki 从「必须理解 microservices 拆分」的超集模式，收窄为一套可作为默认选择的部署形态。新集群优先考虑它，老集群迁移前先读升级指南。
- **三条能力轴要分开评估**：2.2 解决「日志丢不丢」（多行日志、崩溃恢复），2.3 解决「查不查得动」（保留期、pattern parser、15 倍查询提速、recording rules），2.4 解决「跑不跑得省」。升级收益取决于你当前最痛的是哪一条。
- **乱序时间戳是 Loki 长期的隐性丢数据来源**：9 月新增的处理能力针对的正是这条路径，接入时区不一致或采集延迟抖动大的来源时尤其要注意。
- **注意许可变更的时间边界**：4 月之后 Loki 是 AGPLv3，插件、agent 与部分库仍在 Apache 2.0；做分发或托管服务前先确认自己落在哪一侧。
