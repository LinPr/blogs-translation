# Grafana Loki 3.4：标准化存储配置、容量规划指南，Promtail 并入 Alloy

> 原文标题：Grafana Loki 3.4: Standardized storage config, sizing guidance, and Promtail merging into Alloy
> 原文链接：https://grafana.com/blog/grafana-loki-3-4-standardized-storage-config-sizing-guidance-and-promtail-merging-into-alloy/
> 发布日期：2025-02-14

---


## 核心要点

- Loki 3.4 引入了对 Thanos Object Storage Client 的支持，使 Grafana 各 OSS 数据库之间的存储配置更一致
- Loki 3.4 还标志着 Promtail 正式并入 Grafana Alloy，这是我们为用户提供单一遥测采集器这一努力的一部分
- Thanos 对象存储配置在 Loki 3.4 中是可选的，让你可以按自己的节奏迁移
- 建议基于各相关组件的 p90 资源利用率
- Grafana Loki 3.4 版本来了，带来一波新改进：标准化 Loki 的对象存储、帮你为实例选择合适规模，以及增强乱序日志的摄取能力

## 导读

Grafana Loki 3.4 版本来了，带来一波新改进：标准化 Loki 的对象存储、帮你为实例选择合适规模，以及增强乱序日志的摄取能力。（全文分 2 个小节展开。）

---

