# 如何用 Grafana Cloud 观测你的 TensorFlow Serving 实例

> 原文标题：How to observe your TensorFlow Serving instances with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-observe-your-tensorflow-serving-instances-with-grafana-cloud/
> 发布日期：2023-06-21

---


## 核心要点

- 1. 登录你的 Grafana Cloud 账号——使用 TensorFlow Serving 集成需要它
- 2. 在你的 TensorFlow Serving 实例中启用指标的生成与批处理
- 3. 安装 TensorFlow Serving 集成，并配置 Grafana Agent 采集它的日志与指标
- 它消除了为生产环境把 AI 模型通过 API 暴露出去供消费的复杂度，提供了模型版本管理、自动请求批处理、金丝雀发布支持以及 A/B 测试等特性
- 链路里唯一「主动」的一步是 Agent 的拉取，所以指标缺失最常见的两个原因，要么是模型服务器没开监控端点，要么是 Agent 的抓取配置没指到正确端口

## 导读

过去几年，AI 与机器学习的世界以更快的节奏演进，而 ChatGPT、DALL-E 与 Stable Diffusion 的出现让这个话题获得了更多关注。意识到这一点，Grafana Labs 为监控最常用的机器学习模型服务器之一——TensorFlow Serving——准备了一套集成。（全文分 3 个小节展开。）

---

