# 用 Grafana、Timescale 与 Sentilo 监控智慧城市

> 原文标题：Monitoring smart cities with Grafana, Timescale, and Sentilo
> 原文链接：https://grafana.com/blog/monitoring-smart-cities-with-grafana-timescale-and-sentilo/
> 发布日期：2023-05-27

---


## 核心要点

- 例如，巴塞罗那的 Sentilo 实例每天处理超过 750 万条消息
- Sentilo API 提供服务用于与目录交互、以及发布实时数据（1）。数据随后被存入对应仓库（2）
- Sentilo 提供用于不同管理目的的 Web 界面（5）。管理员可以管理目录并可视化实时数据。而借助 Grafana，用户可以探索历史数据库并构建特定仪表盘（6）
- 一个定制的 Sentilo 连接器（基于与 Redis streams 协作的通用 agent 架构）接收数据并存入 TimescaleDB（3）
- 传感器的元数据通过另一个专用模块周期性地同步到 Timescale 数据库（4）

## 导读

*Miquel 是 [Seidor Opentrends](https://www.opentrends.us/en) 的项目经理，专注于智慧城市、数据与 IoT 项目。Seidor Opentrends 总部位于巴塞罗那，在世界各地设有办公室，提供端到端的高质量 IT 转型服务，并为西班牙各地市政机构提供开源与软件架构方面的咨询。*（全文分 2 个小节展开。）

---

在 Seidor OpenTrends，我们构建并维护 [Sentilo](https://www.sentilo.io/wordpress/)——一个面向智慧城市的开源传感器与执行器平台。作为这项工作的一部分，我们一直在寻找方式来集成其他开源项目，在提升智慧城市效率的同时省时省钱。

就像拼拼图一样，我们试着在扩展过程中纳入最适合每种场景的开源工具。Sentilo 最初在 2012 年作为一个小型 IoT 项目与巴塞罗那市议会合作开发。今天，Sentilo 已是一个成熟产品，拥有由公共与私营机构组成的多元社区支持。例如，[巴塞罗那的 Sentilo 实例](https://connecta.bcn.cat/connecta-catalog-web/stats/)每天处理超过 750 万条消息。Seidor Opentrends 为多个客户维护 Sentilo，既有本地部署，也通过其衍生公司 [Thingtia](https://www.thingtia.cloud/en/home-2/) 提供 SaaS 部署。它还在[巴塞罗那市议会](https://ajuntament.barcelona.cat/digital/en/digital-transformation/urban-technology/sentilo)的支持下维护 Sentilo 社区。

随着这种增长，我们需要扩展支撑该平台的开源拼图。我们最近纳入了 Grafana 与 TimescaleDB，两者都已成为我们智慧城市方案中的重要一环。本文我将解释一个客户需求如何促使我们用 Grafana 构建新的可定制可视化，并帮助改进了智慧城市中的一系列流程。

> 💡 **译注**：Sentilo 的架构里有一个非常典型的时序数据模式：**热数据放内存、冷数据落时序库**。Redis 承载实时数据以满足亚秒级分发，但内存很贵且易失，所以必须把历史数据下沉到 TimescaleDB（PostgreSQL 的时序扩展，自动做时间分区）。这类「冷热分层」在可观测性后端里完全同构——Mimir、Loki、Tempo 都是把近期数据放在内存/本地盘、老数据放进对象存储。

## 把 Grafana 与 TimescaleDB 搭配起来

Sentilo 的主要目标之一，是尽可能快地把信息投递给订阅它的模块。这些模块通常是其他系统或数据源，例如能源监控系统或企业数据湖。为此，智慧城市传感器采集的数据（来自车辆、配电盘等等）存放在内存中，从而获得高性能。但内存很贵。这个仓库只是临时的，我们仍然需要长期存储来保存历史数据。

在我们的一些 Sentilo 部署中，用户已有自己的遗留数据湖来做这件事，因此我们提供了一组面向不同目标仓库的连接器，包括 Kafka、Elasticsearch 以及市面上最常见的几种关系型数据库。但这种方案并不适合所有人，因为规模和成本都受限。所以当一位客户要求我们从零为他们建立历史数据仓库并与其 Sentilo 平台集成时，我们不得不评估若干方案，以为该场景提供合适的解。

我们需要的东西要能帮助我们在数据流动过程中处理信息，同时仍然让我们通过基于 Web 的交互式可视化工具来探索与发现历史数据。我们在系统监控方面用过一些 [Grafana](https://grafana.com/grafana/?pg=blog&plcmt=body-txt)，了解它强大的特性以及众多可嵌入的数据源。因此，在分析了市面上的其他选项并做了若干 PoC 之后，我们确定了如下组合：

- [Timescale](https://www.timescale.com/)。这个基于 PostgreSQL 的开源时序数据库，在处理海量数据时提供了高性能与可扩展性。它还通过 SQL 给了我们一个熟悉的工作环境。
- Grafana。这个开源可视化工具拥有大量强大的仪表盘。它还为我们的一些场景提供了有意思的能力，比如嵌入内容、多租户与仪表盘共享。

如架构图所示，我们的智慧城市平台依赖于数据库、传感器、连接器与 Grafana 的组合。下面是这些部分如何协同工作的简要说明：

- Sentilo 把传感器数据存进两个不同的数据库：Redis 存实时数据，MongoDB 存传感器目录元数据。
- Sentilo API 提供服务用于与目录交互、以及发布实时数据（1）。数据随后被存入对应仓库（2）。
- 一个定制的 Sentilo 连接器（基于与 Redis streams 协作的通用 agent 架构）接收数据并存入 TimescaleDB（3）。
- 传感器的元数据通过另一个专用模块周期性地同步到 Timescale 数据库（4）。
- Sentilo 提供用于不同管理目的的 Web 界面（5）。管理员可以管理目录并可视化实时数据。而借助 Grafana，用户可以探索历史数据库并构建特定仪表盘（6）。
- Sentilo 还包含一个面向市民的 Web 界面，任何市民都可以[探索城市地图](https://connecta.bcn.cat/connecta-catalog-web/component/map)，查看传感器及其可公开访问的数据。

通过 Grafana，我们能够交付更丰富、更具交互性、并按具体行业或类型定制的可视化，并把它无缝集成进平台的公开网站。

该方案已在[巴塞罗那智慧大区（Barcelona Smart Region）](https://sentilo.diba.cat/sentilo-catalog-web/component/map?multitenantIsEnabled=true)的 Sentilo 实例上落地，也通过 Thingtia 在西班牙 Eivissa 镇议会落地。它在海量数据（数百万条消息）与长时间跨度（数年）之上，为我们提供了交互式搜索与发现框架，同时依然保持出色的性能。

Grafana 仪表盘被嵌入标准 Sentilo 公开可视化器中，并关联到不同领域：噪声监测、空气质量、灌溉、喷泉与能源监控。我们的客户随后可以自主构建自己的强大仪表盘，并与其他 Sentilo 社区成员共享。

下图示意 Sentilo + TimescaleDB + Grafana 的整体结构：

```
                     ┌───────────────────────────────┐
   传感器/执行器 ────▶│      Sentilo API（(1)）       │
   （车辆、配电盘、   └───────┬───────────────┬───────┘
     噪声、水质…）            │ 实时数据(2)   │ 元数据
                             ▼               ▼
                    ┌─────────────┐   ┌─────────────┐
                    │ Redis       │   │ MongoDB     │
                    │ 内存实时库  │   │ 目录元数据  │
                    └──────┬──────┘   └──────┬──────┘
                           │ Redis streams   │
                           ▼                 │ 周期同步(4)
                    ┌─────────────────────┐  │
                    │ Sentilo connector (3)│  │
                    └──────────┬──────────┘  │
                               ▼             ▼
                    ┌───────────────────────────────┐
                    │ TimescaleDB（PostgreSQL 时序）│
                    │  · 历史数据（冷数据）         │
                    └───────────────┬───────────────┘
                                    │ PostgreSQL 数据源
                                    ▼
        ┌─────────────────────────────────────────────────┐
        │ Grafana（6）                                    │
        │  · 历史数据探索 / 按领域定制仪表盘              │
        │  · 嵌入 Sentilo 公开可视化器 (5)                │
        │  · 多租户、仪表盘共享                           │
        └─────────────────────────────────────────────────┘
                     │
                     ▼
        市民门户：城市地图 / 公开数据
```

热路径（Redis）负责「快」，冷路径（TimescaleDB + Grafana）负责「久」与「深」。

## 用 Grafana 从大数据中获取价值

当然，你始终要记住：处理海量数据与过滤器时，必须优化查询、添加索引，或者限制仪表盘能处理的数据量，尤其是当这些功能对公众开放时。如果你想压住成本、并让查询快速返回结果，这一点很重要。

不过，这套方案已被证明是处理海量数据的一个很好的思路。它帮助我们探索与发现数据，我们也能通过组合不同来源提取有价值的信息。它也是构建强大仪表盘的好办法，且这些仪表盘可以轻松嵌入任意数量的城市专用网站。

如果你想进一步了解 Sentilo 如何工作，或如何把它纳入你自己的智慧城市计划，请访问[社区站点](http://www.sentilo.io)。你可以免费下载它、以 [SaaS](http://www.thingtia.cloud) 方式使用它，或者向我们索取量身定制的[方案](https://www.opentrends.net/en/most-versatile-iot-platform-planet)。

*想和社区分享你的 Grafana 故事与仪表盘？给我们写封信：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- 例如，巴塞罗那的 Sentilo 实例每天处理超过 750 万条消息
- Sentilo API 提供服务用于与目录交互、以及发布实时数据（1）。数据随后被存入对应仓库（2）
- Sentilo 提供用于不同管理目的的 Web 界面（5）。管理员可以管理目录并可视化实时数据。而借助 Grafana，用户可以探索历史数据库并构建特定仪表盘（6）

**行文脉络**

- 把 Grafana 与 TimescaleDB 搭配起来
- 用 Grafana 从大数据中获取价值

*（本段由正文结构与核心要点自动整理。）*
