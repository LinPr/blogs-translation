# Grafana Cloud 中的全栈可观测性：如何跨服务与基础设施调查问题

> 原文标题：Full-stack observability in Grafana Cloud: How to investigate issues across services and infrastructure
> 原文链接：https://grafana.com/blog/full-stack-observability-in-grafana-cloud-how-to-investigate-issues-across-services-and-infrastructure/
> 发布日期：2026-06-30

---


## 核心要点

- 数据库的并发连接数过多，正在拒绝新连接，这导致一些相关服务出现故障
- 有一些默认配置，用来控制知识图谱如何过滤、缩小范围并把你的可观测性数据与环境中的实体关联起来
- 与其试图开箱即用地支持所有配置，我们选择让用户能在知识图谱内定制自己的体验
- 快速跳到数据库日志就能揭示根因
- 从这里开始，你就可以着手排查——无论是增加资源，还是横向扩容更多实例

## 导读

快速跳到数据库日志就能揭示根因。数据库的并发连接数过多，正在拒绝新连接，这导致一些相关服务出现故障。从这里开始，你就可以着手排查——无论是增加资源，还是横向扩容更多实例。（全文分 1 个小节展开。）

---

你还可以创建并分享短 URL，把队友直接带到同一个视图，让调查过程中的协作更容易。

你可能会注意到，当你打开某个 Drilldown 视图时，一些过滤器已经预先应用，以便只呈现最相关的数据。这是因为知识图谱（knowledge graph）是可配置的，可以按你的需求定制。下面我们仔细看看这些配置如何工作，以及你如何为自己的环境定制它们。

## 按你的方式来：定制配置

如上例所示，Drilldown 是一个强大的工具，帮助你无需学习一门全新的查询语言就能理解数据。然而，要在你的各个环境中准确找出最有用的字段与 label 可能是个挑战，因为每个系统、每个团队对遥测的结构化与发出方式可能遵循不同约定。

有一些默认[配置](https://grafana.com/docs/grafana-cloud/knowledge-graph/configure/telemetry-correlation/?pg=full-stack-observability-in-grafana-cloud-how-to-investigate-issues-across-services-and-infrastructure&plcmt=in-text#default-configurations)，用来控制知识图谱如何过滤、缩小范围并把你的可观测性数据与环境中的实体关联起来。这些配置覆盖常见场景，映射 *pod*、*namespace*、*cluster* 之类的 label，以及日志的标准 OpenTelemetry 字段如 **service.name** 与 **service.namespace**。

可能的设置非常多：不同的 label 策略、使用 OpenTelemetry 或不使用、内部约定等等。这导致场景数量几乎无穷。

与其试图开箱即用地支持所有配置，我们选择让用户能在知识图谱内定制自己的体验。

### 创建与编辑配置

你可以为特定环境创建配置、只把它们应用到某些实体类型，或基于实体属性定义 matcher。你甚至可以把它们配置为查询你选择的任意基础数据源。

看下面这个例子（GIF 中所示），它展示了一个新建配置，把实体属性 `deployment.environment` 映射到日志 label `service_namespace`，把实体属性 `service` 映射到日志 label `service_name`。此外，过滤器确保该配置只应用于部署环境以 `prod` 开头的实体。这可能代表一个真实场景：你的生产 metrics 使用 `deployment_environment`，而你的日志只包含 `service_namespace`。

下图示意知识图谱如何把"实体"与"各种遥测"缝合起来：

```
   实体（来自知识图谱）
   ┌────────────────────────────────────┐
   │ service = checkout                │
   │ deployment.environment = prod     │
   └──────┬─────────────┬──────────┬────┘
          │             │          │
      配置映射      配置映射   配置映射
          │             │          │
          ▼             ▼          ▼
   ┌──────────┐  ┌──────────┐  ┌────────────┐
   │ logs     │  │ metrics  │  │ traces     │
   │ 用        │  │ 用       │  │ 用         │
   │ service_ │  │ deployment│ │ service.   │
   │ namespace│  │ _environ- │ │ name       │
   │          │  │ ment      │ │            │
   └──────────┘  └──────────┘  └────────────┘
        ▲ 过滤器：仅当 deployment.environment 以 "prod" 开头才应用

   Drilldown 视图：打开即预置过滤器（短 URL 可分享同一视图）
```

> 💡 **译注**：这段讲的核心痛点是**遥测数据的命名不一致**——注意文中的例子：生产 metrics 里叫 `deployment_environment`，日志里却只有 `service_namespace`，两者描述的是同一个概念，但名字不同。这正是"关联（correlation）"无法自动完成的原因，也是知识图谱的价值所在：它定义了一层**实体（entity）抽象**（service=checkout、env=prod），然后通过可配置的映射规则，把各个 signal 里名字各异的字段都挂到同一个实体上。因此你可以从一个实体的视图横向跳到它的日志、指标、trace，而不必在每种查询语言里分别手写等价的过滤条件。文中的两个可调维度值得记住：**matcher 条件**（只对 `deployment.environment` 以 `prod` 开头的实体生效，避免把测试环境的映射误用到生产）和**作用范围**（只对某些实体类型、甚至可指定任意基础数据源）。这也解释了为什么打开 Drilldown 时"过滤器已经填好了"——那些就是默认配置在起作用，改成你自己的映射后，预置过滤器就会按你的约定自动套上。

---

## 总结

**关键结论**

- 数据库的并发连接数过多，正在拒绝新连接，这导致一些相关服务出现故障
- 有一些默认配置，用来控制知识图谱如何过滤、缩小范围并把你的可观测性数据与环境中的实体关联起来
- 与其试图开箱即用地支持所有配置，我们选择让用户能在知识图谱内定制自己的体验

**行文脉络**

- 按你的方式来：定制配置

*（本段由正文结构与核心要点自动整理。）*