[Loki 3.4](https://grafana.com/docs/loki/v3.4.x/?pg=blog&plcmt=body-txt) 还标志着 Promtail 正式并入 Grafana Alloy，这是我们为用户提供单一遥测采集器这一努力的一部分。内容很多，我们开始吧。

## Loki 功能更新

### 基于 Thanos 的新对象存储配置客户端

Loki 3.4 引入了对 [Thanos Object Storage Client](https://github.com/thanos-io/objstore) 的支持，使 Grafana 各 OSS 数据库之间的存储配置更一致。Thanos 是一个被广泛采用的 CNCF 项目，为 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 指标提供高可用的长期存储与查询。通过采用其对象存储客户端，Loki 对齐了一个经过验证、维护良好且可观测性社区许多人已在依赖的开源标准。

> 💡 **译注**：统一到 Thanos objstore 的价值不在「多支持一个后端」，而在配置语义收敛。此前 Loki、Mimir、Pyroscope 各自实现对象存储客户端，同一份 S3 权限、超时、分片参数要按三套 schema 各写一遍，升级时还容易只改了其中一处；共用同一个库之后，一份配置可在多个数据库间复用，重试、限流、校验等行为也随库一起统一，排查跨产品的存储问题不必先分辨是哪个实现。

如果你已经在使用 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 或 [Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt)，现在可以为 Loki 复用相同的存储配置，减少配置工作与重复。

Thanos 对象存储配置在 Loki 3.4 中是可选的，让你可以按自己的节奏迁移。在未来的版本中，我们会把 Thanos 配置设为默认存储客户端，并把现有存储配置标记为 deprecated。

采用 Thanos Object Storage Client 符合我们拥抱开放标准的理念，我们想感谢 [Thanos 维护者](https://github.com/thanos-io/thanos/blob/main/MAINTAINERS.md)构建并维护这个出色开源库的工作！

### 新的容量规划指南

Loki 3.4 标志着[容量规划指南（sizing guidance）页面](https://grafana.com/docs/loki/latest/setup/size/?pg=blog&plcmt=body-txt)的回归，它帮助用户确定在[微服务模式](https://grafana.com/docs/loki/latest/get-started/deployment-modes/?pg=blog&plcmt=body-txt#microservices-mode)下运行 Loki 所需的 CPU 与内存。我们根据运行 Loki 支撑 Grafana Cloud Logs 的最新经验更新了该指南。基于预期摄取量，Loki 集群被划分为三个层级（规模）的部署。建议基于各相关组件的 p90 资源利用率。

详细的容量规划指南是客户与用户频繁提出的需求——他们想弄清如何为自己的部署规划规模，所以我们很高兴在这个最新版本中提供它。

### 更快从日志中获得价值的更多方式

- Loki 的乱序支持已扩展，允许摄取任意旧的日志行。要启用该特性，请把 `time_sharding_enabled` 设为 true。
- 现在更容易享受[结构化元数据（structured metadata）](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)的好处：新增了在摄取时把字段提取为结构化元数据的特性。
- Loki Helm chart 有若干改进，包括支持 `topologySpreadConstraints` 与 Loki 的 overrides exporter。

## Promtail 并入 Alloy

多年来，Grafana Labs 开发了多个不同的 agent 来帮助用户采集遥测数据。我们构建了 Grafana Agent，为 Loki 日志推出 Promtail，为 Kubernetes 特定场景增加了 Grafana Agent Operator，等等。这些工具各自都发挥了重要作用，但我们持续听到反馈：运维人员更希望有一个工具覆盖他们所有的可观测性需求。

因此，我们一直朝着精简、统一且基于开放标准的遥测采集方式努力，这催生了去年发布的 [Grafana Alloy](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=blog&plcmt=body-txt)——我们对 OpenTelemetry Collector 的开源发行版，也是唯一包含原生 Prometheus 指标高性能 pipeline 的发行版。

在朝着这一遥测采集新愿景迈进的过程中，我们采取下一步：弃用 Promtail，并将其能力完全并入 Alloy。

这一举措酝酿已久，我们相信 Alloy 能在不降低用户体验的前提下维持 Promtail 的功能。我们还构建了迁移工具，使过渡尽可能容易，Loki 用户可以用最小的开销采纳 Alloy。

> Promtail 的弃用时间线如下：
>
> - **2025-02-13：长期支持（LTS）：** Promtail 进入 LTS 阶段，继续提供商业支持、安全更新与关键修复。
> - **2026-03-02：生命周期结束（EOL）：** 不再提供任何支持或更新。

Alloy 是采集 Prometheus 兼容指标最高效、最具成本效益的方式。它消除了为采集不同遥测信号而需要多个独立 agent 或客户端的需要。与 Promtail 不同，Alloy 100% 兼容 OTLP，具备原生 Prometheus pipeline，并支持 metrics、logs、traces 与 profiles。如果你采集的不只是日志，Alloy 会减少你需要安装、配置与管理的 agent 数量。

下图对比 Promtail 与 Alloy 的采集能力范围：

```
   Promtail（仅日志）                Alloy（统一采集）
 ┌──────────────────┐        ┌────────────────────────────┐
 │  log files       │        │  ┌──────────┐              │
 │      │           │        │  │ metrics  │──┐           │
 │      ▼           │        │  ├──────────┤  │           │
 │  ┌────────────┐  │        │  │ logs     │  │  pipeline │
 │  │  scrape /  │  │        │  ├──────────┤  ├─▶ OTLP /  │
 │  │  tail      │  │        │  │ traces   │  │   PromRW  │
 │  └─────┬──────┘  │        │  ├──────────┤  │           │
 │        │         │        │  │ profiles │──┘           │
 │        ▼         │        │  └──────────┘              │
 │   Loki push API  │        │  原生 Prometheus pipeline  │
 └──────────────────┘        └────────────────────────────┘
```

对只采集日志的场景，Promtail 仍然可用（直到 EOL）；但只要涉及第二种信号，Alloy 就能省掉一整套 agent。

### 从 Promtail 迁移到 Alloy

我们编写了迁移文档，你可以在 [Loki](https://grafana.com/docs/loki/latest/setup/migrate/migrate-to-alloy/?pg=blog&plcmt=body-txt) 与 [Alloy](https://grafana.com/docs/alloy/latest/set-up/migrate/from-promtail/?pg=blog&plcmt=body-txt) 文档中找到。文档中包含一个迁移工具，可用一条命令把你的 Promtail 配置转换为 Alloy 配置。

如果你想要更动手的方式学习 Alloy，我们有几个交互式教程：

- [使用 Alloy 把日志发送到 Loki](https://grafana.com/docs/alloy/latest/tutorials/send-logs-to-loki/?pg=blog&plcmt=body-txt)
- [通过 Kafka 使用 Alloy 把日志发送到 Loki](https://grafana.com/docs/alloy/latest/set-up/migrate/from-promtail/?pg=blog&plcmt=body-txt)

如果你更偏好 OpenTelemetry Collector，我们也已经覆盖：

- [使用 Alloy 把 OpenTelemetry 日志发送到 Loki](https://grafana.com/docs/loki/latest/send-data/alloy/examples/alloy-otel-logs/?pg=blog&plcmt=body-txt)
- [OpenTelemetry Collector 入门](https://grafana.com/docs/loki/latest/send-data/otel/otel-collector-getting-started/?pg=blog&plcmt=body-txt)

### 阅读最新文档，今天就开始使用 Loki 3.4

我们很期待你试用 [Loki 3.4](https://grafana.com/docs/loki/v3.4.x/?pg=blog&plcmt=body-txt) 中的所有改动。我们也在努力更新 Loki 文档，让你能更好地开始使用。

本次发布包含大幅修订的 [labels 主题](https://grafana.com/docs/loki/latest/get-started/labels/?pg=blog&plcmt=body-txt)与全新的 [cardinality 主题](https://grafana.com/docs/loki/latest/get-started/labels/cardinality/?pg=blog&plcmt=body-txt)。Query 部分的持续更新包括修订后的 [logcli 主题](https://grafana.com/docs/loki/latest/query/logcli/getting-started/?pg=grafana-loki-3-4-standardized-storage-config-sizing-guidance-and-promtail-merging-into-alloy&plcmt=in-text)与新的 [logcli 教程](https://grafana.com/docs/loki/latest/query/logcli/logcli-tutorial/?pg=blog&plcmt=body-txt)。另外还有两个新增的交互式教程：[在 Azure 上部署 Loki 教程](https://grafana.com/docs/loki/latest/setup/install/helm/deployment-guides/azure/?pg=blog&plcmt=body-txt)与 [Kubernetes Monitoring Helm 教程](https://grafana.com/docs/loki/latest/send-data/k8s-monitoring-helm/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Loki 3.4 引入了对 Thanos Object Storage Client 的支持，使 Grafana 各 OSS 数据库之间的存储配置更一致
- Loki 3.4 还标志着 Promtail 正式并入 Grafana Alloy，这是我们为用户提供单一遥测采集器这一努力的一部分
- Thanos 对象存储配置在 Loki 3.4 中是可选的，让你可以按自己的节奏迁移

**行文脉络**

- Loki 功能更新
- Promtail 并入 Alloy

*（本段由正文结构与核心要点自动整理。）*
