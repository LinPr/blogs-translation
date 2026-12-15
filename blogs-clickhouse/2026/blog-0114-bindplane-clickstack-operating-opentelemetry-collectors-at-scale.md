# Bindplane + ClickStack：规模化运维 OpenTelemetry Collector

> 原文标题：Bindplane + ClickStack: Operating OpenTelemetry collectors at scale
> 原文链接：https://clickhouse.com/blog/bindplane-clickstack-operating-opentelemetry-collectors-at-scale
> 发布日期：2026-01-08

---

## 核心要点

- ClickStack 已被验证可支撑极端规模：客户以 **GB/s** 级别摄入遥测、在 ClickHouse 中存下**数百 PB**，此时瓶颈不再是查询性能或存储效率，而是**可靠地运维 OpenTelemetry Collector 集群**。
- 规模化的典型形态是「贴近应用的 agent 模式 Collector + 集中式 gateway 模式 Collector」，但集群一大，部署变慢、配置漂移、升级风险、排障靠猜都会出现；由于 ClickHouse 的写入能力直接随 Collector 数量线性扩展，**Collector 管理会成为瓶颈**。
- Bindplane 管理规模从数千到**超过 100 万个** OpenTelemetry Collector，提供可视化配置编辑与一键安全发布、pipeline 智能建议、实时过滤 / 采样 / 富化 / 降数据量，以及 **80+ 数据源、40+ 目的地**。
- 集成后 ClickStack 成为 Bindplane 的**原生目的地**，不需要自己写 exporter 或手搓配置；支持自动资源检测与富化、同一份遥测 fan-out 到 ClickStack 与 SIEM 等多处，以及 Collector 健康度 / 吞吐的端到端可见性。
- 接入只需 6 步：在 Bindplane 的 **Library → Add Destination → ClickStack** 填连接信息与 API ingestion key，再建 configuration 并 rollout；两个产品分工是 ClickStack 管「摄入、存储、快速分析」，Bindplane 管「Collector 集群的运维复杂度」。

## 导读

当可观测性数据量涨到每秒数 GB、存储到数百 PB 时，问题会从「数据库快不快」变成「几千个 Collector 怎么管」。ClickHouse 的写入吞吐直接随上报数据的 Collector 数量线性增长，于是 Collector 集群的部署、配置一致性、升级和排障就成了整条链路的天花板。这篇文章介绍 Bindplane 与 ClickStack 的集成：Bindplane 负责集中编排和管理 Collector 舰队，ClickStack 专注自己擅长的摄入、存储与查询。读完你会知道这套组合解决的是哪一类具体痛点、集成带来了哪些能力，以及从零接通的完整操作步骤。

---

## 引言

