# 用新版 Grafana Cloud integration 监控 NGINX 的关键指标与访客画像

> 原文标题：Monitor key metrics and visitor demographics in NGINX with the new Grafana Cloud integration
> 原文链接：https://grafana.com/blog/monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration/
> 发布日期：2021-06-08

---

## 核心要点

- NGINX integration 正式进入 Grafana Cloud，是第一个靠 Loki 处理日志（而不只是抓指标）出成果的集成。
- 做法是让 NGINX 额外写一份自定义 JSON access log，用它可以算出总流量、错误率、独立访客和访客地域分布。
- 这份 JSON 日志是**新增**的，与原有用日志并行写入，不需要替换任何现有配置。
- 配套的 demo 仓库 `rgeyer/grafana-cloud-nginxdemo` 会一次性拉起 NGINX（8000 端口）、示例 HTML5 站点、GeoIP2 地理编码和 Grafana Agent。
- 访客地域依赖 MaxMind GeoIP2/GeoLite2 对客户端 IP 做反查；想造全球流量，可以把 Grafana Cloud Synthetic Monitoring 指向这套 demo。

## 导读

这篇文章回答的是「NGINX 的日志里其实已经有流量和访客信息，怎么把它变成 Grafana 里能看的指标」。答案是 Grafana Cloud 新增的 NGINX integration：不去改你的指标采集，而是让 NGINX 多写一份结构化 JSON access log，由 Grafana Agent 送到 Loki，再用 LogQL 在 dashboard 上算流量、错误率、独立访客与地域分布。读完你会知道这份日志长什么样、它和现有 access log 如何共存、以及在没有现成 NGINX 可改的情况下怎么用官方 demo 快速验证整条链路。

---

我们很高兴地宣布，NGINX integration 已经可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration&plcmt=in-text) 上使用——Grafana Cloud 是我们在 Grafana 之上把 metrics、logs 和 traces 组合起来的可观测性平台。

## access log 的可视化

这个集成是第一个依靠 Loki 的日志处理能力的集成。通过创建一份自定义的 JSON access log，你可以轻松可视化总流量、错误率、独立访客（unique visitors）和访客画像等信息。

关于如何配置这份自定义 access log，可以在该集成的[文档](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-nginx/?pg=monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration&plcmt=in-text)里找到详细说明。这份 access log 不需要替换你现有的日志，直接加在旁边并行输出即可。

> 💡 **译注**：为什么这里执着于「另开一份 JSON 日志」而不是改造现有日志？因为 access log 通常被下游系统消费着——离线分析、合规归档、WAF 审计都按固定格式解析，一旦改格式就会连带破坏它们。JSON 之所以合适，是因为它是自描述的：字段名随日志一起写入，Loki 可以用 `| json` 直接摊平成标签或数值，不需要为每种日志写正则。代价是日志体积变大，所以要留意 Loki 的摄入量与保留策略。

## 沙箱部署

手头没有一套可以随便改配置的 NGINX 部署？我们已经准备好了。

你可以使用这个[简单的 demo 应用](https://github.com/rgeyer/grafana-cloud-nginxdemo)，它会自动把需要的一切都拉起来：

- 监听 8000 端口的 NGINX Server
- 一个[示例 HTML5 应用](https://github.com/cloudacademy/static-website-example)
- [GeoIP2](https://dev.maxmind.com/geoip/geolite2-free-geolocation-data) IP 地址地理编码
- 用来发送日志的 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration&plcmt=in-text)

把这套简单的栈托管在你自己的 VPS 或任意云厂商上，然后把我们的 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration&plcmt=in-text) 指向它，就能制造一些来自全球各地的流量。

![NGINX integration 的数据链路：自定义 JSON access log 与原日志并行落盘，Grafana Agent 采集后送往 Grafana Cloud Logs（Loki），GeoIP2 提供 IP 到地域的映射，dashboard 用 LogQL 聚合出流量、错误率和访客画像。](/images/posts/grafana/673-monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration/01-log-pipeline.svg)

## 开始使用

与 NGINX 的原生集成现已面向 Grafana Cloud 用户开放。

如果你还没在用 Grafana Cloud，我们新推出了免费版和付费版方案，覆盖各种使用场景——[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。这是开始观测 metrics、logs、traces 和 dashboard 最省事的方式。

想了解更多关于 Grafana Cloud 上的监控以及 NGINX 的信息，请[查阅我们的文档](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-nginx/?pg=monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration&plcmt=in-text)，或者加入 Grafana Community Slack 的 #integrations 频道。

## 告诉我们你的想法

请继续关注后续内容，我们会讲怎么最好地利用 Grafana Cloud NGINX integration。也请告诉我们你想看到什么！你可以在我们的 [Community Slack](https://grafana.slack.com/archives/C02258LJ6HY) 上与 Cloud Integrations 团队交流。

---

## 总结

- **这是 Loki 第一次成为 integration 的主角**：此前集成多是「抓 exporter 指标 + 给 dashboard」，这次的可视化对象完全是日志。
- **JSON access log 是低侵入方案**：新增一份日志、不动现有格式，避免打断下游解析链路，是能否在生产落地的关键。
- **「独立访客」和「地域分布」是日志形态的天然优势**：这类按客户端维度去重的统计在纯指标里很难做，日志里一次 `count by` 就能出。
- **GeoIP2 是外部依赖，需要自己承担准确性**：地域分布的质量取决于 IP 库版本与更新频率，内网地址和内网穿透场景会直接落空。
- **demo 栈的价值在验证链路而非生产**：8000 端口的 NGINX 加静态站点只适合证明「日志能到 Loki、面板能出图」。
- 一句话：NGINX integration 演示的是「用日志而不是指标去回答业务问题」这条路可以走通。
