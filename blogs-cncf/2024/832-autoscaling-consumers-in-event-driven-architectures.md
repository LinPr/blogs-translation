# 事件驱动架构中消费者的自动扩缩容

> 原文标题：Autoscaling consumers in event driven architectures
> 原文链接：https://www.cncf.io/blog/2024/05/29/autoscaling-consumers-in-event-driven-architectures/
> 发布日期：2024-05-29
> 原文作者：Rob Williamson

---

## 核心要点

- 微服务自动扩缩容与事件驱动解耦是两个各自正确的目标，但直接拼在一起会冲突：消费者扩缩容需要看到负载，而「看到负载」本身就意味着生产者与消费者重新耦合。
- KEDA 把事件代理当作外部触发器（external trigger），用队列深度驱动 Kubernetes 的 HPA，因此消费者不必自己上报业务指标。
- Solace PubSub+ 的 KEDA scaler 支持三个触发维度：消息条数（`messageCountTarget` 示例值 100）、spool 占用（示例值 100 MB）、接收速率（示例值 50 msg/s，按 1 分钟滑动平均）。
- 只配一个指标会导致副本数反复抖动；文中建议同时设 `messageCount` 与 `receiveRate`，让流入与流出匹配。
- 事件顺序靠「分区队列（Partitioned Queue）」保证：每个 partition 等同于独占队列，同一 key 的事件哈希到同一分区、由同一消费者消费，扩容时在分区之间做再平衡。
- 完整示例里 `pollingInterval: 20`、`cooldownPeriod: 60`、`minReplicaCount: 0`、`maxReplicaCount: 10`，消费者可以从 0 个副本起步。

## 导读

这篇文章要回答的是：在事件驱动架构（EDA）里，生产者与消费者被有意解耦之后，消费者到底该按什么信号伸缩？作者先指出矛盾所在——基于应用自身指标的伸缩会把两端重新耦合起来，于是转而用事件代理的队列指标作为外部触发器，也就是 KEDA 的做法。接着文章把难点推进一层：KEDA 解决了「按需扩容」，但没有解决「有序消费」，因为 stateful 事件必须由同一个消费者按顺序处理。答案是 broker 侧的分区队列配合 KEDA 的触发器配置，两端各让一步、协同工作。文中给出了一份可直接套用的 Solace + KEDA YAML 配置，以及三个触发指标的取舍建议。

---

微服务的自动扩缩容与事件驱动解耦，都是帮助你达成同一个目标——让应用既有最高性能、又有最高效率——的路径。可惜的是，这两个目标也可能彼此抵触，需要先理解架构上的差异才能真正兼顾。不过，只要做对了，你就可以在拿到动态性能的同时，不把异步消息队列搞坏。本文会深入 Kubernetes Event Driven Autoscaling，并以 Solace 为例，说明它如何被事件代理触发、又如何从事件代理取数据。

**问题所在——你「看不见」的时候，怎么自动扩缩容**

在事件驱动架构（EDA）中，一个关键原则是生产者与消费者的解耦。从纯粹的老派消息概念出发，事件代理充当中介，把事件排队供消费者使用。现代事件代理走得更远：支持多种消息模式（pub/sub、streaming、fan-out 等）、多种消息能力（guaranteed、dead-message、智能路由等），以及不同层次的可观测性（broker 指标、事件遥测等）。这一切都让自动扩缩容变得更复杂。

*那就来给它做自动扩缩容吧！企业范围部署的事件驱动架构以异步方式释放数据，用得好的话，消费者的自动扩缩容能与实时数据和事件的路由很好地配合。*

我们来看两张图，它们分别说明了「解耦状态下做伸缩」的挑战与收益。第一张图里是一个简单的独占队列，把一个消费者绑定到一个生产者，且事件无状态。这里说的「无状态」，指的是事件之间彼此无关、不相互依赖，投递与消费的顺序也不重要。它引出了对队列和缓存之类的需求。触发一个活跃消费者扩容是很容易的。

但如果你的事件是有状态的（简单说，就是处理进度需要被跟踪、并且必须保持顺序），那么你就不能用这种队列类型来做自动扩缩容，你的选择只剩两个：在 broker 上开更大的 spool，或者在消费者上用更快的处理器。如果消费者无论横向还是纵向都跟不上，消息就会丢失——不过只要 broker 实现得好，内存是能撑住非常大的 spool 的。

第二张图展示了队列如何触发消费者扩容，但随后有状态的数据集需要被绑定到正确的消费者上。

自动扩缩容的好处是：微服务实例可以按需增加，你不必过度预置，也不会服务不足。这意味着应用必须暴露指标，让集群知道何时按负载伸缩。但除非链路两端都在上报指标，否则它并不知道系统全局的负载。问题就出在这里：用基于应用的伸缩触发器，实际上把应用重新耦合了起来，架构师也就丢掉了 EDA 与解耦带来的大量好处。

