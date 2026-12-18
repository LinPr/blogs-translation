# VictoriaLogs 全面释放：Cluster 版本发布，带来卓越的线性扩展能力

> 原文标题：VictoriaLogs Unleashed: Cluster Version Now Available for Exceptional, Linear Scaling
> 原文链接：https://victoriametrics.com/blog/victorialogs-unleashed-cluster-version-now-available-for-exceptional-linear-scaling/
> 发布日期：2025-06-19

---


## 核心要点

- VictoriaLogs 是一个开源、易用的日志数据库，资源高效且速度快，相比同类方案最多可节省 30 倍 RAM 和 15 倍磁盘空间
- 1. vlinsert：负责日志写入，接受所有支持的协议传入的数据，并把它们智能地分发到可用的存储节点
- 2. vlstorage：存储日志数据的主力
- 3. vlselect：处理传入的查询，把它们分发到相关的 vlstorage 节点，处理结果并返回给用户
- 无缝迁移（Seamless Migration）：从单节点设置升级非常简单。现有的单节点实例可以直接成为新集群中的 vlstorage 节点——只需升级可执行文件并更新配置！

## 导读

VictoriaLogs 是一个开源、易用的日志数据库，资源高效且速度快，相比同类方案最多可节省 30 倍 RAM 和 15 倍磁盘空间；1. vlinsert：负责日志写入，接受所有支持的协议传入的数据，并把它们智能地分发到可用的存储节点；2. vlstorage：存储日志数据的主力。全文分 6 个小节展开。

---

你们提需求，我们来实现！

