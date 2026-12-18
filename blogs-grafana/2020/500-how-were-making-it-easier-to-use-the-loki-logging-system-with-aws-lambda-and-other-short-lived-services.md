# 让 Loki 更好支持 AWS Lambda 等短生命周期服务

> 原文标题：How we’re making it easier to use the Loki logging system with AWS Lambda and other short-lived services
> 原文链接：https://grafana.com/blog/how-were-making-it-easier-to-use-the-loki-logging-system-with-aws-lambda-and-other-short-lived-services/
> 发布日期：2020-09-17

---

## 核心要点

- Loki 对每个**日志流**都有「有序性约束」：同一流内后写入的一行时间戳必须大于等于前一行，而短生命周期服务恰恰同时打乱了流的划分和写入顺序。
- 给 Lambda 加 `{invocation="<id>"}` 这类无界取值的标签，会造出海量只含几行的日志流，直接违背 Loki「保持小索引」的设计前提；不加标签又会撞上 `out-of-order` 错误。
- 折中方案是让 `promtail` 充当中间层：用 Push API（HTTP `3500` / gRPC `3600`）接收 `lambda-promtail` 转发的 CloudWatch 日志，配 `use_incoming_timestamp: false` 由 promtail 重新打时间戳，从而把多个 CloudWatch log stream 合并成同一个流。
- 代价是基数从 `number_of_log_streams` 转成 `number_of_log_groups × number_of_promtails`（笛卡尔积），所以每个 promtail 必须带唯一标签，例如 `--client.external-labels=promtail=${HOSTNAME}`。
- promtail 是批量写入的：它可能已经给上游回了 `204`，却在真正写到 Loki 之前被杀死，这段数据就丢了；要靠部署多个 promtail 副本缓解可用性。
- Grafana Labs 正在考虑放宽 Loki 的有序性约束，一旦落地，这套 fan-in promtail 的中间层就可以整体省掉。

## 导读

这篇文章回答的是一个具体工程问题：被托管的、随时生灭的服务（典型如 AWS Lambda），日志该怎么送进 Loki。难点不在「能不能送」，而在 Loki 的两条硬约束——流内有序、索引要小——在 Lambda 这种并发实例瞬间膨胀的场景下会互相打架：想区分调用就得加高基数标签，不想爆基数就只能把不同调用的日志混进同一个流，然后吃 `out-of-order` 报错。作者给出的答案是让 `promtail` 站到中间当 push 入口，用「重新打时间戳 + 按 log group 收敛标签」把矛盾挪到可控的地方。读完你能拿到一套可照抄的 `lambda-promtail` + promtail 配置，也会清楚这套方案的账单开在哪里：基数从日志流数量转移到了 log group 与 promtail 副本数的乘积上。

---

