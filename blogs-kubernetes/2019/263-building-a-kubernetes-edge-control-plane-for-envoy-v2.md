# 为 Envoy v2 构建 Kubernetes 边缘（Ingress）控制平面

> 原文标题：Building a Kubernetes Edge (Ingress) Control Plane for Envoy v2
> 原文链接：https://kubernetes.io/blog/2019/02/12/building-a-kubernetes-edge-control-plane-for-envoy-v2/
> 发布日期：2019-02-12

---

## 核心要点

- Ambassador **0.50** 把控制平面从「生成 Envoy v1 配置文件 + 热重启进程」换成「Envoy v2 API + ADS 增量下发」，配置变更不再重启 Envoy。
- 迁移的直接动因是热重启：它虽然可靠，但慢，而且在高负载或 WebSocket、gRPC 长连接下会丢连接。
- 内部结构改成类似**多趟编译器（multipass compiler）**的形态，把 Ambassador 配置、IR、Envoy 配置三层的职责拆开，才做得了语义校验。
- 测试框架 **KAT（Kubernetes Acceptance Test）** 把「人手为每个特性组合写一个测试」换成「批量起环境 + 异步并发查询 + 断言」，用工程投入换覆盖率。
- ADS 的更新存在显式顺序依赖，而 Envoy 只提供 Go / Java 的参考实现，于是 Ambassador 在三处切到 Go：ADS 实现、KAT 的查询与后端服务、AKS 上的 API server 连接。
- 团队没有把项目整体重写成 Go：Ambassador 与 Envoy 不在同一概念层次，桥接逻辑的正确性只能靠测试覆盖来保证。

## 导读

这篇文章回答的是：把 Envoy 部署成 Kubernetes 集群的入口代理时，控制平面该怎么造，以及为什么 Ambassador 为了这件事换了语言、重写了内部结构。作者复盘了两个迭代——第一代 watch Service 注解、生成配置文件、热重启；第二代改走 Envoy v2 的 ADS，用 IR 做语义校验，用 KAT 做特性组合测试。读完之后你能判断「配置文件 + 热重启」这条路的天花板在哪、ADS 为什么会把 Go 拖进来，以及为什么他们没有干脆整个重写。

---

