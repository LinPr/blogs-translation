# Prometheus 标签：理解与最佳实践

> 原文标题：Prometheus Labels: Understanding and Best Practices
> 原文链接：https://www.cncf.io/blog/2025/07/22/prometheus-labels-understanding-and-best-practices/
> 发布日期：2025-07-22

---

## 核心要点

- 一条 Prometheus 时间序列 = 指标名 + 一组标签键值对 + 值 + 时间戳，标签才是决定"这是哪条序列"的身份信息。
- 去掉标签后 `http_requests_total 1024` 无法区分 `POST /login` 的 200 与 `GET /auth-token` 的 400，指标立刻失去可用性。
- PromQL 的过滤、`sum by (...)` 分组、`avg by (...)` 跨版本对比全部建立在标签之上；`错误率 > 0.01` 这类查询能把告警精确到单个 endpoint。
- 高基数是标签最大的性能陷阱：`user_id`、`request_id`、UUID、IP 每取一个不同值就多一条序列，必须换成 `status="200"` 这类短而有限的枚举。
- 四条实践：键名自解释、限制基数、值短且有界、提前规划标签 schema，并定期清理不再使用的标签。

## 导读

Prometheus 之所以好用，一半功劳在标签：它把"一个数字"变成"带上下文的数字"，让过滤、聚合、分组这些运维动作成为可能。但标签也是 Prometheus 最容易踩坑的地方——同一个指标名下，标签组合的数量就是时间序列的数量，选错一个高基数标签，内存和查询延迟会一起失控。这篇文章从一条具体的时间序列讲起，依次拆解标签在 PromQL 里的三种用法（过滤、组合过滤、分组）、五类典型场景（过滤、按状态码聚合、多维监控、基础设施健康、业务指标），最后给出四条可落地的设计规则。读完你能判断：这个标签该不该加、值该取什么、schema 该怎么定。

---

在可观测性领域，Prometheus 是 SRE 和工程师们都非常熟悉的工具。真正让 Prometheus 如此高效的，是它实现的标签机制——标签为指标提供上下文，并让过滤、聚合这类操作成为可能。

读完本文，你会明白 Prometheus 标签是什么、为什么重要、该怎么用。我们还会介绍一些 Prometheus 标签最佳实践，帮你把标签用到极致，为可观测性加速。

## Prometheus 指标的解剖

每一条 Prometheus 指标都由以下几个部分组成：

- 指标名（Metric Name）：描述这条指标度量的是什么
- Prometheus 指标标签（Labels）：为指标添加上下文的键值对
- 值（Value）：度量值本身
- 时间戳（Timestamp）：记录该指标的具体时刻

我们用一个 Prometheus 标签示例来看典型指标的结构。考虑下面这条 Prometheus 时间序列：

```
http_requests_total{method="POST", endpoint="/login", status="200"} 1024
```

在上面的时间序列里，`http_requests_total` 是指标名，它的用途一目了然——度量某个时间段内发生的 HTTP 请求数量。接下来是指标标签及其键值对：

- Method，POST
- Endpoint，/login
- Status，200

最后是时间戳与值 `1024`。可以看到，标签让这条指标的含义完整得多。

## 为什么标签在 Prometheus 中很重要

回看上一节那条时间序列。如果把所有标签都去掉，它会变成这样：

```
http_requests_total 1024
```

我们仍然能看懂这个指标在说什么，但有一大堆问题没法回答：它度量的是哪类请求？它和你的服务或后端整体有什么关系？它统计的是所有成功请求，还是包含重定向和失败？

Prometheus 标签的价值在于为指标提供更细粒度的上下文。它们用带语义的元数据丰富你的指标，让跨服务、跨环境的可见性更好。

标签还能把两个同名的指标区分开。

```
http_requests_total{method="POST", endpoint="/login", status="200"} 1024
```

如上所见，上面这条度量的是发往 `/login` 端点、返回状态码 `200` 的 `HTTP POST` 请求。

```
http_requests_total{method="GET", endpoint="/auth-token", status="400"} 1024
```

而这一条度量的是发往 `/auth-token` 端点、返回状态码 `400` 的 `HTTP GET` 请求。

