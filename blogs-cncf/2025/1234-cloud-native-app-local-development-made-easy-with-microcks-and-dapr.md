# 用 Microcks 和 Dapr 简化云原生应用的本地开发

> 原文标题：Cloud Native App Local Development Made Easy with Microcks and Dapr
> 原文链接：https://www.cncf.io/blog/2025/06/25/cloud-native-app-local-development-made-easy-with-microcks-and-dapr/
> 发布日期：2025-06-25

---

## 核心要点

- 问题不是应用写不出来，而是「验证一次改动」要拉起整套依赖：Kubernetes、Dapr 控制面、每个下游服务、Kafka——资源重、反馈慢、还容易配置漂移。
- 解法是把服务边界用合同（OpenAPI / AsyncAPI）固定下来，再由 Microcks 依据合同生成依赖的 mock，让每个团队只启动自己那一个服务。
- Dapr 的 sidecar 把复杂基础设施挡在应用代码之外；给 mock 也配上 sidecar，service invocation、pub/sub、重试、mTLS、可观测性这些语义在本地与集群里保持一致。
- Testcontainers 负责把「服务 + 自己的 sidecar + 若干 mock + Kafka 模拟」这套连线写进代码，平台团队做成可复用库，开发者不再手工拼环境。
- 收益是可以在不跑本地 Kubernetes 的前提下调试和测试，把大部分集成问题左移到提 PR 之前发现。
- 原文是实验性探索：pizza demo 应用 + Salaboy 的示例代码，没有给出性能数字或生产落地案例。

## 导读

云原生应用的本地开发有个反复出现的尴尬：为了验证一个服务的改动，你得把整条调用链都跑起来，而这条链依赖 Kubernetes、sidecar、消息中间件。这篇文章给出的组合拳是 Dapr（管住跨服务通信与基础设施访问）+ Microcks（用合同生成依赖的 mock），再用 Testcontainers 把连线写成代码。核心思想不复杂：先把服务之间的接口变成合同，就能用模拟顶替真实依赖而不失去验证能力。读完之后你该能判断：自己的项目卡在哪一边——是接口没定死，还是环境编排太贵。

---