我们很高兴地宣布 [VictoriaLogs Cluster 版本](https://docs.victoriametrics.com/victorialogs/cluster/)发布——这是用户社区呼声最高、最受期待的更新之一。这标志着 VictoriaLogs 迈出了重要一步，使用户能够处理远超单节点极限的日志量和写入速率。
VictoriaLogs 是一个开源、易用的日志数据库，资源高效且速度快，相比同类方案最多可节省 30 倍 RAM 和 15 倍磁盘空间。
如果你一直在垂直扩展的边界上苦苦支撑，那么水平扩展的解决方案现在来了！

## 为什么需要 Cluster 模式？解决扩展性上限

虽然单节点 VictoriaLogs 提供了出色的效率和简洁性（如果它能满足你的需求，它仍然是首选！），但我们知道许多用户的规模已经到达单机 CPU、RAM、存储或 I/O 的瓶颈。
VictoriaLogs Cluster 通过提供强大的水平扩展能力直接解决这一问题。你现在可以把日志基础设施分布到多个节点上，确保性能和容量能够跟上不断增长的需求。

> 💡 **译注**：VictoriaLogs 的 cluster 版本沿用 VictoriaMetrics 组件式的设计思路，把职责拆成三个独立进程：`vlinsert`（写入）、`vlstorage`（存储）、`vlselect`（查询）。关键之处在于 **`vlstorage` 就是一个完整的单节点 VictoriaLogs 实例**，因此不存在「cluster 专用存储格式」——单机数据可以直接变成集群的一部分，这也是文中「无缝迁移」的技术基础。

## 简单而强大的架构

VictoriaLogs Cluster 在单节点版本的基础上引入了直截了当的分布式架构。上手设计得非常简单。你可以从一个最小集群开始：`vlstorage` 节点就用你现有的单节点实例，只额外加上轻量的 `vlinsert` 和 `vlselect` 组件。

1. **vlinsert**：负责日志写入，接受所有支持的协议传入的数据，并把它们智能地分发到可用的存储节点。
2. **vlstorage**：存储日志数据的主力。**关键点在于，每个 vlstorage 节点本质上就是一个单节点 VictoriaLogs 实例**，因此迁移可以无缝完成。
3. **vlselect**：处理传入的查询，把它们分发到相关的 vlstorage 节点，处理结果并返回给用户。
   这些组件各自都可以独立扩展，让你能按工作负载需求精确调整集群资源——无论你需要更强的写入能力、更多的查询容量，还是更大的存储。

下图示意 cluster 模式下的写入与查询链路：写入侧由 `vlinsert` 分发，查询侧由 `vlselect` 汇聚。

```
                 写入                                     查询
  客户端          ┌──────────┐             客户端         ┌──────────┐
  ┌────────┐      │ vlinsert │             ┌────────┐     │ vlselect │
  │ 日志源 │─────▶│          │             │ 用户   │────▶│          │
  └────────┘      └────┬─────┘             └────────┘     └────┬─────┘
                       │ 按 stream 分发                       │ fan-out
          ┌────────────┼────────────┐            ┌────────────┼────────────┐
          ▼            ▼            ▼            ▼            ▼            ▼
     ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐
     │vlstorage│  │vlstorage│  │vlstorage│  │vlstorage│  │vlstorage│  │vlstorage│
     │ (node1) │  │ (node2) │  │ (node3) │  │ (node1) │  │ (node2) │  │ (node3) │
     └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘
        每个节点 = 一个完整的单节点 VictoriaLogs 实例，可独立扩缩容
```

## VictoriaLogs Cluster 的核心优势：

- **线性扩展（Linear Scalability）**：摆脱单机限制。VictoriaLogs Cluster 的性能和容量随节点数量线性增长，让你的扩展可预期。
- **无缝迁移（Seamless Migration）**：从单节点设置升级非常简单。现有的单节点实例可以直接成为新集群中的 vlstorage 节点——只需升级可执行文件并更新配置！
- **全局查询视图（Global Query View）**：需要查看跨站点、跨环境的日志？`vlselect` 支持跨多个 `vlstorage` 节点、甚至跨完全独立的 VictoriaLogs 集群（或单节点实例）查询，把结果汇总为单一视图。
- **架构灵活性（Architectural Flexibility）**：写入、查询和存储可独立扩展。你甚至可以为复杂环境构建多级集群（multi-level cluster）结构。
- **专注性能（Performance Focused）**：为高效的分布式运行而设计，包括自动性能调优以及通过压缩设置管理网络流量的选项。
- **运维简洁（Operational Simplicity）**：尽管是分布式系统，我们仍专注于保持 VictoriaMetrics 产品一贯的易用性，包括清晰的配置，以及把熟悉的单节点实例作为核心存储组件。由于使用 HTTP，用户可以很容易地接入工具来加固、路由和修改传输中的数据。

## 何时选择 Cluster，何时选择单节点

需要再次强调：如果你的日志需求用单节点 VictoriaLogs 实例就能从容满足（也许只是给那台单机加配置），那它仍然是更简单、通常也更高性能的选择，因为没有网络开销。而且得益于[存储模式双重性（storage mode duality）特性](https://docs.victoriametrics.com/victorialogs/cluster/#single-node-and-cluster-mode-duality)，需要时升级到 cluster 模式非常容易。
cluster 版本专门面向**必须跨多台机器水平扩展**的场景——也就是你已经撞到了单机上限的时候。

下图示意两者的选择路径：

```
                    当前单节点是否够用？
                            │
              ┌─────────────┴─────────────┐
              │ 是                        │ 否（CPU/RAM/磁盘/IO 触顶）
              ▼                           ▼
      ┌───────────────┐           ┌───────────────────┐
      │ 继续用单节点  │           │ 升级为 cluster    │
      │ 无网络开销    │           │ vlinsert          │
      │ 运维最简单    │           │ vlstorage × N     │
      └───────┬───────┘           │ vlselect          │
              │                   └─────────┬─────────┘
              │   存储模式双重性，随时切换  │
              └──────────────◀──────────────┘
```

## 开始使用

准备好扩展了吗？搭建一个基础集群很简单。我们的文档包括：

- Cluster 架构总览：[文档](https://docs.victoriametrics.com/victorialogs/cluster/#single-node-and-cluster-mode-duality)
- 快速开始指南：[按这些步骤，几分钟内即可在本地跑起多节点集群！](https://docs.victoriametrics.com/victorialogs/cluster/#quick-start)
- 使用容器工具部署：为便于本地开发和测试，我们提供了 Docker Compose 示例。对于 Kubernetes 上的生产部署，有官方 Helm chart 可简化配置。
- 安全最佳实践：[了解如何保护集群组件之间的通信](https://docs.victoriametrics.com/victorialogs/cluster/#security)。

## 分享你的反馈

cluster 版本的到来是 VictoriaLogs 的一个重要里程碑，它直接源自我们出色用户群体的需求与反馈。我们非常期待看到你如何利用这一新能力来大规模管理日志。

下载[最新版本](https://docs.victoriametrics.com/victorialogs/quickstart/)，查阅文档，并加入我们的[社区渠道](https://victoriametrics.com/community/)分享反馈！

---

## 总结

**关键结论**

- VictoriaLogs 是一个开源、易用的日志数据库，资源高效且速度快，相比同类方案最多可节省 30 倍 RAM 和 15 倍磁盘空间
- 1. vlinsert：负责日志写入，接受所有支持的协议传入的数据，并把它们智能地分发到可用的存储节点
- 2. vlstorage：存储日志数据的主力

**行文脉络**

- 为什么需要 Cluster 模式？解决扩展性上限
- 简单而强大的架构
- VictoriaLogs Cluster 的核心优势：
- 何时选择 Cluster，何时选择单节点
- 开始使用
- 分享你的反馈

*（本段由正文结构与核心要点自动整理。）*