ClickStack 已经证明自己能够在[可观测性规模的极端尽头运行](https://clickhouse.com/blog/netflix-petabyte-scale-logging)。客户以每秒数 GB 的速度摄入遥测数据，在 ClickHouse 中存储数百 PB。到了这个量级，难题往往不再是查询性能或存储效率，而是[运维支撑这套系统所需的 OpenTelemetry Collector 舰队](https://bindplane.com/solutions)。

要到达那样的摄入量，通常意味着在靠近应用负载的地方运行大量 agent 模式的 Collector，并把遥测数据经由集中式的 gateway 模式 Collector 转发。舰队越大，运维开销也越大：部署变慢、配置漂移悄悄出现、升级风险变高，排障在数千个 Collector 之间变成了猜谜。由于 ClickHouse 的摄入能力直接随推送数据的 Collector 数量扩展，**Collector 管理很快成为瓶颈**。

这正是 [Bindplane](https://bindplane.com/) + [ClickStack](https://clickhouse.com/use-cases/observability) 集成要解决的问题。它把 ClickStack 已被验证的摄入与分析性能，与集中式、OpenTelemetry 原生的 Collector 管理结合起来。**目标很简单：让规模化运行 ClickStack 更容易，而不必把 Collector 管理变成一份全职工作。**

![Bindplane + ClickStack](https://clickhouse.com/uploads/bindplane_clickhouse_ef2016a24c.png)

## 什么是 ClickStack？

ClickStack 是一个云原生可观测性栈，以 ClickHouse 为底座，为日志、指标、trace 提供高性能的存储与查询。它面向的是要处理大规模遥测与高基数数据的团队——在这些场景下，传统可观测性平台要么撑不住，要么成本高得离谱。

ClickStack 聚焦水平可扩展性、高效压缩与可预期的查询性能，即使数据量增长到 PB 级也是如此。它常用于日志分析、运行监控，以及对生产系统做深度排查——这些场景里，摄入速率和保留期是真正要紧的东西。

ClickStack 由以下部分组成：

* **HyperDX UI**，一个专门为探索与可视化可观测性数据而构建的前端
* **一个定制的 OpenTelemetry Collector**，对日志、指标、trace 带有明确的 schema 约定
* **ClickHouse**，整个栈核心的高性能分析数据库

[在 YouTube 上观看](https://youtube.com/watch?v=WBe7ZwTRWuQ)

---

## 了解 ClickStack

探索这个由 ClickHouse 驱动、为规模化 OpenTelemetry 打造的开源可观测性栈。

[开始使用](https://clickhouse.com/use-cases/observability?loc=blog-cta-33-learn-about-clickstack-get-started&utm_blogctaid=33)

---

## 什么是 Bindplane？

[Bindplane](https://bindplane.com/) 是一个 OpenTelemetry 原生的遥测流水线，专门用来[解决遥测的运维侧问题](https://bindplane.com/use-case-demo)。OpenTelemetry 标准化了数据如何被采集与传输，但它并不解决「如何安全、一致地管理数千个 Collector」这件事。这正是 Bindplane 填补的空白。

Bindplane 让你能够从任意数据源采集、加工、路由指标、日志和 trace 到任意目的地，同时为 Collector 的配置方式、部署方式和升级方式提供集中控制。

Bindplane 提供：

* 对数千到超过一百万个 OpenTelemetry Collector 的集中管理
* 可视化配置编辑，以及安全的一键发布
* pipeline 智能与 processor 推荐
* 实时过滤、采样、富化与数据降量
* 覆盖可观测性与安全领域的 80+ 数据源与 40+ 目的地
* 厂商中立、对 BYOC 友好的整条遥测流水线控制能力

它面向的是这样的团队：遥测数据横跨云上、混合与本地环境，需要扩展但不能失去控制。

## 为什么把 Bindplane 和 ClickStack 一起用？

ClickStack 解决的是可观测性的**数据问题**——用集成好的 UI 应对高基数、快速聚合和低延迟查询这些经典挑战。而规模化地运维可观测性，会引入另一组**运维挑战**。

> 在规模化场景下，可观测性既是数据问题，也同样是运维问题。

ClickStack 在极端摄入量与存储量上已被验证，客户每秒推送数 GB 数据、管理数百 PB 数据。但要达到这些量级，需要大量分布在边缘环境和集中式网关上的 agent 舰队。舰队一变大，部署、配置、升级和一致性很快就变成沉重负担。

> 💡 **译注**：为什么 Collector 的管理成本会在这个量级上压过数据库？因为有状态组件的规模问题通常能靠「加机器、加副本、分区」吸收，扩容是可以买来的；而 Collector 是无状态但**数量众多**的部署单元，每一个都要有配置、版本、凭据和健康检查。一百个 Collector 意味着同一条配置变更要正确落到一百个地方，任何一次手工改配置都可能让某个实例的数据悄悄走错目的地。所以这里的「运维」不是修辞，而是真实的变更管理与一致性成本。

Bindplane 通过集中化的 agent 编排与 pipeline 管理来应对这一挑战。它简化了发布与日常运维，让可靠地在企业规模上运行 ClickStack 变得容易得多。这份价值对今天自己管理 agent 的开源用户同样成立，对工作负载持续增长、需要企业级控制能力的 ClickHouse Cloud 用户也是如此。

## Bindplane 现在可以与 ClickStack 协作了

借助这次集成，Bindplane 可以按照 OpenTelemetry 标准采集、转换遥测数据并路由到 ClickStack。在集中管理的遥测流水线里，ClickStack 成了一等公民式的目的地。

这带来：

* **简单的接入**：使用 Bindplane 原生的 ClickStack 目的地——不需要自定义 exporter，也不需要手工搭建配置
* **自动的资源检测与富化**：数据到达 ClickStack 之前，一致地完成资源属性检测与富化
* **扇出路由**：同一份遥测流可以同时送往 ClickStack 以及其他的可观测性或 SIEM 平台
* **完整的流水线可见性**：包括 Collector 健康度、吞吐量和端到端性能

在规模化场景下，ClickHouse 的表现取决于喂给它的 Collector 有多可靠。Bindplane 把大规模舰队上的 Collector 编排集中起来，让部署、配置变更和升级在摄入量增长时更容易运维。这对那些自建 Collector 舰队、并且随着 ClickStack 部署扩大而需要企业级 Collector 管理的用户尤为重要。

对把 Bindplane 与 ClickStack 双双嵌入更广阔的 OpenTelemetry 生态而言，这是重要的一步。

## 试用 Bindplane + ClickStack

按以下步骤上手：

1. 登录你的 Bindplane 账号
2. 进入 **Library**
3. 点击 **Add Destination**
4. 从列表中选择 **ClickStack**
5. 完成认证并**配置连接**信息
6. 给这个 **ClickStack Destination** 起个名字

![在 Bindplane 中添加 ClickStack 目的地](https://clickhouse.com/uploads/bindplane_add_clickstack_385dec0273.png)

### 在 Bindplane 中创建 configuration

集成连上之后，你就可以构建 configuration 来处理并路由遥测数据：

1. 进入 **Configurations** → **Create Configuration**
2. 起个名字，选择 Agent Type 与 Platform
3. 添加一个 telemetry generator source 来模拟流量
4. 添加 **ClickStack Destination**

![创建 configuration](https://clickhouse.com/uploads/bindplane_configuration_2ed3faf4cd.png)

5. **向 configuration 添加一个 Agent（[BDOT Collector](https://docs.bindplane.com/readme/install-your-first-collector)）**
6. **启动一次 Rollout** 来验证该 configuration

![规划路由](https://clickhouse.com/uploads/bindplane_adding_route_cbda12de95.png)

7. 从这里开始，你可以**添加 processor** 来做过滤、采样、脱敏、富化、攒批等等，让遥测数据在到达 ClickHouse 之前就被塑形。

![添加 processor](https://clickhouse.com/uploads/bindplane_add_processors_7040a24ba6.png)

### 在 ClickStack 中观察或监控遥测

configuration 一经发布，遥测数据就会从你托管管理的 Collector 舰队流向 ClickStack。由于 Bindplane 在上游完成了富化与转换，到达 ClickStack 的数据是一致的、结构化的、可以直接分析。

现在你可以：

* 在 ClickStack 中查看日志、指标和 trace
* 在高吞吐数据集之上构建看板和告警
* 用相互关联的遥测数据对服务做端到端排查
* 分析在整个舰队中被一致处理的、已富化的遥测数据

ClickStack 专注于它最擅长的事：**摄入、存储、快速分析查询**。

Bindplane 则**承担运行和管理 Collector 舰队的运维复杂度**。两者合在一起，让扩展可观测性只关乎数据量，而不关乎运维痛苦。

![ClickStack 与 Bindplane 的分工](https://clickhouse.com/uploads/Click_Stack_data_bindplane_981600829a.png)

## 下一步

我们会继续扩展 Bindplane 的集成生态，帮助团队构建可扩展、厂商中立的遥测流水线。希望看到某个具体的集成？**请到 [Bindplane Slack 社区](https://www.launchpass.com/bindplane/free)告诉我们！**

**[今天就试用 Bindplane + ClickStack 集成](https://app.bindplane.com/login)。**

**[关于这次集成的更多信息，可以阅读文档。](https://clickhouse.com/docs/use-cases/observability/clickstack/integration-partners/bindplane)**

## 总结

- **瓶颈会随量级迁移，不随量级消失。** GB/s 摄入、数百 PB 存储都已经被 ClickStack 验证过，那么剩下的风险就集中到「谁来保证几千个 Collector 的配置一致、版本对齐、可排障」上。这也是本文真正的主题：不是数据库能力，而是喂数据的舰队。
- **Collector 数量与存储写入能力直接绑定，所以管理成本是线性膨胀的。** 这句话的含义是：你不能靠「多堆几个 Collector」绕过运维问题，每新增一个 Collector 就同时增加一份吞吐和一份需要被管理的对象，规模化下的运维投入是乘数而非加数。
- **这次集成的价值在「原生目的地」而非「又一个 exporter」。** 手写 OTLP exporter 也能把数据送进 ClickStack，但拿不到集中配置、一键发布、processor 复用和端到端可见性——省下的是配置工作量，拿到的是运维模型。
- **扇出（fan-out）是迁移期最实用的能力。** 同一份遥测同时进 ClickStack 与既有平台，意味着可以先并行验证、再逐步切流，而不必在「全量切换」和「原地不动」之间二选一。
- **分工边界很清楚**：ClickStack 负责摄入、存储、查询，Bindplane 负责 Collector 舰队的配置、部署、升级和观测。评估这套组合时，应把两者当作两个独立的责任域来看，而不是期待任何一方覆盖对方的能力。
- 一句话概括：**规模化可观测性的天花板，往往不是存储引擎，而是采集侧的可运维性**——这次集成补的正是这一块。
