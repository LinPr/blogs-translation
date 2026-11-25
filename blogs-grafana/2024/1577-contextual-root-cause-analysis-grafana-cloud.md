# 用 Grafana Cloud 的上下文根因分析工作流更快解决问题

> 原文标题：Resolve issues faster with contextualized root cause analysis workflows in Grafana Cloud
> 原文链接：https://grafana.com/blog/contextual-root-cause-analysis-grafana-cloud/
> 发布日期：2024-09-25

---


## 核心要点

- 去年我们在 ObservabilityCON 2023 上宣布收购 Asserts.ai 时，就在弥合这一缺口上迈出了一大步
- 到 10 月 2 日，所有 Grafana Cloud Advanced 客户都能从 Grafana Cloud 导航菜单中访问 Asserts 与这些集成工作流
- 从 10 月 2 日起，所有 Grafana Cloud Advanced 客户都可以使用 Asserts 及其与 Grafana Cloud 可观测性方案统一的工作流
- 对于依赖告警的人，Asserts 通过支持设置基于 SLO 的告警来帮助避免告警疲劳
- 统一工作流实际运作的详细示例

## 导读

排查复杂微服务应用时最大的挑战之一，是跨应用层与基础设施层做手工关联。团队必须把这些异常在时间上串起来、理解因果关系的方向、识别模式，才能诊断问题。这个过程往往成本高、耗时长、容易出错，并拖长了平均解决时间（MTTR）。（全文分 4 个小节展开。）

---

