# 宣布 OpenReports：标准化的 Kubernetes 报告

> 原文标题：Announcing OpenReports: Standardized Kubernetes Reporting
> 原文链接：https://www.cncf.io/blog/2025/05/06/announcing-openreports-standardized-kubernetes-reporting/
> 发布日期：2025-05-06

---

## 核心要点

- OpenReports 要给「任意 Kubernetes 工具产出的评估结果」定一套统一、厂商中立的报告 API，策略引擎、扫描器、控制器都可以当生产者，灵感直接来自 OpenTelemetry 对可观测性信号的标准化。
- 这套 API 最早由 Kubernetes Policy Working Group 开发，如今独立成项目，交付物包括 CRD（集群级与命名空间级）、Web 控制台、Reports Routing Service 和 API Aggregation Service。
- 当前痛点是报告碎片化：每个引擎自带一套报告机制和集成点，跨集群的合规全景、违规与系统事件的关联、自动化审计都需要大量定制开发。
- 生态已有 8 个生产者（Falco、Kyverno、Trivy Operator、Kubewarden、jsPolicy、Netchecks、Image Scanner、Tracee Adapter）和 5 个消费者（Fairwinds Insights、Kyverno Policy Reporter、Lula、Nirmata Control Hub、Open Cluster Management）。
- API Aggregation Service 把报告移出 etcd、存进独立数据库，用于报告量大或负载繁忙的集群——etcd 的写入放大扛不住高频报告。
- 项目目前还不是 CNCF 项目，计划在工具全部集成后提交沙箱申请。

## 导读

Kubernetes 生态里的合规与安全工具并不缺，缺的是让它们的结论能互相读懂的一层。OpenReports 想做的正是这一层：用一个通用数据模型描述「谁在什么资源上、按什么规则、得出了什么结论」，让 Falco 的运行时告警和 Kyverno 的策略违规能进同一张表、走同一条导出链路。文章交代了项目的来历（Kubernetes Policy Working Group 的产物）、它提供的四类交付物、已有的生产者与消费者清单，以及为什么作者把它类比成 OpenTelemetry。读完你能判断自己的策略工具链是否值得接这个标准，以及这套东西在多大集群上才需要额外的聚合服务。

---

Kubernetes 生态虽然强大，但工具散落各处。随着组织扩大部署规模，确保合规与安全变得至关重要。可是，你怎么有效地跨多种工具追踪并汇报 Kubernetes 的策略与扫描结果？

**OpenReports（<https://openreports.io/>）** 登场。这是一个很新但潜力巨大的项目，目标是标准化报告，灵感来自 OpenTelemetry 的成功。

OpenReports 的设计目标是捕获、关联并导出任意 Kubernetes 工具的评估结果——策略引擎、扫描器，或任何愿意产出报告的控制器。这是 OpenReports 的核心愿景：项目希望提供一套统一的 API 和工具，用标准化、厂商中立的格式生产与消费报告。