这正是 Kubernetes（K8）Event Driven Autoscaling（KEDA）登场的地方。KEDA 是 Cloud Native Computing Foundation 下的一个开源项目，让你可以按「需要处理的事件数量」来驱动任意 K8 容器的伸缩。他们维护了一份 autoscaler 目录——在 KEDA 的场景里，就是那个以队列深度作为外部触发器来源的事件代理。需要强调的是，KEDA 里的「event」严格来说并不是事件驱动架构里「event」的含义。后者的「event」通常被理解为 pub/sub 中的一条「message」。

好——那么问题解决了吗？很遗憾，还没有。对很多应用来说，（1）事件的顺序很关键，（2）相关事件的处理很关键。举例来说，你不应该在商品已经从购物车里被移除之后还去触发「弃购挽回」流程，因为这多半不是昂贵广告预算的最佳用法。你也不能让一个消费者应用从一条队列里取信用卡数据、却从另一条队列里取（别人的）家庭住址。

库存管理、机器操作、交易处理等场景里也有类似的例子。它们的共同点是：这些都是运营型流程，需要消息的顺序、保证与韧性，却又构建在 pub/sub 模式之上——pub/sub 会把事件动态路由到不同应用（和不同位置）。值得注意的是，不同的开发团队会基于同一批事件构建不同的应用，从而享受真正企业级、围绕 EDA 构建的架构。所以你的伸缩规模，取决于被发布到事件网格（event mesh）上的事件如何被使用。

于是你面临几种选择，包括维护一份并不划算的日志，或者建一个带状态元数据的数据存储——这些选择都会在出网流量与存储上花钱，并增加应用的成本、复杂度和延迟。另一个选项是让消费者与队列同步伸缩——我们已经指出这就不再是解耦了，而且需要 pub/sub 链路两端都做维护、都保持感知。

所以，在事件代理内部，你需要能够按负载（通常是队列大小）触发消费者扩容，同时还要确保消费者拿到的是同类事件、并且顺序一致。

好——如果你读到了这里，希望你已经理解：消费者自动扩缩容与 EDA 需要正确的工具与正确的配置。下面看看怎么搭一套。

**示例——把事件代理配置成 KEDA 的触发器**

这个例子里我们使用 Solace PubSub+ Event Broker。在下图中，它被配置为我们 K8 集群的外部触发器来源。

来源：KEDA 文档（<https://learn.microsoft.com/en-us/azure/aks/keda-about>）

{{< figure src="/images/posts/cncf/832-autoscaling-consumers-in-event-driven-architectures/01-trigger-loop.svg"
    caption="KEDA 从 Event Broker 拉取队列深度等指标，把消费者 Deployment 的副本数交给 HPA 调整；指标回落时再缩容，一条闭环里生产者的代码完全不需要改动。" >}}

我们假设你已经完成了 KEDA 的安装，并且正在把 scaler 接到集群上。这里用队列来触发新的微服务，但 `message count`、`message spool usage`、`message received rate` 这三者中至少要使用一个。如果三个都用，那么只要其中一个参数达标就会触发扩容。当消费者变慢、或相对于发布方而言消费者不够时，这些指标都会上涨。

**触发器**

**Message count**——就是队列中的消息总数。你需要根据队列的突发程度以及它需要多快被消费完来设置阈值。

**Spool usage**——队列缓冲区中已使用的内存总量。对每个组织来说这都是一个弹性数字，所以要按你典型的使用场景来选。

**Receive Rate**——你设定的目标值应当低于单个消费者能处理的最大容量/消息数。这种情况下，broker 会维护一个每分钟计算一次的速率平均值。

为了取得最佳效果，我们建议同时把 message count 与 receive rate 设为目标——它们显然相关，但目标是让流入与流出匹配，从而得到优化的系统。只选其中一个指标的问题是：系统会为了达到稳态而不断地扩容、缩容，而在真实场景里，稳态可能根本不存在。

```
triggers:
- type: solace-event-queue
  metadata:
    solaceSempBaseURL:                  http://solace_broker:8080
    messageVpn:                         message-vpn
    queueName:                          queue_name
    messageCountTarget:                 '100'
    messageSpoolUsageTarget:            '100'       ### Megabytes (MB)
    messageReceiveRateTarget:           '50'        ### Messages/second over last 1 minute interval
    activationMessageCountTarget:       '10'
    activationMessageSpoolUsageTarget:  '5'         ### Megabytes (MB)
    activationMessageReceiveRateTarget: '1'         ### Messages/second over last 1 minute interval
    username:                           semp-user
    password:                           semp-pwd
    usernameFromEnv:                    ENV_VAR_USER
    passwordFromEnv:                    ENV_VAR_PWD
```

<https://keda.sh/docs/2.13/scalers/solace-pub-sub>