关于 Loki 值得称道的地方太多了——我最近在[这里](https://grafana.com/blog/2020/09/09/all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/)写过。但今天我想聊点技术上的事：有一件事对 Loki 用户来说一直是*难点*，以及我们可以怎样把它变得更容易——用 Loki 来处理短生命周期服务。

历史上，Loki 的一个盲区是采集你不掌控的基础设施上的日志，因为你没法把 promtail 这样的转发 agent 与你的应用日志部署在同一处。

我们已经通过插件、docker driver 等工具绕过了不少这类问题。这篇文章要讲的是我们努力的下一步：让 `promtail`——我们的日志转发 agent——能够充当处理流水线中的中间一环。

我也要看一个常见用例：`promtail` 如何从 AWS Lambda（亚马逊的事件驱动、无服务器计算平台）采集日志，以及它为什么天生就带着复杂性。

## 短生命周期服务，以及它们为什么难处理

短生命周期服务存活时间很短，随需生灭，取决于扩缩容需求、基础设施可用性等一堆因素。这些特性让它们非常适合无状态应用，但对 promtail 这类采集服务来说，处理起来会麻烦一些。也许它们跑在你无法掌控的基础设施上；也许它们只通过第三方服务暴露日志，你没法 tail 文件；即便你*真的*掌控了一切，这些服务也可能活得不够久，来不及被有效监控。

短生命周期任务通常跑在更便宜的基础设施上，这些机器可能突然消失，导致你的服务被重新调度。我们把这类基础设施称为**可抢占（preemptible）**的。结果是，你省下了钱，却付出了复杂性成本（要写能应对重新调度的应用）。

其中一项复杂性成本，就是理解 Loki 里**基数（cardinality）**与**顺序（ordering）**如何相互影响。

## 顺序与基数

Loki 有一个我们称为**有序性约束（ordering constraint）**的东西。也就是说，对每个**日志流**（大致可以类比为一个日志文件），Loki 要求日志按序写入：每一行的时间戳都必须大于等于前一行。理解这一点对往 Loki 写入数据是必要的，而它对短生命周期任务尤其重要。

至于基数，在 Loki 里它指的是**唯一日志流的数量**。一个流由一组 Prometheus 风格的标签名与标签值构成，绑定到一批日志上。这些标签通常是拓扑属性，例如 `{app="api", env="production", cluster="eu-west2"}`，用来缩小「日志来自哪里」的范围。

来看下面这组：

- `{app="frontend", env="dev", cluster="eu-west2"}`
- `{app="frontend", env="prod", cluster="eu-west2"}`
- `{app="backend", env="staging" cluster="eu-west2"}`
- `{app="backend", env="prod", cluster="eu-west2"}`

`cluster` 标签的基数是 1，因为它只有一个唯一的键/值对（`eu-west2`）。

`app` 标签的基数是 2，因为它有两个唯一的键/值对（`frontend` 与 `backend`）。

`env` 标签的基数是 3，因为它有三个唯一的键/值对（`dev`、`staging`、`prod`）。

而这组数据跨所有标签的*总*基数是 4，也就是唯一键/值标签组合的数量。

Ed 已经写过一篇考虑周到的[文章](https://grafana.com/blog/2020/04/21/how-labels-in-loki-can-make-log-queries-faster-and-easier/)，讲怎么设计标签，这里不再展开。总结一句：一组键/值对构成一个流，而该流内的所有日志行都必须按时间递增的顺序写入。

## 案例：AWS Lambda

来看基数与顺序如何影响一个很常见的模式：由 AWS Lambda 支撑的可伸缩服务。

短生命周期任务很容易踩到基数最佳实践的红线。在高负载下，一个 AWS Lambda 函数的并发数可能暴涨，在 AWS CloudWatch Logs 里创建出大量日志流。

这就产生了一个问题。那怎么修？

如果为这个来源加一个标签，比如 `{invocation="<id>"}`，你就有基数风险，因为这个标签的取值数量是**无界**的。它们会不断催生新的日志流，而这些流里可能只有几行日志。这在 Loki 里是反模式！记住，我们一直努力保持索引足够小，加一个本质上是 UUID 的字段，长期看只会伤害系统。

另一个办法是干脆忽略这些标签，对吧？不幸的是，这很可能让你撞上 `out-of-order errors`——不同调用的日志被当成同一个流来处理。

这正是把 `promtail` 用作中间层的用武之地。

![Loki 采集 Lambda 日志的中间层：lambda-promtail 从 CloudWatch 拉取并转发，promtail 用 Push API 接收后重新打时间戳、按 log group 收敛标签，再写入 Loki。](/images/posts/grafana/500-how-were-making-it-easier-to-use-the-loki-logging-system-with-aws-lambda-and-other-short-lived-services/01-lambda-pipeline.svg)

### promtail 基础

我们最近为 `promtail` 加上了对 *Push API* 的支持。这让它除了 tail 本地文件之外，还能基于 HTTP 或 gRPC 网络请求来接收日志。

有了这个工具，来看看怎么把 CloudWatch 日志送入一组 promtail，它能以两种方式缓解上述问题：

1. 结合 promtail 的 push API 与 `use_incoming_timestamp: false` 配置，我们让 promtail 依据自己接收到日志的时间来打时间戳，而不是 CloudWatch 赋予的时间戳。显然，这意味着你丢失了原始时间戳，因为现在由 promtail 来赋值；但在这样一个实时采集系统里，这点偏差相对很小。
2. 与第 1 点配合，promtail 可以跨 CloudWatch log stream 合并日志，因为当它把多个来源（比如同一个 Lambda 函数的不同实例）拼在一起时，不再受 `out-of-order` 错误影响。

把一组 promtail 放在负载均衡器后面运行时，有一点必须记住：你实际上是把基数问题从 `number_of_lambdas` 转移到了 `number_of_promtails`。

为了避免每个 promtail 把标签集相同的数据发往 Loki 时出现 `out-of-order` 错误，你需要给每个 promtail 打上一个专属标签。这可以简单地通过给 promtail 传 `--client.external-labels=promtail=${HOSTNAME}` 这类配置实现。

> 💡 **译注**：这两个动作是一对，拆开任何一个都不成立。`use_incoming_timestamp: false` 让 promtail 用「到达时间」覆盖「原始时间」，于是多个 CloudWatch log stream 的日志在时间轴上不再有交叉，合并进同一个 Loki 流就不会违反有序性约束；而给每个 promtail 打唯一标签，是因为**不同 promtail 之间**仍然没有共享时钟，两个 promtail 各自合并后的流如果标签完全相同，Loki 会认为是同一个流，照样乱序报错。换句话说，有序性约束并没有被消除，只是被收敛到了「单个 promtail 的接收顺序」这个足够窄的范围内。

为了做到这一点，我们借助 Loki 的 [`lambda-promtail`](https://github.com/grafana/loki/tree/master/tools/lambda-promtail) AWS [SAM](https://aws.amazon.com/serverless/sam/) 模板，它包含一个 lambda 函数，用于读取 AWS [CloudWatch Logs](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/WhatIsCloudWatchLogs.html) 并发送给 Loki。相关文档在[这里](https://grafana.com/docs/loki/latest/clients/lambda-promtail/)。

### 打标签

使用这个 Lambda 转发器时，进来的日志会带上三个特殊标签，可以在[重新打标签（relabeling）](https://grafana.com/docs/loki/latest/clients/promtail/configuration/#relabel_config)或 promtail [流水线（pipeline）](https://grafana.com/docs/loki/latest/clients/promtail/pipelines/)的后续阶段中使用：

- `__aws_cloudwatch_log_group`：这条日志所属的 CloudWatch Log Group。
- `__aws_cloudwatch_log_stream`：这条日志所属的 CloudWatch Log Stream。
- `__aws_cloudwatch_owner`：该事件所属 AWS 账号的 AWS ID。

我们这个简化示例只会用到 log group，但它们都会带上，以便应对更复杂的场景。

### 配置

为简洁起见，假设 [`lambda-promtail`](https://github.com/grafana/loki/tree/master/tools/lambda-promtail) Lambda 函数已经拿到了要 tail 的 log group，并配置为通过负载均衡器发往我们的 promtail 集群。现在我们用下面这份配置来设置这组 promtail，并在负载均衡器后面跑多个副本以保证可用性。

注意：下列配置应与一个 promtail 专属标签配合使用，最好通过命令行参数传入，例如 `--client.external-labels=promtail=${HOSTNAME}`。它将在端口 `3500`（HTTP）与 `3600`（gRPC）上通过 push API 接收写入。

```
clients:
    - url: http://<lok_address>:3100/loki/api/v1/push

scrape_configs:
    - job_name: push1
      loki_push_api:
          server:
              http_listen_port: 3500
              grpc_listen_port: 3600
          labels:
              # Adds a label on all streams indicating it was processed by the lambda-promtail workflow.
              promtail: "lambda-promtail"
          relabel_configs:
              # Maps the cloudwatch log group into a label called `log_group` for use in Loki.
              - source_labels: ["__aws_cloudwatch_log_group"]
                target_label: "log_group"
```

## 限制

上面这套做法自带一组问题……

### promtail 标签

如前所述，这个工作流把最坏情况下的流基数从 `number_of_log_streams` 变成了 `number_of_log_groups` \* `number_of_promtails`，也就是 log group 与 promtail 的[笛卡尔积](https://en.wikipedia.org/wiki/Cartesian_product)。因此，每个 promtail 都必须给它处理的日志打上唯一标签（最好用 `--client.external-labels=promtail=${HOSTNAME}` 之类的方式）。同时，按你的吞吐与冗余需求，在负载均衡器后面跑少量 promtail 也是明智的。

当你有很多日志流、却想按基数更小的标签（例如 log group）去聚合它们时，这个权衡非常有效。这在 AWS Lambda 里很常见：log group 相当于「应用」，log stream 相当于那些随心起落、甚至只为一次函数调用而存在的应用容器。

### 数据持久性

由于 promtail 会批量写入 Loki 以提升性能，有可能出现这种情况：promtail 收到一条日志，为这次写入了成功状态码 `204`，然后在真正向上游写入 Loki 之前被杀掉。这应该很少见，但确实是这个工作流的缺点。出于可用性考虑，请在负载均衡器后面运行一组 promtail。

## 未来计划

希望这篇文章有助于解释顺序与基数之间的细微差别，以及它为什么不幸地成为一块复杂性高地。接下来我们正在寻找改进方式。我们希望把日志写入 Loki 变得**更简单**、**更直观**，并有可能彻底消除顺序与基数之间的平衡术。

我们在考虑的一种做法——我个人很喜欢——是放宽 Loki 的有序性约束。这样一来，同一个流的日志行就不再需要保证时间戳顺序。我们认为，让用户不必再理解这些细微差别，对 Loki 的使用者会很有吸引力。

就本文描述的 Lambda 用例而言，这项改动将彻底消除用一组 promtail 去 fan-in Lambda 日志的需要。我们反而可以直接把 CloudWatch 日志全部发给 Loki，而无需先操心保证它们的顺序。

在几位维护者眼里，这个方向目前还只是一个闪念，但我对它寄予厚望，认为它是降低 Loki 运维复杂度的一条路。

---

## 总结

- **矛盾的本质是两条约束打架**：Loki 要求流内时间戳有序，且索引要小；短生命周期服务让流的数量与写入顺序都不受控，两个要求无法同时靠加/不加标签解决。
- **promtail 中间层的实质是「重新定义时间」**：`use_incoming_timestamp: false` 用接收时间替代来源时间，把乱序风险收敛到单副本内部，再靠 `--client.external-labels=promtail=${HOSTNAME}` 把副本之间切开。
- **基数没有消失，只是换了位置**：从 `number_of_log_streams` 变成 `number_of_log_groups × number_of_promtails`，调小 promtail 副本数就能压低基数，但可用性会跟着下降——这两个量要一起调。
- **接受一次时间戳失真**：原始时间戳被丢弃，换到的是能在实时采集链路里正常写入；对以「最近发生了什么」为主的排障场景可以接受，对需要精确回溯原始事件时间的审计场景则不合适。
- **该方案有已知的数据丢失窗口**：promtail 批量写，回了 `204` 之后被杀死就会丢这一段，只能靠多副本降低概率，无法根治。
- 一句话：这是一个用「时间戳精度」和「一层额外组件」换取「能在 Lambda 上用 Loki」的工程折中，而放宽有序性约束才是终局解法。

