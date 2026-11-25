# 把数据中心可观测性带入云原生世界

> 原文标题：Bringing data center observability into the cloud native world
> 原文链接：https://www.cncf.io/blog/2025/11/04/bringing-data-center-observability-into-the-cloud-native-world/
> 发布日期：2025-11-04

---

## 核心要点

- 云原生可观测性的盲区在物理层：应用、容器、微服务的指标齐全，但服务器、存储、网络的遥测往往锁在厂商私有平台里，无法和应用信号关联。
- 打通的核心是 OpenTelemetry Collector——用 SNMP、Redfish 等既有协议采集硬件数据，标准化成统一格式后与应用信号走同一条管道。
- 落地栈是开放组合：指标进 Prometheus，日志进 OpenSearch，看板用 Perses 或 Grafana OSS，不绑定单一厂商。
- 规模按需分档：小环境采集器直连存储；大环境用 Kafka 做缓冲削峰；需要长期留存时用 Flink 把日志写成 Parquet 放对象存储，兼顾成本与可审计性。
- 收益是可验证的因果关联：一个网络异常可以和某个 Kubernetes 服务的延迟对上，一个存储故障可以直接关联到应用错误率。
- 巴西联邦区立法议会 CLDF 已把这套框架从概念推进到生产，并因此保持了对自身可观测性数据的完整所有权。

## 导读

这篇文章要回答的是：当所有人都在谈应用侧可观测性时，承载这些应用的物理数据中心为什么成了盲区，以及怎么把它接进同一条管道。作者的判断很明确——硬件侧不缺数据，缺的是「和应用信号同一个格式、同一套存储、同一块看板」，所以解法不是新建一套监控系统，而是把 SNMP、Redfish 这类既有采集手段收敛到 OpenTelemetry Collector 上。文章给出了完整的技术选型（Prometheus + OpenSearch + Perses/Grafana OSS）与按规模分档的演进路径（Kafka 削峰、Flink + Parquet 长期留存），并解释了为什么「自己拥有遥测数据」在主权与合规语境下已从偏好变成硬性要求。读完你能直接对着这套组件清单排一个落地方案，也能理解它的价值不只是多几个硬件仪表盘，而是让跨层因果关联成为可能。

---

提到云原生可观测性，讨论通常围绕应用、容器和微服务展开。但在这些层之下，还有一个同样关键的基础：物理数据中心。服务器、存储系统和网络最终承载着每一个工作负载，然而这些系统产生的遥测数据往往被困在各自的孤岛里，与团队日常依赖的云原生工具彼此隔绝。

这种割裂造成了盲区。它意味着运维可以对应用行为有细致入微的洞察，对底下硬件的了解却少得多。当问题出现时，这道鸿沟会拖慢排查，让人难以在整条栈上把因果连起来。简言之，可观测性的故事仍然是不完整的。

