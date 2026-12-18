# Grafana 新的 Open Distro for Elasticsearch 插件发布，Amazon Managed Service for Grafana 中同样可用

> 原文标题：Introducing the new Open Distro for Elasticsearch plugin for Grafana, also available in Amazon Managed Service for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-new-open-distro-for-elasticsearch-plugin-for-grafana-also-available-in-amazon-managed-service-for-grafana/
> 发布日期：2021-04-20

---

## 核心要点

- Amazon Managed Service for Grafana 结束预览、面向所有人开放，用户可以在其中一键升级到完整的 Grafana Enterprise 体验。
- Grafana Labs 与 AWS 联合发布 Open Distro for Elasticsearch 数据源插件，面向 Amazon Elasticsearch Service 与 Open Distro for Elasticsearch 用户，同时也兼容 OpenSearch。
- 插件最大的增量是支持 PPL（Piped Processing Language）：用管道串联命令写查询，替代 Elasticsearch DSL 的 JSON 对象写法。
- Grafana Enterprise 带来 ServiceNow、Splunk、Snowflake、Datadog、MongoDB、Oracle、New Relic、Dynatrace、Wavefront、SignalFx、AppDynamics 等数据源插件，以及 24x7x365 支持。
- 已在使用 Amazon Managed Service for Grafana 的用户可在 AWS 控制台直接开启 30 天 Grafana Enterprise 试用。

## 导读

这篇是产品合作公告，回答的是「AWS 上的 Grafana 用户现在多出了哪些能力」。结论有两条：一是 Amazon Managed Service for Grafana 从限量预览转为全面可用，并且可以在托管环境里直接升级到 Grafana Enterprise；二是 Grafana Labs 与 AWS 一起放出了一个专门的 Open Distro for Elasticsearch 数据源插件，把 PPL 这种管道式查询语言带进了 Grafana。读完你会知道这个插件到底服务谁（Amazon ES、Open Distro、OpenSearch 用户）、PPL 和 Elasticsearch DSL 的区别在哪，以及它和此前与 Elastic 合作的那个 Elasticsearch 插件是什么关系。

---