如果把两条指标的标签都去掉，你就再也分不清它们了。

更进一步，Prometheus 标签还用于 PromQL 的聚合，比如分组和过滤。后面我们会看到具体用法。

### PromQL 如何使用标签

Prometheus 使用自己的查询语言 PromQL，你可以在指标之上编写查询。你还可以大量使用 PromQL，通过自定义仪表盘直观地理解可观测性模式。

下面是 PromQL 利用 Prometheus 标签做查询的几个常见例子。后续章节会详细展开，说明它们为什么有用。

#### 基本过滤

```
rate(http_requests_total{status="500"}[5m])
```

上面这条查询计算最近 5 分钟内状态码为 500 的 HTTP 请求数量。借助 PromQL，我们把指标过滤到只关注失败请求，从而在不受成功请求干扰的情况下快速发现错误尖峰。

#### 组合多个过滤器

```
rate(http_requests_total{method="POST", endpoint="/api/login"}[5m])
```

上面这条查询度量最近 5 分钟内每秒发往 `/api/login` 端点的 POST 请求数。我们把两个标签过滤条件（method 与 endpoint）组合起来，精确命中应用里一条关键的认证链路。

#### 分组

```
sum by (method) (rate(http_requests_total[5m]))
```

上面这条分组查询帮我们分别看清每种 HTTP 方法的总请求速率，从而评估流量在不同 API 之间的分布。查询先计算 5 分钟内所有 HTTP 请求的每秒速率，再按 HTTP 方法（`GET`、`POST`、`PUT` 等）分组求和。

## 标签的常见用例

下面结合例子看 Prometheus 标签的几个常见用例。

### 1. 过滤指标

现代可观测性系统里定义了海量有价值的指标。如何过滤这些指标，只观察与当前情境相关的那部分？比如你可能只想看某个正在承受高流量的区域的响应时间指标，或者只想看 staging 环境的指标，用来验证功能发布。

借助 Prometheus 提供的标签，你可以按 method、environment、region、team 等各种属性轻松过滤指标。

假设你只想监控 staging 环境的响应时间。如果你给指标打上值为 `staging` 的 environment 标签，就可以用这个标签过滤出 staging 环境的全部响应时间。

```
http_response_time_seconds{environment="staging"}
```

同样地，你也可以用一个名为 region 的标签过滤指标，这能帮你把某个特定区域的指标隔离出来。

```
http_response_time_seconds{environment="staging", region="eu-central"}
```

你也可以把两者组合起来：

```
http_response_time_seconds{environment="staging", region="eu-central"}
```

### 2. 按状态码聚合

把不同的指标结合起来，能很好地反映系统的整体健康状况。出于这个目的，你可以聚合错误、成功之类的指标。

这在监控 HTTP 请求成功率、进而定位特定端点的问题时特别有用。考虑下面这个聚合：

```
sum by (status, endpoint) (rate(http_requests_total[5m]))
```

上面的查询会先把最近 5 分钟内所有 HTTP 请求速率按 Prometheus 提供的标签值分组，具体是按 status 和 endpoint 分组，然后对这若干组的请求速率求和并返回结果。

用这个聚合，你可以看出最近 5 分钟的 HTTP 请求速率里有没有异常。

再看一个聚合特别有用的真实场景：你可以用聚合找出系统里哪些端点在失败。

```
sum by (endpoint, status_code) (rate(http_requests_total{status_code=~"5.."}[5m])) > 0
```

拆解一下这个聚合：

- `rate(http_requests_total[5m])` 计算 5 分钟窗口内每秒的请求速率
- `sum by (endpoint, status_code)` 按 endpoint 与状态码聚合这些速率
- `> 0` 这个过滤只留下确实在报错的端点

上面这条查询能告诉你某个特定端点正在返回 5XX 错误，从而把调试精力集中到那一个服务上，而不是逐个排查所有服务。

再进一步，你可以把错误率与总请求量对比，据此创建错误告警：

```
sum by (endpoint) (rate(http_requests_total{status_code=~"5.."}[5m])) / sum by (endpoint) (rate(http_requests_total[5m])) > 0.01
```