在 KubeCon + CloudNativeCon North America 2025 上，Dash0 首席开发者关系工程师 Julia Furst Morgado 与 CLDF 首席 SRE Pedro Célestin 将探讨如何弥合这道鸿沟。[我们的演讲](https://kccncna2025.sched.com/event/27FXU/integrating-data-center-observability-into-cloud-native-environment-pedro-celestin-cldf-julia-furst-morgado-veeam)会展示开源工具与标准如何把数据中心遥测带入云原生系统已经在用的同一条管道，从而形成从硬件到应用的统一视图。

### 历史遗留的割裂

今天大多数数据中心仍然通过厂商私有平台来监控。这些工具在自己的生态里工作良好，却很少能干净地接入云原生可观测性栈。结果就是一堆数据孤岛拼凑在一起，既限制了灵活性，也模糊了基础设施与工作负载之间的关系。

基础设施团队盯着硬件看板，应用团队关注 Kubernetes 指标——这是同一个故事的两面，却用不同的语言讲述。缺少共享上下文，组织就难以定位根因、做端到端性能优化，也难以应用那些依赖关联数据的预测性分析。

### 一条开放的路径

我们要讨论的框架用一个开放、厂商中立的管道取代这种碎片化。核心是 OpenTelemetry Collector，它把多样的信号标准化成一致的格式。硬件数据通过 SNMP、Redfish 等成熟协议采集，再由 exporter 与 collector 送入更广泛的可观测性流。此后，指标落到 Prometheus 做时序分析，日志在 OpenSearch 中建立索引，看板则用 Perses 或 Grafana OSS 这类工具搭建。最终得到一个共享环境，应用遥测与基础设施遥测共存其中，从而实现此前无法企及的关联与分析。

下图示意这条管道的组成：

{{< figure src="/images/posts/cncf/1341-bringing-data-center-observability-into-the-cloud-native-world/01-pipeline.svg"
    caption="硬件遥测经 Collector 标准化后与应用信号分流进 Prometheus、OpenSearch 与看板层，三条支路共用同一套语义。" >}}

这条管道可以扩展、也可以裁剪。对小环境而言，从采集器到存储的直接路径通常就够用。更大的部署则受益于用 Kafka 做缓冲，既提升韧性也把峰值抹平。当长期留存是关键需求时，可以用 Flink 把日志流式写成 Parquet 文件存到对象存储，既让成本可控，又保证可审计性。

> 💡 **译注**：为什么中间要插一层 Kafka，而不是让 Collector 直接写存储？因为硬件侧的采集节奏和存储侧的写入能力往往不匹配——SNMP 轮询是定时的、每次可能拉回成批的接口计数器，而存储的写入带宽在业务高峰会被挤压。Kafka 在这里承担的不是「消息队列」的角色，而是**背压缓冲**：Collector 可以放心地按采集周期投递，存储短时变慢也不会丢数据，只是滞后。代价是多了一个需要运维的组件，所以小环境不划算。

下图对比两种规模形态的取舍：

{{< figure src="/images/posts/cncf/1341-bringing-data-center-observability-into-the-cloud-native-world/02-scale.svg"
    caption="小规模直连胜在组件少，大规模引入 Kafka 与 Flink 换取削峰能力和长期低成本留存。" >}}

> 💡 **译注**：用 Flink 把日志写成 Parquet 再放对象存储，本质上是在做「冷热分层」：OpenSearch 负责最近一段时间的高频检索，Parquet + 对象存储负责长期的、以审计和回溯为目的的查询。Parquet 是列式格式，压缩率高、按列扫描成本低，所以同样的日志量在对象存储上的单价远低于留在索引引擎里。这也是为什么文中把「成本可控」和「可审计」放在同一句里——它同时解决了两个约束。

### 为什么是现在

整个行业正在向开放、厂商无关的可观测性迁移。硬件厂商开始为 OpenTelemetry 增加原生支持——它是 CNCF 中最活跃的项目之一，如今已被[企业与政府机构共同采纳](https://opentelemetry.io/ecosystem/adopters/)。[NeoNephos Foundation](https://neonephos.org/) 这样的倡议则凸显出可观测性、主权与开源原则正在交汇。

影响是深远的。数据中心里的一个网络异常，现在可以与某个 Kubernetes 服务的延迟关联起来；一个存储故障可以直接对应到应用错误率。把这些视图放在一起，团队响应更快、停机更少、资源决策更明智。

### CLDF：从理论到实践

在 *Câmara Legislativa do Distrito Federal（CLDF）*——巴西联邦区的立法议会，这套开放框架已经从概念走到了生产。CLDF 作为地方议会，负责区域立法与监督，其数字服务必须保持可靠与安全。

通过采用与 CNCF 对齐的开源工具，CLDF 统一了数据中心与云原生系统的可观测性，打破了硬件监控与应用信号之间的孤岛。这一转变加快了排查速度，也确保该机构对自身可观测性数据保持完整的所有权——这对公众信任而言是硬性要求。

### 更大的图景

归根结底，这不只是技术问题，而是控制权与清晰度的问题。开放的可观测性管道让组织拥有自己的遥测数据、保持敏捷，并让分析策略与自身优先级对齐。它们也让组织接入开源社区的集体创新——这个社区持续拓展现代可观测性的边界，其速度是任何单一厂商都无法企及的。

把数据中心视为可观测性织物的一部分，能让讨论超越工具层面，转向对数字系统如何运行与演进的更完整理解。

### 在 KubeCon + CloudNativeCon North America 2025 与我们相会！

想了解更多这个话题，欢迎来我们的 [KubeCon + CloudNativeCon 演讲](https://kccncna2025.sched.com/event/27FXU/integrating-data-center-observability-into-cloud-native-environment-pedro-celestin-cldf-julia-furst-morgado-veeam)！我们会更深入地拆解这个框架、分享架构模式，并讨论真实世界中的影响。

**Integrating data center observability into cloud native environment**

- 2025 年 11 月 11 日，星期二
- 17:00 – 17:30 EST

**讲者：**

Julia Furst Morgado，Dash0 首席开发者关系工程师

Pedro Célestin，CLDF 首席 SRE

---

## 总结

1. **盲区的成因不是缺数据，是缺统一格式。** 硬件侧的数据一直在，只是躺在厂商私有平台里；Collector 的作用是把它们翻译成和应用信号同一种语言，关联才成为可能。
2. **选型原则是「不换采集手段，只换汇聚方式」。** SNMP、Redfish 都是现成的，改造点在汇聚层——这正是这套方案能在受监管、不能随便装 agent 的环境里落地的原因。
3. **规模决定要不要加缓冲层。** 小环境直连，大环境上 Kafka 削峰，需要长期留存再引入 Flink + Parquet；三层是按压力和留存期限递进加的，不是必须全套。
4. **驱动因素是主权与合规，不只是技术偏好。** 硬件厂商原生支持 OpenTelemetry、政府机构要求数据自主，这两股力量让「开放管道」从可选方案变成了默认选项。
5. **可验证的收益是跨层因果。** 网络异常 ↔ 服务延迟、存储故障 ↔ 应用错误率，这类关联在割裂的栈里做不到，在统一管道里是自然结果。