云原生应用开发有时候挺吓人的！设计需要访问并连接复杂基础设施的分布式应用，要求开发者学习各种技术和云服务，这会拖慢他们的开发任务。如果开发者还需要在 [Kubernetes](https://kubernetes.io) 集群上部署、调试和测试应用，就更难了——因为现在他们不仅要掌握 Kubernetes，还要掌握如何容器化并分发自己的应用。测试方面同样如此：如果你的应用由多个服务组成，为了开发和测试场景把它们全部启动起来是件很有挑战的事。如果我们能在推广最佳实践的同时简化这些复杂性，让应用在 Kubernetes 集群上顺畅运行，那该多好？

本文将介绍两个 CNCF 项目如何帮助我们简化云原生开发与测试——无论是跑在 Kubernetes 上还是集群之外。我们先看 [Dapr](https://dapr.io)（CNCF 毕业项目）如何通过给应用开发者提供 API，把对复杂基础设施的访问与应用代码解耦：这些 API 推广最佳实践，并把云服务和复杂基础设施抽象掉，交给平台团队去配置。

当我们给 Kubernetes 集群加上各种扩展时，这会影响应用的运行方式和行为，进而迫使开发团队去想办法为开发任务复刻这套环境。那么，如何在不把应用跑在 Kubernetes 集群上的前提下，保住开发者的生产力（以及快乐）？这正是 [Microcks](https://microcks.io)（CNCF sandbox 项目）的用武之地。它通过为你的依赖提供 mock，减轻搭建复杂环境的痛苦。

本文详细记录了我们的一个实验：把 Microcks 引入 Dapr 知名演示项目 [Salaboy](https://www.linkedin.com/in/salaboy/) 的 [pizza 示例应用](https://github.com/salaboy/pizza)（见 <https://github.com/salaboy/pizza>）。你会学到如何把 Microcks 与 Dapr 组合使用，获得一种前所未有的开发体验：环境轻量，并且能把大部分集成问题提前左移发现。

## 应用概览

Pizza Store 应用模拟一次披萨下单，由不同服务来处理。应用由 `Store` 服务组成，它既是下单的前端也是后端。订单被送往 `Kitchen` 服务制作，做好待配送后，`Delivery` 服务把它送到你家门口。关于同步与异步流程的完整描述，建议你读一下 [README](https://github.com/salaboy/pizza/blob/main/README.md)。

给这个应用加上 [Dapr](https://dapr.io) 后，开发者可以把基础设施、服务间通信、安全、可观测性和弹性这些复杂关切抽象掉，同时简化应用逻辑。对于每个启用了 Dapr 的服务，在 Kubernetes 集群上运行时 Dapr 会注入一个 sidecar，由它暴露应用级 API。Dapr sidecar 现在负责理解如何跨服务路由请求，同时也提供对应用依赖（比如消息中间件 Kafka）的访问，而应用代码里不需要加任何依赖。

`Store`、`Kitchen` 和 `Delivery` 服务现在可以依赖 Dapr API，用任何编程语言实现常见的分布式应用逻辑，复用数百种实现，并让应用在不同环境之间迁移时不需要修改、重新打包或重新发布源码。完整 API 与实现列表见 [Dapr 官方文档](https://docs.dapr.io/concepts/overview/)。

但如前所述，在 Kubernetes 上使用 Dapr 这类依赖 sidecar 模式的项目，会让本地开发与测试变复杂。所以，我们先快速看一下开发者使用这类分布式应用时会遇到的几个挑战。

### 挑战

像 Pizza Store 这样的分布式应用，给开发者修 bug 或给服务加新功能带来挑战：

- 要有信心地测试一个改动，环境里就得齐全所有组件。开发者必须掌握创建 Kubernetes 集群、安装 Dapr、把服务容器化这些活。把所有这些组件跑起来可能需要**相当大的资源**！
- 要测试服务的任何改动，所有依赖都得在本地构建并运行。取决于你的技术栈有多杂，这可能要求**相当高级的知识**！
- 如果你选择不部署全套，就把自己暴露在**集成问题**之下。而全部部署，则暴露在**配置漂移风险**之下！

所有这些关切与挑战都需要团队花时间去缓解，拖慢了开发的反馈闭环，最终**影响开发者的交付速度**！

### 团队的边界与职责

在这个例子里，设想应用的每个服务都由一个不同的开发团队负责。作为服务的所有者，每个团队都关心用其他服务可以依赖的、一致的接口来改进这个服务——即它的同步与异步 API。

我们看 `Store` 服务。会注意到这个团队负责暴露一个用于下单的 REST API 端点，并创建两个对 `Kitchen` 和 `Delivery` 服务的下游调用以处理订单。

这意味着负责 `Store` 服务的团队同时需要 `Kitchen` 和 `Delivery` 服务，才能验证自己的改动不会破坏其他服务。把这些契约固化下来的一个好实践，是用 [OpenAPI](https://www.openapis.org/) 和 [AsyncAPI](https://www.asyncapi.com/en) 这类标准规范来描述这些交互。

如果把 Dapr 加进来，负责测试 Store 服务的开发者不仅需要搭好下游服务，还要搭好它们的 Dapr 配置。

在跳到 [Microcks](https://microcks.io) 如何帮忙之前，我们先看 `Kitchen` 服务，它呈现的是另一种场景。

`Kitchen` 服务负责制作订单，并异步通知 store 制作进度。应用架构师决定用 Kafka 作为应用之间交换消息的传输层；因此每当 `Kitchen` 想通知 store 进度，就往一个 topic 里放一条新的 Kafka 消息。

> 通过使用 Dapr PubSub API，Kitchen 服务团队完全不需要关心 Kafka；他们只用 Dapr 的 PubSub API（`publishEvent(event)`）发出一个关于披萨制作进度的事件。

> 团队选择了一个 Kafka Topic 作为消费者获取消息的中介（无论是否使用 Dapr），从而确保这个组件收到的是格式正确的消息，这毫无疑问是所有者契约承诺的一部分。

对 `Store` 和 `Kitchen` 服务来说，应用开发者需要下游服务和 Kafka 这类应用依赖才能验证改动。利用服务契约、它们的配置和依赖，我们可以界定每个服务的边界。依赖这些服务边界与契约，我们可以用 Microcks 来：

- 从依赖的契约构建出依赖的模拟，让每个团队能独立工作——这是 mock 的部分。
- 从契约构建完整的测试套件，让你能验证自己没有偏离服务的契约——这是测试的部分。

这个思路让我们可以定义出相互隔离的单元，然后在这些单元上套用 Dapr + Microcks 组合。理论说够了！现在进入细节。

## 用 Microcks 简化分布式应用的测试体验

[Microcks](https://microcks.io) 如何帮助我们在本地开发和测试复杂的、启用了 Dapr 的分布式应用，而不逼开发者去学 Kubernetes？

给定 `Store` 服务的组件边界，我们会达成这样的本地配置：Dapr sidecar 紧挨着服务启动，Microcks 同时为 pub/sub 和服务调用两类交互模拟 `Kitchen` 与 `Delivery` 服务组件：

Microcks 依据契约创建 Kitchen 与 Delivery 服务的 mock，并配上对应的端点，让 Store 服务可以拿它们跑测试。Microcks 还会模拟向 Kafka 发送消息，这样应用可以验证自己的行为。

在这个例子里，创建这些测试的配置包括：

- 指向 Kitchen 与 Delivery 服务 REST API 契约（OpenAPI）的引用，
- 指向用于通过 Kafka 交换消息的 AsyncAPI 契约的引用，
- 把 Kitchen 与 Delivery 服务契约的 Microcks 模拟、以及 Dapr 与 Kafka 连接起来所需的配置。

我们看看从 `Store` 服务团队视角，这些组件是怎么接起来的。

{{< figure src="/images/posts/cncf/1234-cloud-native-app-local-development-made-easy-with-microcks-and-dapr/01-topology.svg"
    caption="只启动 Store 一侧时的接线：Kitchen 与 Delivery 用合同生成的 mock 顶替，事件生产者由 Microcks 模拟写入 Kafka，所有跨进程通信仍走各自的 Dapr sidecar，因此重试、mTLS、可观测性这些行为在本地与集群里一致。" >}}

如图所示，我们没有启动 `Kitchen` 和 `Delivery` 服务，而是依赖 Microcks 依据它们的 OpenAPI 契约运行这些服务的模拟。注意所有服务间通信都会经由 Dapr sidecar 完成，从而利用弹性、安全和可观测性这些能力——但这要求我们也为 mock 搭好 Dapr sidecar。

对于测试跨系统的同步交互，这套配置让负责 `Store` 服务的团队不必等 `Kitchen` 和 `Delivery` 团队就能推进工作。只要双方保持契约同步，`Store` 服务团队就能确信自己的改动不会破坏其他服务。

对于异步交互，团队可以依赖 [AsyncAPI](https://asyncapi.com) 定义来验证交换的消息符合先前定义的契约。

Microcks 可以模拟消息生产者，按这些服务的 Async API 契约投递到 Kafka。`Store` 服务可以测试通过 Dapr Subscription 接收异步消息时的预期行为。

有了这套配置，团队得到一个完整可用的应用，其中 Dapr 容器表现得就像连接着真实端点。他们可以用契约优先的方式推进，由 Microcks 根据提供的契约给出所有模拟。这套配置**轻量**、**启动快**，并且**不需要了解**其他组件的技术。不过，所有这些接线工作都需要被收敛成标准做法。这正是平台工程师能帮上忙的地方。

## 这对平台工程师意味着什么？

如上一节所述，我们需要契约、sidecar、模拟服务器，以及一堆配置文件来把这些测试所需的组件连起来。为了搭出这个例子，我们聚焦两个关键点：

- 本地开发体验
- 依赖容器来构建可复现配置与场景的库，供开发团队测试自己的服务

我们希望确保开发者能在本地为开发目的运行应用、跑测试，而不必在 Kubernetes 里运行。为此我们用了 [Testcontainers](https://testcontainers.com/)，这个库让我们可以配置容器如何启动、如何连接起来，从而构造出前面描述的那些场景。

写这些场景很直接，因为两个项目（Dapr 和 Microcks）都集成了 [Testcontainers](https://testcontainers.com)（现属 Docker）。

有了这些配置，平台工程团队可以沉淀出库，让各团队直接使用，避免在每个服务里重复搭建。把所有这些组件与契约的初始接线工作对其他团队做好，开发者就能专注于写测试，而不是琢磨这些零件怎么拼在一起。

使用这些工具还让开发者能够在不起本地 Kubernetes 集群的情况下运行、调试和测试，进一步降低了开发者的认知负担。

> 如果你在想，这种用模拟的做法在 Kubernetes 上是不是也成立，比如用来降低搭建环境的成本——Microcks 已经准备好了！许多 Microcks 使用者也通过它符合 GitOps 的 [Operator](https://www.youtube.com/watch?v=D7Jsr7-R3p8)，在中心化环境里模拟 CRM 或支付服务商这类第三方依赖！

我们相信，这套把 Dapr 与 Microcks 组合起来的技术和思路可以被 CNCF 里的多个项目复用，因为这个例子展示了开发者如何继续使用自己熟悉的工具，而不是花时间去搞懂别的工具怎么用。

{{< figure src="/images/posts/cncf/1234-cloud-native-app-local-development-made-easy-with-microcks-and-dapr/02-compare.svg"
    caption="两种本地开发方式的分界：左边是「什么都跑真的」，右边是「只跑自己的一侧、其余用合同生成的模拟」。后者换来的不只是速度，还有「验证范围被契约明确界定」这件事。" >}}

## 收尾

把 [Dapr](https://dapr.io) 与 [Microcks](https://microcks.io) 结合起来，为简化云原生应用开发提供了有力的方案。借助 Dapr 的 sidecar 架构实现顺滑的服务同步与异步通信，借助 Microcks 做依赖 mock 与测试，开发者可以高效模拟复杂的分布式系统，而不必把每个服务都部署到 Kubernetes 集群。

这个思路简化了开发过程、加速了反馈闭环，并帮助尽早发现集成问题，显著提升生产力以及对应用可靠性的信心。无论你是在 mock API 还是在测试事件驱动的工作流，这个组合都提供了一个轻量、易搭且高效的开发环境，让团队能更多地专注于构建功能、更少地操心基础设施管理。

如果你想进一步了解 Dapr 或 Microcks，或者了解如何组合它们，可以看 [Dapr 官网](https://dapr.io) 和 [Microcks 官网](https://microcks.io)；或者加入它们活跃的社区：[Dapr Discord 服务器](http://bit.ly//dapr-discord) 和 [Microcks Discord 服务器](https://microcks.io/discord-invite/)！

> 💡 **译注**：这篇文章真正的方法论其实是「契约优先」而不是「用两个工具」。关键在于：用 OpenAPI / AsyncAPI 把服务接口写成机器可读的合同之后，「验证改动」这件事才有了明确边界——你验证的是自己有没有偏离合同，而不是「整条链路碰巧跑通」。这带来两个常被忽略的副作用：一是 mock 的保真度取决于合同质量，合同写得含糊，mock 就会在真实环境里撒善意的谎；二是当合同变更时，mock、测试、消费者三方必须同步，否则 mock 会变成「永远通过的假测试」。所以落地时通常要把合同纳入版本控制，并在 CI 里对合同变更做兼容性检查（向后不兼容的变更应当阻断合并），否则这套方案只是把环境搭建的成本挪到了维护 mock 的成本上。

---

## 总结

1. **痛点定位准确**：本地开发的成本不在写代码，而在「验证一次改动需要多少组件在场」。原文把这点拆成资源、知识门槛、集成风险、配置漂移四条，值得对照自己团队的情况逐条打勾。
2. **先有合同，才谈模拟**：OpenAPI 描述同步接口、AsyncAPI 描述消息契约。有了合同，mock 才有依据，测试才有判断标准；没有合同就直接 mock，等于把猜测固化下来。
3. **sidecar 是保真度的来源**：给 mock 也配 Dapr sidecar，是为了让重试、超时、mTLS、指标这些行为在本地与集群中一致。如果 mock 绕开 sidecar，本地跑通的路径在集群里可能完全不是同一回事。
4. **把接线交给平台团队**：Testcontainers 让「服务 + sidecar + mock + Kafka 模拟」的连线成为可复用代码，这是平台工程的典型产出——开发者拿到的不是一个文档，而是一个能直接 `new` 出来的环境。
5. **适用范围要想清楚**：这套方案最适合「服务间以合同交互、依赖可被模拟」的场景；对强依赖真实数据一致性、真实第三方行为的验证（比如支付对账、跨库事务），模拟会掩盖问题，仍需在集成环境里补一轮。
6. 一句话概括：把依赖换成合同驱动的模拟，不是降低验证标准，而是把「集成是否正确」这个问题提前到写代码的时候回答。