[TensorFlow Serving](https://github.com/tensorflow/serving) 是一个开源、灵活的 serving 系统，为大规模使用机器学习模型而构建。它消除了为生产环境把 AI 模型通过 API 暴露出去供消费的复杂度，提供了模型版本管理、自动请求批处理、金丝雀发布支持以及 A/B 测试等特性。

让我带你了解如何[开始使用这套方案](https://grafana.com/solutions/tensorflow-serving/monitor/?pg=blog&plcmt=body-txt)，把监控你的 AI 环境变成一件愉快而轻松的事。

## 如何用 Grafana Cloud 配置 TensorFlow Serving

这套集成依赖 TensorFlow Serving 内置的 Prometheus 指标服务器来生成遥测数据。你可以按以下简单步骤开始用 Grafana Cloud 监控你的部署：

1. 登录你的 Grafana Cloud 账号——使用 TensorFlow Serving 集成需要它。如果你还没有 Grafana Cloud 账号，可以[立即注册免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在你的 TensorFlow Serving 实例中启用指标的[生成与批处理](https://www.tensorflow.org/tfx/serving/serving_config?hl=pt-br#monitoring_configuration)。
3. 安装 TensorFlow Serving 集成，并配置 Grafana Agent 采集它的日志与指标。更多信息请参考我们的[集成安装与管理文档](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=body-txt)。关于为该集成配置 Grafana Agent 的细节，请参考 [TensorFlow Serving 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-tensorflow/?pg=blog&plcmt=body-txt#post-install-configuration-for-the-tensorflow-integration)。

> 💡 **译注**：TensorFlow Serving 的指标暴露方式是**进程内嵌的 Prometheus exporter**，而不是 OTLP 或 statsd——它直接在 `/monitoring/prometheus/metrics` 路径上吐 Prometheus 文本格式。这意味着 Grafana Agent 在这里扮演的是「带服务发现的 Prometheus scraper」角色：它按固定间隔去拉取，而不是等模型服务器主动推送。理解这点很重要，因为「拉模式」决定了几个运维特征——模型服务器必须**持续**可达（短暂重启只是丢几个点），抓取间隔决定了延迟下限，而 Agent 侧的 `scrape_configs` 才是指标裁剪（`metric_relabel_configs`）的实际发生地。

下图示意从模型推理到指标落盘的完整链路：

```
  ┌──────────────────────────────────────────────┐
  │        TensorFlow Serving 实例               │
  │  ┌────────────────────────────────────────┐  │
  │  │ 模型加载 / 推理 / 批处理队列           │  │
  │  └───────────────┬────────────────────────┘  │
  │                  │ 进程内统计               │
  │                  ▼                          │
  │  ┌────────────────────────────────────────┐  │
  │  │ 内嵌 Prometheus exporter               │  │
  │  │ /monitoring/prometheus/metrics         │  │
  │  └───────────────┬────────────────────────┘  │
  └──────────────────┼───────────────────────────┘
                     │ ① HTTP 拉取（scrape，按间隔）
                     ▼
           ┌──────────────────────┐
           │   Grafana Agent      │  ② 裁剪 / 打标签 / 远程写
           │  (scrape + remote    │
           │   write)             │
           └──────────┬───────────┘
                      │ ③ remote_write
                      ▼
           ┌──────────────────────┐
           │  Grafana Cloud       │──▶ 预置仪表盘 + 告警
           │  (Metrics / Mimir)   │
           └──────────────────────┘
```

链路里唯一「主动」的一步是 Agent 的拉取，所以指标缺失最常见的两个原因，要么是模型服务器没开监控端点，要么是 Agent 的抓取配置没指到正确端口。

## 开始监控你的 TensorFlow Serving 实例

集成安装好之后，你会看到为 TensorFlow Serving 预置的两张仪表盘，以及一组与 TensorFlow Serving 相关的告警，它们会被自动安装进你的 Grafana Cloud 账号。

### TensorFlow Serving 概览仪表盘

这张仪表盘基于内嵌 Prometheus 服务器暴露的全部指标，给出 TensorFlow Serving 实例的整体概览。

被监控的关键指标如下：

- 模型请求速率（`:tensorflow:serving:request_count`）
- 模型请求延迟（`:tensorflow:serving:request_latency_count`）
- 模型运行时延迟（`:tensorflow:serving:runtime_latency_count`）
- 图执行次数（`:tensorflow:core:graph_runs`）
- 批处理队列延迟与吞吐（`:tensorflow:serving:batching_session:queuing_latency_count`）

你也可以直接从仪表盘查看 TensorFlow 实例的日志。

### TensorFlow Serving 告警

这套集成还打包了两条顺手的告警。

**TensorFlowModelRequestHighErrorRate**

这条告警监控 `tensorflow:serving:request_count` 指标，如果在过去 5 分钟内超过 30% 的请求状态不是 `OK`，则以 `Critical` 严重级别告警。这意味着你的模型服务或请求本身出了问题。

**TensorFlowServingHighBatchQueuingLatency**

这条告警监控 `tensorflow:serving:batching_session:queuing_latency` 指标的速率，如果过去 5 分钟内高于 5000000µs，则以 `Warning` 严重级别告警。这将是模型服务中的一处瓶颈，导致响应延迟。

所有告警阈值都是默认示例，可以按你环境的需求进行配置。

## 今天就开始监控 TensorFlow Serving

这些仪表盘与告警能帮你以轻松的方式把 TensorFlow Serving 监控跑起来，这也是这套集成的目标。

试试我们的 TensorFlow Serving 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道找到我们。

如果你想监控更多环境，请看我们的[解决方案页面](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，那里列出了你可以用 Grafana Cloud 可视化与监控的其他工具与平台。在 Grafana Labs，我们秉持[「大帐篷」理念](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx#.ZGYza3bMKJE)：在尽可能多的数据源与环境上提供一致的体验，我们也在持续扩展集成以满足社区的需求。

*Grafana Cloud 是上手指标、日志、trace 与仪表盘的最简单方式。我们有慷慨的永久免费额度，以及适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 1. 登录你的 Grafana Cloud 账号——使用 TensorFlow Serving 集成需要它
- 2. 在你的 TensorFlow Serving 实例中启用指标的生成与批处理
- 3. 安装 TensorFlow Serving 集成，并配置 Grafana Agent 采集它的日志与指标

**行文脉络**

- 如何用 Grafana Cloud 配置 TensorFlow Serving
- 开始监控你的 TensorFlow Serving 实例
- 今天就开始监控 TensorFlow Serving

*（本段由正文结构与核心要点自动整理。）*