Kubernetes 已经成为基于容器的微服务应用事实上的运行时，但这个编排框架本身并不提供运行分布式系统所需的全部基础设施。微服务通常通过 HTTP、gRPC、WebSockets 这类七层协议通信，因此能够在七层上做路由决策、改写协议元数据、进行观测，就变得至关重要。然而传统的负载均衡器和边缘代理主要面向 L3/4 流量。这正是 [Envoy Proxy](https://www.envoyproxy.io/) 的用武之地。

Envoy proxy 由 Lyft 工程团队从零设计成[通用数据平面](https://blog.envoyproxy.io/the-universal-data-plane-api-d15cec7a)，面向今天这个分布式、以 L7 为中心的世界：广泛支持 L7 协议、提供实时管理配置的 API、一等公民级别的可观测性，并在很小的内存占用下保持高性能。但 Envoy 庞大的特性集合和灵活的用法也让它的配置变得非常复杂——看一眼它丰富却冗长的[控制平面](https://blog.envoyproxy.io/service-mesh-data-plane-vs-control-plane-2774e720f7fc)语法就很清楚。

在开源 [Ambassador API Gateway](https://www.getambassador.io) 中，我们想解决这样一个挑战：新建一个控制平面，专注「把 Envoy 作为 Kubernetes 集群内朝外的边缘代理来部署」这个用例，并且对 Kubernetes operator 来说足够地道。本文会走过 Ambassador 设计的两个主要迭代，以及我们如何把 Ambassador 与 Kubernetes 集成。

{{< figure src="/images/posts/kubernetes/263-building-a-kubernetes-edge-control-plane-for-envoy-v2/01-iterations.svg"
    caption="两代控制平面的差别不在配置语法，而在下发通道：前者写文件后重启进程，后者通过 ADS 把 xDS 按序推给运行中的 Envoy。" >}}

## Ambassador pre-2019：Envoy v1 API、Jinja 模板文件与热重启

Ambassador 自身以 Kubernetes Service 的形式跑在容器里，并把加在 Kubernetes Service 上的 annotation 当作[核心配置模型](https://www.getambassador.io/reference/configuration)。这种做法[让应用开发者可以把路由](https://www.getambassador.io/concepts/developers)作为 Kubernetes service 定义的一部分来管理。我们明确选择这条路，是因为当前 [Ingress API spec](/docs/concepts/services-networking/ingress/) 存在[局限](https://blog.getambassador.io/kubernetes-ingress-nodeport-load-balancers-and-ingress-controllers-6e29f1c44f2d)，而且我们喜欢「扩展 Kubernetes service」这种简单性，而不是再引入一种自定义资源类型。一个 Ambassador annotation 的例子如下：

```yaml
kind: Service
apiVersion: v1
metadata:
  name: my-service
  annotations:
    getambassador.io/config: |
      ---
        apiVersion: ambassador/v0
        kind:  Mapping
        name:  my_service_mapping
        prefix: /my-service/
        service: my-service
spec:
  selector:
    app: MyApp
  ports:
  - protocol: TCP
    port: 80
    targetPort: 9376
```

把这样一个简单的 Ambassador annotation 配置翻译成合法的 [Envoy v1](https://www.envoyproxy.io/docs/envoy/v1.6.0/configuration/overview/v1_overview) 配置并不是件小事。按设计，Ambassador 的配置并不建立在与 Envoy 配置相同的概念模型上——我们有意要聚合、简化操作与配置。所以在两套概念之间做转换，需要 Ambassador 内部相当多的逻辑。

在 Ambassador 的第一个迭代里，我们写了一个基于 Python 的服务，watch Kubernetes API 中 Service 对象的变化。一旦检测到新增或更新的 Ambassador annotation，就把它们从 Ambassador 语法翻译成一种中间表示（IR），IR 承载了我们的核心配置模型与概念。接着 Ambassador 把这份 IR 翻译成一份具体的 Envoy 配置，保存成文件放到运行 Ambassador k8s Service 的 pod 里。随后 Ambassador「热重启」pod 内的 Envoy 进程，触发新配置加载。

> 💡 **译注**：IR（中间表示）在这里不是学术意义上的编译中间代码，而是一道**解耦闸门**。Ambassador 的配置面向开发者（一个 `Mapping` 就够了），Envoy 的配置面向数据平面（listener、filter chain、cluster、route 各成体系），两者不是一一对应关系。有了 IR，语义校验可以发生在「进 Envoy 之前」，也可以在不改动对用户暴露的配置语法的前提下替换下发方式——0.50 换掉 Envoy 版本时，改的正是 IR 之后那一段。

这个初始实现有很多好处。涉及的机制本质上很简单，Ambassador 配置到 Envoy 配置的转换可靠，基于文件的热重启与 Envoy 的集成也值得信赖。

但这个版本的 Ambassador 也有明显的挑战。首先，热重启虽然对大多数客户的用例有效，但并不快，一些客户（尤其是应用部署规模很大的）发现它限制了自己改配置的频率。热重启还可能丢连接，尤其是 WebSocket 或 gRPC stream 这类长连接。

更关键的是，IR 的第一个实现虽然支持快速原型，但过于原始，以至于做实质性的改动非常困难。这个问题从一开始就存在，而在 Envoy 转向 [Envoy v2 API](https://www.envoyproxy.io/docs/envoy/latest/configuration/overview/v2_overview) 之后成了关键问题。很清楚 v2 API 会给 Ambassador 带来很多好处——正如 Matt Klein 在博文[《The universal data plane API》](https://blog.envoyproxy.io/the-universal-data-plane-api-d15cec7a)里所说——包括能用上新特性、以及解决上面提到的丢连接问题，但同时也很清楚，现有的 IR 实现无法完成这次跃迁。

## Ambassador >= v0.50：Envoy v2 API（ADS）、用 KAT 测试，以及 Golang

在与 [Ambassador 社区](http://d6e.co/slack)沟通之后，[Datawire](https://www.datawire.io) 团队在 2018 年对 Ambassador 的内部做了一次重新设计。这由两个关键目标驱动。第一，我们要接入 Envoy 的 v2 配置格式，从而支持 [SNI](https://www.getambassador.io/user-guide/sni/)、[限流](https://www.getambassador.io/user-guide/rate-limiting)和 [gRPC 认证 API](https://www.getambassador.io/user-guide/auth-tutorial)这类特性。第二，鉴于 Envoy 配置越来越复杂（尤其是在大规模应用部署下），我们希望对它做比原来强得多的语义校验。

### 起步阶段

我们从把 Ambassador 内部改造成更接近多趟编译器（multipass compiler）的结构开始。类层次被调整为更贴近「Ambassador 配置资源 / IR / Envoy 配置资源」之间的关注点分离。Ambassador 的核心部分也被重新设计，以便 Datawire 之外的社区成员贡献代码。我们选择这种做法有几个原因。第一，Envoy Proxy 是一个迭代非常快的项目，我们意识到需要一种方式，让看似微小的 Envoy 配置变更不会在 Ambassador 内部引发数天的返工。此外，我们希望能对配置做语义校验。

随着我们越来越多地和 Envoy v2 打交道，测试上的挑战很快暴露出来。Ambassador 支持的特性越多，它在处理那些不常见但完全合法的特性组合时冒出的 bug 就越多。这催生了一条新的测试要求：Ambassador 的测试套件必须重做，让它自动管理大量特性组合，而不是靠人一个一个写测试。而且我们希望测试套件跑得快，才能把工程效率最大化。

于是，作为 Ambassador 架构改造的一部分，我们引入了 [Kubernetes Acceptance Test（KAT）](https://github.com/datawire/ambassador/tree/master/python/kat)框架。KAT 是一个可扩展的测试框架，它会：

1. 把一批 service（连同 Ambassador）部署到 Kubernetes 集群
2. 对起好的 API 跑一系列验证查询
3. 对这些查询结果做一批断言

KAT 是为性能而设计的——它先把测试环境批量准备好，然后用一个高性能客户端把第 3 步的查询全部异步跑完。KAT 里的流量驱动在本地通过 [Telepresence](https://www.telepresence.io) 运行，调试问题更方便。

### 把 Golang 引入 Ambassador 技术栈

KAT 到位之后，我们很快在 Envoy v2 配置和热重启上撞到一些问题，这正好给了我们改用 Envoy 的 Aggregated Discovery Service（ADS）API 而不是热重启的机会。这彻底消除了「配置变更必须重启」的要求——我们发现正是重启会在高负载或长连接下丢连接。

> 💡 **译注**：ADS（Aggregated Discovery Service）解决的不是「怎么发配置」，而是「按什么顺序发」。Envoy 的 xDS 拆成 CDS、EDS、LDS、RDS 等多路 API，彼此有依赖：route 引用的 cluster 必须先存在，cluster 引用的 endpoint 必须已经就绪，否则 Envoy 会进入 warming 状态、配置版本互相打架。ADS 把这些资源塞进**同一条 gRPC 流**，用「一个响应里带全部变更」的方式给出一致的快照。这也解释了后文的连锁反应：顺序逻辑一旦写错，症状不是报错，而是流量短暂走错——所以 Envoy 才只敢提供 Go / Java 的参考实现。

然而在考虑转向 ADS 时，我们遇到了一个有意思的问题。ADS 并不像想象中那么简单：向 Envoy 发送更新时存在显式的顺序依赖。Envoy 项目有这套排序逻辑的参考实现，但只有 Go 和 Java 版本，而 Ambassador 主要用 Python。我们纠结了一阵，最后认为最简单的路是接受这个多语言的世界，用 Go 来实现我们的 ADS。

我们还发现，有了 KAT 之后，测试已经走到了 Python 在多网络连接下性能成为瓶颈的地步，于是同样在这里利用了 Go，把 KAT 的查询与后端服务主要用 Go 写。毕竟，既然都已经下水了，再多个 Golang 依赖又算什么呢？

有了新的测试框架、能生成合法 Envoy v2 配置的新 IR 和 ADS，我们以为 Ambassador 0.50 的重大架构改动到此结束。可惜又撞上一个问题：在 Azure Kubernetes Service 上，Ambassador annotation 的变更不再被检测到。

与响应非常及时的 AKS 工程团队合作后，我们定位到了问题——AKS 的 Kubernetes API server 暴露在一串代理之后，要求客户端更新到能理解如何用 API server 的 FQDN 去连接，而这个 FQDN 是通过 AKS 里的 mutating webhook 提供的。不幸的是，官方 Kubernetes Python 客户端并不支持这个特性，于是这是我们选择用 Go 替代 Python 的第三处。

这引出一个有意思的问题：「为什么不干脆扔掉所有 Python 代码，把 Ambassador 整个用 Go 重写？」这是个合理的问题。重写的主要顾虑在于：Ambassador 与 Envoy 运行在不同的概念层次上，而不是用不同语法表达同一组概念。要确信我们已经用新语言表达好了这些概念桥梁，并不是一件轻松的事，在没有已经就位的、非常出色的测试覆盖之前，不该动这个念头。

此时此刻，我们用 Go 覆盖那些非常具体、边界清晰的函数，验证它们的正确性比验证一次完整的 Golang 重写要容易得多。未来会怎样，谁知道呢？但对 0.50.0 来说，这种功能上的切分让我们既能利用 Golang 的优势，又能对 0.50 里的所有改动保持更多信心。

## 经验教训

在构建 [Ambassador 0.50](https://blog.getambassador.io/ambassador-0-50-ga-release-notes-sni-new-authservice-and-envoy-v2-support-3b30a4d04c81)的过程中我们学到很多。几条关键收获：

- Kubernetes 和 Envoy 都是非常强大的框架，但它们也是移动极快的靶子——有时候读源码、找 maintainer 聊（幸运的是他们都很容易联系上）是无可替代的。
- Kubernetes / Envoy 生态里支持最好的库都是 Go 写的。我们喜欢 Python，但不得不采纳 Go，才不至于被迫自己维护太多组件。
- 有时候必须重新设计测试脚手架，软件才能往前走。
- 重新设计测试脚手架的真实成本，往往在于把旧测试移植到新实现上。
- 为边缘代理用例设计和实现一个有效的控制平面很有挑战，来自 Kubernetes、Envoy 和 Ambassador 开源社区的反馈极其有用。

把 Ambassador 迁移到 Envoy v2 配置和 ADS API 是一段漫长而艰难的旅程，需要大量架构与设计讨论，也需要大量编码，但早期结果的反馈是正面的。[Ambassador 0.50 现已可用](https://blog.getambassador.io/announcing-ambassador-0-50-8dffab5b05e0)，你可以试跑一下，并把反馈分享到我们的 [Slack channel](http://d6e.co/slack) 或 [Twitter](https://www.twitter.com/getambassadorio)。

---

## 总结

- **换的是下发通道，不是配置语法。** Ambassador 对用户暴露的仍是 Service annotation，改动集中在 IR 之后：从「写文件 + 热重启」变成「ADS 增量推送」，这才是 0.50 的实质。
- **热重启的代价是连接。** 它可靠但慢，且在高负载、长连接（WebSocket / gRPC stream）下会断流；如果你的控制平面也在写入文件后重启代理，早晚会撞上同一个问题。
- **语义校验必须前移到 IR。** Envoy 配置的组合爆炸靠人工 review 拦不住，先有可校验的中间表示，才谈得上自动化测试。
- **ADS 的门槛是顺序，不是协议。** 引入 ADS 等于接手 CDS/EDS/LDS/RDS 的依赖排序；参考实现只存在于 Go / Java，这是 Ambassador 引入 Go 的真实原因，而非「Go 更流行」。
- **适用边界：** 这套设计针对「Envoy 作为集群入口代理」的单一用例，并非通用 service mesh 控制平面；文中的 in-tree 方式与 v0.50 的 API 细节都属于 2019 年的状态，Envoy 之后已转向统一的 xDS v3。
- **容易踩的坑：** 以为「不重启就没有中断」——ADS 下推错顺序照样会让流量走错；也容易低估把旧测试移植到新框架的成本，那往往才是重新设计测试脚手架的真实账单。