当某个端点的错误率超过 1% 时，你就能收到告警并采取相应动作。

### 3. 多维监控

我们知道 Prometheus 标签能为指标补充上下文。一个常见用法是加入多个维度，比如主机、服务、软件版本等。

举例来说，假设你想把 CPU 尖峰定位到某个具体的软件版本。不同应用版本和主机上的 CPU 使用情况可以用下面这条指标表示：

```
cpu_usage_seconds_total{host="server01", service="auth", version="v2.0.1"}
```

借助 host、service、version 这些多维度的 Prometheus 标签，你现在可以按某个具体维度理解 CPU 使用情况。

假设你刚上线了认证微服务的新版本 `v2.0.1`，随后发现应用延迟升高。你可以用 Prometheus 标签做多维监控，比较新版本端点在资源消耗上与上一版本的差异：

```
avg by (version) (rate(cpu_usage_seconds_total{service="auth"}[5m]))
```

上面这条查询会给出新版本比上一版本多用了多少 CPU 资源，据此你可以选择修复新版本，或者在必要时回滚。

多维监控另一个有用的场景，是把这些维度组合起来在整条基础设施上追踪指标。考虑下面这条查询：

```
memory_usage_bytes{cluster="prod-east", namespace="backend", pod=~"auth-.*", container="app"}
```

上面这条查询给出从数据中心集群一直到单个容器的内存使用概览，便于有针对性地排障。

### 4. 监控基础设施与应用健康

Prometheus 标签帮你区分不同基础设施组件的资源使用情况，从而评估应用的健康状况。

例如，如果想避免数据库宕机，你可以监控数据库节点上的磁盘使用：

```
node_disk_usage_bytes{host="db-server-1", mountpoint="/var/lib/postgresql/data"}
```

此外，你还能发现并处理运行在 Kubernetes 这类容器环境中的特定微服务的内存泄漏。

```
container_memory_usage_bytes{pod="auth-service-pod-1", namespace="backend"}
```

设想凌晨两点把工程师叫起来排查数据库性能问题。有了 Prometheus 标签，这些指标能帮你轻松确定性能问题的根因：

```
node_disk_io_time_seconds_total{host="db-server-1", device="sda"} / node_disk_io_time_weighted_seconds_total{host="db-server-1", device="sda"}
```

上面这条查询给出磁盘利用率，而下面这条相关查询告诉你文件系统还剩多少空间：

```
(node_filesystem_size_bytes{mountpoint="/var/lib/postgresql/data"} - node_filesystem_free_bytes{mountpoint="/var/lib/postgresql/data"}) / node_filesystem_size_bytes{mountpoint="/var/lib/postgresql/data"} * 100
```

也许你最近跑的一次数据导入没有清理临时文件，导致磁盘空间紧张、内存占用升高，数据库因此变慢——上面这些查询正好给出了这个结论。

有了这些带标签的指标，你就定位到：最近一次数据导入任务没有清理临时文件，随着磁盘空间逼近上限，数据库随之变慢。

### 5. 业务指标与自定义维度

Prometheus 标签最被低估的用例，也许是追踪业务指标，比如注册量、购买量或交易量、流失等。这些元数据对业务团队和分析团队改进产品很有帮助。

下面这条指标使用 source 和 campaign 两个 Prometheus 标签，通过统计某次营销活动带来的注册量来衡量活动效果。

```
user_signups_total{source="google_ads", campaign="spring_sale"}
```

再举一个例子，它帮你分析不同支付方式和币种下的交易趋势与性能，为改进产品的结账流程提供洞察。

```
transactions_total{payment_method="credit_card", currency="USD"}
```

## Prometheus 标签的最佳实践

在可观测性环境中使用 Prometheus 标签时，遵循一些标准的标签最佳实践很重要，否则这些标签最终会适得其反。

1. 使用一致且有意义的键

标签的键应当始终自解释、有描述性。不要用随机字符串或关键字给标签键命名，而要用能表达标签含义的词，比如 method、status 等。

2. 限制基数，避免动态值