去年我们在 [ObservabilityCON 2023](https://grafana.com/events/observabilitycon/2023/opening-keynote-event/?pg=contextual-root-cause-analysis-grafana-cloud&plcmt=in-text) 上宣布[收购 Asserts.ai](https://grafana.com/blog/2023/11/14/grafana-labs-acquires-asserts/?pg=contextual-root-cause-analysis-grafana-cloud&plcmt=in-text) 时，就在弥合这一缺口上迈出了一大步。Asserts 利用 AI/ML 提供自动化方式，把你的应用与基础设施信号中的异常关联起来，从而更快解决问题。

此后，我们团队一直专注于把 Asserts 与 Grafana Cloud 的各方案集成。今天，在 [ObservabilityCON 2024](https://grafana.com/events/observabilitycon/?pg=blog&plcmt=body-txt) 上，我们很高兴分享这些努力的结果——一整套把 Asserts 与 Grafana Cloud 方案连接起来的统一工作流，进一步简化排查、降低 MTTR，涵盖：

- [应用性能监控](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/asserts/?pg=blog&plcmt=body-txt)
- [Kubernetes 工作负载监控](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt#access-root-cause-analysis-tool)
- [基础设施监控](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/troubleshoot-infra-apps/workbench/?pg=blog&plcmt=body-txt#view-dashboards)
- [SLO 管理](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/configure/manage-slos/?pg=blog&plcmt=body-txt)

通过自动化地关联跨基础设施层与应用层的异常，并在 Grafana Cloud 中提供更连贯的排查体验，这些 AI 驱动的推断让初级工程师也能更有效地理解和诊断复杂系统中的问题。

我们已经开始逐步推出这些新能力，到 10 月 2 日，所有 Grafana Cloud Advanced 客户都能从 Grafana Cloud 导航菜单中访问 Asserts 与这些集成工作流。（*说明：运行 Asserts 需要启用 Grafana Cloud 中的 Kubernetes Monitoring。我们的系统会自动分析你的环境，并引导你完成接入流程。*）

本文会探讨：

- Asserts 如何工作
- 如何在 Grafana Cloud 中用 Asserts 做领域特定的调查
- 统一工作流实际运作的详细示例

## 什么是 Asserts？

Asserts 为 Prometheus 与 OpenTelemetry instrumentation 而构建，是一个自动化异常检测与关联的工具，为你的应用与基础设施遥测提供一个独特的上下文层。这使它成为高效、有效排查的理想起点。

### Asserts 如何工作

**对应用与基础设施的实时监控**

对于偏好从系统组件及其健康状况的高层总览入手的用户，Asserts 提供 [Entity Explorer](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/troubleshoot-infra-apps/explore-entity-graph/?pg=blog&plcmt=body-txt)。它提供应用与基础设施架构的实时地图，展示各实体的健康状态，并对该图建立索引以便搜索。

**基于 SLO 的告警**

对于依赖告警的人，Asserts 通过支持设置基于 SLO 的告警来帮助避免告警疲劳。[直接在 Asserts 中创建 SLO](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/configure/manage-slos/?pg=blog&plcmt=body-txt) 现在比以往更简单，因为有一个精选的、无需写查询的创建流程，用户只需选择服务及其端点即可定义 SLO。

**自动异常检测与关联**

当告警被触发时，Asserts 会带你进入一个精选的 [RCA（根因分析）Workbench](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/troubleshoot-infra-apps/workbench/?pg=blog&plcmt=body-txt)。这个 workbench 提供相关系统 [assertions](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/introduction/about-base-assertions/?pg=blog&plcmt=body-txt)（对系统异常的自动检查）的时间线，帮助你分析数据、隔离问题区域，并对事件之间的因果关系形成假设。

下图示意 Asserts 的分析闭环：

```
  ┌──────────────┐   anomaly    ┌──────────────┐   trigger   ┌──────────────┐
  │  telemetry   │─────────────▶│   Asserts    │────────────▶│  SLO alert   │
  │  (Prom/OTel) │              │  detection   │             └──────┬───────┘
  └──────────────┘              └──────┬───────┘                    │
                                       │ assertion                  │
                                       ▼                            ▼
                                ┌──────────────────────────────────────┐
                                │        RCA Workbench                 │
                                │  timeline + entity graph + summary   │
                                └──────────────────┬───────────────────┘
                                                   │ 假设
                                                   ▼
                                ┌──────────────────────────────────────┐
                                │  domain dashboards (AppObs / K8s /   │
                                │  infra / SLO) 验证根因               │
                                └──────────────────────────────────────┘
```

## 如何用 Asserts 与 Grafana Cloud 做领域特定分析

一旦用户对问题的可能原因形成假设，他们往往需要深入特定实体及其遥测数据，以验证发现并定位根因。为此，我们把 Asserts 与 Grafana Cloud 一流的可观测性方案集成起来：

- [Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt)
- [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)
- [基础设施方案](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，覆盖 [MongoDB](https://grafana.com/solutions/mongodb/monitor/?pg=blog&plcmt=body-txt)、[Jenkins](https://grafana.com/solutions/jenkins/monitor/?pg=blog&plcmt=body-txt)、[Apache Tomcat](https://grafana.com/solutions/apache-tomcat/monitor/?pg=blog&plcmt=body-txt)、[Docker](https://grafana.com/solutions/docker/monitor/?pg=blog&plcmt=body-txt)、[MySQL](https://grafana.com/solutions/mysql/monitor/?pg=blog&plcmt=body-txt)、[SNMP](https://grafana.com/solutions/snmp/monitor/?pg=blog&plcmt=body-txt)、[PostgreSQL](https://grafana.com/solutions/postgresql/monitor/?pg=contextual-root-cause-analysis-grafana-cloud&plcmt=in-text)、[Clickhouse](https://grafana.com/solutions/clickhouse/monitor/?pg=blog&plcmt=body-txt) 与 [Caddy](https://grafana.com/solutions/caddy/monitor/?pg=blog&plcmt=body-txt)。（我们还在持续扩充支持的方案清单。）

隔离出问题领域后，用户可以查看受影响的实体的性能摘要，以及它的指标、日志与 trace——无论该实体是应用服务、Kubernetes 工作负载还是其他基础设施组件。这是通过把各 Grafana Cloud 方案中预置的性能总览仪表盘直接集成进 Asserts 实现的。用户也能轻松跨跳到各个 Grafana Cloud 方案中做更细致的排查。

此外，这些工作流是双向的。Asserts 提供精选的告警规则库来分析指标，并以 assertion 的形式检测异常。这些 assertion 按 [SAAFE 模型](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/introduction/about-saafe-model/?pg=blog&plcmt=body-txt)——Saturation、Amend、Anomaly、Failure、Error——分类，以说明它们对系统的影响。借助新的 Asserts 与 Grafana Cloud 工作流，用户可以在各个可观测性方案中查看这些 assertion，并跳转到 Asserts RCA Workbench 获得因果链的更广上下文。这种无缝体验让用户在调查过程中高效穿梭于应用层与基础设施层，而不丢失上下文。

> 💡 **译注**：assertion 是 Asserts 的核心抽象——它不是单纯的阈值告警，而是「对系统状态的一段自动断言」，例如「某服务的错误率不应高于基线」。SAAFE 五个类别分别对应容量饱和（Saturation）、配置变更（Amend）、行为异常（Anomaly）、功能失败（Failure）与错误率上升（Error），目的是让一串 assertion 直接读出「问题属于哪一类」。

## 示例：Asserts 与 Grafana Cloud 如何协同

我们用例子说明 Asserts 与 Grafana Cloud 如何协同。设想你在运行一个业务关键的电商应用，由多个组件构成，包括 frontend 服务、product catalog 服务、recommendation 服务、PostgreSQL 数据库等（详细架构见下）。

一个针对 `Search Products Latency` 的 SLO 告警被触发，并带有直达 Asserts RCA Workbench 的链接。在 RCA Workbench 的时间线视图中，你能看到相关组件在一段时间内触发的所有 assertion 的合并总览，从而快速、全面地理解当前形势。

RCA Workbench 的摘要视图提供这些 assertion 的扩展视图，突出它们随时间推移、以及跨依赖关系的演化。按时间排序，我们可以很快建立事件的时间顺序：

- 一个 feature flag 被切换（展开该 assertion 后，我们看到它名为 `productCatalogReadFromPostgres`），问题就是那时开始浮现的。UI 中的蓝条清楚地标示了这一点，它代表系统中的变更（amend）。
- PostgreSQL 数据库连接数剧增，记录到异常数量的连接。
- 与此同时，Frontend、Recommendation 与 Product Catalog 服务都开始出现异常行为。

  - Product Catalog 服务开始 crash-loop，随后 `Get Product` 端点延迟飙升，`List Products` 端点错误率越过阈值。
  - Frontend 与 Recommendation 服务也在请求速率与延迟上开始出现异常。

打开页面右上角的 Graph Preview，可为我们的调查增加空间维度，并立刻告诉我们这些服务如何连接。

有了这张全局图，我们就可以开始拼凑可能发生了什么。那个 feature flag 是否引发了一连串跨 PostgreSQL 数据库及其依赖的问题？让我们深入各个实体。

从 Graph Preview 可以看到，PostgreSQL 数据库是最下游的组件，并且显示出问题迹象，所以我们从它开始调查。打开该实体的 KPI 抽屉，会带我们进入由 [Grafana Cloud 的 PostgreSQL 方案](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-postgres/?pg=blog&plcmt=body-txt)驱动的 PostgreSQL 总览仪表盘。Asserts 会自动把该实体识别为 PostgreSQL，并呈现相关仪表盘。在这里，我们观察到活跃连接数周期性飙升又跌落，这为问题提供了关键线索。

接下来看看 Product Catalog 服务的数据，它位于 PostgreSQL 数据库的上游。我们已经从 assertion 中知道该服务在 crash loop、`List Products` 端点返回错误，但底层原因是什么？打开 Product Catalog 服务的 KPI 抽屉，会显示一组与该实体相关的仪表盘。由 Grafana Cloud Application Observability 驱动的 Application observability 仪表盘确认，该服务的错误数与响应时长都在飙升。

由 Grafana Cloud Kubernetes Monitoring 驱动的 Kubernetes 仪表盘提供该 Kubernetes 工作负载性能的全面总览。它很快排除了内存不足（OOM）问题，确认该工作负载没有超出内存限制。

接着查看服务日志做进一步调查。日志消息清楚地指出了空指针异常（null pointer exception），它导致服务反复崩溃。这进而导致与下游 PostgreSQL 数据库的连接周期性飙升与跌落。

我们可以在 RCA workbench 中对比 `PostgresSQLHighConnections` 与 `KubePodCrashLooping` 这两条 assertion，进一步验证这种关系。

既然我们已确定应用问题的根因，就可以为事故报告列出清晰的事件序列。那个 feature flag `productCatalogReadFromPostgres` 本意是让 Product Catalog 服务从 PostgreSQL 数据库读取数据。但这个功能似乎存在问题——可能与数据库连接、查询逻辑或数据处理代码有关——导致空指针异常。

这些异常使 Product Catalog 服务反复崩溃，在 Kubernetes 中进入 CrashLoopBackOff 状态。服务每次重启都会尝试连接 PostgreSQL，导致活跃连接飙升。由于服务很快又崩溃，这些连接随之断开，形成我们在 PostgreSQL 中看到的周期性模式。这种不稳定也影响了依赖 Product Catalog 服务的其他服务，例如 Frontend 与 Recommendation。

有了这些理解，我们可以立刻与团队一起回滚该 feature flag，把应用恢复到稳定状态，同时继续排查底层代码问题。关闭 feature flag 后，RCA workbench 显示此前用红条标示的 error 与 failure assertion 全部消失。

下图示意这次事故的因果链：

```
  feature flag 切换
  productCatalogReadFromPostgres
        │
        ▼
  Product Catalog service ──null pointer exception──▶ crash loop
        │                                              │
        │ 每次重启都建连                                │
        ▼                                              ▼
  PostgreSQL connections 周期性飙升 ◀────────── CrashLoopBackOff
        │
        ▼
  Frontend / Recommendation 受影响
```

回滚 feature flag 后，整条链上的 assertion 依次恢复。

## 开始使用 Asserts 与精简后的排查工作流

从 10 月 2 日起，所有 Grafana Cloud Advanced 客户都可以使用 Asserts 及其与 Grafana Cloud 可观测性方案统一的工作流。要启用 Asserts，请进入 Grafana Cloud 菜单中的 **Asserts** 区域并按提示操作。

Asserts 在与基础设施指标、RED（Rate、Errors、Duration）指标以及 service graph 指标一起使用时体验最佳。想了解设置 Asserts 所需条件，请参阅我们的 [Asserts 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/get-started/prerequisites-troubleshooting/?pg=blog&plcmt=body-txt)。我们的系统会自动分析你的环境，如有需要额外协助，可能会提示你提交支持工单。

完整的接入细节与最佳实践，请参阅我们的[快速开始文档](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/get-started/?pg=blog&plcmt=body-txt)。

*[注册 Grafana Cloud Advanced 账户](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=advanced-body-txt)* *开始使用 Asserts，或* *[联系我们](https://grafana.com/contact?pg=blog&plcmt=volume&value=volume%2Bbased%2Bpricing%2Binquiry&about=grafana-cloud&topic=volume-pricing)* *咨询批量折扣。*

---

## 总结

**关键结论**

- 去年我们在 ObservabilityCON 2023 上宣布收购 Asserts.ai 时，就在弥合这一缺口上迈出了一大步
- 到 10 月 2 日，所有 Grafana Cloud Advanced 客户都能从 Grafana Cloud 导航菜单中访问 Asserts 与这些集成工作流
- 从 10 月 2 日起，所有 Grafana Cloud Advanced 客户都可以使用 Asserts 及其与 Grafana Cloud 可观测性方案统一的工作流

**行文脉络**

- 什么是 Asserts？
- 如何用 Asserts 与 Grafana Cloud 做领域特定分析
- 示例：Asserts 与 Grafana Cloud 如何协同
- 开始使用 Asserts 与精简后的排查工作流

*（本段由正文结构与核心要点自动整理。）*
