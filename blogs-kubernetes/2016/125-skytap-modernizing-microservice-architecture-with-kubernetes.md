# 用 Kubernetes 现代化 Skytap Cloud 的微服务架构

> 原文标题：Modernizing the Skytap Cloud Micro-Service Architecture with Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/11/skytap-modernizing-microservice-architecture-with-kubernetes/
> 发布日期：2016-11-07
> 原文作者：Shawn Falkner-Horine（Skytap）、Joe Burchett（Skytap）

---

## 核心要点

- Skytap 放弃「宠物式」VM 模板，转向容器打包，核心动因是可复用的运行时环境与更细的资源控制，而不是为了追新技术。
- 选型上评估了 Docker Swarm、Mesosphere 与 Kubernetes：Mesosphere 的「分布式操作系统」模型与其保留离散 VM 管理的需求冲突，Swarm 当时尚不成熟，最终选 Kubernetes。
- 集成问题被拆成四类：服务控制与部署、服务间通信、基础设施集成、工程支持与教育。
- 服务间通信优先走既有消息队列而非 TCP 服务发现，既避免重写负载均衡，也让切换容器化的过程对其他服务完全透明。
- 对外流量沿用 F5 负载均衡器：F5 把请求打到节点，节点上的 kube-proxy 完成到 Pod 的最后一步转发；一个专门的「load balancer Pod」监听 Service 对象变化，通过 F5 的 Web API 动态更新后端池。
- 网络用 Calico + BGP 做路由通告，让 F5 与 Pod 网络能对接；自动扩缩容当时只做了准备（按上下界复制 + `kubectl scale`），尚未实现反应式伸缩。

## 导读

这是一篇少见的「集成视角」案例：讲的不是 Kubernetes 有多好，而是当公司已经有一整套 VM 平台、Puppet 供给体系、F5 负载均衡和消息队列时，怎么把 Kubernetes 塞进去而不推倒重来。文章把问题拆成四块，逐块给出取舍——用 Capistrano 扩展包住 kubectl 以隔离上游变更，用 ConfigMap 替掉运行时 cURL 拉配置，用消息队列绕开 TCP 服务发现，用「监听 Service 对象的 Pod」把动态 Pod 变化翻译成 F5 的静态配置。读完你能拿到一套在既有基础设施上落地 Kubernetes 的方法论，也能看清当年（2016）哪些能力还得自己造。

---

