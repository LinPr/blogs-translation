# Grafana Enterprise Logs 发布：Grafana Enterprise Stack 一体化可观测性方案的核心组件

> 原文标题：Introducing Grafana Enterprise Logs, a core part of the Grafana Enterprise Stack integrated observability solution
> 原文链接：https://grafana.com/blog/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/
> 发布日期：2021-02-18

---

## 核心要点

- Grafana Labs 发布 Grafana Enterprise Logs（GEL），由 Loki 的开源维护者基于 Loki 构建，补齐企业自管理日志场景。
- Grafana Enterprise Stack 至此由三块组成：Grafana Enterprise、Grafana Enterprise Metrics、Grafana Enterprise Logs。
- Loki 只索引日志的元数据而非日志行本身，因此又快又便宜、可扩展；并与 Prometheus 共用服务发现，保证日志与指标的标签一致。
- GEL 提供可脚本化的 REST API 与内置 Grafana 界面来管理实例、访问策略和 token 生成，可直接对接已有的 OIDC 认证提供方。
- GEL 与开源 Loki 的功能集 100% 兼容，企业特性是在 Loki 之上叠加，不削弱上游开源项目。
- 面向「不能把日志放到云上」的企业提供本地部署方案，附带支持、培训与咨询。

## 导读

这是一篇产品发布公告，回答的是「企业已经有日志方案了，为什么还要 Grafana Enterprise Logs」。它的核心论点是：日志方案的瓶颈往往不在存储能力，而在访问控制、合规与成本——尤其当业务规模上来、日志量爆炸之后。读完之后你会知道 GEL 补的是 Loki 开源版没有的那几块（权限、token、OIDC、支持承诺），以及它在 Grafana Enterprise Stack 里的位置。

---

今天，我们发布一款新产品：[Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)。它由用于云原生日志聚合的开源项目 [Grafana Loki](https://grafana.com/oss/loki/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text) 驱动，由该项目的维护者构建，为我们不断壮大的、面向企业的自管理可观测性栈添上了令人兴奋的一块。

我们一体化的 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text) 现在包含：

- **[Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)**：Grafana 的增强版，包含企业功能、支持服务，以及针对 Splunk、New Relic、MongoDB、ServiceNow、Oracle 和 Snowflake 等其他商业工具的数据源插件。
- **[Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)**：一个无限扩展、兼容 Prometheus 的指标系统，面向大型组织设计，使用和维护都很简单。
- **[Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)**。

**注意：** 我们也在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text) 提供完全托管的全栈方案，它的[免费套餐包含 10K 条 Prometheus 指标序列和 50GB 日志](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)。

日志是现代可观测性栈的关键支柱之一。向云原生和微服务架构的迁移，带来了日志量的爆炸式增长。日志虽然很有价值，但我们经常从企业客户那里听到：随着业务规模扩大，其他日志方案会变得贵到无法承受，而且不能与指标原生集成。

开源的 Loki 项目解决了这些问题——自[我们在 2018 年发布它](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)以来，它的人气一路飙升。Loki 只索引日志周边的元数据，而不索引日志行本身，这让它成为一个快速、高性价比且高度可扩展的方案。通过使用与 Prometheus 相同的服务发现，Loki 能保证你的日志与指标拥有一致的标签——这让你可以在指标与日志之间无缝切换，保留上下文、节省时间。Loki 把所有东西都存在常见的对象存储里，依赖最少，运维也因此简化。

但企业往往需要额外功能，包括访问控制、赔偿条款与支持保证，才能推动更广泛的采用。许多公司不能把日志放在云上，需要本地部署方案。

这就是 Grafana Enterprise Logs 的用武之地。

> 💡 **译注**：为什么「只索引元数据」能决定一套日志方案的成本曲线？因为倒排索引的规模取决于标签（label）的基数，而不是日志条数——日志正文只进压缩后的 chunk，索引大小因此几乎与写入量脱钩，而对象存储又比块存储便宜一个数量级。这和 Elasticsearch 那类「为每行建立全文索引」的路线是根本性的分歧：后者查询灵活但索引随数据线性膨胀。代价是 Loki 的查询本质上是「按标签缩小范围 + 对 chunk 做 grep」，复杂全文检索会更慢，这也是企业版需要用其它手段（比如分片与配额）来兜住查询成本的原因。

## 介绍 Grafana Enterprise Logs

Grafana Enterprise Logs 建立在一套独特的日志索引、存储与管理控制方法之上，让公司能够安全地大规模运行它。组织里的每个人都能访问到与自己相关的全部日志数据；而有特定安全策略或身处受监管行业的公司，可以利用内置的 Grafana 界面轻松管理权限与设置，把资源授予需要的人，同时不牺牲成本。