OpenReports API 最初由 [Kubernetes Policy Working Group](https://github.com/kubernetes/community/blob/master/wg-policy/README.md) 开发，现在已独立成单独的项目。

**挑战：报告碎片化**

目前 Kubernetes 里的报告是碎片化的。每个策略引擎、扫描器或控制器往往有自己的报告机制和集成点。这给以下方面带来了明显困难：

- **集中可见性**：想要获得跨多个集群的策略合规全景视图很困难。
- **关联与分析**：把策略违规与其他系统事件关联起来很麻烦。
- **自动化与审计**：自动化合规报告与审计轨迹需要大量定制集成。

**OpenReports：统一的做法**

OpenReports 通过提供以下能力来应对这些挑战：

- **标准化数据模型**：一套通用数据模型，用于表示评估结果，包含名称、资源详情、评估状态和相关元数据。
- **收集与聚合**：提供机制，从不同引擎收集报告并聚合到中央仓库。
- **导出与集成**：标准化导出格式（例如 JSON、Prometheus metrics），并与主流监控和日志系统（例如 Prometheus、Elasticsearch、Grafana）集成。

**OpenReports 提供什么**

OpenReports 项目提供一个 Kubernetes Custom Resource Definition（CRD）和若干用于管理报告的工具：

- **OpenReports API**：集群级与命名空间级的报告资源。
- **Web Console**：用于查看报告的 Web UI。
- **Reports Routing Service**：把报告路由到各种通知目标的服务，例如 Slack、Teams、ElasticSearch 等。
- **API Aggregation Service**：把报告存到独立数据库以卸载 etcd 压力的服务。当集群较大或较繁忙、可能产生大量报告时，这一服务是必需的。

> 💡 **译注**：为什么要把报告从 etcd 里挪出去？Kubernetes 的所有 API 对象都落在 etcd，而 etcd 对写入敏感——每写一次都要在 Raft 里复制并落盘，还要保留历史 revision。报告类对象的特点是「数量随扫描频率线性增长、几乎不被修改、读多写多」，把它塞进 etcd 会跟 Pod、Service 这些核心对象抢写入带宽。API Aggregation Service 用聚合 API 把这类对象接到独立数据库上，etcd 只留一份 API 注册信息，这才让「每几分钟全集群扫一遍」变得可行。

**报告生产者与消费者**

OpenReports 虽然是个新项目，但这套 API 已由 Kubernetes Policy Working Group 维护了数年，生产者与消费者都已存在。以下是当前清单：

**报告生产者：**

- [Falco](https://github.com/falcosecurity/falcosidekick/blob/master/outputs/policyreport.go)
- [Image Scanner](https://github.com/statnett/image-scanner-operator)
- [jsPolicy](https://github.com/loft-sh/jspolicy/)
- [Kyverno](https://kyverno.io/docs/policy-reports/)
- [Netchecks](https://docs.netchecks.io/)
- [Tracee Adapter](https://github.com/fjogeleit/tracee-polr-adapter)
- [Trivy Operator](https://aquasecurity.github.io/trivy-operator/v0.15.1/tutorials/integrations/policy-reporter/)
- [Kubewarden](https://docs.kubewarden.io/explanations/audit-scanner/policy-reports)

**报告消费者：**

- [Fairwinds Insights](https://fairwinds.com/insights)
- [Kyverno Policy Reporter](https://kyverno.github.io/policy-reporter/)
- [Lula](https://github.com/defenseunicorns/lula)
- [Nirmata Control Hub](https://nirmata.com/nirmata-control-hub/)
- [Open Cluster Management](https://open-cluster-management.io/)

{{< figure src="/images/posts/cncf/1205-announcing-openreports-standardized-kubernetes-reporting/01-report-pipeline.svg"
    caption="报告链路：各类策略引擎、扫描器、运行时安全工具作为生产者写入统一的 Report 对象，Web Console、Reports Routing Service 与下游分析工具作为消费者只读这一种格式。" >}}

**为什么 OpenReports 说得通**

拿 OpenTelemetry 作对比是恰当的。正如 OpenTelemetry 标准化了可观测性信号（traces、metrics、logs），OpenReports 想标准化策略报告。这带来几项关键优势：

- **厂商中立**：OpenReports 被设计为厂商中立，确保不同策略引擎与报告工具之间可以互操作。
- **社区驱动**：作为一个 CNCF 沙箱项目（希望如此——计划在工具全部集成后提交申请！），OpenReports 将受益于社区贡献与协作。
- **可扩展性与性能**：项目面向大规模 Kubernetes 部署和高报告量设计。
- **集成简化**：标准化格式与集成点，简化了把策略报告接入既有监控与日志工作流的成本。

**Kubernetes 合规的未来**

OpenReports 有潜力通过提供统一、标准化的策略报告方式，改变 Kubernetes 合规的玩法。通过简化策略与控制器评估结果的收集、分析和汇报，OpenReports 让组织能构建更安全、更合规的 Kubernetes 环境。

随着 Kubernetes 生态继续演进，像 OpenReports 这类项目对于让安全与合规保持优先地位至关重要。如果你对 Kubernetes 策略管理与报告有热情，可以考虑为这个令人兴奋的项目做贡献。Kubernetes 合规的未来，很可能就取决于此。

**参与方式：**

- 访问 OpenReports 网站：<https://openreports.io/>
- 在 GitHub 上浏览项目：<https://github.com/openreports>
- 加入社区讨论：<https://cloud-native.slack.com/archives/C08JH5223A6>

请持续关注 OpenReports 的更多进展，它正在朝着「标准化 Kubernetes 策略报告」的目标前进。

---

## 总结

- **它标准化的不是「怎么扫」，而是「怎么记」**。OpenReports 不规定扫描器如何实现、策略怎么写，只规定评估结果长什么样、怎么被收集与导出。这跟 OpenTelemetry 只标准化信号格式、不管各家 SDK 内部实现是同一个思路。
- **迁移成本低是关键优势**。API 在 Policy Working Group 下已存在多年，Kyverno、Trivy Operator、Kubewarden 等工具早就在产出这份格式的报告，接入方不需要重写引擎，多数情况只需要部署消费者侧组件。
- **四类组件按需选**：单集群小规模只要 CRD 加一个查看界面；要发通知上 Reports Routing Service；报告量大到影响 etcd 才需要 API Aggregation Service。别一上来就把四件套全装上。
- **边界要清楚**：它是「报告的汇聚层」，不是策略执行层，也不替代 SIEM。跨集群、跨云的长周期审计仍需外接到 Elasticsearch、对象存储或专门的合规平台。
- **项目阶段仍需观察**：CNCF 沙箱申请尚未提交，路线图、治理与长期维护者构成都还在形成中；把它当作生产依赖前，建议先评估治理成熟度，而不是只看功能清单。
