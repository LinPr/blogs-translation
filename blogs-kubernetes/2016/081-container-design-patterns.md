# 容器设计模式

> 原文标题：Container Design Patterns
> 原文链接：https://kubernetes.io/blog/2016/06/container-design-patterns/
> 发布日期：2016-06-21
> 原文作者：Brendan Burns（Google）、David Oppenheimer（Google）

---

## 核心要点

- Kubernetes 的 API 有两类受众：给管理员做管理动作的 API，以及给容器化应用与管理平台交互的 API，前者的能力已经铺开，后者才刚开始。
- 已经在 Kubernetes 里落地的「应用侧 API」至少有三种：`graceful termination` 回调、liveness/readiness 探针、ConfigMap。
- 作者把容器设计模式分成三类：管理类模式、同一节点上多个协作容器组成的模式、跨多个节点上容器协作的模式。
- 类比的参照物是面向对象的设计模式；容器与软件对象在模块化、封装、抽象、复用上提供类似的好处，而 HTTP + JSON 让这些好处与语言无关。
- `Pod` 抽象是后两类模式（单节点多容器协作、跨节点协作）的关键使能器——「一组容器」被当成一个可调度、可共享资源的整体。
- 观点出处是 HotCloud '16 的论文；作者认为这只是把 Borg 十年经验带入开源社区的第一步，模式本身还需要与学术界、实践界一起继续归纳和固化。

## 导读

这篇文章不是功能介绍，而是一次「范式宣言」：Kubernetes 想做的不仅是指挥系统把应用跑起来，还要给开发者一套写分布式应用的积木。文章先给出三个已经存在的应用侧 API 作为证据，再把它们归类成三类设计模式，并指出 Pod 是其中两类的支点。读完之后，你会更容易把后续几年里出现的 sidecar、ambassador、adapter、init container 这些名词放回它们所属的位置：它们不是零散技巧，而是同一套「容器即对象」思路的延伸。

---

Kubernetes 自动化了应用的部署、运维与扩缩容，但我们在 Kubernetes 项目里的目标不止于系统管理——我们希望 Kubernetes 也能帮助开发者。Kubernetes 应当让他们更容易编写运行在云端和数据中心环境里的分布式应用与服务。为此，Kubernetes 不仅定义了供管理员执行管理动作的 API，也定义了供容器化应用与管理平台交互的 API。

我们在后一方面的工作才刚刚开始，但你已经能在 Kubernetes 的几个特性里看到它的雏形。例如：

- [优雅终止（graceful termination）](https://kubernetes.io/docs/api-reference/v1/definitions/#_v1_podspec)机制会在容器被杀掉之前的可配置时间段内，向容器发起一次回调（触发原因可能是滚动更新、节点排水维护等）。这使应用能够干净地关闭，例如把内存中的状态持久化、干净地结束打开的连接。
- [Liveness 与 readiness 探针](https://kubernetes.io/docs/user-guide/production-pods/#liveness-and-readiness-probes-aka-health-checks)会去检查一个可配置的应用 HTTP 端点（也支持其他探针类型），以判断容器是否存活、是否准备好接收流量。检查结果决定 Kubernetes 是否会重启该容器、是否把它纳入其 Service 的负载均衡池等。
- [ConfigMap](https://kubernetes.io/docs/user-guide/configmap/)让应用可以从 Kubernetes 资源里读取配置，而不是依赖命令行参数。

更一般地看，我们认为 Kubernetes 正在催生新一代设计模式，类似于[面向对象的设计模式](https://en.wikipedia.org/wiki/Object-oriented_programming#Design_patterns)，只不过这次是面向容器化应用的。设计模式从容器化架构中涌现并不令人意外——在模块化/打包、抽象和复用方面，容器提供了与软件对象相同的许多好处。更好的是，由于容器之间通常通过 HTTP 和 JSON 这类广泛可用的数据格式交互，这些好处可以以与语言无关的方式提供。

本周 Kubernetes 联合创始人 Brendan Burns 将在[第八届 Usenix 云计算热点研讨会](https://www.usenix.org/conference/hotcloud16)（HotCloud '16）上展示一篇[**论文**](https://www.usenix.org/conference/hotcloud16/workshop-program/presentation/burns)，概述我们对这一主题的思考。这个会议是学术界研究者与产业实践者聚在一起讨论私有云与公有云技术前沿想法的地方。论文描述了三类模式：管理类模式（例如上面提到的那些）、涉及同一节点上多个协作容器的模式，以及涉及跨多个节点上容器的模式。我们不想破坏读论文的乐趣，但可以说：你会看到 [Pod](https://kubernetes.io/docs/user-guide/pods/) 抽象是后两类模式的关键使能器。

> 💡 **译注**：为什么 Pod 是「后两类模式」的关键？因为单节点上的多容器协作（如 sidecar 共享网络与卷）和跨节点的容器协作，都需要一个「比容器大、比节点小」的调度与生命周期单位。没有 Pod，共享网络命名空间、共享卷、原子调度这些能力就得由每个应用自己重新发明一遍；有了 Pod，模式就可以被表达成「同一个 Pod 里放哪几个容器、它们各自承担什么角色」。这也是后来 sidecar、ambassador、adapter 这些名字能被标准化讨论的前提。

随着 Kubernetes 项目持续把我们十年 [Borg](https://queue.acm.org/detail.cfm?id=2898444) 经验带给开源社区，我们的目标不仅是让大规模应用部署与运维变得简单可靠，还要让「一开始就用云原生方式写应用」变得容易。围绕基于容器的服务的设计模式、以及 Kubernetes 对这些模式的使能作用，我们做的记录与梳理工作就是这个方向上的第一步。我们期待与学术界和实践界一起识别并固化更多模式，目标是帮助容器兑现它的承诺：让整个软件生命周期——从开发、到部署、到运维——都变得更简单、更可靠。

想了解更多关于 Kubernetes 项目的信息，请访问 [kubernetes.io](http://kubernetes.io/)，或在 Slack 上与我们交流：[slack.kubernetes.io](http://slack.kubernetes.io/)。

## 总结

- 这篇文章的价值在于分类框架而非新特性：管理类、单节点多容器协作、跨节点协作，三类模式各自解决的问题不同，混在一起谈容易失焦。
- 判断一个「模式」是否成立，看它是否依赖平台提供的原语。优雅终止、探针、ConfigMap 之所以是模式而不是技巧，是因为它们背后有 kubelet 与 API Server 的约定在支撑。
- Pod 是这套框架的地基：它把「共享网络、共享卷、原子调度」变成平台保证，应用侧才能只关心角色划分。
- 需要注意的是时间点：文中提到的 API 路径（如 `/docs/user-guide/...`）和当时的能力集都属于 1.2/1.3 时代，读的时候不要把这些当成当前行为。
- 作者明确说这只是第一步——模式需要社区共同归纳。换句话说，后续出现的那些模式名字不是官方钦定，而是实践收敛的结果。
