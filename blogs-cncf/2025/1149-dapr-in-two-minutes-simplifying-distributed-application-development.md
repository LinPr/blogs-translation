# 两分钟读懂 Dapr：简化分布式应用开发

> 原文标题：Dapr in Two Minutes: Simplifying Distributed Application Development
> 原文链接：https://www.cncf.io/blog/2025/03/11/dapr-in-two-minutes-simplifying-distributed-application-development/
> 发布日期：2025-03-11
> 原文作者：Whitney Lee

---

## 核心要点

- Dapr（**D**istributed **Ap**plication **R**untime）的核心是把服务调用、状态管理、密钥管理等分布式能力封装成一组「building block」API，开发者调用 API 而不接触具体中间件。
- 状态存储的实际选型（PostgreSQL、DynamoDB、Redis 等）由平台团队决定，之后更换后端时应用代码零改动——这是 Dapr 最主要的解耦价值。
- 实现方式是 sidecar 架构：能力以独立进程随应用部署，应用代码里不含任何基础设施相关依赖。
- sidecar 带来三个直接收益：集成简单、应用逻辑与实现逻辑分离、sidecar 随应用一起自动扩缩。
- 除 SDK 之外，也可以直接用 HTTP 或 gRPC 调用这些 API；SDK 覆盖 Go、Java、JavaScript、.NET、PHP、Python 六种语言。

## 导读

这是一篇两分钟的入门短文，作者把它定位成「读完就能理解 Dapr 是什么、为什么这样设计」。文章从最常见的需求——存个状态——切入，说明开发者只需调 State Management API，而后端的 PostgreSQL、DynamoDB、Redis 由平台团队挑，之后要换也不影响应用代码。接着解释这套 API 为什么用 sidecar 而不是库的形式交付，并给出 sidecar 的三个收益。最后点明 SDK 与 HTTP/gRPC 两条接入路径和六种受支持语言。文章末尾是作者在 KubeCon + CloudNativeCon Europe 的演讲与注册推广，属于原文的会议宣传内容。

---

Dapr（**D**istributed **Ap**plication **R**untime）把构建分布式应用的痛苦拿掉了：它向开发者提供一组简单的「building block」API，用来应对与复杂基础设施对接的种种挑战。开发者可以用这些 API 与其他系统或组件交互，例如服务间调用、状态管理和密钥管理。他们还能借此为应用接入可观测性——所有这些都不必陷入实现细节。

举个例子，假设某个开发者需要存状态。他只需调用 Dapr 的「State Management」building block API，就这样，完事。状态被存下来了，他可以继续干别的。而与此同时，在幕后，平台团队挑选实际的状态存储技术——PostgreSQL、DynamoDB、Redis，什么都行。然后 BAM！平台团队可以在不给开发者增加细节负担的前提下落地最佳实践。如果平台团队之后想换掉后端呢？没关系——开发者的代码保持不变。

而这只是一个 API。Dapr 有一大堆这样的 building block——[在这里查看全部](https://docs.dapr.io/concepts/overview/#microservice-building-blocks-for-cloud-and-edge)。

它是怎么做到的？Dapr 通过 sidecar 架构暴露它的 building block API。这样一来，应用代码就不需要包含任何与具体基础设施相关的依赖。这带来三个好处：第一，sidecar 让把 Dapr 集成进应用变得容易；第二，sidecar 把应用逻辑与实现逻辑隔离开；最后，sidecar 会随你的应用一起自动扩缩。

下图示意这套布局：

{{< figure src="/images/posts/cncf/1149-dapr-in-two-minutes-simplifying-distributed-application-development/01-sidecar-blocks.svg"
    caption="Dapr 的 sidecar 布局：业务容器只调用本地 sidecar 暴露的 building block API，真正的中间件选型与连接细节留在 sidecar 与平台配置里。" >}}

锦上添花的是，Dapr 还提供了 SDK，让集成更简单；但你也可以直接通过 HTTP 或 gRPC 调用它的 API。受支持的语言包括 Go、Java、JavaScript、.NET、PHP 和 Python。

> 💡 **译注**：sidecar 这种「能力进程化」的交付方式，关键收益不是省了几行依赖，而是把「能力升级」和「应用发布」解耦了。平台团队升级 sidecar 镜像就能改掉重试策略、换上新的 mTLS 证书、调整限流阈值，应用团队不需要重新构建、不需要改代码、也不需要重新走一遍发布评审。代价是每个 Pod 多一个容器，以及一次 localhost 网络跳转——这也是为什么 Dapr 强调 sidecar 的启动与资源开销要足够低。

如果你有问题，别问我！我只是花了一些时间把文档啃明白了。我建议你去看看 [Dapr 官网](https://dapr.io/)，或者到 Discord 上向 [Dapr 社区](http://bit.ly/dapr-discord)提问。

### 喜欢这篇文章吗？

Whitney 将在 4 月 1–4 日于伦敦举办的 [KubeCon + CloudNativeCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上演讲！欢迎参加她的互动演讲 [Choose Your Own Adventure: The Dignified Pursuit of a Developer Platform](https://sched.co/1txFt)，或者看看她在 [Platform Engineering Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/platform-engineering-day/) 上参与的[趣味圆桌讨论](https://sched.co/1u5m3)。♫

[立即注册！](https://bit.ly/41rO7JB)

## 总结

- **Dapr 卖的是接口而不是中间件**：building block API 把「我要存状态」与「状态存在哪」拆成两件事，前者归开发者，后者归平台团队。
- **替换后端不改代码**是这套抽象最实际的收益：从 Redis 换到 PostgreSQL，改的是 Dapr component 的配置，不是业务仓库。
- **sidecar 而非 SDK 库**的选择，让语言无关成为可能——HTTP/gRPC 是唯一真实接口，六种语言的 SDK 只是便利封装。
- **边界**：这篇是入门介绍，没有涉及 sidecar 的资源开销、多副本下的状态一致性、以及运维 sidecar 本身的成本；真要上生产，这些才是决策点。
- **与相邻概念的区别**：Dapr 不是服务网格。服务网格管的是流量（mTLS、路由、遥测），Dapr 管的是应用与基础设施之间的能力接口，两者可以并存。