### 需要日志的人都能拿到日志

为了控制成本，公司往往需要对日志施加严格的配额。Grafana Enterprise Logs 让保留大量日志数据以备将来查阅这件事变得划算，同时又能吸收摄取量的巨大尖峰。

那些必须限制机密信息访问权限的企业，需要强制执行策略，禁止开发者访问某些日志。Grafana Enterprise Logs 默认就是安全的，并且同时提供可脚本化的 REST API 和内置 Grafana 界面，让管理员可以轻松管理实例、访问策略和 token 生成。这些能力与 Grafana Enterprise 的数据源权限相结合，确保用户和用户组只能看到他们有权查看的日志。此外，GEL 可以直接对接已有的 OIDC 认证提供方，把你的认证集中在一处。

### 可组合的日志

Grafana Enterprise Logs 与你的技术栈并存，这意味着如果你已经有日志工具，不需要把它们拆掉或替换掉。

同样，它用起来很简单，所以不必担心只能从其他大型组织招人，也不必害怕新来的工程师对你选的工具没有经验。Loki 的 LogQL 在语法上也与 Prometheus 的 PromQL 相似，这意味着熟悉 Prometheus 的团队不必再学一门全新的查询语言。

### 指标与日志的关联

传统方案诞生于 Prometheus 成为云原生与 Kubernetes 事实标准开源指标监控方案之前。由于 Prometheus 的查询语言和数据模型与 Elasticsearch、Splunk 等方案差别很大，把指标和日志关联起来会更困难。

理解所有相关数据——以及它们之间的关系——很重要。Grafana Enterprise Logs 提供了对 Prometheus 标签模型的集成，让指标与日志之间的切换毫不费力，因此与 Kubernetes、Prometheus 以及在 Grafana 里的可视化非常契合。

### 支持

使用 Grafana Enterprise Logs，团队可以获得由 Grafana Labs 团队（包括 Loki 的创造者与维护者）提供的支持、培训和咨询。组织在落地 Loki 和 Grafana Enterprise Logs 过程中需要的任何事情，我们都会帮忙。

### 对开源的承诺

Grafana Enterprise Logs 与开源 Loki 已有的功能集 100% 兼容。它在 Loki 已有能力之上构建，增加专为企业定制的特性，这些特性是对开源项目的补充，绝不削弱开源项目。Grafana Labs 团队承诺持续改进并为上游 Loki 增加新功能，并将继续主导这个开源项目的开发。

> 💡 **译注**：这段「100% 兼容 + 不削弱上游」是商业开源公司必须明确表态的地方。Grafana Labs 的模式是 open core：核心能力留在 Apache 2.0 的 Loki 里，企业版只叠加多租户权限、审计、支持这类「组织级」需求。真正的风险不是功能分割，而是上游被掏空——一旦社区认为开源版是「试用装」，贡献就会流向别处。所以「继续主导上游开发」既是承诺，也是这类公司维持生态位的前提。

## 进一步了解 Grafana Enterprise Logs

我们将在 3 月 18 日一场一小时的网络研讨会上深入介绍 Grafana Enterprise Logs。[现在注册「Grafana Enterprise Logs: Logging with security and scale」](https://grafana.com/go/webinar/grafana-enterprise-logs-logging-with-security-and-scale?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)。

你也可以[在文档里进一步了解 Grafana Enterprise Logs](https://grafana.com/docs/enterprise-logs/latest/?pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)；如果想试用，[联系我们](https://grafana.com/contact?about=grafana-enterprise-logs&pg=introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution&plcmt=in-text)！

---

## 总结

- **GEL 补的是「组织能力」而不是「查询能力」**：存储与查询仍由 Loki 负责，企业版增加的是实例管理、访问策略、token 签发、OIDC 对接与支持承诺——这些恰恰是采购流程里绕不过去的项。
- **它与开源版的边界是明确的**：功能集 100% 兼容，企业特性叠加在 Loki 之上；这意味着你可以先在开源版验证查询与运维模式，再决定是否购买。
- **成本论证的关键在索引模型**：只索引元数据 + 对象存储，使存储成本与日志行数脱钩；但查询侧依赖标签选择器，标签设计糟糕时省下的钱会从查询性能上加倍还回去。
- **场景是「日志不能出机房」的企业**：受监管行业、有本地化要求、或有既有日志工具需要共存的组织，是这套自管理方案的目标用户；不想自运维的则应看 Grafana Cloud。
- 一句话：这是 Grafana 把 Loki 从一个优秀开源项目，包装成能过企业采购与合规审查的产品。
