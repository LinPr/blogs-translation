# 用 Grafana Cloud 的 Fleet Management 管理你的 OpenTelemetry Collector

> 原文标题：Manage your OpenTelemetry Collectors with Fleet Management in Grafana Cloud
> 原文链接：https://grafana.com/blog/manage-your-opentelemetry-collectors-with-fleet-management-in-grafana-cloud/
> 发布日期：2026-10-08

---


## 核心要点

- 这为那些想引入 OpenTelemetry、但不想一次性替换掉所有现有 agent 的团队提供了一条采用路径
- 无论你的 collector 是直接发到后端，还是通过网关层处理遥测，OpAMP 支持都能让你把受支持的 OTel Collector 纳入统一的管理工作流
- 然后你可以用 Fleet Management 管理受支持的 OTel 网关及其共享处理配置
- 你可以在保留自己的 OTel 发行版、YAML pipeline 与部署模型的同时，采用集中式 collector 管理
- 这让你能把远端 pipeline 作为独立的、可复用的片段来管理，而由 Fleet Management 负责为 collector 组合它们

## 导读

这让你能把远端 pipeline 作为独立的、可复用的片段来管理，而由 Fleet Management 负责为 collector 组合它们。你可以围绕每个 pipeline 做什么、属于哪里来组织配置，而不必为每一种 pipeline 组合手工拼装一份独立的配置文件。（全文分 2 个小节展开。）

---

## **使用适合你基础设施的部署模式**

配置只是管理 OTel 部署的一部分。你把 collector 跑在哪里、遥测如何流动，同样影响你如何应用共享处理并维护你的集群。

Fleet Management 在各 collector 部署模式上都能工作。对于管理大型或混合集群的组织，网关模式（gateway pattern）是一个值得考虑的选项。

### **把本地采集与共享处理分离**

网关模式把采集分成两层。边缘 collector 从服务、pod 与 node 采集遥测，然后发给网关 collector。网关在把遥测转发到后端之前应用共享处理。

例如，你可以在网关给 metrics 加上团队标签、对 trace 做 tail sampling，或过滤 logs。把这些策略保留在网关层，意味着你能管理共享处理，而不必在每个边缘 collector 上放同样的逻辑。

Fleet Management 让你把配置定向到每个 collector 的角色：边缘的采集 pipeline 与网关的共享处理 pipeline。这给了你一种集中管理两层、同时保持职责区分的方式。

### **在混合集群中引入 OTel 网关**

你的边缘 agent 和网关不必使用相同的软件。如果你已经在跑 Fluent Bit 或 Telegraf 之类的软件，你可以把它们保留在边缘，并用兼容协议把遥测发给 OTel 网关。

然后你可以用 Fleet Management 管理受支持的 OTel 网关及其共享处理配置。这为那些想引入 OpenTelemetry、但不想一次性替换掉所有现有 agent 的团队提供了一条采用路径。

网关模式并非 Fleet Management 的必需前提。无论你的 collector 是直接发到后端，还是通过网关层处理遥测，OpAMP 支持都能让你把受支持的 OTel Collector 纳入统一的管理工作流。

## **把你的 OTel 集群纳入 Fleet Management**

你可以在保留自己的 OTel 发行版、YAML pipeline 与部署模型的同时，采用集中式 collector 管理。Fleet Management 把配置定向与 collector 健康带进 Grafana Cloud，并为希望把该工作流作为代码管理的团队提供 Terraform 支持。

要开始使用，注册一个 OTel Collector、给它分配一个 YAML pipeline、并查看它的健康状态。从那里，你可以把同一套工作流扩展到你已经运营的 collector 与环境上。

