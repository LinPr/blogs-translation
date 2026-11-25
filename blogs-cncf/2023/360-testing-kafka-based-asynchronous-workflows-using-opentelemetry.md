# 用 OpenTelemetry 测试基于 Kafka 的异步工作流

> 原文标题：Testing Kafka-based asynchronous workflows using OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2023/04/04/testing-kafka-based-asynchronous-workflows-using-opentelemetry/
> 发布日期：2023-04-04
> 原文作者：Arjun Iyer、Scott Cotton

---

## 核心要点

- 测试 Kafka 端到端流程有三种资源模型：**隔离集群**（隔离度最高、成本最高）、**隔离 Topic**（省下 Kafka 集群但每个租户仍要复制全套服务）、**隔离消息**（共享 baseline，只靠 header 路由）。
- 第三种模型最划算：所有租户共享一套持续由 CI/CD 更新的 baseline 环境，新增一个租户不需要创建任何基础设施，只需部署「待测」的那几个服务。
- 关键机制是给每条请求和消息打上 `tenantID` header，Kafka 消费者据此**选择性消费**——每个消费者以独立 Consumer Group 接入，从而拿到 Topic 的全量消息副本。
- `tenantID` 的跨边界传播直接复用 OpenTelemetry 的 [上下文传播](https://opentelemetry.io/docs/concepts/signals/traces/#context-propagation)与 [Baggage](https://opentelemetry.io/docs/concepts/signals/baggage/)，Java / Node.js / Python 可用自动插桩，不改业务代码。
- 方案有四个必须自行处理的边界：**非请求作用域的批处理流程**、**映射缓存的一致性**、**Consumer Group 生命周期与租户对齐**、**offset 起始位置**。

## 导读

异步架构把服务解耦了，也把「怎么在隔离环境里测一条完整链路」变成了难题：Kafka 是分布式系统，起一套测试环境要摆好 broker、producer、consumer，还要考虑安全、副本和分区。这篇文章把业界常见的三种做法摆在一起对比成本与隔离度，然后详细展开第三种——共享 baseline 环境、用 OpenTelemetry 传播 `tenantID`、让消费者按 header 过滤消息。读完你应该能判断自己的团队该选哪种模型，以及实现消息隔离时会踩到哪些坑。

---

## 引言

异步架构在云原生应用里非常普遍，因为它能解耦服务，并提升系统的可扩展性与可靠性。消息队列是异步架构的基础，可选方案从 Kafka、RabbitMQ 这类开源工具，到 Google Cloud Pub/Sub、AWS SQS 这类托管系统，种类繁多。在所有这些选项中，Apache Kafka 凭借高吞吐、低延迟成为云原生应用里的热门选择。Kafka 的分布式架构、容错性与可扩展性，使它成为构建高弹性、高响应异步架构的理想选择。

### 测试基于 Kafka 的异步工作流

由于 Kafka 是分布式系统，搭建测试环境需要配置 broker、producer、consumer 等多个组件，还要在安全、副本与分区上做正确的设定。更进一步，搭建发布到 Kafka 和从 Kafka 消费的服务本身就很耗时，尤其是在涉及不同编程语言和框架的时候。因此，要搭建一套包含 Kafka、又能以隔离方式测试端到端流程的环境，会遇到一些独特的挑战。

> 在本文语境下，我们把「租户（Tenant）」定义为一个需要以隔离方式运行测试场景的参与者。

测试涉及 Kafka 的端到端流程有三种方式，它们在资源隔离程度与成本上各有优缺点。

### 1. 隔离 Kafka 集群

如果你希望租户之间完全隔离，可以为每个租户新建一套 Kafka 集群，包括其中所有的 producer 和 consumer。但这种做法很难管理，特别是当你有一套资源消耗很大的 Kafka 集群、又跑着许多服务的时候。如果没有自动化机制让每个环境持续跟进已合并到主分支的变更，这些环境很快就会过期，维护成本相当高。

**优点：**

- 环境之间隔离度高

**需要考虑的点：**

- 要为每个租户复制整套基础设施，费用高昂
- 要管理多个相互独立的环境，运维开销复杂
- 需要自动化手段，持续保证每个环境里的所有服务都是最新的

### 2. 隔离 Kafka Topic

另一种做法是所有租户共用一个 Kafka 集群，按需为每个租户创建新的临时 Topic。你仍然需要把所有 producer 和 consumer 拉起来，并把它们重新配置成连接新创建的 Topic，才能测试端到端流程。相比上一种做法，这种方式能省钱，但如果你有一组复杂的 producer 和 consumer，就不太实际了——因为每来一个新 Topic，你都得复制并重新配置这些服务。

**优点：**

- 多个环境共享 Kafka 集群，节省成本

**需要考虑的点：**

- 需要围绕「为每个测试环境创建和销毁 Kafka Topic」做自动化
- 每个环境都要复制全部服务，带来运维复杂度
- 所有服务都要重新配置以连接新建的 Topic，容易出错

### 3. 隔离 Kafka 消息

在这种做法里，你先建立一套「baseline」环境，其中包含 Kafka 以及所有服务（包括 producer 和 consumer）。这套 baseline 可以是预发环境，由你选定的 CI/CD 工具持续更新，所有租户共享它。每个租户都有一份到一组「待测（under-test）」服务的映射。为了把租户彼此隔离开，你利用请求与消息的动态路由：用 OpenTelemetry 打标签并把 header 透传到各服务与 Kafka 中，然后根据 header 的值把请求和消息动态路由到特定的服务版本。

**优点：**

- 不需要为每个测试环境创建 / 销毁基础设施
- 成本效率最高，尤其是当你有一套复杂的 Kafka 和大量服务时
- 运维开销最低，因为每个环境只需要跑极少数服务
- baseline 基于现有 CI/CD 流水线持续更新，消除了环境过期的问题

**需要考虑的点：**

- 需要花一些功夫用 OpenTelemetry 给服务做插桩
- Kafka 消费者需要改造，才能有选择地从 Kafka 消费
- 如果需要基础设施层面的隔离，这可能不是最佳选择

要以低成本扩展异步流程的测试，最优解就是上面的第 3 种做法。本文余下部分将详细展开。

## 实现基于消息隔离的测试

在这个系统中，每个租户被分配一个唯一的 `tenantID`，并带有到特定服务版本的映射——这些「待测」版本需要被一起测试。每当有请求或消息发出时，都会打上 `tenantID` 标签，并依据映射把消息动态路由到特定版本的服务。

由于 `tenantID` 在同步与异步的服务间通信中都被用于路由决策，你必须把它在服务调用之间传播开来。对同步调用，可以用 **`http`** 或 **`gRPC`** header 传播。接下来看看在 Kafka 这样的异步系统里该怎么做。

### 通过 Kafka 传播 tenantID

用 Kafka producer 发布消息时，你需要在消息头里带上 `tenantID`，标明这条消息面向哪个租户。通常这个 `tenantID` 来自收到的请求或消息。注意，同一个 Kafka broker、同一批 Topic 上可以存在多个版本的 Producer，每条消息通过 `tenantID` header 的取值携带路由信息。

### 把消息路由到 Kafka 消费者

当多个 Kafka 消费者共用同一个 Kafka broker 时，必须确保每个消费者只消费发给自己的消息。这种选择性的消息过滤，是通过从中央服务获取「`tenantID` → 服务集合」的映射来实现的。为此，Kafka 消费者需要实现下述伪代码里的逻辑。

```
//fetch mappings of sandboxIDs <=> services
svc_mapping = call_central_service_to_get_svc_mapping()

//look over msgs and filter out the messages not intended for this svc
for each msg from Kafka:
	sandboxID = get_sandbox_id (msg)
	if (svc_mapping[sandboxID] includes _this_ service)
		process msg
	else
		skip msg
```

为了让每个消费者都能看到 Topic 里的全部消息，你的每个 Kafka 消费者都需要以新的 Consumer Group 接入 Kafka。这样你就可以同时跑多个版本的消费者，让它们安全地共用一个 Kafka 实例，并协作消费各自该处理的消息。

下图描绘了这一架构：

{{< figure src="/images/posts/cncf/360-testing-kafka-based-asynchronous-workflows-using-opentelemetry/01-message-isolation.svg"
    caption="消息隔离测试：baseline 环境中的 A 与 D 不动，只把 B、C 换成待测版本 B″、C″；tenantID 头随请求与 Kafka 消息一路透传，消费者据此决定处理还是丢弃。" >}}

## 用 OpenTelemetry 做上下文传播

要确保 `tenantID` 能透过同步请求和异步消息传播，你可以用 [OpenTelemetry](https://opentelemetry.io/)（OTel）。OTel 是一个开源的观测框架，支持[上下文传播](https://opentelemetry.io/docs/concepts/signals/traces/#context-propagation)，能把上下文跨服务边界传递下去。OTel 提供多种语言的库，为框架做上下文传播的插桩，其中包括以 [Baggage](https://opentelemetry.io/docs/concepts/signals/baggage/) 形式携带的自定义键值对。这就为「把 `tenantID` 跨同步调用和包括 Kafka 在内的异步消息传播」提供了便利机制。OTel 还为 Java、Node.js、Python 这类动态语言提供了[自动插桩](https://opentelemetry.io/docs/instrumentation/)，你可以在不改应用代码的前提下开启上下文传播。

要给 Kafka producer 和 consumer 插桩、让上下文穿过 Kafka 传播，可以参考 OTel 文档里的具体示例。这个[示例](https://opentelemetry.io/blog/2022/instrument-kafka-clients/)演示了如何把 `tenantID` 从发布者经 Kafka 传达到消费者。

> 💡 **译注**：这里之所以选 Baggage 而不是普通的自定义 header，是因为 Baggage 是 OTel 上下文规范的一部分——它会被 SDK 自动随 trace context 一起注入和提取，同步的 HTTP/gRPC 与异步的 Kafka 走的是同一套传播机制。如果自己塞一个 header，你就得在每条链路上手写透传代码，而这恰好是异步链路里最容易漏掉的一环。

## 串起来

我们以服务 A、B、C、D 加上 Kafka 作为 baseline 来举例。你希望用新的 B″ 和 C″ 版本测试一条端到端流程。假设有一个中央服务负责管理租户与映射，并假设所有服务都已用 OTel 插桩以传播 `tenantID`。下面是把一个租户搭起来、端到端测试你改动的步骤：

1. 构建并部署 B″ 与 C″，把它们关联到一个 `tenantID=123` 的租户上。`tenantID` 及其到 B″、C″ 的映射元数据存放在中央服务里。
2. C″ 以新的 Consumer Group 接入 Kafka，因此它会收到 C 所收到的全部消息的副本。
3. 带 `tenantID: 123` 的 header 向 A 发起一次 HTTP 请求。基于 `tenantID=123 ⇒ (B″, C″)` 的映射，该请求被路由到 B″。具体路由机制取决于服务运行的基础设施；例如跑在 Kubernetes 上时，可以用服务网格或 sidecar。
4. B″ 向 Kafka 发布一条消息，header 中带 `tenantID=123`。
5. 消费者 C 与 C″ 都会收到这条消息，但 C 丢弃它，C″ 处理它。二者都通过向中央服务获取映射来完成这一过滤。
6. C″ 发起一次同步调用到 D，把 `tenantID=123` 作为 http header 传入。
7. 端到端测试整条流程 A → B″ → Kafka → C″ → D，无需重新部署 Kafka 或其他未改动的服务（例如 A 和 D）。
8. 测试完成后，删除该租户。

上面的例子展示了单个租户的端到端测试场景。这样的系统可以在不复制基础设施的前提下支撑大量并发租户。接下来我们看看实现这类多租户系统时的一些额外考量。

{{< figure src="/images/posts/cncf/360-testing-kafka-based-asynchronous-workflows-using-opentelemetry/02-consumer-filter.svg"
    caption="同一 Topic 上的消息被多个消费者版本共享：C 与 C″ 各自以独立 Consumer Group 接入，收到相同消息后按中央服务下发的映射决定处理还是跳过。" >}}

## 其他注意事项

以下是关于上述方案的一些额外考量。

### 测试非请求作用域的流程

对于某些类型的流程，上述方案可能不够用，例如不涉及外部请求的批处理任务。举例来说，如果一个批处理任务从数据库读取若干行、处理之后再向 Kafka 发布消息，那么 `tenantID` 可能需要在读取的行里就有，并继续通过 Kafka header 传播。

### Kafka 消费者间的分布式缓存一致性

为了优化性能，建议把从中央服务取回的映射结果缓存在每个 Kafka 消费者的本地。但这样一来，如果中央服务里的映射已被更新，本地缓存就可能读到陈旧数据。因此必须妥善管理缓存，确保各个 Kafka 消费者之间的缓存是一致的。

### Kafka 消费者组的生命周期

要让自己这个 Kafka 消费者以唯一的 Consumer Group 名接入，你可以选择在应用代码里设置，也可以通过 Kafka CLI 设置。记住：删除租户时，也应删除其对应的 Consumer Group，以释放 Kafka broker 上的资源。务必让 Consumer Group 的生命周期与租户的生命周期保持同步。

### Kafka 消费者组 offset

你需要根据具体用例考虑 Kafka 消费者的 offset 设置。一个常见场景是：使用 baseline 消费者的 offset，以便处理最新的消息。

## 结论

把使用 Kafka 这类异步系统的环境扩展到多个租户，会遇到一些独特的挑战。应对方式有多种，各自在资源隔离与成本上有不同的优劣。最具成本效益的方法之一，是让所有租户共享一套公共的 baseline 环境。这种做法允许以最小的运维开销实现可扩展的隔离测试，并消除了环境过期的问题。借助 OpenTelemetry 在 Kafka 中传播 header、并动态路由消息，你可以在保持高隔离度与灵活性的同时，高效地扩展 Kafka 环境。值得一提的是，这套做法可以很容易地推广到其他消息队列，因此对异步应用来说是一个通用的解法。

如果想了解更多，可以查看 [Signadot 的文档](?utm_campaign=Article%20Syndication&utm_source=cncf&utm_medium=referral)，或者到我们的[社区 Slack 频道](https://signadotcommunity.slack.com/join/shared_invite/zt-1estxm8pv-qfiaNfiFFCaW~eUlXsVoEQ#/shared-invite/email)继续讨论。

---

## 总结

- **先算清成本再选模型**：隔离集群的代价是「每租户一套全栈」，隔离 Topic 的代价是「每租户重配全部服务」，只有隔离消息把成本压到「只部署改动的服务」，这是它能规模化的根本原因。
- **`tenantID` 是这套方案的契约**：它在 HTTP/gRPC header 和 Kafka 消息头里是同一个值、同一套传播机制，同步与异步链路的语义才能对齐；用 OTel Baggage 而非自造 header，是为了免掉逐条链路手写透传。
- **消费者的选择性消费需要两条前提**：每个版本以独立 Consumer Group 接入才能看到全量消息，同时必须能从中央服务拿到最新映射，否则过滤逻辑会失效。
- **适用边界在「请求」这个词上**：批处理、定时任务这类无外部请求触发的流程拿不到 `tenantID`，必须让标识随数据行一起流入。
- **别忘了收尾**：租户删除时要同步删除 Consumer Group，否则 broker 上的资源会持续泄漏；这属于典型的「测试环境开得起来、关不干净」的问题。