**轮询间隔与消费者数量**

这一项配置很直接。下面的例子里我们选择了 20 秒的轮询间隔、最多 10 个消费者。

```
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name:      solace-scaled-object
  namespace: solace
spec:
  scaleTargetRef:
    apiVersion:    apps/v1
    kind:          Deployment
    name:          solace-consumer
  pollingInterval: 20
  cooldownPeriod:  60
  minReplicaCount:  0
  maxReplicaCount: 10
```

**事件顺序**

现在你已经把一个事件代理队列配置成了自动扩缩容的触发器，那怎么保证顺序？答案在队列类型上。事件代理里有两种基本类型：独占队列与非独占队列。它们的定义（希望）是不言自明的，传统上分别用于「状态重要、所以用单个消费者」和「规模重要但状态不重要、所以用多个消费者」这两种情况。

要在消费者不断变化的过程中维持状态，你要用非独占队列中的一种，叫做「分区队列（Partitioned Queue）」。每个分区实际上就是一个独占队列，最多只能绑定一个消费者，从而保证顺序。启用之后，应用开发者需要定义一个 key 值，这个 key 会被哈希，以便生成维持分区所用的 key。逻辑上，选定的 key 值应当反映你扩展分区数量的需要。举例来说，如果你设想事件中存储的账号（account #）是随应用逻辑扩展的，那么你可以用账号号来做哈希。

那么后端到底发生了什么？对每一个新消费者，事件代理都会在不同分区之间重新平衡队列——每个消费者对应一份分区。状态因此得以维持，同类事件会被同一个消费者按正确顺序消费。消费者上线和下线的过程中会有再平衡延迟，以便队列被完全消费。这一组设置都配置在事件代理里，所以它能对你在 KEDA 中的配置做出响应。

{{< figure src="/images/posts/cncf/832-autoscaling-consumers-in-event-driven-architectures/02-queue-types.svg"
    caption="独占队列保证顺序但只能有一个消费者，分区队列用 key 哈希把事件固定到分区，从而既保留同 key 有序、又允许多消费者并行。" >}}

**事件代理与 KEDA 的双人舞**

就像探戈，设计并部署自动扩缩容环境也需要两个人配合，但一旦上手其实并不难。在上面的例子里，我们把 autoscaler 配置成响应应用典型的事件队列画像，又把事件代理配置成按 KEDA 的行为方式来创建队列。结果是两者的好处兼得：

在需要的地方、需要的时候分配容量 = 更高性能、更低成本。

面向应用的分区。

维护事件上下文。

维护事件顺序。

智能再平衡。

开箱即用的集成（无需维护自定义代码）。

Solace 事件代理是「在 broker 与事件网格上做 KEDA 自动扩缩容」的一种实现。想进一步了解事件驱动架构、以及 Solace 为支持 OpenTelemetry、Kubernetes 等开源社区所做的其他工作，[请看我们在这方面的最新资源](https://solace.com/resources/cncf)。

**关于 Rob**

Rob 在技术行业有超过 20 年的产品管理与市场营销经验。他的公开活动包括撰写、演讲和写博客，主题涵盖企业架构、软件开发工具、网络安全和 DNS。他是一位热衷的产品营销者，愿意花时间与 IT 专业人士交流，把对方工作所需的信息和细节讲清楚。

> 💡 **译注**：为什么「用应用指标扩缩容」等于放弃解耦？因为一旦消费者要按自己的队列积压程度扩容，它就必须知道上游还有多少事件待处理——这个信息只有在 broker 侧才天然存在。KEDA 的做法是把这份信息从 broker 里「拉」出来（SEMP 轮询），让伸缩决策依赖外部系统而不是应用内部状态，生产者与消费者因此可以互不认识。

---

## 总结

- **解耦与伸缩的张力在「指标从哪来」**。消费者按自身指标扩容会把两端重新耦合；把 broker 的队列指标当作外部触发器，才能在保持解耦的前提下伸缩。
- **三个触发指标各有盲区**：message count 反应滞后，spool usage 取决于你给的缓冲上限，receive rate 是 1 分钟均值。只配一个指标会让副本数在阈值附近来回震荡，文中建议 count 与 rate 同时设。
- **KEDA 的「event」不等于 EDA 的「event」**。前者是触发器读到的那个计数/速率，后者是 pub/sub 里的一条消息；把两者混同会误判 KEDA 能保证什么。
- **顺序问题必须在 broker 侧解决**。partitioned queue 让同一 key 的事件永远落在同一分区、由同一消费者处理，扩容时的再平衡因此不会破坏顺序，但会带来一段再平衡延迟。
- **`minReplicaCount: 0` 是这类方案的关键收益**：没有积压时消费者完全下线，只需为 broker 的 spool 付费；代价是冷启动的第一个事件要等副本拉起。