下图示意边缘/网关两层结构下 Fleet Management 的管理方式：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ Grafana Cloud — Fleet Management                             │
   │   · 配置定向（按 collector 角色下发）                        │
   │   · collector 健康状态                                       │
   │   · Terraform 支持（工作流即代码）                           │
   │   · 基于 OpAMP 协议与 collector 通信                         │
   └───────────────┬──────────────────────────────┬───────────────┘
                   │ 下发"采集 pipeline"          │ 下发"共享处理 pipeline"
                   ▼                              ▼
   ┌───────────────────────────┐   ┌──────────────────────────────┐
   │ 边缘层（采集）            │   │ 网关层（共享处理）           │
   │  ┌──────────┐ ┌────────┐  │   │  ┌────────────────────────┐  │
   │  │OTel      │ │Fluent  │  │   │  │ OTel gateway           │  │
   │  │Collector │ │Bit     │──┼──▶│  │ · 加 team 标签         │  │
   │  └──────────┘ └────────┘  │   │  │ · tail sampling traces │  │
   │  ┌──────────┐             │   │  │ · 过滤 logs            │  │
   │  │Telegraf  │─────────────┼──▶│  └───────────┬────────────┘  │
   │  └──────────┘  兼容协议   │   │              │               │
   └───────────────────────────┘   └──────────────┼───────────────┘
                                                  ▼
                                        后端（Grafana Cloud）

   关键点：
   · 混合集群可保留 Fluent Bit / Telegraf 在边缘，逐步引入 OTel
   · 共享处理逻辑只放在网关层，不复制到每个边缘 collector
   · 网关模式不是必需前提，collection 直连后端也能纳入管理
```

> 💡 **译注**：这篇文章讲的是 collector 集群治理，核心概念值得分清：**OpAMP（Open Agent Management Protocol）** 是 OpenTelemetry 社区定义的 agent 管理协议，用来解决"成百上千个 collector 如何远程下发配置、采集健康状态"这个问题——没有它，你就只能靠 Ansible/配置管理工具往每台机器推 YAML 再重启，既看不到健康状态也无法灰度。Fleet Management 就是这个协议在 Grafana Cloud 中的实现。几个要点：① **"pipeline 作为独立可复用片段"** 这个设计解决的是配置组合爆炸。传统做法是每个 collector 一份完整 YAML，一旦有 N 种采集场景 × M 个环境，你就要维护 N×M 份文件，而且共享处理逻辑被复制了 N×M 次。把 pipeline 拆成独立资源、由管理平台负责组装，就从"文件维护"变成了"引用组合"。② **网关模式的真正价值不是"多一层"，而是把变更集中到一个可控点**。文中列举的三件事——加团队标签、tail sampling、过滤 logs——有一个共同特征：**它们都需要对全局数据做决策**。tail sampling 必须看到整条 trace 的完整 span 才能判断是否保留，这在边缘 collector 上是做不到的（边缘只看到自己那一段）。所以网关层不是可选优化，而是某些能力的前提条件。③ **混合集群这条**对企业落地特别实用。现实中几乎没有公司能一次性替换掉所有 agent，而"Fluent Bit/Telegraf 留在边缘 → 用兼容协议发给 OTel 网关"这条路让迁移可以是渐进的。注意这里的关键是**协议兼容而非软件统一**——只要边缘 agent 能往 OTLP 或兼容端点推数据，网关就能接管后续的共享处理。④ 要留意文末那句"**网关模式并非必需前提**"——这是产品在澄清适用范围。如果你的 collector 都是直连后端的小规模部署，OpAMP 一样能给你配置下发与健康可见性，不必为了用 Fleet Management 而先重构架构。⑤ 实操入口很轻：**注册 collector → 分配 YAML pipeline → 看健康状态**。这三步的顺序也暗示了 OpAMP 的三个核心能力：身份注册（谁）、配置分发（做什么）、状态上报（做得怎样）。

---

## 总结

**关键结论**

- 这为那些想引入 OpenTelemetry、但不想一次性替换掉所有现有 agent 的团队提供了一条采用路径
- 无论你的 collector 是直接发到后端，还是通过网关层处理遥测，OpAMP 支持都能让你把受支持的 OTel Collector 纳入统一的管理工作流
- 然后你可以用 Fleet Management 管理受支持的 OTel 网关及其共享处理配置

**行文脉络**

- **使用适合你基础设施的部署模式**
- **把你的 OTel 集群纳入 Fleet Management**

*（本段由正文结构与核心要点自动整理。）*
