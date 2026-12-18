# 用 Grafana Tempo 和 Grafana Agent 做 trace 采样的入门指南

> 原文标题：An introduction to trace sampling with Grafana Tempo and Grafana Agent
> 原文链接：https://grafana.com/blog/an-introduction-to-trace-sampling-with-grafana-tempo-and-grafana-agent/
> 发布日期：2022-05-12

---

## 核心要点

- 一条 trace 按 40 个 span、每 span 300 字节估算约 12KB；量级到每秒百万请求时，「全存」在 CPU、内存和存储上同时不可承受，采样因此成为必需。
- **head sampling**（头部采样）在 trace 刚创建时于应用内做决定，几乎零成本，但看不到后续 span，无法按「是否有错误」或「是否够慢」来过滤。
- **tail sampling**（尾部采样）等整条 trace 的 span 全部到齐再判断，只保留有错误、够慢、命中特定属性的 trace；代价是要缓存整条 trace，原文明确建议「克制使用」。
- Grafana Agent 自带 OpenTelemetry tail sampling processor，支持 `status_code`、`string_attribute`、延迟、概率、限流以及 `and` / 组合策略。
- 多 Agent 部署必须开启 `load_balancing`：按 trace ID 把同一条 trace 的 span 固定送到同一个 Agent，否则尾部采样直接失效；代价是 span 可能被发送两次。
- 文中给出了三个递进的配置实验：只留 `ERROR` 状态码 → 用 `invert_match` 丢掉 `/healthcheck` 和 `/metrics` → 用 `and` 策略把两者组合起来。

## 导读

工程团队最常被问到的两个 tracing 问题是「我需要采样吗」和「我该怎么采样」，而答案取决于你到底想舍弃什么样的请求。这篇文章先把「全量存储」的成本算清楚，再区分 head sampling 与 tail sampling 的能力边界，最后用一套可运行的 Docker Compose 环境，把 Grafana Agent 的 `tail_sampling` 配置从零写到能同时表达「只要错误」和「不要健康检查」的组合策略。读完你能拿到的不只是几个 YAML 片段，而是一套「先问清楚要丢什么，再选采样位置」的判断方法。

---

> 本文于 2023 年 8 月更新，以反映 OpenTelemetry tail sampling 配置的变更以及 Grafana 的最新特性。

各位朋友，大家好！

在 Field Engineering 团队，我们经常被问到关于 tracing 的问题。其中两个问题出现的频率特别高：*我需要对我的 traces 采样吗？* 以及 *我该怎么对我的 traces 采样？* 来问的人，通常用的 trace 存储根本就不可能装下产生的全部 traces。

