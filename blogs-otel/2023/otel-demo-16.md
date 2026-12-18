# OpenTelemetry Demo 1.6 发布

> 原文标题：OpenTelemetry Demo 1.6 released
> 原文链接：<https://opentelemetry.io/blog/2023/otel-demo-16/>
> 发布日期：2023 年

---

## 核心要点

- 这是 Demo 项目首次集成日志数据库，选择了 OpenSearch 作为日志存储后端（因其开源许可与项目对齐）
- Logs 的真正价值在于弥合应用追踪和基础设施之间的差距
- 未来几个版本将增强这一场景，计划收集 Kubernetes、Envoy 等与 Demo 相关的基础设施日志

## 导读

OpenTelemetry Demo 已更新至 1.6 版本，并引入了对 OpenTelemetry [Log 信号](https://opentelemetry.io/docs/concepts/signals/logs/)的 alpha 级支持！（全文分 3 个小节展开。）

---

## 关于 logs 的几点想法

为什么我们认为 logging 支持还处于 alpha 阶段？原因有几个。最重要的一点是：这是 demo 首次随发布附带日志数据库。我们选择 [OpenSearch](https://opensearch.org/) 作为日志存储后端，因为它是一个流行且与项目许可证兼容的选择。值得注意的是，demo 并不依赖应用级日志——你关心的所有信息都可以作为 span 获取。

> 💡 **译注**：OpenTelemetry 的思路是让 traces、metrics、logs 三大信号协同工作。许多传统上靠日志获取的信息也可通过 span 的事件（span events）和属性（attributes）承载。

logs 真正大放异彩的场景在于弥合应用 tracing 与基础设施之间的缺口。在接下来的几个版本中，我们计划通过收集 Kubernetes、Envoy 以及其他与 demo 相关的日志来强化这一方向。

如果这听起来是个有趣的难题，欢迎成为[贡献者](https://github.com/open-telemetry/opentelemetry-demo/blob/59c9b2ca32be41e464fedc1eed6dcf4ad1503c3d/CONTRIBUTING.md?from_branch=main)！我们也欢迎你就如何改进 logging 支持提出反馈。

## 其他变更

本次发布还在 Kubernetes 方面带来了一些不错的增强——例如，你可以增加每个服务的副本数。同时，项目中大量依赖也得到了更新。

## 下一步？

随着 logging 的加入，demo 在功能上已基本完整。不过仍有许多工作可做，未来几个月我们将重点关注以下几个方向：

- 增加更多有文档说明的场景，展示 OpenTelemetry 如何用于解决真实世界的问题。
- 确保 demo 反映 OpenTelemetry 的功能矩阵，充分展示项目能做的每一件事。
- 改进仪表板，并为 demo 增加告警、SLO 等可观测性特性。
- 在其他客户端和前端 RUM（Real User Monitoring）功能发布时予以支持。

一如既往，我们欢迎你对 demo 的反馈；如果你正在寻找一个开始贡献的入口，demo 是个绝佳的起点！

请查看 [demo 仓库](https://github.com/open-telemetry/opentelemetry-demo)获取更多信息，以及最新发布。

---

## 总结

**关键结论**

- 这是 Demo 项目首次集成日志数据库，选择了 OpenSearch 作为日志存储后端（因其开源许可与项目对齐）
- Logs 的真正价值在于弥合应用追踪和基础设施之间的差距
- 未来几个版本将增强这一场景，计划收集 Kubernetes、Envoy 等与 Demo 相关的基础设施日志

**行文脉络**

- 关于 logs 的几点想法
- 其他变更
- 下一步？

*（本段由正文结构与核心要点自动整理。）*
