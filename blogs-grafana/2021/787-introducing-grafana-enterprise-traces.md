# 推出 Grafana Enterprise Traces：让追踪与指标、日志并列进入 Grafana Enterprise Stack

> 原文标题：Introducing Grafana Enterprise Traces, joining metrics and logs in the Grafana Enterprise Stack observability solution
> 原文链接：https://grafana.com/blog/introducing-grafana-enterprise-traces/
> 发布日期：2021-11-10

---

## 核心要点

- Grafana Labs 发布 Grafana Enterprise Traces（GET），基于开源 Tempo、由 Tempo 维护者打造，自管理企业栈至此凑齐 metrics / logs / traces 三件套（此前已有 Grafana Enterprise Metrics 与 Grafana Enterprise Logs）。
- GET 与开源 Tempo 的功能集 100% 兼容，多出来的全是企业运维刚需：管理 API + 插件做租户增删改、per-tenant 读写限流、realm + scope 的细粒度访问策略（read / write / delete）、OpenID Connect 认证、跨集群查询联邦、原厂支持与培训。
- Tempo 不索引 trace、长期数据全放对象存储，换来的是「同一成本存下数量级更多数据」，以及在读路径上追踪 100% 请求而不击穿预算；代价是 trace 发现要靠 Grafana、Prometheus、Loki 的深集成，而不是靠索引检索。
- 查询联邦（query federation）把一条查询扇出到多个 GET 集群、合并结果后返回，解决多地域 / 多环境 / 高可用多集群部署下「没有单一全局视图」的问题。
- 三信号关联走两条既有通路：Prometheus exemplar 从指标跳进 trace，Grafana 的 derived fields 从日志行一键跳进同一条 trace。
- 企业不能把 trace 放上云、或需要访问控制与支持保障，是 GET 与全托管 Grafana Cloud 的分界线；Cloud 免费额度为 10K series 指标、50GB 日志、50GB trace。

## 导读

这是一篇产品发布公告，但背后的技术决定值得细读：Grafana Labs 把 Tempo 商业化的方式，是先接受「不建索引」这个根本性的架构取舍，再用多租户、访问策略、查询联邦这些企业运维能力去补它的短板。文章先解释为什么要在此时做分布式追踪，再交代 GET 补了哪些企业功能、每项功能解决什么问题，最后用「对开源的承诺」划清商业版与 OSS 版的边界。读完你能判断一件事：如果你已经在跑 Tempo，什么情况下才真的需要换成 GET。

---

今天，我们发布又一个新产品：Grafana Enterprise Traces。它由我们的开源分布式追踪后端 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 驱动，由该项目的维护者亲手打造，是为企业量身定做的自管理可观测性栈中令人兴奋的新成员。