去年 12 月，Amazon Web Services（AWS）与 Grafana Labs 合作，面向一小批客户以预览形式推出了 [Amazon Managed Service for Grafana](https://aws.amazon.com/grafana/)。Amazon Managed Service for Grafana 是一项可伸缩的托管服务，让 AWS 客户可以在 AWS 内、和其他 AWS 服务放在一起，以原生方式运行 Grafana。

现在，任何人都可以注册 Amazon Managed Service for Grafana，并顺畅地[升级到完整的 Grafana Enterprise 体验](https://grafana.com/products/enterprise/aws/?pg=introducing-the-new-open-distro-for-elasticsearch-plugin-for-grafana-also-available-in-amazon-managed-service-for-grafana&plcmt=in-text)。升级后，客户可以通过面向 ServiceNow、Splunk、Snowflake、Datadog、MongoDB、Oracle、New Relic、Dynatrace、Wavefront、SignalFx 和 AppDynamics 的数据源插件把数据汇到一起，从而放大既有的 IT 投入。Grafana Enterprise 客户还能直接获得 Grafana Labs 提供的 24x7x365 专家支持，以及定制化培训和专业服务。

如果你已经在用 Amazon Managed Service for Grafana，可以[在这里开启 Grafana Enterprise 的 30 天试用](https://console.aws.amazon.com/grafana/home/)。

Grafana Labs 与 AWS 合作，还放出了一个新的 [Open Distro for Elasticsearch 数据源插件](https://grafana.com/grafana/plugins/grafana-es-open-distro-datasource/?pg=introducing-the-new-open-distro-for-elasticsearch-plugin-for-grafana-also-available-in-amazon-managed-service-for-grafana&plcmt=in-text)。这个插件面向 Amazon Elasticsearch Service 和 Open Distro for Elasticsearch 的用户——后者是一个以 Apache 2.0 许可发布、并在其上增强了企业级安全、告警、SQL 等能力的 Elasticsearch 发行版。新的 Open Distro for Elasticsearch 插件进一步扩展了 Grafana 的插件生态，就在不久前我们还宣布了与 Elasticsearch 的创造者 [Elastic.co](http://elastic.co) 合作开发的 Grafana Elasticsearch 数据源插件。

> 💡 **译注**：这里 2021 年 4 月的两条产品线值得放在一起看，否则很容易搞混。Elastic 在 2021 年 1 月把 Elasticsearch 和 Kibana 从 Apache 2.0 改成 SSPL/Elastic License 双许可，AWS 随即基于最后一个 Apache 2.0 版本 fork 出 OpenSearch 与 Open Distro for Elasticsearch——它们的目标正是「保持 Apache 2.0 的那些能力」。所以 Grafana 同时有两个 Elasticsearch 插件：一个是与 Elastic 官方合作的通用 Elasticsearch 插件，另一个就是这个面向 Open Distro/Amazon ES 的插件，后者额外支持 PPL。选哪个不取决于哪个更新，而取决于你后端跑的是 Elastic 官方发行版还是 AWS 的 Open Distro/OpenSearch——这决定了你有哪些查询语言可用。

Open Distro for Elasticsearch 插件同样支持 [OpenSearch](https://aws.amazon.com/blogs/opensource/introducing-opensearch/)，并支持 Piped Processing Language（[PPL](https://aws.amazon.com/blogs/big-data/using-pipes-to-explore-discover-and-find-data-in-amazon-es-with-piped-processing-language/)）——这是在 Elasticsearch 里写复杂查询、快速探索和发现数据的一种新方式。作为 Elasticsearch DSL 语句或 JSON 对象查询的替代品，PPL 查询由一组用管道分隔的命令组成。管道让你可以把两个或多个命令串成一条链：前一个命令的输出作为后一个命令的输入。举例来说，你可以先搜索关键字，再把管道左侧命令的结果套用到管道右侧的命令上。

![在 Grafana 中用 Open Distro for Elasticsearch 数据源查询](https://a-us.storyblok.com/f/1022730/5af54078e8/odfe_plugin.png)

> 💡 **译注**：PPL 的意义不在于「又多了一种语法」，而在于它把查询写成了线性的数据流，而不是嵌套的 JSON 树。写成 `source=... | where ... | stats ... | sort ...`，从左到右读就是数据经过的阶段，调错时你只需要盯住某一段管道；而 DSL 的 JSON 一旦嵌套三层（bool → must → nested），改一个过滤条件就得重新理清整个结构。代价是 PPL 的表达能力受限于 Open Distro 提供的命令集，复杂聚合与自定义打分仍得回退到 DSL。顺带一提，这套「管道即数据流」的思路和 Loki 的 LogQL、Splunk 的 SPL 是同一种设计传统。

下面是使用 Elasticsearch 默认示例数据的一条 PPL 查询。这条查询在日志里找出出现过 503 和 404 错误的客户端 IP：

```
source=kibana_sample_data_logs
| fields host, clientip, response, bytes
| where response='503' or response='404'
| stats count() as ip_count, sum(bytes) as sum_bytes by host, response
| rename response as resp_code
| sort - ip_count, + sum_bytes
| eval per_ip_bytes=sum_bytes/ip_count,
double_per_ip_bytes = 2 * per_ip_bytes
```

或者一个简化版：

```
source=kibana_sample_data_logs
| fields host, clientip, response, bytes
| where response='503' or response='404'
| stats count() as ip_count, sum(bytes) as sum_bytes by host, response
```

关于这个 Open Distro for Elasticsearch 插件，你可以[在这里读到更多](https://grafana.com/grafana/plugins/grafana-es-open-distro-datasource/?pg=introducing-the-new-open-distro-for-elasticsearch-plugin-for-grafana-also-available-in-amazon-managed-service-for-grafana&plcmt=in-text)，也可以报名参加 4 月 22 日由 AWS 与 Grafana Labs 联合举办的 [webinar](https://na01.safelinks.protection.outlook.com/?url=https%3A%2F%2Famazon.webex.com%2Famazon%2Fj.php%3FRGID%3Drd8c90792ae5ff3f290ea2995216942e3&data=04%7C01%7C%7Cc568daab8b104cee6f3308d8fe0bb85b%7C84df9e7fe9f640afb435aaaaaaaaaaaa%7C1%7C0%7C637538673572723713%7CUnknown%7CTWFpbGZsb3d8eyJWIjoiMC4wLjAwMDAiLCJQIjoiV2luMzIiLCJBTiI6Ik1haWwiLCJXVCI6Mn0%3D%7C1000&sdata=AmDtnPJKbg6KS43fLnC%2BRdMtLQ%2B7ymPvZrIaSX9%2Fne0%3D&reserved=0)，了解更多关于 Amazon Managed Service for Grafana、Grafana Enterprise 和 Open Distro for Elasticsearch 插件的内容。

---

## 总结

- **这是一次「渠道 + 插件」的组合动作**：Grafana Enterprise 从 AWS 控制台就能开启试用，同时用一个专门的数据源插件覆盖 Open Distro/OpenSearch 这批用户。
- **PPL 是插件真正的卖点**：如果你的团队更习惯 SPL/LogQL 那种管道写法，PPL 能显著降低写 Elasticsearch 查询的门槛；但如果查询里需要复杂聚合或自定义打分，仍然要落回 DSL。
- **两个 Elasticsearch 插件别装错**：跑 Elastic 官方发行版就用与 Elastic 合作的那个插件，跑 Amazon ES / Open Distro / OpenSearch 才需要这个插件。
- **托管不等于功能受限**：Amazon Managed Service for Grafana 里可以升级到完整的 Grafana Enterprise，企业插件和支持都在，不是「阉割版 Grafana」。
- 一句话：AWS 上的 Grafana 用户这一次拿到的是「更多可连的数据源 + 一种更顺手的查询语言」，而不是 Grafana 本身的新能力。
