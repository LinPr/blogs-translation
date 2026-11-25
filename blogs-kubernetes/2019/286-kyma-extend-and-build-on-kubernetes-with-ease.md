# Kyma —— 在 Kubernetes 上轻松扩展与构建

> 原文标题：Kyma - extend and build on Kubernetes with ease
> 原文链接：https://kubernetes.io/blog/2019/05/23/kyma-extend-and-build-on-kubernetes-with-ease/
> 发布日期：2019-05-23
> 原文作者：Lukasz Gornicki (SAP)

---

## 核心要点

- Kyma 1.0 是 SAP 捐给开源社区的 Kubernetes 扩展框架，定位是「不重写单体，只把它接入事件驱动架构」，首个大版本于 2019 年发布。
- 它把 CNCF 生态里现成的项目拼起来而不自造：Prometheus + Grafana 做监控告警、Loki 做日志、Knative + NATS 做事件、Minio 做对象存储、Istio 做服务网格、Jaeger 做链路追踪、dex 做认证，Kyma 1.0 时已在用 Istio 1.1。
- 三个核心组件分工明确：Application Connector 负责把任意应用接入集群并暴露其 API 与 Event，Serverless 让开发者写函数扩展，Service Catalog 把集成系统以服务形式暴露给业务方使用。
- 接入单体支持三类契约：REST（OpenAPI）与 OData（Entity Data Model）用于同步通信，AsyncAPI 定义的 event catalog 用于异步通信，内部经 NATS Streaming 通道配合 Knative eventing 投递。
- 函数所需的外部系统地址与凭据由 Service Catalog 集成和 Service Binding Usage controller 自动注入环境变量，开发者不必去云厂商控制台取 key。
- 迁移单体的三个真实目标是可伸缩性、更快的特性交付、更灵活的扩展方式——而这三者都不要求重写。

## 导读

这篇文章回答的是「云原生落地到第二个阶段时，真正的难点在哪，Kyma 想怎么解决」。作者先承认选型难（CNCF landscape 太大）和单体迁移路径难（要么重写要么搁置），然后给出 Kyma 的答案：不重写单体，用 Application Connector 把它的 API 和事件接进集群，用 Knative + NATS 做事件总线，用 Serverless 函数承载新增逻辑。读完之后你能看清 Kyma 的组件分工、一条从单体事件到函数的完整链路，以及它「用现成项目拼装」这一设计取舍的代价。

---