[联系我们了解更多](https://grafana.com/contact?about=grafana-enterprise-traces&pg=blog&plcmt=body-txt)

[Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text) 现在包括：

- **Grafana Enterprise Traces**，刚刚宣布加入 Grafana Enterprise Stack 的最新成员，GET 是一个可扩展、安全、自管理的追踪服务。
- **Grafana Enterprise**，Grafana 的增强版，包含企业功能、支持，以及用于 Splunk、New Relic、MongoDB、ServiceNow、Oracle、Snowflake 等其他商业工具的数据源插件。
- **Grafana Enterprise Metrics**，一个可无限扩展、兼容 Prometheus 与 Graphite 的指标系统，面向大型组织设计，使用与维护都很简单。
- **Grafana Enterprise Logs**，一套独特的日志索引、存储与管理控制方案，在专家支持下安全地大规模运行。

*Grafana Enterprise Traces 的发布对我们意义特殊，因为它完成了公司自 2018 年发布 Grafana Enterprise 时开启的一段旅程。*

注意：我们也提供完全托管、代管运维的可观测性栈 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，其[免费额度包含 10K series 的 Prometheus 指标、50GB 日志和 50GB trace](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=introducing-grafana-enterprise-traces&plcmt=in-text)。

## 让我们聊聊分布式追踪

尽管今天[分布式追踪的采用率](https://grafana.com/blog/2021/01/25/a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/?pg=blog&plcmt=in-text)相对日志和指标仍然有限，但它的热度在快速上升。

分布式追踪的兴起与云原生、微服务架构的兴起紧紧绑在一起。在这类系统里，一次请求可能横跨数十个微服务，而这些服务跑在不同的容器、环境和／或云厂商上。分布式追踪让用户可以走完整个请求链路，从而让开发者定位到链路上究竟哪一步是 bug 或性能瓶颈的源头。

在 Grafana Labs，我们依赖分布式追踪来兑现为托管可观测性服务 Grafana Cloud 设定的严格 SLO。但随着 trace 量不断增长，我们发现自己撞上了既有追踪后端在扩展性和成本上的天花板。

我们构建 Tempo 来[解决这些挑战](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=introducing-grafana-enterprise-traces&plcmt=in-text)——把它设计成一个能追踪读路径上 100% 请求、同时不击穿预算的系统。

Tempo 不索引 trace，这让它用同样的成本就能存下数量级更多的数据。它不建索引，而是利用 Grafana、Prometheus、Loki 内部的深度集成来做 trace 发现，让你可以在指标、日志、追踪之间无缝切换。长期 trace 存储完全走对象存储，让 Tempo 的运营[极具成本效益](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/?pg=blog&plcmt=in-text)。

Tempo 还兼容任何开源追踪协议，包括 Jaeger、Zipkin 和 OpenTelemetry，在这些技术之间切换也很容易。

> 💡 **译注**：为什么「不建索引」是这个产品的立身之本？传统追踪后端（如 Jaeger 的 Cassandra / Elasticsearch 后端）要为每个 tag 建倒排索引，索引本身的写入放大和存储成本常常超过原始 trace。Tempo 的做法是「只按 trace ID 建索引」，等于放弃了「按 tag 搜索历史 trace」，换回极低的存储成本。代价转移到了别处：你必须先知道 trace ID 才能取到它，而这个 ID 要么来自日志（derived fields），要么来自指标的 exemplar。这也解释了为什么 GET 的能力清单里，「与 Prometheus / Loki 的关联」和「多租户 / 访问控制」是并列的一等公民——前者是它可用的前提，后者是企业能用的前提。

但企业往往需要额外能力——包括访问控制、赔偿责任（indemnification）和支持保障——才会把采用范围推得更广。很多公司不能把 trace 存在云上，需要一个自己能托管的方案。

这就是 Grafana Enterprise Traces 登场的地方。

## 推出 Grafana Enterprise Traces

Grafana Enterprise Traces（GET）建立在一套独特的 trace 索引、存储与管理控制方法之上，使企业能够安全地大规模运行它。组织里的每个人都可以访问到与自己相关的全部 trace 数据；而那些有特定安全策略、或身处受监管行业的公司，可以借助内建的 Grafana 界面轻松管理权限与设置，把所需资源的访问权授予具体个人，同时不牺牲成本。

### 租户管理

与 Tempo 一样，Grafana Enterprise Traces 天生具备多租户架构。对于想向内部客户提供「tracing as a service」、又要把管理负担控制住的集中式可观测性团队来说，这一点至关重要。借助多租户，可观测性团队可以只运行一个 GET 集群，却为每个客户团队提供逻辑隔离的数据分区。GET 让多租户的搭建更易管理：它提供管理 API 和插件，用来创建、删除、编辑租户，以及设置每个租户的读写负载上限。

这套 API 与插件沿用了 Enterprise Metrics 和 Enterprise Logs 相同的设计模式，因此熟悉其中一个产品的操作者上手另外两个会很快。

*GET 让你轻松创建新租户、为每个租户设置限额以免彼此干扰，并让每个团队都获得「拥有自己专属追踪后端」的体验。*

### 安全

Grafana Enterprise Traces 包含企业在为大型分布式团队扩展追踪时所需的安全功能。健壮的数据访问策略让管理员能够保护与治理数据，控制 trace 存放在哪里、谁能使用它们。

- 管理员可以使用内建界面或简单 API 创建访问策略，并生成令牌来授予或限制对单个资源的访问。
- 访问策略可以用 realm 和 scope 来定义，因此管理员既能指定用户可访问哪些租户，也能指定访问类型：read、write 或 delete。
- GET 的认证层支持 OpenID Connect 标准，让可观测性团队可以轻松对接组织里已有的令牌提供方。

*GET 自带原生认证支持，并支持定义细粒度的访问策略。*

### trace 数据的全局视图

大型企业可能出于各种原因同时运行多个 GET 集群。他们可能在多个地理区域有业务，希望每个区域一个集群；也可能希望有多个集群接收相同的 trace 数据，以便在单个集群宕机时提供高可用与冗余；还可能希望把不同环境（例如生产与开发）的 trace 分开，从而管理两个较小的集群而不是一个巨型集群，并在其中一个宕机时限制爆炸半径。

在这些部署里，用户有时需要同时在所有 GET 集群中查找一条 trace。为满足这一需求，GET 提供了查询联邦（query federation）能力——把一个查询扇出到多个集群，在返回给用户之前把结果合并起来。这为大型组织提供了横跨其全部追踪后端的全局视图。

![GET 的查询联邦：一条 trace 查询在 Grafana 侧发一次，扇出到各区域 / 环境 / 冗余集群，结果合并后才返回，因此用户看到的是全局视图而不是某一个集群的视图。](/images/posts/grafana/787-introducing-grafana-enterprise-traces/01-query-federation.svg)

> 💡 **译注**：为什么联邦查询要「扇出再合并」，而不是把所有集群的数据汇到一个中心集群？汇聚合集会引入跨地域的数据搬运、双写一致性和一个新的巨型单点，成本和故障域都会变大；而联邦把复杂性放在查询侧，各集群保持自治、互不依赖，某个集群不可用时其他集群照常查询（只是结果不完整）。代价是延迟由最慢的分片决定，且跨集群的全局过滤 / 排序只能在合并阶段做——这也是为什么联邦查询通常要配合较粗的时间范围与过滤条件使用。

### 指标、日志与 trace 之间的关联

理解你的全部遥测数据——以及它们之间的关系——很重要。Grafana Enterprise Traces 允许你通过 [exemplar](https://grafana.com/blog/2021/03/31/intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/?pg=introducing-grafana-enterprise-traces&plcmt=in-text) 从 Prometheus 指标无缝跳进相关的 trace。它同样支持日志与 trace 之间的无缝切换。从 [Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=blog&plcmt=in-text) 或开源 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 出发，用户可以逐层过滤到真正关心的日志行，再用 Grafana 的 derived fields 支持，一键打开与之相关的 trace 视图。

由于这一切都遵循整体化的设计，在真正的云原生规模上于指标、日志、追踪之间无缝切换才成为可能。

### 支持

借助 Grafana Enterprise Traces，团队可以获得由 Grafana Labs 团队提供的支持、培训与咨询，这个团队里就包括 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 的创建者与维护者。组织在落地 Tempo 与 Grafana Enterprise Traces 时需要的任何事情，我们都可以帮忙。

### 对开源的承诺

Grafana Enterprise Traces 与开源 Tempo 已有的功能集 100% 兼容。它建立在 Tempo 已有的能力之上，增加的只是为满足企业需求而裁剪的功能，这些功能是对开源项目的补充，绝不会削弱开源项目。Grafana Labs 团队承诺持续改进并为上游 Tempo 增加新功能，也会继续主导这个开源项目的开发。

## 进一步了解 Grafana Enterprise Traces

想了解更多？如果你希望试用 Grafana Enterprise Traces，[联系我们](https://grafana.com/contact?about=grafana-enterprise-traces&pg=blog&plcmt=body-txt)；也欢迎参加我们在 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 2021 上的[《分布式追踪入门》](https://grafana.com/go/observabilitycon/2021/tracing/?pg=blog&plcmt=in-text)专场。

---

## 总结

- **产品定位的实质是「补齐企业运维能力」而非「补齐功能」**：GET 的全部增量都是租户管理、访问策略、认证、联邦查询、支持合同，追踪本身的能力与 OSS Tempo 一致。
- **架构取舍决定了使用方式**：不建索引意味着低成本、高写入效率，但也意味着「按 tag 搜历史 trace」不可用，trace 发现必须从指标（exemplar）或日志（derived fields）进入。
- **多租户 + per-tenant 限流是「tracing as a service」的最小闭环**：没有限流，一个吵闹的团队就能拖垮整个集群；GET 把限流做进管理 API，正是为了避免这种共享集群的经典故障。
- **查询联邦换来的是自治与故障隔离，不是更低的延迟**：它适合多地域 / 多环境的高可用布局，但查询延迟由最慢的分片决定。
- **边界要看清**：GET 是自管理产品，托管需求对应 Grafana Cloud；文中的免费额度（10K series、50GB 日志、50GB trace）属于 Cloud 的免费层，与 GET 无关。
- 一句话：GET 是把 Tempo 从「一个好用的开源后端」变成「一个组织能放心交给多个团队共用的服务」所需要的那层运维外壳。