这两个都是好问题，答案取决于几个不同的因素。

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)、[Grafana Cloud Traces](https://grafana.com/products/cloud/features/?pg=an-introduction-to-trace-sampling-with-grafana-tempo-and-grafana-agent&plcmt=in-text#cloud-traces)、[Grafana Enterprise Traces](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=blog&plcmt=body-txt) 都是高度可扩展、成本高效的方案，它们本身就是为「完全不做采样也能存下你基础设施和应用里的大部分 traces」而设计的。这不仅让想立刻观察数据如何在服务间流动的用户直接受益，也能帮到那些想回溯上周或几周前的历史 traces、与当前状态做对比的工程师和 SRE——他们据此找到数据流里潜在的优化点和瓶颈。

然而有些时候，你确实不需要全部 traces。原因可能是你对经过系统的某些请求不感兴趣，比如耗时低于某个阈值的请求、没有产生错误的请求，或者进入某个你压根不在意的端点的请求。

因此，一个组织应该先问自己几个问题，来判断是否需要采样：

- 是否存在充分的理由，让我们不该存下全部 traces？
- 如果不发送全部 traces，我们可能会漏掉什么？
- 系统或基础设施中，有没有哪些部分是我们永远不需要 traces 的？
- 是否存在某些类型的 traces，我们根本不关心？

如果其中任何一个答案是「是」，那你大概率需要做某种形式的 trace 采样。

当然，你心里可能还有一个更根本的问题：*trace 采样到底是个什么东西？*

## 尾部采样（tail sampling）简介

当应用被 tracing SDK（比如 [OpenTelemetry](https://opentelemetry.io/docs/instrumentation/) SDK）插桩后，它会发出组成单条 trace 的各个 span。通常 trace 以一个进入系统的唯一请求为基础，请求被处理完后把响应返回给调用方。这样一来，每个收到的请求都能被单独观测，这对定位错误、延迟以及其他影响用户体验的因素极有帮助。

举例来说，如果你每秒收到一个请求，那就是每分钟 60 个、每天 86,400 个请求。这……不算多。假设一个 SaaS 方案由 20 个微服务组成，每个服务有几个 span，每个 span 约 300 字节，那么一条 trace 大约 40 个 span、每 span 300 字节——也就是一条 trace 12KB。于是一天下来，你需要大约 1GB 的 trace 存储。

好吧，一天 1GB 不算多，你完全存得起，也能轻松翻查。但如果你每天只收到 86,400 个请求，那说明有件非常关键的事正在发生：你要倒闭了，因为你的客户实在太少。

大多数常见的 SaaS 方案每秒会收到几万、几十万乃至上百万个请求。12,000 字节（一条 trace）乘以一百万，再乘以 60×60×24，这个数字大到我都懒得按计算器。要真正处理并存储这么多 traces，成本会非常高昂——不只是 CPU 和内存，存储也一样。

正因如此，如今很多 tracing 方案会用某种形式的采样来降低传输与存储 traces 的负担。最简单的形式是每 N 条 trace 里只采一条——比如百分之一——这被称为**概率采样**（probabilistic）或**随机采样**（random sampling）。它背后的理论依据是：既然发出的 traces 这么多，只采一小部分也仍然能看到对你而言相关的那些 trace，例如抛出了错误的请求，或耗时超过某个下限的请求。

不少方案比这更聪明，会使用更高级的采样手段：利用能检测异常、识别「正常 trace」偏离的技术，确保离群样本被抓住并存储下来。这种做法效果不错，但有时也会漏掉重要的 trace——这正是我们 Grafana Labs 认为「应当捕获全部 traces」的原因之一。

## head sampling 与 tail sampling

采样通常有两种截然不同的形式。

下图对比这两种时机在信息量和成本上的取舍：

![head sampling 在 trace 创建时就做决定，只能依据端点、路径这类先验信息；tail sampling 等整条 trace 的 span 到齐，才能按 status code、延迟、属性过滤，但要缓存整条 trace。](/images/posts/grafana/923-an-introduction-to-trace-sampling-with-grafana-tempo-and-grafana-agent/01-head-vs-tail.svg)

**head sampling**（头部采样）通常发生在被插桩的应用内部。这类采样在 trace 生命周期极早的阶段就决定这条 trace 是否要被捕获。举个例子：假设你有若干健康检查端点，对任何请求都只回一句「ALIVE!」。这大概不是你真正关心的代码。（这话有点不老实——你当然关心它，但既然它多半不是什么复杂函数，你只想确认它还活着，并不想 trace 它。）

当针对该端点的请求创建出一条新 trace 时，你可以在端点处理函数里写几行代码，指示 trace instrumentor 直接不继续这条 trace。这样就不会有任何 span 被发往你使用的 trace 存储，这条 trace 后续产生的 span 也会被忽略。也就是说，在 trace 的头部就做出了「丢弃」的决定，无论后面还有多少 span。

如你所料，**tail sampling**（尾部采样）发生在 trace 的末尾——即一条 trace 的全部 span 都已发出、trace 已经结束时。它通常不发生在应用插桩里，因为微服务的复杂性意味着一条 trace 往往在发起处之外的下游服务中结束。相反，尾采样通常发生在 trace 存储后端，更常见的是发生在应用基础设施里本地运行的 agent 或 trace collector 上。

由于 tail sampling 会等到一条 trace 的全部 span 都被收到，它能基于整条 trace 做判断。根据 trace 的所有 span，它可以只存储那些在任意 span 中表现出错误的 trace、超过最短耗时要求的 trace，甚至 span 中包含特定 tag 和属性的 trace。它也可以只做最简单的随机采样！

话虽如此，尽管 tail sampling 比 head sampling 灵活得多，它也更耗资源——因为它必须处理一条 trace 的全部 span，才能套用对应采样类型所需的逻辑。因此，它应该被克制地使用。

> 💡 **译注**：head sampling 之所以「看不到错误」，不是因为实现不够聪明，而是因为时序：采样决定必须在 trace 的第一个 span 被导出前做出，而 `status.code` 要等这段业务逻辑执行完、失败与否已知才写得上去。Tail sampling 把这笔账反过来算——先用内存把一条 trace 的 span 攒住（collector 里叫 `decision_wait`），等窗口关闭或 trace 结束后再按完整信息判断，代价就是这段驻留内存。所以「只保留错误 trace」这类需求，本质上只能靠尾部采样实现。

## 用 Grafana Agent 做 tail sampling

读到这里，你大概率已经比较清楚自己是否需要采样、以及要采什么。那么下一个问题可能是：*能不能在把 traces 发给 Grafana Tempo、Grafana Enterprise Traces 或 Grafana Cloud Traces 之前就采样？*

可以！

[Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 是一个通用的可观测性采集器，能抓取 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 指标、采集日志并发往 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，也能接收来自任何 Tempo 兼容插桩 SDK（例如 OpenTelemetry、Jaeger、Zipkin 等）的 traces。

Grafana Agent 还内置了大量处理 traces 的能力，比如从传入的 trace span 中生成 Rate、Error、Duration（RED）指标；为传入的 traces 自动生成日志行；从流行的自动发现机制（例如 k8s 的详细信息）中追加标签；当然还有 tail sampling。

由于遵循 OpenTelemetry SDK 标准，Grafana Agent 也包含 OpenTelemetry 规范中定义的全部 tail sampling 策略。（你可以在[这里](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor)找到它们，不过要看最新的受支持策略列表，最好直接读[代码](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/tailsamplingprocessor/config.go)。）

一些常用的采样策略：

- trace 耗时
- span 标签 / 属性值
- 被标记为错误的 span

前面已经提过，做 tail sampling 的前提是一条 trace 的全部 span 都可用。但如果你的服务规模很大、跑着多个 Agent 呢？这种情况下，你大概会以轮询（或其他负载均衡）方式部署 Grafana Agent，于是同一条 trace 的 span 有可能被送到不同的 Agent。这很快就会变成问题：虽然后端存储（Tempo、GET、Grafana Cloud Traces）仍能把这些 span 拼成一条完整 trace，但 tail sampling 已经做不了了。

别担心！Grafana Agent 有一个配置项，可以在所有已知 Agent 之间做负载均衡：它保证 span 总是由同一个 Agent 处理，配置方式既可以是静态列出已知 Agent 列表，也可以是通过 DNS 记录返回一组 Agent IP（例如 Kubernetes 的 headless service）。这让即便有多个 Agent 实例，tail sampling 依然可行。需要注意的一点是，这会额外消耗资源——为了让正确的 Agent 收到 span，同一份 span 信息最多可能被发送两次。

详见 [Grafana Agent 配置指南](https://grafana.com/docs/agent/latest/configuration/traces-config/?pg=an-introduction-to-trace-sampling-with-grafana-tempo-and-grafana-agent&plcmt=in-text)里的 `load_balancing` 部分。

![负载均衡按 trace ID 哈希决定归属：同一条 trace 的所有 span 都落到同一个 Agent，该 Agent 才有完整信息做尾部采样，Tempo 只负责拼装与存储。](/images/posts/grafana/923-an-introduction-to-trace-sampling-with-grafana-tempo-and-grafana-agent/02-agent-load-balancing.svg)

## 几个实操示例

前面啰嗦了这么久，你可能在想：「他到底什么时候讲到正题？」那就扶好帽子、头发或头皮，我们这就进入实用示例。

我是那种「看见、做过、才记得住」的人，所以这里的示例是交互式的。如果还没装，你需要先安装：

- Git
- [Docker](https://docs.docker.com/desktop/)（如果你用的不是最新版 Docker，可选装 Docker Compose）

装好工具后，[克隆这个 git 仓库](https://github.com/grafana/opentelemetry-trace-sampling-blogpost)（假设你已经给 GitHub 配好了 SSH key）：

```
git clone git+ssh://github.com/grafana/opentelemetry-trace-sampling-blogpost.git
cd opentelemetry-trace-sampling-blogpost
```

仓库里有一个 Docker Compose 文件，包含：

- [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)（数据可视化）
- [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)（存储与查询 traces）
- [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)（存储与查询日志）
- [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt)（把 trace 数据处理好再发给 Tempo）
- 一个用于演示 trace 采样的 demo 应用，它会：

  - 把 traces 发给 Grafana Agent
  - 通过 HTTP API 直接把日志写到 Loki（这里本可以用 [Docker driver](https://grafana.com/docs/loki/latest/clients/docker-driver/?pg=blog&plcmt=body-txt)，但直接写省掉一些麻烦，还能顺便加几个标签）

在命令行里用标准的 Docker Compose 命令就能把项目启动起来：

```
docker compose up
```

这会拉起全部组件、为应用构建一个小 Docker 镜像，然后运行它。

我们先大致看看 Grafana。启动后，登录 <http://localhost:3000>。

有两个数据源已经预先配置好：Tempo 和 Loki。Loki 里有 demo 应用的日志输出——包括 trace ID——Tempo 里则存着 traces。一开始，demo 应用发出的所有 traces 都会被存储。我们可以打开 Grafana 的 Explore 页面，[看一下全部日志](http://localhost:3000/explore?orgId=1&left=%7B%22datasource%22:%22Loki%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22expr%22:%22%7Bjob%3D%5C%22dummy-server%5C%22%7D%22%7D%5D,%22range%22:%7B%22from%22:%22now-5m%22,%22to%22:%22now%22%7D%7D)来快速验证这一点。

展开几行日志、再关掉日志面板，我们来看看 traces。

这里我不打算讲 traces 在 Grafana 里是怎么可视化的，因为已经有[大量博客](https://grafana.com/tags/tracing/?pg=blog&plcmt=body-txt)介绍如何用 Grafana 做 tracing，[文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/traces/?pg=an-introduction-to-trace-sampling-with-grafana-tempo-and-grafana-agent&plcmt=in-text)里也有。

目前，应用产生的所有 traces 都被捕获了。因为我们是用 Grafana Agent 先把 traces 汇总、分批再发给 Tempo，所以要配置「捕获并 remote write 到后端」非常简单。

找到 `agent/config.yaml` 文件，用你喜欢的编辑器打开。它长这样：

```
server:
  log_level: debug

# Configure trace receiving.
traces:
  # Define a single trace configuration, named `server_traces`.
  configs:
  - name: server_traces
    # Define the protocols to receive traces on, OTLP HTTP on the default port (4318).
    # See https://grafana.com/docs/agent/latest/configuration/traces-config/ receivers.
    receivers:
      otlp:
        protocols:
          http:
            endpoint: "0.0.0.0:4318"

    # Send batched traces to the locally running Tempo service.
    remote_write:
      - endpoint: tempo:4317
        insecure: true
```

简单说，这段配置让 agent 以 debug 模式记录所有内容，并新建一个 traces 配置段，用来接收来自应用的 OTLP 格式 traces，然后把它们写入你运行中的 Tempo 实例。

接下来我们要往配置文件里加一个新段落。Grafana Agent 使用 OpenTelemetry 的 tail sampling processor，因此支持 OpenTelemetry collector 的全部采样策略。

我们做一个明显的改动：用 tail sampling 保证只接收带错误的 traces。

怎么做？你需要知道如何过滤进入 Agent 的 trace 的 span 数据，让它只标记出有错误的那些。幸运的是，[OpenTelemetry 规范里有一个约定](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/trace/api.md#set-status)，包含为 span 设置状态码。这意味着在你写的代码里，任何发生错误的地方，都可以在那一刻为正在生成的 span 设置错误状态，从而标记出「发生了错误」。通常还应当设置具体的错误码和消息，说明到底哪里出了问题。

快速看一眼下面应用代码（`src/index.js` 文件），可以看到正是这么做的：

```
let spanStatus = api.SpanStatusCode.OK;
if (dbError) {
   spanStatus = api.SpanStatusCode.ERROR;
   dbSpan.setAttributes({
       'db.error': 'INVALID_DATA',
       'db.error_message': 'Invalid data sent to Database',
   });
   …
}
dbSpan.setStatus({ code: spanStatus });
```

我特意在这个 span 上设置了错误码状态，并额外把错误信息作为属性写入。这同时也能保证父 span 被置上错误，把这个信号沿链路向上传递——在代码稍后部分可以看到。

我们可以用 [Grafana 里 Tempo 数据源](http://localhost:3000/explore?orgId=1&left=%7B%22datasource%22:%22Tempo%22,%22queries%22:%5B%7B%22query%22:%2228a9d55b7a2fa6babdf53fde5078eb2f%22,%22refId%22:%22A%22,%22queryType%22:%22nativeSearch%22,%22search%22:%22status.code%3D2%22%7D%5D,%22range%22:%7B%22from%22:%22now-5m%22,%22to%22:%22now%22%7D%7D)的 span 搜索功能搜出错来，看看实际效果。搜索带有相应状态码的 span，你就能看到所有内部抛过错误的 traces。

这几乎可以直接翻译成 Agent 里 tail sampling 的过滤条件。回到它正在使用的配置（`agent/config.yaml` 文件），新增一个段落（注意它需要与 `remote_write` 那一段对齐）：

```
    tail_sampling:
      policies:
        - type: status_code
          status_code:
            status_codes:
              - ERROR
```

这段配置做了几件事。首先声明我们在定义一个 `tail_sampling` 段落，然后说明它将包含一个或多个策略（你可以同时定义多个策略）。`status_code` 策略接收一个名为 `status_codes` 的配置块，用来定义「必须出现哪些状态码才存储这条 trace」。目前这些取值是：`UNSET`、`ERROR` 和 `OK`。这里我们只想存储 span 上带有 `ERROR` 状态的 traces。最后，我们本可以给这个策略起个名字（用 `name` 属性），如果还要叠加别的策略、需要方便识别，多半会这么做；但在这个例子里没有必要。

在另一个命令行终端里，运行下面的命令重启 Agent：

```
docker compose restart agent
```

这会让 Agent 带着新的 tail sampling 策略重启。此时不妨去泡杯茶（或你喜欢的饮料），既算小憩一下，也因为让系统多跑几分钟之后，「你现在只收集带错误的 traces」这件事会明显得多。

回到 Grafana 实例看变化。我们来看[这些 trace 对应的日志](http://localhost:3000/explore?orgId=1&left=%7B%22datasource%22:%22Loki%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22expr%22:%22%7Bjob%3D%5C%22dummy-server%5C%22%7D%22%7D%5D,%22range%22:%7B%22from%22:%22now-5m%22,%22to%22:%22now%22%7D%7D)（当然也可以用我们之前用过的 Tempo 可视化里的 span 搜索功能「Search」或「TraceQL」）。展开一条没有发生错误的日志详情（任意绿色条目），点击该日志条目的「Tempo」按钮，你会看到类似这样的结果：

尽管我们确实有一行日志记录了这个事件、这条 trace 也确实由应用插桩产生，但 Tempo 面板里出现查询错误的原因是：Grafana Agent 用它的 tail sampling 策略把这条 trace 丢掉了，因为其中没有任何 span 的状态码被置为错误。要证明我们仍在收集 traces，可以找一条被标记为错误的日志（红色条目），点 Tempo 按钮跳到对应的 trace，它一定存在。

### 按 span 标签过滤

另一个有用的过滤器是「只收集有价值的端点的 traces」。大多数服务都有健康检查（或「ping」）端点，用来判断服务是否存活。我们的应用正在 trace 的端点之一就是 `/healthcheck`。另外还有几个 metrics 端点——同样是我们不太关心的。所以，我们再创建一个 tail sampling 策略，把这两类都忽略掉。

回到编辑器里的 Grafana Agent 配置，删掉刚才为捕获错误创建的策略，替换成下面这段：

```
    tail_sampling:
      policies:
        - type: string_attribute
          string_attribute:
            key: http.target
            values:
              - ^\/(?:metrics\/.*|healthcheck)$
            enabled_regex_matching: true
            invert_match: true
```

这里定义了一个类型为 `string_attribute` 的新策略。该策略需要一个用于过滤的 span 标签/属性 key，这里找的是 `http.target` 属性，它表示被请求的端点。`values` 数组允许你设置一个或多个值，与字符串属性 key 对应的值做匹配。匹配上，这条 trace 就会被存储。在这个例子里，我们决定匹配 `/metrics/*` 和 `/healthcheck` 端点。

此时你大概在想：「等等——如果匹配的是这些值，那这些 traces 会被存储……这跟我们想要的正好相反啊！」

没错！好在，这个策略类型提供了 `invert_match` 布尔开关，意味着只有 span 不匹配这些值的 traces 才会被存储。健康检查和 metrics 端点的 traces 反而会被丢弃。

你可以在命令行终端里再次重启 agent：

```
docker compose restart agent
```

再让系统跑上几分钟，然后用 LogQL 在 Loki 里[找一些健康检查和 metrics 端点的 traces](http://localhost:3000/explore?orgId=1&left=%7B%22datasource%22:%22Loki%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22expr%22:%22%7Bjob%3D%5C%22dummy-server%5C%22%7D%20%7C%20logfmt%20%7C%20endpoint%3D~%5C%22%2F(%3F:metrics%2F.*%7Chealthcheck)%5C%22%22%7D%5D,%22range%22:%7B%22from%22:%22now-5m%22,%22to%22:%22now%22%7D%7D)：

这个 LogQL 查询只会找到与 `/healthcheck` 或 `/metrics/*` 相关的日志行。选中其中任意一条、再去查它关联的 traces，会查不到——因为这类 traces 已经被你过滤掉了。

如果你去看其他日志行——[把刚才的 LogQL 查询取反](http://localhost:3000/explore?orgId=1&left=%7B%22datasource%22:%22Loki%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22expr%22:%22%7Bjob%3D%5C%22dummy-server%5C%22%7D%20%7C%20logfmt%20%7C%20endpoint!~%5C%22%2F(%3F:metrics%2F.*%7Chealthcheck)%5C%22%22,%22datasource%22:%7B%22type%22:%22loki%22,%22uid%22:%22loki%22%7D%7D%5D,%22range%22:%7B%22from%22:%22now-5m%22,%22to%22:%22now%22%7D%7D)——再点开其中任意一条被记录的 trace，你会发现其他端点的 traces 全都被存下来了。

很好！现在你已经知道如何创建两个独立的策略：一个收集错误，一个过滤掉特定端点。但如果你只想看到「你关心的端点上的错误」，该怎么办？

嗯，OpenTelemetry 里还有几个策略可以把其他策略组合起来。其中一个是 `and` 策略，顾名思义，它允许你把多个策略 AND 成一个超级策略。

再次编辑 Agent 配置文件，把 tail sampling 段落替换成下面这段：

```
 tail_sampling:
      policies:
        - type: and
          and:
            and_sub_policy:
            - name: and_tag_policy
              type: string_attribute
              string_attribute:
                key: http.target
                values:
                    - ^\/(?:metrics\/.*|healthcheck)$
                enabled_regex_matching: true
                invert_match: true
            - name: and_error_policy
              type: status_code
              status_code:
                status_codes:
                  - ERROR
```

这里用 `and` 策略把之前的两个策略合成一个。现在你只会看到「发生了错误、且不在 metrics 或健康检查端点上」的 traces。

再在另一个终端窗口里重启 agent：

```
docker compose restart agent
```

现在你可以放心地确保只存储你关心的端点上的错误了！回到 Grafana 就能轻松验证：你应该只能看到发生在健康检查和 metrics 端点之外的错误 traces。

我们可以用一个 [TraceQL 查询](http://localhost:3000/explore?orgId=1&left=%7B%22datasource%22:%22tempo%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22datasource%22:%7B%22type%22:%22tempo%22,%22uid%22:%22tempo%22%7D,%22queryType%22:%22traceql%22,%22limit%22:20,%22query%22:%22%7B%20status%20%3D%20error%20%26%26%20.http.target%20%3D~%20%5C%22%5E%5C%5C%5C%5C%2F%28%3F:metrics%5C%5C%5C%5C%2F.%2A%7Chealthcheck%29$%5C%22%20%7D%22%7D%5D,%22range%22:%7B%22from%22:%22now-5m%22,%22to%22:%22now%22%7D%7D)来验证：它搜索包含错误、且 HTTP 端点为 `/metrics` 或 `/healthcheck` 前缀的 traces。

反过来，[搜索任意 trace](http://localhost:3000/explore?orgId=1&left=%7B%22datasource%22:%22tempo%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22datasource%22:%7B%22type%22:%22tempo%22,%22uid%22:%22tempo%22%7D,%22queryType%22:%22traceql%22,%22limit%22:20,%22query%22:%22%7B%20status%20%3D%20error%20%26%26%20.http.target%20%3D~%20%5C%22%5E%5C%5C%5C%5C%2F%28%3F:account%7Ccart%7Ccheckout%7Cinfo%29%5C%22%20%7D%22%7D%5D,%22range%22:%7B%22from%22:%22now-5m%22,%22to%22:%22now%22%7D%7D)——带错误、且不带 `/metrics` 或 `/healthcheck` 端点前缀的——则会列出大量被捕获的 traces。

## 更多 trace 采样策略

以上是对用 Grafana Agent 做 tail sampling 的一次走马观花，但值得说明的是，状态码和 span 属性策略只是两个最基本的例子。实际上还有不少有用的采样策略：

- 概率（有时称为随机）采样，让你只存储 Agent 所见 traces 的 1/N。
- 延迟过滤，确保只存储耗时超过某个阈值的 traces。
- 数值型 span 属性检查，让你只存储属性值落在 min 与 max 之间的 traces。
- 限流，每秒最多存储一定数量的 traces。
- 复合策略，把进入的 traces 按比例分配给各个子策略。

这些已经足够覆盖你几乎所有可能需要的 trace 过滤需求了。

采样愉快！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **先想清楚要丢什么，再选采样位置**：如果丢弃理由在 trace 出生时就已知（健康检查、内部探针、固定比率），用 head sampling 就够了，成本几乎为零；只有依赖「整条 trace 长什么样」的判断（是否报错、是否超时、是否命中某个属性）才值得付 tail sampling 的缓存代价。
- **tail sampling 的成本在「等」**：为了判断，Agent 必须把一条 trace 的全部 span 暂存在内存里，直到 trace 结束。原文说「应该克制地使用」，本质是因为这份缓存会随吞吐线性增长，策略写得越宽泛，驻留的 trace 越多。
- **多 Agent 是 tail sampling 的隐形杀手**：没有 `load_balancing` 时，轮询式分发会把同一条 trace 的 span 送到不同 Agent，每个 Agent 看到的都是残缺 trace，策略再对也不会命中。开启后按 trace ID 哈希固定归属，代价是同一份 span 可能被发送两次。
- **`and` 策略才是真实世界的形状**：单一策略通常不够用。把 `string_attribute`（排除无用端点）与 `status_code`（只要错误）用 `and` 组合，才是「只看关键路径上的故障」这类需求的正确表达。
- **配置改动要重启 Agent 才生效**：文中每次改完 `agent/config.yaml` 都执行 `docker compose restart agent`，这既是实验步骤，也提醒你线上滚动更新时要确保新配置被真正加载。
- **只做概率采样会漏掉长尾**：1/N 随机采样对大流量服务的成本控制有效，但错误和慢请求本就是少数派，抽稀之后可能一条都不剩——这正是需要按语义过滤的原因。

一句话概括：采样不是「少存一点」，而是「决定哪些 trace 值得被记住」，而 head 与 tail 的区别就在于你愿意等多久、花多少资源去换这个决定的准确性。
