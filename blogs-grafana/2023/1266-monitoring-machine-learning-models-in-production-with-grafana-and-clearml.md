# 用 Grafana 与 ClearML 在生产环境中监控机器学习模型

> 原文标题：Monitoring machine learning models in production with Grafana and ClearML
> 原文链接：https://grafana.com/blog/monitoring-machine-learning-models-in-production-with-grafana-and-clearml/
> 发布日期：2023-08-19

---


## 核心要点

- 提供任何生产服务都必须包含可扩展性的考量，而技术栈中每个组件都有各自不同的扩展考量与需求
- 网络延迟与模型延迟指标是默认采集的，但 ClearML 也支持把自定义指标记录到 Prometheus
- 如果需要帮助，欢迎加入我们的 Slack 频道，社区会很乐意提供支持
- Grafana 与其最好的伙伴 Prometheus 一起，被用于 ClearML Serving 中，提供模型服务里至关重要的监控组件
- ClearML 同时支持 Grafana OSS 与 Grafana Enterprise

## 导读

*Victor Sonck 是 ClearML 的开发者关系工程师（Developer Advocate），ClearML 是一个面向机器学习运维（MLOps）的[开源平台](https://github.com/allegroai/clearml)。MLOps 平台用于促进机器学习模型在生产环境中的部署与管理。*（全文分 1 个小节展开。）

---

正如大多数机器学习工程师都能证明的，在生产环境中做模型服务（model serving）很难。但让它变简单的一种方法，是把你的模型服务引擎与 MLOps 技术栈的其余部分连接起来，然后用 Grafana 监控模型的预测结果与速度。

ClearML 本质上是一套模块化工具箱，帮助数据科学家更快地把机器学习模型推上生产。其中一件工具叫做 [ClearML Serving](https://github.com/allegroai/clearml-serving)。它同样是开源的，是构建在流行的 [NVIDIA Triton Inference Server](https://developer.nvidia.com/nvidia-triton-inference-server) 之上的 ClearML 模块，而且关键在于，它增加了若干特性，使其成为 MLOps 技术栈中更整合的一部分。

Grafana 与其最好的伙伴 Prometheus 一起，被用于 ClearML Serving 中，提供模型服务里至关重要的监控组件。ClearML 同时支持 [Grafana OSS](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 与 [Grafana Enterprise](https://grafana.com/docs/grafana/latest/introduction/grafana-enterprise/?pg=blog&plcmt=body-txt)。

本文中，你将了解 Grafana 如何在 ClearML Serving 内部被使用，为用户提供正在运行的模型的相关洞察、在模型行为异常时告警，并让他们能分析异常的模型输出（也称为**模型漂移**）。

### MLOps 对生产环境的要求

把模型部署到生产环境，不只是启动一个推理引擎实例然后维护它那么简单。额外的服务对于记录与监控服务行为（既包括实时，也包括历史分析）以及自动化发布与部署流水线都至关重要。

提供任何生产服务都必须包含可扩展性的考量，而技术栈中每个组件都有各自不同的扩展考量与需求。

### ClearML Serving 的关键特性

有了 ClearML Serving，推理服务器被连接到模型仓库，因此你可以轻松部署模型的新版本，并在需要时自动化这一过程。它还支持[金丝雀部署](https://wa.aws.amazon.com/wat.concept.canary-deployment.en.html)，因此你可以把流量逐步从旧模型切分到新模型。

日志记录也是在生产中提供任何服务的重要组成部分。ClearML Serving 在服务模型的过程中收集所有日志，并把它们发送到一台中心服务器，在那里可以被查看、被轻松搜索。所有原始的模型训练日志与部署流程日志都放在同一处，因此出问题时更容易做深度分析。

最后，还可以设置额外的自动化部署触发器。例如，当新版本的数据集到来时，ClearML Serving 可以自动在这批新数据上启动一个模型训练任务、跑一些检查，然后以完全自动化的 A/B 灰度方式把新模型部署到生产。

### 用 Grafana 做模型监控

模型监控是任何优秀服务栈的关键部分。

本质上，服务指标由 ClearML Serving 的 Inference wrapper 捕获。这个 wrapper 把数据通过一个 [Apache Kafka](https://github.com/apache/kafka) 服务发送到自定义的 ClearML Serving Statistics 服务，后者可以对指标做（前置/后置）处理、把它们按时间窗口聚合，并上报给 Prometheus。数据一旦进入 Prometheus，就可以用 Grafana 做可视化与分析。

网络延迟与模型延迟指标是默认采集的，但 ClearML 也支持把自定义指标记录到 Prometheus。这只需通过 CLI 命令即可完成，甚至可以在模型运行期间进行。最常见的用例是跟踪输入数据的分布、警惕数据漂移（data drift），如下面的截图所示。

其思路是把给定时间窗口内所有输入特征取出，转成一个分布。热力图里每一列就是那个时间窗口的一个特征分布，颜色代表各个 bin 的取值。这样形成了一种"滚动分布图"，能迅速可视化出输入数据何时不再符合历史数据的分布，甚至不再符合训练数据的分布。在上面的截图中可以看到，在中间区域——也就是这张时序直方图的中央——数据分布发生了相当剧烈的偏移。

> 💡 **译注**：这里需要把机器学习监控里三个容易混淆的"漂移"概念分开，因为它们对应完全不同的检测手段与处置动作：
>
> | 名称 | 变了什么 | 怎么发现 | 需要标签吗 |
> |------|---------|---------|-----------|
> | **数据漂移**（data drift / covariate shift） | 输入特征 $P(X)$ 的分布变了 | 对比线上特征分布 vs 训练集分布（本文的热力图） | 不需要 |
> | **概念漂移**（concept drift） | 输入到输出的关系 $P(Y\mid X)$ 变了 | 只能看模型效果指标（准确率等）下滑 | 需要 |
> | **模型漂移**（model drift） | 笼统指模型表现变差，通常是上面两者的结果 | 效果指标 + 业务指标 | 通常需要 |
>
> 这个区分之所以重要，是因为**只有数据漂移能在没有标签的情况下被实时检测**。线上预测时你拿不到真实标签（那要等用户行为回填，可能是几天后），所以你无法直接算准确率；但你可以随时统计输入特征的分布。这就是为什么几乎所有生产 ML 监控的第一个抓手都是「输入分布对比图」——它是唯一不需要等待真值的效果代理指标。
>
> 本文的链路值得单独画出来，它展示了一个很典型的分层解耦设计：
>
> ```
>   ┌─ 推理路径（同步，必须在延迟预算内）──────────────────────┐
>   │                                                          │
>   │   客户端请求                                             │
>   │       │                                                  │
>   │       ▼                                                  │
>   │   ┌──────────────────────────┐                           │
>   │   │ ClearML Serving Wrapper  │                           │
>   │   │  ① 转发给 Triton 推理    │──▶ NVIDIA Triton ──▶ 响应 │
>   │   │  ② 顺手把指标丢进 Kafka  │                           │
>   │   └────────────┬─────────────┘                           │
>   └────────────────┼─────────────────────────────────────────┘
>                    │ 异步（不阻塞推理）
>                    ▼
>   ┌─ 指标路径（异步，可以慢、可以重算）──────────────────────┐
>   │                                                          │
>   │   Apache Kafka                                           │
>   │       │  削峰 + 缓冲，推理侧不受监控侧影响                │
>   │       ▼                                                  │
>   │   Statistics Service                                     │
>   │       ├─ 预处理 / 后处理                                 │
>   │       ├─ 按时间窗口聚合                                  │
>   │       └─ 计算特征分布（热力图的数据来源）                 │
>   │       │                                                  │
>   │       ▼                                                  │
>   │   Prometheus ◀── 自定义指标（CLI 注册）                   │
>   │       │                                                  │
>   │       ├──▶ Grafana 仪表盘（延迟 / 分布 / 漂移）           │
>   │       └──▶ Grafana Alerting ──▶ Slack / 电话              │
>   └──────────────────────────────────────────────────────────┘
> ```
>
> 中间那个 Kafka 是整张图的设计要点：**监控路径绝不能阻塞推理路径**。如果把指标统计做成同步的，那么统计服务一慢，模型推理也跟着慢——监控反而成了故障源。用 Kafka 把它解耦之后，监控侧可以独立扩展、独立重启、甚至挂掉一段时间，推理仍然照常服务。这是所有「旁路观测」系统的共同模式（对比 Loki 的 Promtail → Kafka、OTel Collector 的 batch processor，思路一致）。

### 用 Grafana 做生产告警

创建自定义仪表盘只是故事的一部分。用 Grafana，你还可以[配置自定义告警](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/?pg=blog&plcmt=body-txt)。

延迟、数据分布与漂移检测相关的告警，全都可以在 Grafana 界面里设置。当你的生产模型开始漂移、或产出结果精度下降时，你会收到告警——例如一条 Slack 消息或一个电话通知——这样你就能立刻介入并解决问题。

## 下一步

进一步了解 Grafana 令人兴奋的告警特性。另外，如果你有兴趣试试 ClearML，请前往我们的 [GitHub 仓库](https://github.com/allegroai/clearml)跑一跑！如果需要帮助，欢迎加入我们的 [Slack 频道](https://clearml.slack.com/)，社区会很乐意提供支持。

---

## 总结

**关键结论**

- 提供任何生产服务都必须包含可扩展性的考量，而技术栈中每个组件都有各自不同的扩展考量与需求
- 网络延迟与模型延迟指标是默认采集的，但 ClearML 也支持把自定义指标记录到 Prometheus
- 如果需要帮助，欢迎加入我们的 Slack 频道，社区会很乐意提供支持

**行文脉络**

- 下一步

*（本段由正文结构与核心要点自动整理。）*