避免使用高基数或取值唯一的标签，因为它们会导致性能问题。例如 `user_id="12345"`、`request_id="abc-123"` 这类标签基数很高；应改用低基数的标签，例如 `status="200"`。避免使用 UUID 或 IP 地址这类标签。

> 💡 **译注**：Prometheus 为每一组唯一的标签组合分配一条独立的时间序列，标签值每多一种取值，序列数就按乘法增长——`user_id` 有 10 万个取值，就凭空多出 10 万条序列，全部进入内存索引、参与每次查询的扫描。这就是"基数爆炸"（cardinality explosion）的机制，也是 Prometheus 最常见的性能事故原因；而 `status="200"` 这种枚举标签，取值只有几十个，基数天然可控。

3. 把标签值限制为短且有界

为了简单直观，标签值应当短且取值有限。像 `region="us-west"` 这样的标签值就是短而有界的；而 `query="SELECT * FROM large_table"` 这样的标签值是无界的。

4. 规划你的 schema

在可观测性策略里提前定义好标签 schema，这能帮你有效地组织标签。如果不规划 schema，你可能最终创建出过多标签，或者给可观测性系统引入不必要的复杂度。

下图对比了这两类标签在序列数量上的差别：

{{< figure src="/images/posts/cncf/1248-prometheus-labels-understanding-and-best-practices/01-cardinality.svg" caption="低基数标签的组合数量是有限的小数字；一旦混入 user_id、request_id 这类每个请求都不同的标签，序列总数按乘法放大到几十万级，内存索引与每次查询的扫描量随之恶化。" >}}

### 实践中调试与管理标签

创建 Prometheus 标签只是一个可靠可观测性系统的起点。你还需要学会如何调试这些标签、把它们转化成工程洞察，并在整个监控周期里有效地管理它们。

验证 Prometheus 标签是否正确、排查相关问题时，最有效的办法是直接使用 `/metrics` 端点。这是调试时获取标签信息最可靠的方式。你甚至可以用 Grafana、Prometheus 这类可视化工具理解标签的使用模式，从而更直观地识别问题。由于 Prometheus 与 Middleware 这类外部监控工具集成良好，你可以用自己中意的监控工具更有效地可视化 Prometheus 标签。

你还应该定期做清理，删掉那些让可观测性平台变得臃肿的废弃指标或标签。周期性地管理标签、随系统演进而更新标签，是充分发挥 Prometheus 标签价值的关键。

### 在真实系统中设计标签

我们讨论了 Prometheus 标签在哪些地方有用、如何用它们做监控，但真实系统充满快速变化的复杂度和约束。遵循一些策略，能帮你在实际系统中理清标签设计。

例如在微服务架构中，一致的标签策略是必需的。由于多个服务相互调用，一致的标签能确保跨服务查询顺畅，并保持可观测性口径的统一。

在云原生环境中，标签可以用来刻画服务网格内部的关系。它能清楚地表达服务之间如何交互，并勾勒出依赖关系。

### 结语

Prometheus 标签是一项强大的特性，为你的指标提供有意义的上下文。把 Prometheus 标签用在正确的场景、配合正确的实践和工具，就能增强它对系统可观测性的作用。

---

## 总结

1. **标签即身份**：指标名只说明"量的是什么"，标签组合才决定"是哪一条序列"。同名指标下，标签是唯一区分手段。
2. **查询能力来自标签**：过滤（`{status="500"}`）、组合过滤、`sum by` / `avg by` 都是对标签做操作；标签设计得好，PromQL 就短而清晰，设计得差，就得靠正则硬凑。
3. **基数是硬约束**：`user_id`、`request_id`、UUID、IP 属于"每来一个请求就多一条序列"的标签，应改成枚举型；值要短、要有界，`region="us-west"` 可以，`query="SELECT ..."` 不行。
4. **schema 要提前定**：在可观测性策略阶段就定义标签键，比事后清理几十个含义重叠的标签便宜得多。
5. **标签会腐烂**：服务下线、版本退役后残留的标签会持续放大基数，需要定期用 `/metrics` 端点核对并清理。

一句话：给指标加标签是在加"可查询的维度"，每加一个维度都要先问一句——它的取值会无限增长吗？