[Skytap](https://www.skytap.com/) 是一个全球公有云，为客户提供在任何给定状态下保存与克隆复杂虚拟化环境的能力。我们的客户包括在混合云中运行应用的企业组织、提供[虚拟培训实验室](https://www.skytap.com/solutions/virtual-training/)的教育机构、需要易于维护的开发测试实验室的用户，以及各种拥有不同 DevOps 工作流的组织。

一段时间以前，我们开始加速业务增长——用户基数与工程组织同时在持续扩大。这是令人兴奋且有回报的挑战！但要让应用与组织平滑地扩展并不容易，我们谨慎地对待这件事。当我们最初开始寻找改进工具链以支撑规模时，很清楚传统的操作系统级虚拟化无法有效达成我们的扩展目标。我们发现 VM 的持久性会鼓励工程师构建并维护定制的「宠物」VM；这和我们想要构建可复用、状态稳定可预测的运行时环境的愿望并不一致。幸运的是，Docker 与 Kubernetes 社区的增长与我们的增长同步，社区参与度的爆发（从我们的角度看）帮助这些工具走向成熟。

本文探讨 Skytap 如何把 Kubernetes 作为关键组件，用在承载 Skytap Cloud 增长中生产负载的服务里。

随着工程师数量增加，我们希望保持敏捷，并继续让各组件在软件开发生命周期内保持归属清晰。这要求我们在流程的关键环节做大量模块化并保持一致。过去我们通过 VM 与环境模板做系统级打包来推动复用，但随着规模扩大，容器作为打包机制变得越来越重要，因为它们相对轻量，且能精确控制运行时环境。

除了打包上的灵活性，容器还帮助我们建立更高效的资源利用，并阻止一种不断增长的复杂性——团队天然倾向于把资源混进大型、高度专用的 VM 里。举例来说，我们的运维团队会安装监控健康度与资源利用率的工具，开发团队会部署某个服务，安全团队可能安装流量监控；把这些全都塞进一台 VM 会极大增加测试负担，而且经常带来意外——哎呀，你不小心引入了一个新的系统级 Ruby gem！

用 Docker 把服务中的单个组件容器化相当简单。上手容易，但任何构建过含多个组件的分布式系统的人都知道，真正的难点在部署、伸缩、可用性、一致性，以及集群内各单元之间的通信。

**让我们容器化吧！**

我们已经开始把许多深爱的宠物 VM 换成——[套用那句老话](https://ericsysmin.com/2016/03/07/pets-vs-cattle/)——牛群。

```
_____
/ Moo \
\---- /
       \   ^__^
        \  (oo)\_______
           (__)\       )\/\
               ||-----w |
               ||     ||
```

不过，分布式系统的挑战并不会因为造出一大群散养的容器就变简单。开始使用容器时，我们意识到需要一个容器管理框架。我们评估了 Docker Swarm、Mesosphere 和 Kubernetes，但发现 Mesosphere 的使用模型不符合我们的需求——我们需要管理离散 VM 的能力，这与 Mesosphere 的「分布式操作系统」模型不匹配——而 Docker Swarm 当时还不够成熟。于是我们选择了 Kubernetes。

启动 Kubernetes 并构建一个新的分布式服务相对容易（对这类服务而言这话也只能说到这个程度：你终究绕不过 [CAP 定理](https://en.wikipedia.org/wiki/CAP_theorem)）。然而，我们需要把容器管理与既有平台和基础设施集成起来。平台的一些组件用 VM 承载更合适，而且我们需要能够迭代地把服务容器化。

我们把这一集成问题拆成四类：

1. 服务控制与部署
2. 服务间通信
3. 基础设施集成
4. 工程支持与教育

**服务控制与部署**

我们使用 [Capistrano](https://github.com/capistrano/capistrano) 的自定义扩展（我们称之为 Skycap）来部署服务并在运行时管理这些服务。对我们来说，用一套单一且久经考验的框架同时管理容器化服务与经典服务很重要。我们还需要把 Skycap 与 Kubernetes 这类活跃开发中的工具必然带来的破坏性变更隔离开。

为此，我们在服务控制框架中加入包装层，把 kubectl 隔离在 Skycap 之后，并处理诸如忽略虚假日志消息之类的问题。

部署给我们增加了一层复杂度。Docker 镜像是一种很好的软件打包方式，但历史上我们是从源码部署，而不是从软件包部署。我们的工程团队预期「改源码就足以让工作发布」；开发者不希望还要处理额外的打包步骤。我们并没有为了容器化而重建整个部署与编排框架，而是为容器化服务使用一条持续集成流水线。每次向项目提交，我们都会自动构建一个新的 Docker 镜像，然后用该提交的 Mercurial（Hg）变更集编号给它打标签。在 Skycap 一侧，从某个特定 Hg 修订版本部署时，就会去拉取打了相同修订号标签的 Docker 镜像。

我们在多个环境之间复用容器镜像。这要求把环境相关的配置注入到每个容器实例中。直到不久前，我们还用类似的「基于源码」的思路来注入这些配置值：每个容器在运行时通过 cURL 从仓库拉取原始文件，从而拿到相关的 Hg 配置文件。但网络可用性与波动是最好避开的问题，所以现在我们把配置加载到 Kubernetes 的 [**ConfigMap**](https://kubernetes.io/blog/2016/04/configuration-management-with-containers) 特性中。这不仅简化了我们的 Docker 镜像，还让 Pod 启动更快、更可预测（因为容器不必再从 Hg 下载文件）。

**服务间通信**

我们的服务主要通过两种方式通信。第一种是消息代理（message brokering），这在 Skytap 平台内部的进程间通信中很典型。第二种是直接的点对点 TCP 连接，这对于与外部世界通信的服务（例如 Web 服务）很典型。我们会在下一节把 TCP 方式作为基础设施集成的一部分来讨论。

以服务能够理解的方式管理 Pod 之间的直连是很复杂的。此外，我们的容器化服务还需要与经典的基于 VM 的服务通信。为缓解这种复杂性，我们主要使用既有的消息队列系统。这帮助我们避免为了处理 Pod 与非 Kubernetes 服务之间的流量而另写一套基于 TCP 的服务发现与负载均衡系统。

这降低了我们的配置负担——服务只需要知道如何与消息队列通信，而不必知道如何与它需要交互的每一个其他服务通信。我们在管理 Pod 运行状态之类的事情上获得了额外灵活性：节点重启期间消息会在队列中缓冲，我们也不必在每次 Pod 加入或离开集群时重新配置 TCP 端点。更进一步，MQ 模型让我们可以用更准确的「拉取式」方法管理负载均衡：由接收方决定自己何时准备好处理新消息，而不是用「最少连接数」这类只统计打开套接字数量来估算负载的启发式方法。

相比迁移那些使用复杂 TCP 直连或负载均衡连接的服务，把启用了 MQ 的服务迁移到 Kubernetes 相对直接。此外，消息代理提供的隔离意味着，从经典服务切换到基于容器的服务，对其他任何启用了 MQ 的服务来说基本上是透明的。

**基础设施集成**

作为基础设施提供商，我们在为平台配置 Kubernetes 时面临一些独特的挑战。[AWS](https://aws.amazon.com/) 与 [GCP](https://cloud.google.com/) 提供了开箱即用的方案，简化了 Kubernetes 的供给，但它们对底层基础设施做了一些与我们的现实不符的假设。有些组织拥有专门建造的数据中心。这条路会要求我们放弃现有的负载均衡基础设施、基于 Puppet 的供给系统，以及围绕这些工具积累的专业能力。我们对放弃这些工具和既有经验没有兴趣，所以我们需要一种能与我们的世界集成、而不是重建我们世界的 Kubernetes 管理方式。

于是，我们用 Puppet 来供给和配置 VM，这些 VM 反过来运行 Skytap 平台。我们编写了自定义部署脚本在这些 VM 上安装 Kubernetes，并与运维团队协作，为 Kube-master 与 Kube-node 主机做容量规划。

在上一节我们提到了基于点对点 TCP 的通信。对于面向客户的服务，Pod 需要一种与 Skytap 三层网络基础设施对接的方式。Skytap 中的例子包括基于 HTTPS 的 Web 应用与 API、基于 Web Socket 的远程桌面、FTP、TCP/UDP 端口转发服务、完整公网 IP 等等。我们需要仔细管理这类外部流量的入向与出向，并且历史上一直使用 [F5](https://f5.com/) 负载均衡器。面向内部服务的 MQ 基础设施不足以承载这类负载，因为各类客户端（例如 Web 浏览器）使用的协议非常具体，而 TCP 是它们的最低共同标准。

为了让负载均衡器与我们的 Kubernetes Pod 通信，我们在每个节点上运行 kube-proxy。负载均衡器把流量路由到节点，再由 kube-proxy 完成到相应 Pod 的最后一步交接。

下图示意这条外部请求路径：F5 并不直接认识 Pod，它只把流量交给某个节点，入节点之后才由 kube-proxy 完成到后端 Pod 的一跳。

{{< figure src="/images/posts/kubernetes/125-skytap-modernizing-microservice-architecture-with-kubernetes/01-flow.svg" caption="F5 只按后端池把请求打到节点，节点上的 kube-proxy 负责最后一步转发，Pod 地址对负载均衡器不可见。" >}}

而 F5 后端池里的节点列表是动态的，靠一个专门的「load balancer」Pod 维持：它 watch Kubernetes 的 svc 对象，一旦发现 Pod 增减就调用 F5 的 Web API 更新池成员。于是「Pod 会漂移」这件事被挡在了负载均衡设备之外，对发起请求的客户端完全不可见。

我们不能忘记，Kubernetes 还需要在 Pod 之间路由流量（无论基于 TCP 还是基于 MQ 的消息传递）。我们为 Kubernetes 网络使用 [Calico](https://www.projectcalico.org/calico-networking-for-kubernetes/) 插件，并配了一个专用服务：当 Kubernetes 启动或回收 Pod 时，用它来重新配置 F5。Calico 通过 [BGP](https://en.wikipedia.org/wiki/Border_Gateway_Protocol) 处理路由通告，这简化了与 F5 的集成。

当 Pod 进入或离开集群时，F5 也需要重新配置它的[负载均衡池](https://support.f5.com/kb/en-us/products/big-ip_ltm/manuals/product/ltm-concepts-11-2-0/ltm_pools.html)。F5 设备维护一个由后端组成的负载均衡池；进入容器化服务的流量经这个池被导向承载服务 Pod 的某个节点。对于静态网络配置，这很直接——但由于我们用 Kubernetes 管理 Pod 的复制与可用性，网络状况就变成动态的了。为应对变化，我们有一个「load balancer」Pod，它监视 Kubernetes 的 svc 对象变化；如果某个 Pod 被移除或新增，这个「load balancer」Pod 会通过 svc 对象检测到变化，然后通过设备的 Web API 更新 F5 配置。这样，Kubernetes 透明地处理复制与故障转移/恢复，而动态的负载均衡器配置让这个过程对发起请求的服务或用户始终保持不可见。同样，Calico 虚拟网络加 F5 负载均衡器的组合意味着：无论是运行在传统 VM 基础设施上的服务，还是已迁移到容器的服务，TCP 连接的行为都应当保持一致。

有了网络的动态重配置，Kubernetes 的复制机制让水平扩缩容和（大部分）故障转移/恢复变得非常直接。我们还没有达到反应式伸缩的里程碑，但已经用 Kubernetes 与 Calico 基础设施打好了地基，让实现它的一条路径变得清晰：

- 为服务的副本数配置上下界
- 构建一个负载分析与伸缩服务（简单吧？）
- 如果负载模式匹配伸缩服务中配置的触发器（例如请求速率或请求量超过某个界限），执行：`kubectl scale --replicas=COUNT rc NAME`

这将让我们在平台层面而非应用自身实现细粒度的自动扩缩容控制——但我们也会评估 Kubernetes 中的 [**Horizontal Pod Autoscaling**](/docs/user-guide/horizontal-pod-autoscaling/)，它可能无需自定义服务就能满足我们的需求。

请关注[我们的 GitHub 账号](https://github.com/skytap)与 [Skytap 博客](https://www.skytap.com/blog/)；随着我们对这类问题的解决方案逐步成熟，我们希望与开源社区分享我们构建的东西。

> 💡 **译注**：为什么 Skytap 宁愿加一个「load balancer Pod」去改 F5，也不直接把 Service 暴露成 LoadBalancer 类型？因为 2016 年的 Kubernetes 还没有通用的 cloud provider 实现来驱动一台自建的 F5 设备——LoadBalancer 类型要求云厂商提供 API 去创建外部 LB。他们的做法本质上是自己写了一个 controller：watch Service 对象、把期望状态翻译成对 F5 的 API 调用。这正是后来 Service controller / ingress controller 模式的雏形，只是当年必须自己造。

**工程支持**

像我们这样的容器化项目，需要参与维护和贡献平台的工程师改变工作流，并学习创建与排查服务的新方法。

由于不同的学习风格需要多管齐下的方式，我们从三方面入手：文档、直接触达工程师（也就是 brownbag 分享或团队辅导），以及提供易于获取的临时支持。

我们持续维护一批文档，指导如何把经典服务迁移到 Kubernetes、如何创建新服务、如何运维容器化服务。文档并不适合所有人，而且尽管我们尽了最大努力，有时它还是会缺失或不完整，所以我们还运营一个内部的 #kube-help Slack 频道，任何人都可以进来求助，或安排更深入的一对一讨论。

我们还有一个更有力的支持工具：我们会自动构建并测试包含这套 Kubernetes 基础设施的类生产环境，这让工程师可以有很大自由度去实验和动手使用 Kubernetes。我们在[这篇文章](https://www.skytap.com/blog/continuous-delivery-fully-functional-environments-skytap-part-1/)中更详细地探讨了自动化环境交付。

**最后的思考**

我们在 Kubernetes 和容器化整体上取得了很大成功，但也确实发现，与一套既有全栈环境集成会带来许多挑战。从企业生命周期角度看虽然不算开箱即用，但 Kubernetes 的灵活性与可配置性仍然是构建我们模块化服务生态的非常强大的工具。

我们喜欢应用现代化的挑战。Skytap 平台非常适合这类迁移工作——当然，我们在 Skytap 里运行 Skytap，这对我们的 Kubernetes 集成项目帮助极大。如果你正在规划自己的现代化工作，[联系我们](https://www.skytap.com/)，我们乐意帮忙。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 迁移的第一性问题不是「用什么编排器」，而是「哪些组件适合留在 VM、哪些适合容器化」——Skytap 明确保留了离散 VM 管理能力。
- 用包装层（Skycap 包 kubectl）隔离上游的破坏性变更、用 CI 按 Hg 变更集自动打镜像标签，两者共同让「开发者只改源码」这件事在容器时代继续成立。
- 运行时 cURL 拉配置是常见的临时做法，但引入了对网络的依赖；改用 ConfigMap 后 Pod 启动更快也更可预测。
- 优先复用既有消息队列而不是自建 TCP 服务发现，是降低集成风险的关键决策——切换过程对其他服务透明。
- 动态 Pod 与静态外部 LB 之间的矛盾必须由 controller 弥合：watch Service 对象、调用设备 API，而不是指望编排器开箱支持。
- 自动扩缩容在 2016 年仍需自建（上下界 + 负载分析 + `kubectl scale`），HPA 当时只是待评估选项。
