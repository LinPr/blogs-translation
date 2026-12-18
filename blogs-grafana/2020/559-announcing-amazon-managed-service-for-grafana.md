# 我们与 AWS 的新合作，让 Grafana 用户有了更多选择

> 原文标题：Our new partnership with AWS gives Grafana users more options
> 原文链接：https://grafana.com/blog/announcing-amazon-managed-service-for-grafana/
> 发布日期：2020-12-16

---

## 核心要点

- AWS re:Invent 上，AWS 副总裁兼 CTO Werner Vogels 宣布了 Amazon Managed Service for Grafana——AWS 客户可以在 AWS 内直接运行 Grafana，与其他 AWS 服务并列。
- 官方口径的规模是「我们能看到的」超过 60 万次活跃安装，Grafana 已成为运维仪表盘技术与可观测性的默认前端。
- 双方同时在 Amazon Managed Service for Prometheus 上合作，该服务基于 Cortex 项目构建，用于大规模运行 Prometheus。
- Amazon Managed Service for Grafana 用户可以无缝升级到完整的 Grafana Enterprise，通过数据源插件接入 ServiceNow、Splunk、Snowflake、Datadog 等十余个系统。
- Grafana Labs 自己仍提供完整栈：Grafana Cloud（含 Loki、Prometheus/Graphite、Tempo），以及面向私有环境的 Grafana Enterprise Metrics。

## 导读

这是一篇合作公告，回答的是「Grafana 为什么同时出现在 AWS 托管服务里，又继续以 Grafana Cloud 存在」。结论是定位分工而非冲突：AWS 的托管版解决「客户想在自己的 AWS 账号与服务体系里用 Grafana」，Grafana Labs 负责提供跨数据源的统一视图与升级路径。读完你能理清三条产品线的关系——Amazon Managed Service for Grafana、以 Cortex 为基础的 Amazon Managed Service for Prometheus，以及 Grafana Labs 自家的 Cloud 与 Enterprise Metrics，也能理解 Grafana 商业模式的底层假设：客户要的是「选择与互操作」，而不是被锁进某一家的数据孤岛。

---

今天在 AWS re:Invent 上，[Amazon.com](http://Amazon.com) 副总裁兼 CTO Werner Vogels 博士宣布了 AWS 与 Grafana Labs 的合作，成果就是 [Amazon Managed Service for Grafana](https://grafana.com/go/amazon-managed-service-grafana/?pg=blog&plcmt=body-txt)——一项可扩展的托管服务，为 AWS 客户提供一种原生方式，让他们能在 AWS 内部、与其他所有 AWS 服务并列地直接运行 Grafana。

我们要向整个 Grafana 社区致以大大的感谢。他们不仅用如此多出色的用例启发了我们，还每天都在帮助我们做出更好的软件。目前（我们能看到的）有超过 60 万次 Grafana 活跃安装，它已经成为运维仪表盘技术，以及可观测性的默认前端。

AWS 显然认可我们社区的力量，这项新服务正好回应了其客户对 Grafana 的需求。作为一家公司，我们希望确保 Grafana 能以最合理的方式、在最合理的地方提供给用户。而这最终正是我们与 AWS 合作的核心。

> 💡 **译注**：这里的「选择与互操作」不是公关话术，而是 Grafana 商业模式的支点。Grafana 本身不生产数据，它靠数据源插件把 Prometheus、Loki、Elasticsearch、CloudWatch 等异构后端拉到同一个查询与面板层，因此它越「中立」，能接的后端越多，价值越大。这解释了为什么 Grafana Labs 乐意让 AWS 托管 Grafana：托管版扩大的是 Grafana 这个「统一查询层」的覆盖面，而不是把用户锁进 Grafana Cloud；真正的收入来自 Enterprise 插件、支持与 Cloud 托管，而不是软件许可证。

我们还在 AWS 新的 Amazon Managed Service for Prometheus 上与 AWS 合作，该服务基于 [Cortex](https://grafana.com/oss/cortex/?pg=announcing-amazon-managed-service-for-grafana&plcmt=in-text) 项目构建，用于大规模运行 [Prometheus](https://grafana.com/oss/prometheus/?pg=announcing-amazon-managed-service-for-grafana&plcmt=in-text)。这项服务可以与 Amazon Managed Service for Grafana 互补。在 Grafana Labs 工作的 Cortex 维护者（包括其共同创建者）把他们的专业能力带入这项合作，而我们 staff 中的众多 Prometheus 维护者也在持续塑造这两个项目的方向。这次发布同样证明了社区与开源的力量。

在 Grafana Labs，我们专注于帮助客户在可观测性战略上取得成功。他们看重选择与互操作，这也是 Grafana 可组合的可观测性栈如此受欢迎的原因：它让客户把全部数据汇集起来并理解它们，无论数据存放在哪里。

我们很高兴，使用 Amazon Managed Service for Grafana 的客户可以无缝[升级到完整的 Grafana Enterprise 体验](https://grafana.com/products/aws-enterprise/?pg=announcing-amazon-managed-service-for-grafana&plcmt=in-text)，从而通过 ServiceNow、Splunk、Snowflake、Datadog、MongoDB、Oracle、New Relic、Dynatrace、Wavefront 和 AppDynamics 等数据源插件把数据汇集到一起，放大既有的 IT 投资。Grafana Enterprise 客户可以直接从 Grafana Labs 获得 7×24×365 的专家支持，以及定制化培训与专业服务。

Grafana Labs 也在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=announcing-amazon-managed-service-for-grafana&plcmt=in-text) 上提供完整栈（其中包含用于日志的 [Grafana Loki](https://grafana.com/oss/loki/?pg=announcing-amazon-managed-service-for-grafana&plcmt=in-text)、用于指标的 Prometheus 与 Graphite，以及用于追踪的 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=announcing-amazon-managed-service-for-grafana&plcmt=in-text)）。这套完整且高度集成的方案对大客户和小客户都理想。此外，我们最近还推出了 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=announcing-amazon-managed-service-for-grafana&plcmt=in-text)，它是 Cortex 的增强版本，专为在私有环境中以 Prometheus-as-a-service 的方式运行而设计。

我们铺开这一整套产品，是为了在用户所在的地方与他们相遇。我们期待看到社区接下来把我们带向何方。

---

## 总结

- **托管版是渠道扩张，不是替代**：Amazon Managed Service for Grafana 把 Grafana 送进 AWS 客户的账号与服务体系，Grafana Labs 的 Cloud 与 Enterprise 仍然各司其职。
- **升级路径是设计好的**：托管版可无缝升级到 Grafana Enterprise，卖点是通过十余个企业数据源插件把 ServiceNow、Splunk、Datadog 等系统拉到同一视图。
- **Cortex 是这次合作的隐藏主角**：Amazon Managed Service for Prometheus 基于 Cortex 构建，Grafana Labs 的 Cortex 与 Prometheus 维护者同时影响两个开源项目的走向。
- **60 万活跃安装是生态信号**：这个数字说明 Grafana 已从「画图工具」变成可观测性的默认前端，也解释了云厂商为何愿意把它做成托管服务。
- 一句话：这次合作把「Grafana 作为中立查询与可视化层」的定位，从自建部署推进到了云厂商的原生服务里。