根据这份[刚完成的 CNCF 调查](https://www.cncf.io/blog/2018/08/29/cncf-survey-use-of-cloud-native-technologies-in-production-has-grown-over-200-percent/)，云原生技术在生产环境中的采用率正在快速增长。Kubernetes 处于这场技术革命的中心。自然地，云原生技术的增长也伴随着其周边生态的增长。当然，云原生技术的复杂性也随之上升。只要在 Google 里搜一句「Kubernetes is hard」，你会得到大量解释这个复杂性问题的文章。CNCF 社区最好的地方在于，这类问题可以由聪明人构建新工具来解决，让 Kubernetes 用户受益：比如 Knative 及其 [Build resource](https://github.com/knative/build) 扩展这样的项目，就是为了在多种场景下降低复杂度。尽管不断上升的复杂度看起来是最重要的问题，但它并不是你转向云原生时面临的唯一挑战。

## 需要解决的问题

### 选对技术很难

现在你已经搞懂了 Kubernetes，团队受过训练，你已经开始在上面构建应用，是时候面对新一层的挑战了。云原生并不只是意味着为开发者部署一个可供其上构建的平台。开发者还需要存储、备份、监控、日志，以及一个服务网格来对传输中的数据施加策略。这些系统每一个都必须被正确配置和部署，而且还要各自被记录日志、监控和备份。CNCF 在这里提供帮助。我们提供了一份覆盖所有云原生技术的 [landscape](https://landscape.cncf.io/) 概览，但这份清单极其庞大，可能让人不知所措。

这正是 [Kyma](http://kyma-project.io) 让你日子好过一点的地方。它的使命是提供一种灵活、简单的方式来扩展应用。

这个项目的设计目标是给你所需的工具，让你能写出端到端、生产级的云原生应用。[Kyma](https://github.com/kyma-project/kyma/) 是由 [SAP](https://www.sap.com) 捐赠给开源社区的；SAP 在编写生产级云原生应用方面有丰富经验。这就是为什么我们如此兴奋地[宣布](https://twitter.com/kymaproject/status/1121426458243678209) [Kyma 1.0](https://github.com/kyma-project/kyma/releases/tag/1.0.0) 的首个重要版本！

### 从单体走向云原生的路径很难定

试着在 Google 里搜 `monolith to cloud native` 或 `monolith to microservices`，你会得到一长串讨论这个挑战的演讲和论文。把单体迁移到云上有很多不同路径，而我们的经验让我们在这个领域相当有主见。首先，让我们回答一个问题：你为什么想从单体走向云原生？驱动这次迁移的目标通常是：

- 提升可伸缩性。
- 更快地实现新特性。
- 更灵活的扩展方式。

你不必重写单体就能达成这些目标。为什么要花那么多时间去重写你已经有的功能？只需专注于让你的单体能够支持[事件驱动架构](https://en.wikipedia.org/wiki/Event-driven_architecture)就够了。

## Kyma 如何解决你的挑战？

### Kyma 是什么？

[Kyma](https://kyma-project.io/docs/root/kyma/#overview-overview) 运行在 Kubernetes 上，由若干不同组件构成，其中三个是：

- [Application connector](https://kyma-project.io/docs/components/application-connector/)：用它可以把任意应用与 Kubernetes 集群连接起来，并通过 [Kubernetes Service Catalog](https://github.com/kubernetes-incubator/service-catalog) 暴露其 API 与 Event。
- [Serverless](https://kyma-project.io/docs/components/serverless/)：让你能轻松为应用编写扩展。你的函数代码可以由 API 调用触发，也可以由来自外部系统的事件触发。你还能在函数中安全地回调被集成的系统。
- [Service Catalog](https://kyma-project.io/docs/components/service-catalog/)：负责把被集成的系统暴露出来。这种集成也让你能使用 Azure、AWS 或 Google Cloud 这类超大规模云厂商的服务。[Kyma](https://kyma-project.io/docs/components/service-catalog/#service-brokers-service-brokers) 支持轻松集成 Microsoft 和 Google 维护的官方 service broker。

你可以看[这段视频](https://www.youtube.com/watch?v=wJzVWFGkiKk)，它基于一个真实演示场景，简要介绍了 Kyma 的关键特性。

### 我们替你选好了技术

只有在被恰当监控和配置的前提下，像 Kyma 这样的项目才能提供可靠的扩展能力。我们决定不重复造轮子。CNCF landscape 里有很多优秀的项目，大多数背后都有庞大的社区。我们决定挑出最好的那些，在 Kyma 里把它们粘合起来。你可以看到与上面相同的那张架构图，不过这次聚焦于我们拼装成 Kyma 的那些项目：

- 监控与告警基于 [Prometheus](https://prometheus.io/) 和 [Grafana](https://grafana.com/)
- 日志基于 [Loki](https://grafana.com/loki)
- 事件使用 [Knative](https://github.com/knative/eventing/) 和 [NATS](https://nats.io/)
- 资产管理使用 [Minio](https://min.io/) 作为存储
- 服务网格基于 [Istio](https://istio.io/)
- 链路追踪用 [Jaeger](https://www.jaegertracing.io/)
- 认证由 [dex](https://github.com/dexidp/dex) 支持

你不必自己去集成这些工具：我们确保它们能良好协同工作，并且始终是最新的（Kyma 已经在使用 Istio 1.1）。借助我们定制的 [Installer](https://github.com/kyma-project/kyma/blob/master/docs/kyma/04-02-local-installation.md) 和 [Helm](https://helm.sh/) chart，我们实现了便捷的安装与便捷的升级到新版 Kyma。

### 不要重写你的单体

重写很难、很贵，而且大多数情况下没有必要。归根到底，你需要的是能更快地编写新特性并把它们投入生产。你可以用 [Application Connector](https://kyma-project.io/docs/components/application-connector) 把你的单体连接到 Kyma 来做到这一点。简而言之，这个组件确保：

- 你可以安全地回调已注册的单体，不必自己处理授权，因为 Application Connector 会处理它。
- 从单体发出的事件会安全地抵达 Kyma Event Bus。

目前，你的单体可以消费三种不同类型的服务：用于同步通信的 REST（配套 [OpenAPI](https://www.openapis.org/) 规范）和 OData（配套 Entity Data Model 规范），以及用于异步通信的、基于 [AsyncAPI](https://www.asyncapi.com/) 规范注册的事件目录。你的事件随后在内部通过 [NATS Streaming](https://nats.io/) 通道配合 [Knative eventing](https://github.com/knative/eventing/) 投递。

一旦单体的服务被连接起来，你就可以借助前面提到的 [Service Catalog](https://kyma-project.io/docs/components/service-catalog/) 集成，把它们在选定的 Namespace 中 provision 出来。作为开发者，你可以打开 catalog，看到所有你能消费的服务列表。既有来自你单体的服务，也有通过已注册的 Service Broker 带来的第三方提供方服务，比如 [Azure 的 OSBA](https://github.com/Azure/open-service-broker-azure)。这是唯一一个集中了所有你需要的东西的地方。如果你想立起一个新应用，你需要的一切都已经在 Kyma 里可用。

下图示意从单体事件到函数执行这条链路：

{{< figure src="/images/posts/kubernetes/286-kyma-extend-and-build-on-kubernetes-with-ease/01-event-path.svg" caption="Kyma 的事件路径：单体通过 Application Connector 注册 API 与事件，事件经 Knative Eventing + NATS 投递后触发 Serverless 函数，鉴权与安全通道由 Connector 承担。" >}}

### 终于来点代码

看看我为了把一个单体与 Azure 服务集成而不得不写的一些代码。我想了解客户在产品评论区里表达的情绪。对于每一条带评论的事件，我都想用机器学习调用一个情感分析服务，而在评论为负面时，我想把它存进数据库以便后续查看。这是借助我们的 [Serverless](https://kyma-project.io/docs/components/serverless) 组件创建的一个函数代码。注意我的代码注释：

> 你可以看[这段](https://www.youtube.com/watch?v=wJzVWFGkiKk)短视频，里面有情感分析函数的完整演示。

```
/* It is a function powered by NodeJS runtime so I have to import some necessary dependencies. I choosed Azure's CosmoDB that is a Mongo-like database, so I could use a MongoClient */
const axios = require("axios");
const MongoClient = require('mongodb').MongoClient;

module.exports = { main: async function (event, context) {
    /* My function was triggered because it was subscribed to customer review event. I have access to the payload of the event. */
    let negative = await isNegative(event.data.comment)
    
    if (negative) {
      console.log("Customer sentiment is negative:", event.data)
      await mongoInsert(event.data)
    } else {
      console.log("This positive comment was not saved:", event.data) 
    }
}}

/* Like in case of isNegative function, I focus of usage of the MongoClient API. The necessary information about the database location and an authorization needed to call it is injected into my function and I just need to pick a proper environment variable. */
async function mongoInsert(data) {

    try {
          client = await MongoClient.connect(process.env.connectionString, { useNewUrlParser: true });
          db = client.db('mycommerce');
          const collection = db.collection('comments');
          return await collection.insertOne(data);
    } finally {
      client.close();
    }
}
/* This function calls Azure's Text Analytics service to get information about the sentiment. Notice process.env.textAnalyticsEndpoint and process.env.textAnalyticsKey part. When I wrote this function I didn't have to go to Azure's console to get these details. I had these variables automatically injected into my function thanks to our integration with Service Catalog and our Service Binding Usage controller that pairs the binding with a function. */
async function isNegative(comment) {
    let response = await axios.post(`${process.env.textAnalyticsEndpoint}/sentiment`,
      { documents: [{ id: '1', text: comment }] }, {headers:{ 'Ocp-Apim-Subscription-Key': process.env.textAnalyticsKey }})
    return response.data.documents[0].score < 0.5
}
```

多亏了 Kyma，我不必操心函数周围的基础设施。如前所述，我在 Kyma 里有所有需要的工具，而且它们已经集成在一起。我可以通过 [Loki](https://grafana.com/loki) 快速访问日志，也可以快速打开一个预配置好的 Grafana 面板，查看由 [Prometheus](https://prometheus.io/) 和 [Istio](https://istio.io/) 提供的、我那个 Lambda 的指标。

这种做法在添加新功能时给了你很大的灵活性。它也给了你时间去重新思考是否真的需要重写旧功能。

> 💡 **译注**：`process.env.textAnalyticsEndpoint` 这类写法能成立，靠的是 Service Catalog 的 **ServiceBinding** 机制：绑定被创建后，控制器把服务实例的连接信息写进 Secret，再注入函数的运行环境。它的价值不在于省了几行配置，而在于**凭据不再经过开发者手里的代码和仓库**——轮转和吊销在集群侧完成，函数代码不需要改。这也是「不重写单体」能真正落地的前提：新写的扩展不需要重新实现一套配置与密钥管理。

## 参与贡献与反馈

Kyma 是一个开源项目，我们希望帮助它成长。而它成长的方式就是你的帮助。读完这篇文章，你已经知道我们不想重复造轮子。在我们的工作模式里我们坚持这一做法，而这种模式赋能社区贡献者。我们在 [Special Interest Groups](https://github.com/kyma-project/community/tree/master/contributing) 里工作，并且有公开录制的会议，你随时可以参加，所以我们的组织方式和你从 Kubernetes 本身所熟悉的那套很相似。

也欢迎你通过 [Twitter](https://twitter.com/kymaproject) 或 [Slack](http://slack.kyma-project.io) 与我们分享反馈。

## 总结

- **Kyma 的核心主张是「扩展而非重写」。** 它把单体当成一个已存在的服务提供方，通过 Application Connector 注册其 API 与事件，新增逻辑用 Serverless 函数承载，从而绕开重写成本。
- **它是集成工程，不是自研基础设施。** 监控、日志、事件、存储、网格、追踪、认证全部选用现成项目并保证版本同步（1.0 时已跟进到 Istio 1.1），代价是整条技术栈的升级节奏受上游约束。
- **事件契约有三类入口：** 同步用 REST/OpenAPI 与 OData/EDM，异步用 AsyncAPI 定义的 event catalog；内部投递由 NATS Streaming + Knative eventing 完成。
- **适用边界：** 这套方案适合「单体还要长期存在、但需要快速加特性」的组织；如果单体本身即将被替换，或者团队没有 Kubernetes 运维能力，引入 Kyma 只是在原有复杂度上再加一层。
- **容易踩的坑：** 把 Serverless 函数当成微服务的替代品——文中函数是无状态的事件处理器，一旦需要事务、长连接或复杂状态，还是得回到服务层；另外 Service Catalog 在后续 Kubernetes 版本中已被移除，照着本文搭建前务必确认你所用版本的对应关系。
